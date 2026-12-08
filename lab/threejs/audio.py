"""Procedural soundtrack for the tornado proof of concept (free: numpy + scipy, no samples, no voice).
Every sound is placed on the same event times as tornado.js.   python3 audio.py out/tornado.wav"""
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
T = np.arange(N) / SR
mix = np.zeros((N, 2))

LIGHTNING = [0.35, 3.42, 6.9, 10.15, 13.2]
CALM = 13.4


def filt(x, kind, f):
    return sosfilt(butter(2, f, kind, fs=SR, output="sos"), x)


def env(t0, a, d, length):
    n = int(length * SR); t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)


def put(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR); sig = sig[: max(0, N - i)]
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    mix[i:i + len(sig), 0] += sig * gain * l; mix[i:i + len(sig), 1] += sig * gain * r


def sstep(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


# wind: brown-ish roar + a resonant howl that sweeps; it builds to the fly beat and drops to a breeze at CALM
storm = np.where(T < CALM, 0.45 + 0.55 * sstep(0, 12, T), 0.0)
calm = np.where(T >= CALM, 1.0, 0.0) * (1 - 0.6 * sstep(CALM, CALM + 0.4, T))
for ch, sd in ((0, 1), (1, 2)):
    w = np.random.default_rng(sd).standard_normal(N)
    roar = filt(np.cumsum(w) * 0.02 - filt(np.cumsum(w) * 0.02, "low", 2), "low", 380)
    lfo = 1 + 0.35 * np.sin(2 * np.pi * 0.31 * T + sd) + 0.2 * np.sin(2 * np.pi * 0.9 * T)
    howl = np.zeros(N)
    for k, (lo, hi) in enumerate(((420, 700), (650, 1100))):
        fc = lo + (hi - lo) * (0.5 + 0.5 * np.sin(2 * np.pi * (0.17 + 0.05 * k) * T + sd))
        seg = SR // 10
        for s in range(0, N, seg):
            f = fc[s]; band = filt(w[max(0, s - 4000):s + seg], "band", [f * 0.94, f * 1.06])[-(min(seg, N - s)):]
            howl[s:s + len(band)] += band
    rain = filt(w, "high", 4500) * 0.18
    breeze = filt(w, "band", [200, 900]) * 0.25
    sig = (roar * 0.9 * lfo + howl * 1.6) * storm + rain * (T < CALM) + breeze * calm
    mix[:, ch] += sig
mix /= np.max(np.abs(mix)) / 0.42

# thunder: crack + long rumble
for t0 in LIGHTNING:
    n = int(3.2 * SR); w = rng.standard_normal(n)
    crack = filt(w, "high", 1500) * env(t0, 0.002, 0.08, 3.2) * 0.9
    rumble = filt(np.cumsum(w) * 0.03, "low", 120) * env(t0, 0.15, 0.9, 3.2)
    rumble = rumble / (np.max(np.abs(rumble)) + 1e-9) * 0.75
    put(crack + rumble, t0 + 0.02, pan=rng.uniform(-0.5, 0.5), gain=0.9 if t0 < CALM else 0.6)


# whooshes for the fly-bys (centre time, pan from -> to)
def whoosh(tc, length, pan, gain=0.8, lo=300, hi=2500):
    n = int(length * SR); w = rng.standard_normal(n); t = np.arange(n) / n
    out = np.zeros(n); seg = SR // 50
    for s in range(0, n, seg):
        f = lo + (hi - lo) * np.sin(np.pi * t[s]) ** 2
        out[s:s + seg] = filt(w[max(0, s - 2000):s + seg], "band", [f * 0.7, f * 1.3])[-len(out[s:s + seg]):]
    out *= np.sin(np.pi * t) ** 2
    out /= np.max(np.abs(out)) + 1e-9
    put(out, tc - length / 2, pan=pan, gain=gain)


for tc, ln, pan in ((1.0, 1.6, -0.3), (1.9, 0.7, 0.6), (3.15, 0.8, 0.5), (5.95, 1.0, 0.4), (7.2, 1.0, -0.5), (8.8, 0.7, 0.6),
                    (11.05, 0.8, -0.5), (12.45, 0.8, 0.5), (12.0, 1.4, 0.0), (12.9, 1.2, -0.2)):
    whoosh(tc, ln, pan)

# Gus hums while watering (soft vowel-ish tones), stops when he opens his eyes
notes = [(0.0, 392), (0.4, 440), (0.8, 494), (1.2, 440), (1.6, 392), (2.0, 330), (2.4, 392), (2.75, 440)]
for t0, f in notes:
    n = int(0.36 * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5.5 * t)
    tone = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * np.minimum(t / 0.04, 1) * np.minimum((0.36 - t) / 0.08, 1)
    put(filt(tone, "low", 1800) * 0.16, t0 + 0.1, pan=-0.1)

# slide whistle up as the hat flies (3.92 s)
n = int(0.55 * SR); t = np.arange(n) / SR; f = 600 * 2 ** (t / 0.55 * 1.6)
put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(t / 0.02, 1) * np.exp(-t * 1.5) * 0.22, 3.92, pan=0.3)


