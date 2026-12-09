"""Event-driven sound design: every sound sits on the exact frame of its picture event (events.json from
render_board.py). No samples, no voice: synthesised (numpy + scipy).

python studio/director/sound.py events.json board.json out.wav
Events: step kick rattle smack flare torch_on torch_off whoosh impact plow_on cut sting horn joy plant touch.
Beds: wind (board "storm"), the plow's diesel once it is on. Board extras per beat: "sfx": [{"t": s, "s": name}].
"""
import sys, json, wave
import numpy as np
try:
    from scipy.signal import lfilter
except ImportError:          # slow fallback
    lfilter = None

SR = 48000
FPS = 30
ev = json.load(open(sys.argv[1]))
board = json.load(open(sys.argv[2]))
DUR = board["duration"]
N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR
L = np.zeros(N)
R = np.zeros(N)


def at(f):
    return int((f - 1) / FPS * SR)


def _g(e):
    return float(e.get("gain", 1.0))


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR)
    if lfilter is not None:
        return lfilter([1 - a], [1, -a], x)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def bandpass(x, lo, hi):
    return lowpass(x, hi) - lowpass(x, lo)


def env(n, attack, decay):
    k = np.arange(n) / SR
    return np.minimum(1, k / max(attack, 1e-4)) * np.exp(-k / decay)


def add(sig, start, gain=1.0, pan=0.0):
    s = max(0, start)
    e = min(N, s + len(sig))
    if e <= s:
        return
    seg = sig[: e - s] * gain
    L[s:e] += seg * np.sqrt(0.5 * (1 - pan))
    R[s:e] += seg * np.sqrt(0.5 * (1 + pan))


def noise(n):
    return rng.standard_normal(n)


# ---------------------------------------------------------------- recipes
def crunch(start, gain=1.0, deep=True):
    """Boot into snow: a short low compression + crackly grains."""
    n = int(0.22 * SR)
    grains = np.zeros(n)
    for _ in range(int(rng.integers(7, 13))):
        p = int(rng.integers(0, int(0.12 * SR)))
        m = int(0.008 * SR)
        g = bandpass(noise(m), 1200, 5000) * env(m, 0.0003, 0.002) * rng.uniform(0.3, 1.0)
        grains[p:p + m] += g[: n - p]
    body = lowpass(noise(n), 350 if deep else 600) * env(n, 0.004, 0.05) * 3.0
    add(grains * 0.9 + body, start, 0.55 * gain, rng.uniform(-0.2, 0.2))


def kick(start):
    n = int(0.25 * SR)
    add(bandpass(noise(n), 1500, 7000) * env(n, 0.01, 0.06), start, 0.18, rng.uniform(-0.3, 0.3))


def rattle(start, count=5, period=0.12):
    for i in range(count):
        n = int(0.06 * SR)
        for j in range(3):
            c = bandpass(noise(n), 2500, 7000) * env(n, 0.0005, 0.008)
            add(c, start + int(i * period * SR) + j * int(0.012 * SR), 0.9 * (1 - i * 0.12), -0.3)


def smack(start):
    n = int(0.25 * SR)
    k = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (95 - 40 * k / 0.25) * k) * env(n, 0.001, 0.05)
    slap = bandpass(noise(n), 400, 4000) * env(n, 0.0005, 0.02)
    add(thump * 1.3 + slap * 0.9, start, 1.0, -0.2)


def flare(start):
    n = int(0.35 * SR)
    k = np.arange(n) / SR
    tink = (np.sin(2 * np.pi * 2650 * k) + 0.4 * np.sin(2 * np.pi * 5300 * k)) * env(n, 0.001, 0.07)
    add(tink, start + int(0.02 * SR), 0.35, -0.2)
    add(bandpass(noise(n), 100, 900) * env(n, 0.01, 0.09), start, 0.6, -0.1)
    n = int(0.18 * SR)
    k = np.arange(n) / SR
    zip_ = np.sin(2 * np.pi * np.cumsum(1400 - 5000 * k) / SR) * env(n, 0.002, 0.06)
    add(zip_, start + int(0.06 * SR), 0.25, 0.1)


def buzz(start, level=1.0):
    n = int(SR / FPS)
    k = np.arange(n) / SR
    b = np.sign(np.sin(2 * np.pi * 120 * k)) * 0.5 + noise(n) * 0.4
    add(bandpass(b, 200, 3000) * level, start, 0.35, -0.3)


def click(start, gain=0.8):
    n = int(0.03 * SR)
    add(bandpass(noise(n), 1500, 6000) * env(n, 0.0005, 0.006), start, gain, -0.3)


def whoosh(start, dur=0.45, gain=0.5):
    n = int(dur * SR)
    k = np.arange(n) / SR
    e = np.sin(np.pi * k / dur) ** 2
    w = bandpass(noise(n), 300, 2500) * e
    add(w, start, gain, 0.0)


def impact(start, strength=1.0):
    n = int(0.6 * SR)
    k = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (70 - 35 * k / 0.6) * k) * env(n, 0.002, 0.12)
    poof = lowpass(noise(n), 900) * env(n, 0.005, 0.18) * 3
    add((boom * 1.4 + poof) * strength, start, 0.9, 0.0)
    for i in range(6):
        crunch(start + int(i * 0.03 * SR), 0.5 * strength)


