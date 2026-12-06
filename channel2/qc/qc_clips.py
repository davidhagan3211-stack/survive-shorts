"""Channel 2 automatic clip QC (free, CPU: numpy + OpenCV 4). One of TWO gates: a take is usable only where this
automatic check passes AND the visual review (channel2/qc/REVIEW_GUIDE.md -> review.json) approves it.
python3 channel2/qc/qc_clips.py CLIPS_DIR SHOTS.json OUT_DIR

Per take, per frame (16 fps source):
- face_intrusion  shots with "qc": {"no_face": true} (hand/prop inserts): a face (frontal or profile Haar detector) in
                  >= 3 consecutive frames = character substitution / extra anatomy.          -> FAIL from that frame
- novel           share of the frame in colours that were absent from the first 4 frames (HSV 18x6x6 bins): a new
                  person (other hair/skin/clothes) brings new colours. Rise > 1.5 % of the frame within 0.5 s, or
                  > 4 % in total = character substitution / clothing change.  -> FAIL (from the start of the rise)
- drift           colour signature (HSV hue x saturation histogram, Bhattacharyya) against the first frame: > 0.45, or
                  a jump > 0.15 within 0.5 s = morphing / set change. (Slow drift is normal: the shot moves.) -> FAIL
- track           "qc": {"track": {"name": [x, y, w, h]}} (pixels of the start frame; use an object that nothing
                  covers): searched near its last position; correlation below 80 % of its first-frames level for
                  >= 4 frames = object disappearance.                                         -> FAIL
- glare           share of bright pixels (luma >= 225) grows > 4 % of the frame over the first frame, or > 8 %
                  near-white (>= 245): light floods / hides the subject.                       -> FAIL
- flicker         frame-to-frame jump of mean brightness beyond the local trend.                -> FAIL
- boil            optical-flow warp residual (what motion cannot explain: morphing, boiling texture, background
                  instability), relative to the clip's own median.                             -> FAIL above a ceiling
- camera          global (median) motion in px/frame at 720 px wide: reported, and > 6 px/frame is flagged for the
                  visual check ("camera movement that disguises poor animation").
The Haar face detector is weak on illustrated profiles: an extra signal, not the main one.
Thresholds are calibrated on run 47552421498's 15 takes against the visual labels (calibration.md).
A take's result is "clean_until" = the time of the first FAIL (or its full length): cut.json may only use
[in, in+dur] inside it. Feet sliding, extra fingers, anatomy and physical interaction are visual checks only."""
import json, pathlib, sys
import cv2
import numpy as np

FPS = 16
TH = dict(novel_slope=1.5, novel_abs=4.0, drift_abs=0.45, drift_slope=0.15, track_rel=0.8, glare_rise=4.0,
          clip_abs=0.08, flicker=4.0, boil_rel=2.6, camera=6.0, face_run=3, track_run=4, win=8)
