"""The automatic sound chain, same for every episode and every voice:
  python sound.py scratch EPISODE MODEL_DIR OUT    free local stand-in voices (Kokoro) + exact sound and word times
  python sound.py mix EPISODE OUT                  places lines and effects from their measured lengths -> lines.json, cues.json, mix.wav, captions.ass
A paid voice only has to write the same OUT/<key>.wav and OUT/take.json ({key: who, text, dur, ph, words}); mix does the rest."""
import importlib, json, math, os, re, sys
import numpy as np
SR = 24000; FILL = dict(finn="&H00F6C27A", gaz="&H0080F08A", nia="&H0040C8FF", mo="&H007A8CFF", ruth="&H00E8D86A")          # caption colours (BGR): jacket colours, brightened


def scratch(E, model, out):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(model + "/timed.onnx", model + "/voices.bin"); J = {}
    for i, c in enumerate(E.SCRIPT):
        if c[0] == "sfx": continue
        v, sp = E.SCRATCH[c[0]]; a, sr, tm = k.create_timed(c[1], v, speed=sp, lang="en-gb"); key = f"{i:02d}_{c[0]}"; a = np.asarray(a); on = np.flatnonzero(np.abs(a) > .012); t0, t1 = max(0, on[0] / sr - .03), min(len(a) / sr, on[-1] / sr + .08); sf.write(f"{out}/{key}.wav", a[int(t0 * sr):int(t1 * sr)], sr)
        ph = [(t.phoneme, round(max(0, t.start - t0), 3), round(min(t1, t.end) - t0, 3)) for t in tm]; J[key] = dict(who=c[0], text=c[1], dur=round(t1 - t0, 3), ph=ph, words=words(c[1], ph, t1 - t0))
    json.dump(J, open(out + "/take.json", "w"), ensure_ascii=False)


def words(text, ph, dur):
    """word times from the spoken sounds; if the counts differ, by letters"""
    W = text.split(); g = [[]]
    for p, a, b in ph: g.append([]) if p == " " else g[-1].append((a, b)) if p.isalpha() or p in "ˈˌː" else None
    g = [q for q in g if q]
    if len(g) == len(W): return [(w, q[0][0], q[-1][1]) for w, q in zip(W, g)]
    n = np.cumsum([0] + [len(w) + 1 for w in W]) / sum(len(w) + 1 for w in W) * dur; return [(w, round(float(a), 3), round(float(b), 3)) for w, a, b in zip(W, n, n[1:])]


r = np.random.default_rng(3); T = lambda d: np.arange(int(d * SR)) / SR; noise = lambda n: r.normal(0, 1, n)
def lp(s, f, hi=0): k = np.fft.rfft(s); q = np.fft.rfftfreq(len(s), 1 / SR) + 1e-3; return np.fft.irfft(k / (1 + (q / f) ** 4) * (1 / (1 + (hi / q) ** 4) if hi else 1), len(s))
def knock(): t = T(.35); one = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, a, q in ((172, .5, 34), (318, .28, 48), (655, .10, 80))) + lp(noise(len(t)), 1500) * np.exp(-t * 140) * .35; o = np.zeros(int(.8 * SR)); [o.__setitem__(slice(int(i * .18 * SR), int(i * .18 * SR) + len(t)), o[int(i * .18 * SR):int(i * .18 * SR) + len(t)] + one * (.62 + .1 * i)) for i in range(3)]; return o
def thud(): t = T(.5); return .62 * (sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, a, q in ((66, .8, 14), (118, .4, 20))) + lp(noise(len(t)), 500) * np.exp(-t * 22) * .55)
def crunch():
    o = np.zeros(int(1.3 * SR))
    for i in range(6):
        for q in r.integers(0, int(.11 * SR), 26 if i == 0 else 9): j = int(i * .2 * SR) + q; o[j:j + 60] += noise(60) * np.exp(-np.arange(60) / 12) * (.16 if i == 0 else .045)
    return o