def sting(start):
    """Dramatic reveal: a low swell + bright stab."""
    n = int(1.4 * SR)
    k = np.arange(n) / SR
    swell = (np.sin(2 * np.pi * 55 * k) + 0.6 * np.sin(2 * np.pi * 82.4 * k) + 0.3 * np.sin(2 * np.pi * 110 * k)) * np.minimum(1, k / 0.05) * np.exp(-k / 0.7)
    stab = bandpass(noise(n), 2000, 8000) * env(n, 0.001, 0.12)
    add(swell * 0.9 + stab * 0.4, start, 0.45, 0.0)


def joy(start):
    for i, hz in enumerate([523.25, 659.25, 783.99, 1046.5]):
        n = int(0.7 * SR)
        k = np.arange(n) / SR
        pl = (np.sin(2 * np.pi * hz * k) + 0.35 * np.sin(2 * np.pi * 2 * hz * k) + 0.1 * np.sin(2 * np.pi * 3 * hz * k)) * env(n, 0.002, 0.18)
        add(pl, start + i * int(0.055 * SR), 0.16, 0.25 * (i - 1.5) / 1.5)


def horn(start):
    n = int(0.32 * SR)
    k = np.arange(n) / SR
    e = np.minimum(1, k / 0.015) * np.minimum(1, (0.32 - k) / 0.04)
    h = (np.tanh(3 * np.sin(2 * np.pi * 349 * k)) + np.tanh(3 * np.sin(2 * np.pi * 440 * k))) * e
    add(lowpass(h, 2500), start, 0.2, -0.5)


def plow_bed(start):
    n = N - start
    if n <= 0:
        return
    k = np.arange(n) / SR
    fade = np.clip(k / 1.2, 0, 1) ** 1.5
    rum = (np.sin(2 * np.pi * 42 * k) + 0.5 * np.sin(2 * np.pi * 84 * k + 1) + 0.3 * np.sin(2 * np.pi * 126 * k)) \
        * (0.7 + 0.3 * np.sin(2 * np.pi * 8.5 * k)) + lowpass(noise(n), 300) * 1.5
    add(rum * fade, start, 0.22, -0.4)


# ---------------------------------------------------------------- the wind bed
storm = board.get("storm", 1.0)
if storm > 0:
    gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.31 * t + 1.0) * np.sin(2 * np.pi * 0.13 * t + 0.3)
    body = lowpass(noise(N), 500) * 2.4
    whistle = bandpass(noise(N), 700, 1300) * 0.9 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.47 * t) ** 2)
    wind = (body + whistle) * gust * storm
    # ducks a little under big moments so they land
    L += wind * 0.30
    R += np.roll(wind, 900) * 0.30

# ---------------------------------------------------------------- (2026-12-04) indoor room tone: fridge hum + faint street
if board.get("set") == "kitchen":
    hum = (np.sin(2 * np.pi * 50 * t) * 0.5 + np.sin(2 * np.pi * 100 * t) * 0.25) * 0.05 + lowpass(noise(N), 220) * 0.35
    L += hum * 0.25
    R += hum * 0.25


def tone(start, f0, f1, dur, gain, pan=0.0):
    """a sine sweep f0 -> f1 Hz (power-down / power-up)"""
    n = int(dur * SR); k = np.arange(n) / SR
    fr = f0 + (f1 - f0) * k / dur
    add(np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, 0.02, dur * 0.4), start, gain, pan)


def clonk(start, pitch=850, gain=0.8):
    """hollow ceramic knock (bowl on a head)"""
    n = int(0.35 * SR); k = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * pitch * k) + 0.6 * np.sin(2 * np.pi * pitch * 2.7 * k)) * np.exp(-k * 18)
    add(sig + bandpass(noise(n), 1500, 5000) * env(n, 0.001, 0.02), start, gain, 0.0)


CRASH_KIND = {"car": "metal", "bin1": "plastic", "bin2": "plastic", "bike": "metal_small", "table": "wood", "chair_max": "wood",
              "chair_far": "wood", "bowl": "ceramic", "mug": "ceramic", "spoon": "metal_small", "box": "card", "carton": "card",
              "cushion": "soft", "milkblob": "splash", "neighbour": "body"}
CRASH_KIND.update({"bin3": "plastic", "bike2": "metal_small", "toaster": "metal_small", "kettle": "plastic", "pan": "metal_small",
                   "cone0": "plastic", "cone1": "plastic", "ball": "soft", "dog": "soft", "fridge": "wood",
                   **{f"plate{i}": "ceramic" for i in range(6)}, **{f"cup{i}": "ceramic" for i in range(3)}})   # (2026-12-04) chaos kitchen
CRASH_KIND.update({**{f"cup{i}": "ceramic" for i in range(3, 7)}, **{f"plate{i}": "ceramic" for i in range(6, 18)},
                   "apple0": "soft", "apple1": "soft", "apple2": "soft", "orange0": "soft", "orange1": "soft", "lemon0": "soft",
                   "bottle0": "plastic", "bottle1": "plastic"})   # (2026-12-04, additions) mayhem kitchen props