HAAR = [cv2.CascadeClassifier(cv2.data.haarcascades + f) for f in
        ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")]


def frames(path):
    cap, out = cv2.VideoCapture(str(path)), []
    while True:
        ok, f = cap.read()
        if not ok:
            return out
        out.append(f)


def faces(img):
    g = cv2.equalizeHist(cv2.cvtColor(cv2.resize(img, (360, 640)), cv2.COLOR_BGR2GRAY))
    n = 0
    for c in HAAR:
        for im in (g, cv2.flip(g, 1)):                 # the profile detector only finds left-facing profiles
            n += len(c.detectMultiScale(im, 1.1, 6, minSize=(40, 40)))
    return n


def sig(img):
    h = cv2.calcHist([cv2.cvtColor(img, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 8], [0, 180, 0, 256])
    return cv2.normalize(h, h).astype(np.float32)


def q3(img):
    hsv = cv2.cvtColor(cv2.resize(img, (180, 320)), cv2.COLOR_BGR2HSV)
    return (hsv[..., 0] // 10).astype(np.int32) * 36 + (hsv[..., 1] // 43) * 6 + hsv[..., 2] // 43


def rise_at(v, d, win):
    """first index i where v[i + win] - v[i] > d (or None)"""
    return next((i for i in range(len(v) - win) if v[i + win] - v[i] > d), None)


def first_run(flags, run):
    """index where `run` consecutive True values start, else None"""
    k = 0
    for i, f in enumerate(flags):
        k = k + 1 if f else 0
        if k >= run:
            return i - run + 1
    return None


def analyse(path, qc):
    fr = frames(path)
    n, (H, W) = len(fr), fr[0].shape[:2]
    s = W / 720.0
    small = [cv2.cvtColor(cv2.resize(f, (180, 320)), cv2.COLOR_BGR2GRAY) for f in fr]
    luma = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fr]
    m = {}
    ref = np.zeros(18 * 36)
    for f in fr[:4]:
        ref += np.bincount(q3(f).ravel(), minlength=18 * 36)
    ref /= ref.sum()
    m["novel"] = [float((ref[q3(f)] < 2e-4).mean() * 100) for f in fr]
    m["bright"] = [float((l >= 225).mean() * 100) for l in luma]
    sig0 = sig(fr[0])
    m["drift"] = [float(cv2.compareHist(sig0, sig(f), cv2.HISTCMP_BHATTACHARYYA)) for f in fr]
    white = [float((l >= 245).mean()) for l in luma]
    m["overexposed"] = white
    mean = np.array([l.mean() for l in luma])
    trend = np.convolve(np.pad(mean, 2, mode="edge"), np.ones(5) / 5, mode="valid")
    m["flicker"] = [float(x) for x in np.abs(mean - trend)]
    boil, cam = [0.0], [0.0]
    for a, b in zip(small, small[1:]):
        flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        gx, gy = np.meshgrid(np.arange(180, dtype=np.float32), np.arange(320, dtype=np.float32))
        warped = cv2.remap(a, gx + flow[..., 0], gy + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        boil.append(float(np.abs(warped.astype(np.float32) - b.astype(np.float32))[8:-8, 8:-8].mean()))
        cam.append(float(np.hypot(np.median(flow[..., 0]), np.median(flow[..., 1])) * 4 / s))   # px/frame at 720 wide
    m["boil"], m["camera"] = boil, cam
    if qc.get("no_face"):
        m["faces"] = [faces(f) for f in fr]
    tracks = {}
    for name, (x, y, w, h) in (qc.get("track") or {}).items():
        x, y, w, h = (int(round(v * s)) for v in (x, y, w, h))
        tpl, pos, sc = luma[0][y:y + h, x:x + w], (x, y), []
        for l in luma:
            mx = max(w, h) // 2
            x0, y0 = max(0, pos[0] - mx), max(0, pos[1] - mx)
            win = l[y0:min(H, pos[1] + h + mx), x0:min(W, pos[0] + w + mx)]
            r = cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED)
            _, best, _, loc = cv2.minMaxLoc(r)
            sc.append(float(best))
            if best >= 0.4:
                pos = (x0 + loc[0], y0 + loc[1])
        tracks[name] = sc
    m["track"] = tracks

    fails, w = {}, TH["win"]
    cand = [rise_at(m["novel"], TH["novel_slope"], w), next((k for k, v in enumerate(m["novel"]) if v > TH["novel_abs"]), None)]
    cand = [c for c in cand if c is not None]
    if cand: fails["novel colours (character substitution / clothing change)"] = min(cand)
    cand = [rise_at(m["drift"], TH["drift_slope"], w), next((k for k, v in enumerate(m["drift"]) if v > TH["drift_abs"]), None)]
    cand = [c for c in cand if c is not None]
    if cand: fails["drift (morphing / set change)"] = min(cand)
    b0 = m["bright"][0]
    i = first_run([b - b0 > TH["glare_rise"] or wh > TH["clip_abs"] for b, wh in zip(m["bright"], white)], 2)
    if i is not None: fails["glare (light floods the frame / hides the subject)"] = i
    i = next((k for k, v in enumerate(m["flicker"]) if v > TH["flicker"]), None)
    if i is not None: fails["flicker"] = i
    med = float(np.median(boil[1:])) or 1e-6
    i = next((k for k, v in enumerate(boil) if v > TH["boil_rel"] * med), None)
    if i is not None: fails["boil (morphing / unstable background)"] = i
    if "faces" in m:
        i = first_run([f > 0 for f in m["faces"]], TH["face_run"])
        if i is not None: fails["face_intrusion (a face appears in a no-face insert)"] = i
    for name, sc in tracks.items():
        base = float(np.median(sc[1:7]))
        i = first_run([v < TH["track_rel"] * base for v in sc], TH["track_run"])
        if i is not None: fails[f"track lost: {name} (object disappears)"] = i
    first = min(fails.values()) if fails else n
    flags = []
    if max(cam) > TH["camera"]:
        flags.append(f"camera moves up to {max(cam):.1f} px/frame: check it does not hide poor animation")
    return dict(frames=n, seconds=round(n / FPS, 2), clean_until=round(first / FPS, 2),
                fails={k: round(v / FPS, 2) for k, v in sorted(fails.items(), key=lambda kv: kv[1])},
                flags=flags, peaks=dict(novel=round(max(m["novel"]), 2), glare_rise=round(max(m["bright"]) - m["bright"][0], 2),
                                        drift=round(max(m["drift"]), 3), overexposed=round(max(white), 3),
                                        flicker=round(max(m["flicker"]), 2), boil=round(max(boil), 2),
                                        boil_median=round(med, 2), camera=round(max(cam), 1),
                                        **({"faces_frames": int(sum(f > 0 for f in m["faces"]))} if "faces" in m else {}),
                                        **{f"track_{k}_min": round(min(v), 2) for k, v in tracks.items()})), m


def sheet(path, res, out):
    """contact sheet, a frame every 6, red border from the first automatic FAIL"""
    fr = frames(path)
    cut = int(round(res["clean_until"] * FPS))   # round, not int: 3.06 s * 16 = 48.96 used to paint a clean last frame red
    tiles = []
    for i in range(0, len(fr), 6):
        t = cv2.resize(fr[i], (180, 320))
        col = (0, 0, 255) if i >= cut else (0, 160, 0)
        cv2.rectangle(t, (0, 0), (179, 319), col, 4)
        cv2.putText(t, f"{i / FPS:.2f}s", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        tiles.append(t)
    cv2.imwrite(str(out), np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 85])


def main():
    clips, shots, out = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2])), pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    qcs = {c["id"]: dict(shots.get("qc_defaults", {}), **c.get("qc", {})) for c in shots["clips"]}
    report, lines = {}, ["| take | length | clean until | automatic FAILs (from s) | flags |", "|---|---|---|---|---|"]
    for avi in sorted(clips.rglob("*.avi")):
        tid = avi.stem
        res, m = analyse(avi, qcs.get(tid, {}))
        report[tid] = res
        sheet(avi, res, out / f"{tid}_qc.jpg")
        (out / f"{tid}_metrics.json").write_text(json.dumps(m))
        f = "; ".join(f"{k} @{v}" for k, v in res["fails"].items()) or "none"
        lines.append(f"| {tid} | {res['seconds']} s | **{res['clean_until']} s** | {f} | {'; '.join(res['flags'])} |")
        print(lines[-1], flush=True)
    (out / "qc.json").write_text(json.dumps(report, indent=1))
    (out / "qc.md").write_text("# Automatic clip QC\n\n" + "\n".join(lines) + "\n\nThresholds: " + json.dumps(TH) + "\n")


if __name__ == "__main__":
    main()