def door(): t = T(.5); f = 420 + 260 * t; return .05 * np.sin(2 * np.pi * np.cumsum(f) / SR + 2 * np.sin(2 * np.pi * 31 * t)) * np.sin(np.pi * t / .5) ** 2 + np.r_[np.zeros(int(.36 * SR)), lp(noise(len(t) - int(.36 * SR)), 900) * np.exp(-T(.5)[:len(t) - int(.36 * SR)] * 50) * .5]
def ping(): t = T(.7); return .10 * sum(np.sin(2 * np.pi * f * t) * a * np.exp(-t * 7) for f, a in ((1568, 1), (3136, .3)))
def kick(): t = T(.2); return .45 * np.sin(2 * np.pi * 95 * t) * np.exp(-t * 32) + lp(noise(len(t)), 1200) * np.exp(-t * 60) * .3
def sofa(): t = T(.8); return lp(noise(len(t)), 700, 90) * np.sin(np.pi * t / .8) ** 2 * .22
def neigh():
    t = T(1.25); f = np.interp(t, [0, .18, .5, 1.25], [700, 1250, 980, 430]) * (1 + .10 * np.sin(2 * np.pi * 13 * t)); p = 2 * np.pi * np.cumsum(f) / SR; s = sum(np.sin(p * h) / h ** 1.1 for h in range(1, 9)) + lp(noise(len(t)), 2600, 700) * .9; return .11 * s * np.interp(t, [0, .05, .8, 1.25], [0, 1, .75, 0]) * (.72 + .28 * np.sin(2 * np.pi * 13 * t))
def silence(): return np.zeros(8)


def mix(E, out):
    import soundfile as sf
    take = json.load(open(out + "/take.json")); t = .0; J, cues = {}, []
    for i, c in enumerate(E.SCRIPT):
        t += c[2] * getattr(E, "PACE", 1.)
        if c[0] == "sfx": cues.append((c[1], round(t, 3), c[4])); t += c[3]
        else: k = f"{i:02d}_{c[0]}"; L = J[k] = {**take[k], "at": round(t, 3)}; t += L["dur"]
    n = int(t * SR); v, x = np.zeros(n), np.zeros(n)
    def put(b, at, s): j = int(at * SR); m = min(len(s), n - j); b[j:j + m] += s[:m]
    for k, L in J.items():
        a, sr = sf.read(f"{out}/{k}.wav"); a = a if sr == SR else np.interp(np.arange(0, len(a) / sr, 1 / SR), np.arange(len(a)) / sr, a); put(v, L["at"], a / np.sqrt((a[np.abs(a) > .02] ** 2).mean()) * .11)
    for name, at, _ in cues: put(x, at, globals()[name]())
    e = np.convolve(v, np.r_[np.zeros(int(.019 * SR)), .10, np.zeros(int(.012 * SR)), .06])[:n]; m = np.tanh((v + e + x + lp(noise(n), 260) * .012) * 1.15); sf.write(out + "/mix.wav", m / max(1, np.abs(m).max() / .9), SR)
    json.dump(J, open(out + "/lines.json", "w"), ensure_ascii=False); json.dump(dict(end=round(t, 3), sfx=cues), open(out + "/cues.json", "w")); ass(J, out + "/captions.ass"); n_ = sum(len(L["words"]) for L in J.values()); print(f"{t:.1f} s, {n_} words, {len(J)} lines, {len(cues)} effects, speech {100 * sum(L['dur'] for L in J.values()) / t:.0f} %")


def ass(J, p, size=86, y=1400):
    """1-4 words at a time, the speaker's own colour plus a white outline, never over a mouth"""
    ts = lambda t: f"{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}"; H = "[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\n" + "".join(f"Style: {w},DejaVu Sans,{size},{c},&H00180C10,&H80000000,-1,1,7,3,5,90,200,0\n" for w, c in FILL.items()) + "\n[Events]\nFormat: Layer,Start,End,Style,Text\n"
    for L in J.values():
        g = []; n = 0
        for w, a, b in L["words"]:
            if not g or len(g[-1]) == 4 or n + len(w) > 15 or re.search(r"[.!?]$", g[-1][-1][0]): g.append([]); n = 0
            g[-1].append((w, a, b)); n += len(w) + 1
        for i, q in enumerate(g): a = L["at"] + q[0][1]; b = L["at"] + (g[i + 1][0][1] if i + 1 < len(g) else L["dur"] + .12); H += f"Dialogue: 0,{ts(a)},{ts(b)},{L['who']},{{\\pos(500,{y})\\fscx92\\fscy92\\t(0,70,\\fscx100\\fscy100)}}{' '.join(w for w, _, _ in q)}\n"
    open(p, "w").write(H)


if __name__ == "__main__":
    a = sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); E = importlib.import_module(a[1]); os.makedirs(a[-1], exist_ok=True); scratch(E, a[2], a[3]) if a[0] == "scratch" else mix(E, a[2])