crash_flakes = 0
# ---------------------------------------------------------------- events
last_torch = None
for e in ev:
    s, ty = at(e["f"]), e["type"]
    if ty == "step":
        crunch(s, 1.0 if e.get("style") != "land" else 1.6)
    elif ty == "kick":
        kick(s)
    elif ty == "rattle":
        rattle(s)
    elif ty == "smack":
        smack(s)
    elif ty == "flare":
        flare(s)
    elif ty in ("torch_on", "torch_off"):
        buzz(s, 1.0 if ty == "torch_on" else 0.4)
        click(s, 0.5)
    elif ty == "whoosh":
        whoosh(s)
    elif ty == "impact":
        impact(s, e.get("strength", 1.0))
    elif ty == "plow_on":
        plow_bed(s)
    elif ty == "sting":
        sting(s)
    elif ty == "joy":
        joy(s)
    elif ty == "horn":
        horn(s)
    elif ty in ("plant", "touch", "grab"):
        crunch(s, 0.8)
    elif ty == "throw":
        whoosh(s - int(0.08 * SR), 0.3, 0.55)
    elif ty == "release":
        click(s, 0.2)
    elif ty == "thud":
        impact(s, 0.45 * e.get("strength", 1.0))
    elif ty == "scrape":
        if e["f"] % 3 == 0:
            n = int(0.12 * SR)
            add(lowpass(noise(n), 900) * env(n, 0.01, 0.05) * 2, s, 0.25, 0.0)
    # ---- additions 2026-12-04 (visual-storytelling phase)
    elif ty == "click":                       # rubber switch under a mitten: a firm, close click
        click(s, 1.0)
        n = int(0.03 * SR); add(bandpass(noise(n), 2500, 6000) * env(n, 0.001, 0.01) * 1.2, s, 0.35, 0.0)
    elif ty == "dig":
        crunch(s, 0.9)
        n = int(0.25 * SR); add(lowpass(noise(n), 1400) * env(n, 0.02, 0.12) * 1.5, s + int(0.05 * SR), 0.22, 0.2)
    elif ty == "pat":
        crunch(s, 0.6, deep=False)
    elif ty == "collapse":                    # poles snap, fabric slumps under the snow, a heavy whump
        impact(s, 0.9)
        whoosh(s - int(0.1 * SR), 0.5, 0.6)
        for k in range(3):
            n = int(0.02 * SR); add(bandpass(noise(n), 1800, 5000) * env(n, 0.001, 0.008) * 2, s + int((0.03 + 0.07 * k) * SR), 0.3, -0.2 + 0.2 * k)
    elif ty == "window":                      # electric window motor
        n = int(0.55 * SR); k = np.arange(n) / SR
        add(bandpass(noise(n), 250, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * k)) * env(n, 0.04, 0.1) * 1.4, s, 0.3, -0.3)
    elif ty == "brake":                       # air brakes: a hiss as the truck settles
        n = int(0.7 * SR)
        add(bandpass(noise(n), 2500, 8000) * env(n, 0.01, 0.45) * 1.3, s, 0.35, -0.2)
    # ---- additions 2026-12-04 (gravity / kitchen)
    elif ty == "gravity_off" and e.get("region", "room") == "room":
        tone(s, 140, 38, 1.4, 0.35)                     # everything powers down
        whoosh(s, 0.9, 0.35)
    elif ty == "gravity_on" and e.get("region", "room") == "room":
        impact(s, 1.2)
        tone(s - int(0.25 * SR), 35, 90, 0.3, 0.3)
    elif ty == "tick":
        click(s, 0.55)
    elif ty == "crash":
        who = str(e.get("who", ""))
        kind = CRASH_KIND.get(who, "flake" if who.startswith("flake") else "wood")
        st = e.get("strength", 0.6)
        if kind == "flake":
            crash_flakes += 1
            if crash_flakes % 4 == 0:                   # a pattering of flakes, not 36 clicks
                click(s, 0.12)
        elif kind == "metal":
            impact(s, 1.5 * st + 0.4)
            n = int(0.6 * SR); add(bandpass(noise(n), 1800, 6000) * env(n, 0.002, 0.25) * 1.6, s, 0.4, -0.3)
            k = np.arange(int(2.4 * SR)) / SR           # and the car alarm starts
            alarm = np.sign(np.sin(2 * np.pi * np.where((k * 2.5) % 1 < 0.5, 950, 700) * k)) * 0.5
            add(bandpass(alarm, 500, 2500) * np.clip(k / 0.05, 0, 1) * np.clip((2.4 - k) / 0.3, 0, 1), s + int(0.25 * SR), 0.16, -0.4)
        elif kind == "metal_small":
            n = int(0.25 * SR); add(bandpass(noise(n), 2500, 8000) * env(n, 0.001, 0.08) * 1.5, s, 0.3 * st + 0.1, 0.2)
        elif kind == "plastic":
            impact(s, 0.5 * st + 0.2)
            n = int(0.2 * SR); add(bandpass(noise(n), 400, 1800) * env(n, 0.002, 0.07) * 1.6, s, 0.3, 0.3)
        elif kind == "ceramic":
            clonk(s, 1300, 0.35 * st + 0.15)
        elif kind == "splash":
            n = int(0.3 * SR); add(bandpass(noise(n), 300, 2500) * env(n, 0.005, 0.12) * 1.2, s, 0.3, 0.0)
        elif kind == "soft":
            impact(s, 0.2)
        elif kind == "body":
            impact(s, 0.7)
        else:                                            # wood: table / chairs
            impact(s, 0.9 * st + 0.3)
            n = int(0.18 * SR); add(bandpass(noise(n), 600, 2400) * env(n, 0.002, 0.06) * 1.8, s, 0.35, 0.1)
    # ---- additions 2026-12-07 (Channel 2 "sneeze" animatic)
    elif ty == "sneeze":                                 # breathy build-up "ah... ah..." then the burst
        n = int(0.9 * SR); kk = np.arange(n) / SR
        add(bandpass(noise(n), 700, 3200) * (kk / 0.9) ** 2 * 0.5, s - n, 0.35 * _g(e))
        m = int(0.35 * SR); add(bandpass(noise(m), 300, 5000) * env(m, 0.004, 0.09) * 2.2, s, 0.8 * _g(e))
        impact(s, 0.25 * _g(e))
    elif ty == "poof":                                   # air rushing in where he was
        n = int(0.8 * SR); kk = np.arange(n) / SR
        add(bandpass(noise(n), 300, 4000) * np.sin(np.pi * np.minimum(kk / 0.8, 1)) ** 2 * 0.9, s, 0.45 * _g(e))
    elif ty == "land_snow":
        n = int(0.5 * SR); add(lowpass(noise(n), 900) * env(n, 0.003, 0.12) * 2.0, s, 0.6 * _g(e)); impact(s, 0.5 * _g(e))
    elif ty == "splash_big":
        impact(s, 0.6 * _g(e))
        n = int(1.4 * SR); add(bandpass(noise(n), 250, 6000) * env(n, 0.004, 0.35) * 1.6, s, 0.7 * _g(e))
    elif ty == "splat":
        impact(s, 0.8 * _g(e))
        n = int(0.45 * SR); add(lowpass(noise(n), 1400) * env(n, 0.002, 0.1) * 2.2, s, 0.6 * _g(e))
    elif ty == "gasp":                                   # a crowd's sharp intake of breath
        for k in range(12):
            n = int(0.5 * SR); kk = np.arange(n) / SR
            add(bandpass(noise(n), rng.uniform(600, 1200), rng.uniform(2500, 4000)) * np.sin(np.pi * kk / 0.5) ** 3,
                s + int(rng.uniform(0, 0.12) * SR), 0.06 * _g(e), rng.uniform(-0.7, 0.7))
    elif ty == "sizzle":
        n = int(float(e.get("dur", 1.5)) * SR); kk = np.arange(n) / SR
        add(bandpass(noise(n), 3000, 9000) * (0.6 + 0.4 * rng.random(n)) * np.minimum(1, (kk[-1] - kk) / 0.3), s, 0.12 * _g(e))
    elif ty == "whistle":                                # lifeguard's whistle running out of puff
        n = int(0.6 * SR); kk = np.arange(n) / SR
        add(np.sin(2 * np.pi * (2900 - 900 * kk) * kk + 3 * np.sin(2 * np.pi * 40 * kk)) * env(n, 0.01, 0.3), s, 0.12 * _g(e))
    elif ty == "clink":
        clonk(s, 2400, 0.3 * _g(e))
    elif ty == "ticker":                                 # TV news jingle: three bright notes
        for k, f in enumerate((660, 880, 1320)):
            n = int(0.22 * SR); kk = np.arange(n) / SR
            add(np.sin(2 * np.pi * f * kk) * env(n, 0.005, 0.12), s + int(0.14 * k * SR), 0.2 * _g(e))
    elif ty == "rumble":
        n = int(float(e.get("dur", 2.0)) * SR); kk = np.arange(n) / SR
        add(lowpass(noise(n), 90) * 6 * np.sin(np.pi * kk / kk[-1]), s, 0.5 * _g(e))
    elif ty == "bump":
        impact(s, 0.15 * e.get("strength", 0.5))
    elif ty == "knock":
        impact(s, 0.4)
    elif ty == "land_on":
        if e.get("who") == "bowl":
            clonk(s, 820, 1.0)
            n = int(0.4 * SR); add(bandpass(noise(n), 400, 3000) * env(n, 0.01, 0.15), s + int(0.03 * SR), 0.35, 0.0)
        else:
            click(s, 0.3)                                # the last cornflake: one tiny tick in the silence
    elif ty == "cut" and e.get("move") == "whip":
        whoosh(s - int(0.15 * SR), 0.3, 0.4)

