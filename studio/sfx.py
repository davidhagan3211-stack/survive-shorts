"""Synthesised sound design for the 5-second demo (no samples, no voice): python studio/sfx.py out.wav
Every sound is placed on the exact frame of the picture event (30 fps)."""
import sys, wave
import numpy as np

SR = 48000
DUR = 150 / 30
N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR
L = np.zeros(N)
R = np.zeros(N)


def fr(f):
    return int((f - 1) / 30 * SR)


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):          # one-pole, fine for a few seconds
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def bandpass(x, lo, hi):
    return lowpass(x, hi) - lowpass(x, lo)


def add(sig, start, gain=1.0, pan=0.0):
    s = max(0, start)
    e = min(N, s + len(sig))
    if e <= s:
        return
    seg = sig[: e - s] * gain
    L[s:e] += seg * np.sqrt(0.5 * (1 - pan))
    R[s:e] += seg * np.sqrt(0.5 * (1 + pan))


def env(n, attack, decay):
    k = np.arange(n) / SR
    return np.minimum(1, k / max(attack, 1e-4)) * np.exp(-k / decay)


# --- wind: brown-ish noise, gusting; brighter whistle band; louder on the exposed shots
noise = rng.standard_normal(N)
gust = 0.6 + 0.4 * np.sin(2 * np.pi * 0.31 * t + 1.0) * np.sin(2 * np.pi * 0.13 * t + 0.3)
level = np.where(t < 72 / 30, 0.8, np.where(t < 108 / 30, 1.0, 0.85))
body = lowpass(noise, 500) * 2.4
whistle = bandpass(rng.standard_normal(N), 700, 1300) * 0.9 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.47 * t) ** 2)
wind = (body + whistle) * gust * level
L += wind * 0.32
R += np.roll(wind, 900) * 0.32

# --- torch flicker: electric buzz bursts on the lit frames, a dying 'tick'
pattern = {30: 1.0, 31: 0.12, 32: 0.85, 33: 0.0, 34: 0.55, 35: 0.05, 36: 0.25}
for f, v in pattern.items():
    n = int(SR / 30)
    k = np.arange(n) / SR
    buzz = np.sign(np.sin(2 * np.pi * 120 * k)) * 0.5 + rng.standard_normal(n) * 0.4
    add(bandpass(buzz, 200, 3000) * v, fr(f), 0.35, -0.3)
click = bandpass(rng.standard_normal(int(0.03 * SR)), 1500, 6000) * env(int(0.03 * SR), 0.0005, 0.006)
add(click, fr(37), 0.8, -0.3)

# --- shaking: batteries rattling on each shake peak
for i in range(4):
    f = 46 + i * 3.6
    n = int(0.06 * SR)
    for j in range(3):
        c = bandpass(rng.standard_normal(n), 2500, 7000) * env(n, 0.0005, 0.008)
        add(c, fr(f) + j * int(0.012 * SR), 0.9 * (1 - i * 0.18), -0.35)

# --- the smack: padded thump + slap, then the switch 'tink' and the light 'whomp'
n = int(0.25 * SR)
k = np.arange(n) / SR
thump = np.sin(2 * np.pi * (95 - 40 * k / 0.25) * k) * env(n, 0.001, 0.05)
slap = bandpass(rng.standard_normal(n), 400, 4000) * env(n, 0.0005, 0.02)
add(thump * 1.3 + slap * 0.9, fr(64), 1.0, -0.2)
n = int(0.35 * SR)
k = np.arange(n) / SR
tink = (np.sin(2 * np.pi * 2650 * k) + 0.4 * np.sin(2 * np.pi * 5300 * k)) * env(n, 0.001, 0.07)
add(tink, fr(65), 0.35, -0.2)
whomp = bandpass(rng.standard_normal(n), 100, 900) * env(n, 0.01, 0.09)
add(whomp, fr(65), 0.6, -0.1)
# recoil: quick cartoon zip down
n = int(0.18 * SR)
k = np.arange(n) / SR
zip_ = np.sin(2 * np.pi * np.cumsum(1400 - 5000 * k) / SR) * env(n, 0.002, 0.06)
add(zip_, fr(66), 0.25, 0.1)

# --- the snowplow: diesel rumble fading in through the storm, then two happy honks
start = fr(86)
n = N - start
k = np.arange(n) / SR
fade = np.clip(k / 1.2, 0, 1) ** 1.5
rum = (np.sin(2 * np.pi * 42 * k) + 0.5 * np.sin(2 * np.pi * 84 * k + 1) + 0.3 * np.sin(2 * np.pi * 126 * k)) \
    * (0.7 + 0.3 * np.sin(2 * np.pi * 8.5 * k)) + lowpass(rng.standard_normal(n), 300) * 1.5
add(rum * fade, start, 0.22, -0.5)
for f in (132, 141):
    n = int(0.32 * SR)
    k = np.arange(n) / SR
    e = np.minimum(1, k / 0.015) * np.minimum(1, (0.32 - k) / 0.04)
    horn = (np.tanh(3 * np.sin(2 * np.pi * 349 * k)) + np.tanh(3 * np.sin(2 * np.pi * 440 * k))) * e
    add(lowpass(horn, 2500), fr(f), 0.2, -0.5)

# --- the joy sting when she throws her arms up: a bright pluck arpeggio
notes = [523.25, 659.25, 783.99, 1046.5]
for i, hz in enumerate(notes):
    n = int(0.7 * SR)
    k = np.arange(n) / SR
    pl = (np.sin(2 * np.pi * hz * k) + 0.35 * np.sin(2 * np.pi * 2 * hz * k) + 0.1 * np.sin(2 * np.pi * 3 * hz * k)) * env(n, 0.002, 0.18)
    add(pl, fr(124) + i * int(0.055 * SR), 0.16, 0.25 * (i - 1.5) / 1.5)

# --- master: soft limiter, fade in/out
mix = np.stack([L, R], 1)
mix *= 0.9 / max(1e-6, np.percentile(np.abs(mix), 99.95))
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
fade_in = np.clip(t / 0.15, 0, 1)
fade_out = np.clip((DUR - t) / 0.12, 0, 1)
mix *= (fade_in * fade_out)[:, None]
out = sys.argv[1] if len(sys.argv) > 1 else "sfx.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32000).astype("<i2").tobytes())
print("wrote", out)