def metal(t0, base, gain, pan=0.0):
    n = int(0.8 * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * base * k * t) * np.exp(-t * (6 + 3 * i)) for i, k in enumerate((1, 2.76, 5.4, 8.9)))
    put(s * gain / 3, t0, pan)


metal(4.35, 520, 0.35, -0.2)                                       # the watering can lands
metal(4.42, 610, 0.2, -0.2)


def thunk(t0, f=95, gain=0.6, pan=0.0):
    n = int(0.35 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t * (1 - t)) * np.exp(-t * 18) + filt(rng.standard_normal(n), "band", [300, 1500]) * np.exp(-t * 40) * 0.5
    put(s * gain, t0, pan)


thunk(7.62, 140, 0.55)                                             # grabs the post
# the cow moos at Gus (9.9 s)
n = int(1.2 * SR); t = np.arange(n) / SR; f = 150 - 40 * t / 1.2 + 6 * np.sin(2 * np.pi * 4 * t)
saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
moo = filt(saw, "band", [250, 900]) * np.minimum(t / 0.15, 1) * np.minimum((1.2 - t) / 0.3, 1)
put(moo * 0.55, 9.85, pan=0.2)
# the post creaks, then snaps out of the ground
n = int(0.5 * SR); t = np.arange(n) / SR; f = 210 + 40 * np.sin(2 * np.pi * 9 * t) + rng.standard_normal(n).cumsum() * 0.02
creak = filt(2 * ((np.cumsum(f) / SR) % 1) - 1, "band", [400, 2200]) * np.sin(np.pi * t / 0.5)
put(creak * 0.35, 11.28)
thunk(11.75, 70, 0.9); put(filt(rng.standard_normal(int(0.4 * SR)), "high", 900) * env(0, 0.001, 0.05, 0.4) * 0.8, 11.75)
# landing in the hay: thump + crunch + boing; the hat lands with a plink
thunk(14.15, 60, 1.0)
put(filt(rng.standard_normal(int(0.5 * SR)), "band", [1500, 6000]) * env(0, 0.003, 0.12, 0.5) * 0.5, 14.15)
n = int(0.7 * SR); t = np.arange(n) / SR; f = 220 * (1 + 0.25 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 3))
put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) * 0.35, 14.2)
n = int(0.3 * SR); t = np.arange(n) / SR
put(np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 20) * 0.25 + np.sin(2 * np.pi * 1980 * t) * np.exp(-t * 26) * 0.12, 14.86, pan=0.2)
# birds after the storm
for t0 in (13.7, 13.95, 14.5, 14.62):
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 3200 + 1600 * np.sin(np.pi * t / 0.12)
    put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.12) * 0.12, t0, pan=-0.6 + (t0 - 13.7))
# a low tension drone under the storm, a warm chord at the end
dr = (np.sin(2 * np.pi * 55 * T) + 0.5 * np.sin(2 * np.pi * 82.4 * T)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * T)) * (T < CALM) * sstep(0, 1.5, T) * 0.07
mix[:, 0] += dr; mix[:, 1] += dr
ch = sum(np.sin(2 * np.pi * f * T) for f in (261.6, 329.6, 392.0)) * sstep(14.2, 14.5, T) * (1 - sstep(14.7, 15, T)) * 0.05
mix[:, 0] += ch; mix[:, 1] += ch

mix *= 0.89 / np.max(np.abs(mix))
pcm = (mix * 32767).astype("<i2")
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "out/tornado.wav", "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
print("ok")