# ---- additions 2026-12-04 (tiny_max): the robot vacuum's motor bed follows its speed; phone + vacuum cues
VAC = board.get("movers", {}).get("vacuum", {}).get("path")
if VAC:
    import os as _os
    sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
    from director.movers import mover_at
    on_t = min([e["f"] / FPS for e in ev if e["type"] == "vac_on"] or [0.0])
    hop = 480
    sp = []
    for i in range(0, N, hop):
        tt = i / SR
        a_, b_ = mover_at(VAC, tt), mover_at(VAC, tt + 0.05)
        sp.append(((b_[0] - a_[0]) ** 2 + (b_[1] - a_[1]) ** 2) ** 0.5 / 0.05 + abs(b_[3] - a_[3]) / 0.05 * 0.08)
    sp = np.repeat(np.array(sp), hop)[:N]
    lvl = np.where(t >= on_t, 0.05 + 0.3 * np.clip(sp / 15.0, 0, 1), 0.0)
    lvl = lfilter([0.002], [1, -0.998], lvl) if lfilter else lvl
    motor = (np.sin(2 * np.pi * 96 * t) * 0.5 + np.sin(2 * np.pi * 192 * t) * 0.25 + np.sin(2 * np.pi * 288 * t) * 0.12)
    whirr = bandpass(noise(N), 500, 2600) * 0.8
    bed = (motor * 0.6 + whirr) * lvl
    L += bed * 0.9; R += bed * 0.9
for e in ev:
    s, ty = at(e["f"]), e["type"]
    if ty == "chime":                                     # the screen wakes: two soft rising notes
        tone(s, 880, 880, 0.18, 0.18, -0.1); tone(s + int(0.14 * SR), 1320, 1320, 0.3, 0.16, 0.1)
    elif ty == "lock_buzz":                               # face not recognised: a flat double buzz
        for k in (0, 1):
            n = int(0.16 * SR); kk = np.arange(n) / SR
            add(np.sign(np.sin(2 * np.pi * 150 * kk)) * env(n, 0.005, 0.03) * 0.5, s + int(k * 0.22 * SR), 0.3, 0.0)
    elif ty == "vac_on":                                  # the vacuum wakes: a cheerful two-note beep
        tone(s, 1046, 1046, 0.12, 0.2, 0.2); tone(s + int(0.15 * SR), 1568, 1568, 0.18, 0.2, 0.2)
    elif ty == "vac_bump":                                # plastic bumper against the chair leg
        impact(s, 0.6)
        n = int(0.2 * SR); add(bandpass(noise(n), 400, 1800) * env(n, 0.002, 0.07) * 1.6, s, 0.35, 0.2)
        tone(s + int(0.3 * SR), 700, 700, 0.1, 0.12, 0.2)
    elif ty == "vac_red":                                 # it has seen him: a low descending tone
        tone(s, 520, 260, 0.6, 0.28, 0.0)

# ---- additions 2026-12-04 (gravity_rework): smashing china, the fridge's huge landing, cupboard creaks
for e in ev:
    s, ty = at(e["f"]), e["type"]
    if ty == "clang":                                     # (2026-12-04) a frying pan hits a cupboard: metal ring + wood knock
        clonk(s, 700, 0.9); tone(s, 1180, 1150, 0.5, 0.25); tone(s, 1730, 1700, 0.35, 0.18)
    elif ty == "drawer":                                  # a drawer slides out: runner rumble + cutlery rattle
        n = int(0.25 * SR); add(bandpass(noise(n), 150, 900) * env(n, 0.01, 0.12), s, 0.35)
        for k in range(6):
            click(s + int((0.05 + 0.035 * k) * SR), 0.3)
    elif ty == "smash":                                     # china breaking: a bright crack + a shower of shards
        clonk(s, 1500, 0.5)
        n = int(0.5 * SR); add(bandpass(noise(n), 3000, 9000) * env(n, 0.001, 0.18) * 2.0, s, 0.5, 0.2)
        for k in range(5):
            click(s + int((0.06 + 0.05 * k) * SR), 0.25)
    elif ty == "heavy_crash":                             # 200 kg on the floor: a deep boom, rattles, a crack
        impact(s, 2.6)
        n = int(1.2 * SR); kk = np.arange(n) / SR
        add(np.sin(2 * np.pi * 42 * kk) * env(n, 0.002, 0.45) * 1.6, s, 0.9, 0.0)
        add(bandpass(noise(n), 800, 4000) * env(n, 0.01, 0.35) * 1.2, s + int(0.05 * SR), 0.4, -0.2)
    elif ty == "creak":                                   # a cupboard door swings open
        tone(s, 300, 520, 0.35, 0.08, -0.3)

# ---- additions 2026-12-06 (Channel 2, mystery): hinges, wooden steps on stairs, glass, a palm slam, heartbeat, booms
#      and ambience beds: board "beds": [[t, "forest" | "room" | "none"], ...]
def creak_long(s, dur=1.3, gain=0.22, pan=-0.1):
    n = int(dur * SR); kk = np.arange(n) / SR
    f = 180 + 140 * np.sin(2 * np.pi * 0.7 * kk) + 25 * rng.standard_normal(n).cumsum() / np.sqrt(np.arange(1, n + 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    rub = np.sign(np.sin(ph)) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 9 * kk)))
    add(bandpass(rub, 150, 2400) * env(n, 0.05, dur * 0.6), s, gain, pan)


def wood_step(s, gain=0.5, pan=0.0):
    n = int(0.22 * SR); kk = np.arange(n) / SR
    add(np.sin(2 * np.pi * 85 * kk) * env(n, 0.002, 0.06) * 1.4 + bandpass(noise(n), 200, 900) * env(n, 0.001, 0.04),
        s, gain, pan)


for e in ev:
    s, ty = at(e["f"]), e["type"]
    g = float(e.get("gain", 1.0))
    if ty == "door_creak":
        creak_long(s, float(e.get("dur", 1.4)), 0.24 * g)
    elif ty == "latch":
        clonk(s, 420, 0.7 * g); click(s + int(0.06 * SR), 0.4 * g)
    elif ty == "wood_step":                              # footsteps downstairs: gain grows as they get closer
        wood_step(s, 0.5 * g, float(e.get("pan", 0.3)))
    elif ty == "stair_creak":
        creak_long(s, 0.45, 0.12 * g, 0.3)
    elif ty == "dust":
        n = int(0.5 * SR); add(bandpass(noise(n), 300, 2500) * env(n, 0.03, 0.18), s, 0.18 * g)
    elif ty == "glass":
        clonk(s, 1900, 0.35 * g)
        n = int(0.6 * SR); add(bandpass(noise(n), 2500, 9000) * env(n, 0.001, 0.15) * 1.6, s, 0.45 * g, 0.1)
        for k in range(4):
            click(s + int((0.05 + 0.06 * k) * SR), 0.2 * g)
    elif ty == "slam":
        impact(s, 1.6 * g)
        n = int(0.3 * SR); add(bandpass(noise(n), 150, 1200) * env(n, 0.001, 0.08) * 1.5, s, 0.5 * g)
    elif ty == "heartbeat":
        for k, a in ((0, 1.0), (0.22, 0.7)):
            n = int(0.25 * SR); kk = np.arange(n) / SR
            add(np.sin(2 * np.pi * 55 * kk) * env(n, 0.004, 0.07), s + int(k * SR), 0.7 * a * g)
    elif ty == "boom":
        n = int(2.0 * SR); kk = np.arange(n) / SR
        add(np.sin(2 * np.pi * (60 * np.exp(-kk * 1.2)) * kk) * env(n, 0.003, 0.7) * 1.5, s, 0.9 * g)
    elif ty == "breath":
        n = int(0.7 * SR); kk = np.arange(n) / SR
        add(bandpass(noise(n), 500, 3000) * np.sin(np.pi * kk / 0.7) ** 2, s, 0.12 * g)
    elif ty == "hum":
        n = int(float(e.get("dur", 1.5)) * SR); kk = np.arange(n) / SR
        add((np.sin(2 * np.pi * 110 * kk) + 0.5 * np.sin(2 * np.pi * 165 * kk)) * np.sin(np.pi * kk / kk[-1]) ** 2, s, 0.08 * g)
# ---- additions 2026-12-07 (Channel 2, plane window): a record scratch, a balloon squeak, oxygen masks dropping, tyres
#      touching down; beds "cabin" (engine drone), "gale" (decompression roar), "high_wind", "cold_cabin", "cockpit",
#      "apron", "terminal"
for e in ev:
    s, ty = at(e["f"]), e["type"]
    g = float(e.get("gain", 1.0))
    if ty == "scratch":                                   # a vinyl record scratch: two fast pitch swoops of noise
        for k, (f0, f1) in enumerate(((900, 2600), (2400, 700))):
            n = int(0.16 * SR); kk = np.arange(n) / SR
            car = np.sin(2 * np.pi * (f0 + (f1 - f0) * kk / kk[-1]) * kk)
            add(bandpass(noise(n), 600, 5000) * (0.5 + 0.5 * car) * env(n, 0.005, 0.06) * 1.4, s + int(k * 0.15 * SR), 0.45 * g)
    elif ty == "inflate":                                 # a rubbery balloon squeak, rising
        tone(s, 260, 620, 0.5, 0.09 * g, 0.0)
        tone(s + int(0.05 * SR), 390, 900, 0.4, 0.05 * g, 0.1)
    elif ty == "masks":                                   # panels pop open down the cabin: a ripple of clacks + rattles
        for k in range(9):
            clonk(s + int(k * 0.07 * SR), 700 + 60 * (k % 3), 0.35 * g)
            click(s + int((k * 0.07 + 0.03) * SR), 0.25 * g)
    elif ty == "touchdown":                               # tyres meet the runway: two chirps + a rumble
        for k in (0, 0.18):
            n = int(0.18 * SR); add(bandpass(noise(n), 1200, 5000) * env(n, 0.002, 0.08) * 1.4, s + int(k * SR), 0.4 * g)
        n = int(2.0 * SR); add(lowpass(noise(n), 150) * env(n, 0.05, 0.9) * 2.0, s, 0.5 * g)

# ---- additions 2026-12-07 (Channel 2, cruise overboard): a big splash, a bubble burst, a ship's alarm horn, a rescue
#      boat passing, a helicopter; beds "ocean_night" (waves + wind), "underwater" (muffled rumble), "deck_party"
#      (crowd + a muffled four-on-the-floor beat), "bridge" (instrument hum), "sea_dawn" (calm swell + gulls)
for e in ev:
    s, ty = at(e["f"]), e["type"]
    g = float(e.get("gain", 1.0))
    if ty == "splash":                                    # a body into the sea: a deep thump, a sheet of spray, drips
        impact(s, 1.4 * g)
        n = int(1.1 * SR); add(bandpass(noise(n), 400, 6000) * env(n, 0.005, 0.35) * 1.8, s, 0.6 * g)
        for k in range(7):
            n2 = int(0.05 * SR); add(bandpass(noise(n2), 1500, 5000) * env(n2, 0.002, 0.02), s + int((0.4 + 0.11 * k) * SR), 0.15 * g, (k % 3 - 1) * 0.3)
    elif ty == "bubbles":                                 # a burst of rising bubbles: quick pitch-up blips
        for k in range(14):
            f0 = float(rng.uniform(300, 900))
            tone(s + int(k * 0.045 * SR + rng.uniform(0, 0.02) * SR), f0, f0 * 2.2, 0.06, 0.05 * g, float(rng.uniform(-0.4, 0.4)))
    elif ty == "horn":                                    # a ship's alarm: three short blasts
        for k in range(3):
            n = int(0.42 * SR); kk = np.arange(n) / SR
            x = np.sign(np.sin(2 * np.pi * 180 * kk)) * 0.5 + np.sin(2 * np.pi * 360 * kk) * 0.3
            add(lowpass(x, 1800) * env(n, 0.02, 0.25), s + int(k * 0.55 * SR), 0.22 * g)
    elif ty == "boat":                                    # an outboard approaching: a buzzing engine swelling up
        n = int(2.2 * SR); kk = np.arange(n) / SR
        x = lowpass(np.sign(np.sin(2 * np.pi * (70 + 10 * kk) * kk)) + 0.3 * noise(n), 900)
        add(x * np.clip(kk / 1.6, 0, 1) ** 2 * env(n, 0.3, 1.5), s, 0.18 * g)
    elif ty == "heli":                                    # a helicopter: rotor thump at ~11 Hz under a turbine whine
        n = int(3.0 * SR); kk = np.arange(n) / SR
        x = lowpass(noise(n), 300) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 11 * kk))) + np.sin(2 * np.pi * 1900 * kk) * 0.02
        add(x * np.sin(np.pi * kk / kk[-1]), s, 0.5 * g)

# ---- additions 2026-12-09 (Channel 2, ep31 level crossing): the crossing bell, a freight horn, a train passing, a barrier
#      clunk, a brake squeal; beds "rail_dusk" (crickets + distant bell), "cab" (diesel idle + rattle)
for e in ev:
    s, ty = at(e["f"]), e["type"]
    g = float(e.get("gain", 1.0))
    if ty == "xbell":                                     # crossing bell: bright double-ding, repeated
        for k in range(int(e.get("n", 6))):
            c = s + int(k * 0.3 * SR); n = int(0.28 * SR); kk = np.arange(n) / SR
            add((np.sin(2 * np.pi * 1180 * kk) + 0.5 * np.sin(2 * np.pi * 2430 * kk)) * np.exp(-kk * 14), c, 0.16 * g)
    elif ty == "trainhorn":                               # two-tone diesel horn, long blast
        d = float(e.get("dur", 1.8)); n = int(d * SR); kk = np.arange(n) / SR
        x = (np.sin(2 * np.pi * 311 * kk) + np.sin(2 * np.pi * 392 * kk) + 0.4 * np.sin(2 * np.pi * 622 * kk)) * 0.4
        add(lowpass(x, 2500) * env(n, 0.08, d * 0.5), s, 0.4 * g)
    elif ty == "trainpass":                               # a big rumble that swells then fades, with wagon clacks
        d = float(e.get("dur", 3.2)); n = int(d * SR); kk = np.arange(n) / SR
        sw = np.sin(np.pi * kk / d) ** 1.5
        add(lowpass(noise(n), 220) * sw * 3.0, s, 0.9 * g)
        add(bandpass(noise(n), 800, 4000) * sw * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 7 * kk))) * 0.5, s, 0.22 * g)
    elif ty == "clunk":
        clonk(s, 300, 0.7 * g); impact(s, 0.6 * g)
    elif ty == "squeal":                                  # steel wheels braking
        n = int(1.4 * SR); kk = np.arange(n) / SR
        add(np.sin(2 * np.pi * (2400 - 500 * kk) * kk) * 0.5 * env(n, 0.05, 0.9) + bandpass(noise(n), 2000, 6000) * 0.4 * env(n, 0.05, 0.9), s, 0.12 * g)
    elif ty == "crunch_car":                              # metal hit
        impact(s, 1.8 * g)
        for k in range(6):
            clonk(s + int(k * 0.05 * SR), 500 + 140 * k, 0.4 * g)
        n = int(0.8 * SR); add(bandpass(noise(n), 1000, 7000) * env(n, 0.002, 0.3), s, 0.5 * g)


BEDS = sorted(board.get("beds", []))
for i, (b0, kind) in enumerate(BEDS):
    b1 = BEDS[i + 1][0] if i + 1 < len(BEDS) else DUR
    a, b = int(b0 * SR), min(N, int(b1 * SR))
    if b <= a:
        continue
    n = b - a; kk = np.arange(n) / SR
    fade = np.minimum(np.minimum(kk / 0.3, 1), np.minimum((kk[-1] - kk) / 0.3, 1))
    if kind == "forest":                                  # leaves in a soft breeze + a few distant birds
        x = bandpass(noise(n), 400, 3000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * kk)) * 0.10
        for j in range(int(n / SR / 1.7)):
            c = int(rng.uniform(0, max(1, n - 0.3 * SR))); m = int(0.12 * SR); q = np.arange(m) / SR
            fb = rng.uniform(2800, 4200)
            x[c:c + m] += np.sin(2 * np.pi * (fb + 900 * np.sin(2 * np.pi * 14 * q)) * q) * env(m, 0.005, 0.04)[:len(x[c:c + m])] * 0.05
    elif kind == "room":                                  # dead-still room tone: a low hush
        x = lowpass(noise(n), 300) * 0.05
    elif kind == "ice":                                   # polar wind, gusting
        x = bandpass(noise(n), 200, 2500) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * kk) ** 2) * 0.16
    elif kind == "desert":                                # hot, still air + a fly passing
        x = lowpass(noise(n), 500) * 0.05
        q = int(min(n, 2 * SR)); x[:q] += np.sin(2 * np.pi * (180 + 30 * np.sin(2 * np.pi * 3 * kk[:q])) * kk[:q]) * 0.015
    elif kind == "pool":                                  # water lapping + distant chatter
        x = bandpass(noise(n), 300, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.6 * kk)) * 0.07 + bandpass(noise(n), 500, 2500) * 0.03
    elif kind == "party":                                 # garden party murmur
        x = bandpass(noise(n), 300, 2000) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.4 * kk)) * 0.08
    elif kind == "volcano":                               # deep roar
        x = lowpass(noise(n), 120) * 0.9 + bandpass(noise(n), 200, 900) * 0.04
    elif kind == "kitchen":                               # warm room + a clock
        x = lowpass(noise(n), 400) * 0.04
        for j in range(int(n / SR)):
            c = int(j * SR); m = int(0.02 * SR); x[c:c + m] += bandpass(noise(m), 2000, 6000) * 0.04
    elif kind == "storm":                                 # (2026-12-07) rain hiss + gusting wind + slow wave surges
        x = (bandpass(noise(n), 1500, 7000) * 0.07 + bandpass(noise(n), 150, 1200) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * kk) ** 2) * 0.12
             + lowpass(noise(n), 200) * (0.4 + 0.6 * np.clip(np.sin(2 * np.pi * 0.11 * kk), 0, 1) ** 3) * 0.6)
    elif kind == "lamp_room":                             # the storm through glass: muffled wind, rain on the panes
        x = lowpass(noise(n), 600) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * kk) ** 2) * 0.10 + bandpass(noise(n), 2500, 6000) * 0.025
    elif kind == "mine":                                  # a runaway cart: rail clatter at speed + cave rumble
        x = lowpass(noise(n), 150) * 0.5 + bandpass(noise(n), 300, 1500) * 0.04
        for j in range(int(n / SR / 0.16)):
            c = int(j * 0.16 * SR); m = int(0.03 * SR)
            if c + m < n:
                x[c:c + m] += bandpass(noise(m), 800, 4000) * env(m, 0.002, 0.02)[:m] * 0.12
    elif kind == "canyon":                                # dry wind in the open
        x = bandpass(noise(n), 250, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.12 * kk)) * 0.06
    elif kind == "market":                                # a busy street: crowd murmur and bustle
        x = bandpass(noise(n), 250, 2200) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * kk)) * 0.09
    elif kind == "frozen":                                # time stopped: near silence, a faint high ring
        x = np.sin(2 * np.pi * 3100 * kk) * 0.006 + lowpass(noise(n), 200) * 0.015
    elif kind == "cabin":                                 # (2026-12-07) a cruising airliner: low engine drone + air hiss
        x = lowpass(noise(n), 180) * 0.35 + bandpass(noise(n), 800, 3000) * 0.025 + np.sin(2 * np.pi * 96 * kk) * 0.006
    elif kind == "gale":                                  # decompression: a huge roar of air through the hole
        x = (lowpass(noise(n), 400) * 0.9 + bandpass(noise(n), 600, 4000) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * kk) ** 2) * 0.12)
        x *= np.clip(1.4 - kk / max(1.0, kk[-1]) * 0.7, 0.4, 1.0)
    elif kind == "high_wind":                             # outside the plane: a steady rushing wind
        x = bandpass(noise(n), 200, 2200) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * kk)) * 0.12
    elif kind == "cold_cabin":                            # after the rush: wind whistling at the hole + the drone
        x = lowpass(noise(n), 180) * 0.25 + bandpass(noise(n), 1500, 4000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * kk) ** 2) * 0.03
    elif kind == "cockpit":                               # the flight deck: fans, a faint warning tone
        x = lowpass(noise(n), 300) * 0.2 + bandpass(noise(n), 1000, 3000) * 0.02
    elif kind == "apron":                                 # on the ground: idling engines far off, a light breeze
        x = lowpass(noise(n), 250) * 0.18 + bandpass(noise(n), 300, 1500) * 0.03
    elif kind == "terminal":                              # a gate lounge: soft crowd murmur
        x = bandpass(noise(n), 250, 2200) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.4 * kk)) * 0.06
    elif kind == "ocean_night":                           # (2026-12-07) open sea at night: slow wave washes + wind
        x = (bandpass(noise(n), 200, 1800) * (0.35 + 0.65 * np.clip(np.sin(2 * np.pi * 0.16 * kk), 0, 1) ** 2) * 0.16
             + bandpass(noise(n), 300, 2000) * 0.03)
    elif kind == "underwater":                            # muffled, close, pressure: low rumble only
        x = lowpass(noise(n), 160) * 0.5
    elif kind == "deck_party":                            # crowd murmur + a muffled dance beat
        x = bandpass(noise(n), 300, 2000) * 0.06
        for j in range(int(n / SR / 0.5)):
            c = int(j * 0.5 * SR); m = int(0.12 * SR)
            if c + m < n:
                q = np.arange(m) / SR; x[c:c + m] += np.sin(2 * np.pi * 58 * q) * env(m, 0.003, 0.05)[:m] * 0.25
    elif kind == "bridge":                                # instruments humming, a faint fan
        x = lowpass(noise(n), 250) * 0.12 + np.sin(2 * np.pi * 60 * kk) * 0.01
    elif kind == "sea_dawn":                              # a calm swell + a couple of distant gulls
        x = bandpass(noise(n), 200, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.12 * kk) ** 2) * 0.08
        for j in range(2):
            c = int(rng.uniform(0.2, 0.7) * n); m = int(0.35 * SR); q = np.arange(m) / SR
            if c + m < n:
                x[c:c + m] += np.sin(2 * np.pi * (1500 + 600 * np.sin(2 * np.pi * 6 * q)) * q) * env(m, 0.02, 0.15)[:m] * 0.02
    elif kind == "rail_dusk":                             # dusk air, crickets, a faint bell far off
        x = lowpass(noise(n), 400) * 0.05 + np.sin(2 * np.pi * 4300 * kk) * (0.5 + 0.5 * np.sin(2 * np.pi * 26 * kk)) * 0.006
    elif kind == "cab":                                   # diesel idle + rail rattle
        x = lowpass(noise(n), 160) * 0.22 + np.sin(2 * np.pi * 48 * kk) * 0.03 + bandpass(noise(n), 600, 2500) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 5.5 * kk))) * 0.02
    else:
        continue
    L[a:b] += x * fade; R[a:b] += x * fade

mix = np.stack([L, R], 1)
mix *= 0.9 / max(1e-6, np.percentile(np.abs(mix), 99.95))
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
mix *= (np.clip(t / 0.12, 0, 1) * np.clip((DUR - t) / 0.12, 0, 1))[:, None]
with wave.open(sys.argv[3], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32000).astype("<i2").tobytes())
print("wrote", sys.argv[3])
