"""python mix_demo1.py LINES_DIR OUT.wav: voices + synthesised knock, thud, crunch, quiet room tone (temporary sound, no samples, no music)"""
import json, sys
import numpy as np
import soundfile as sf
from script_demo1 import *
d, out = sys.argv[1:3]; SR = 24000; n = int(END * SR); J = json.load(open(d + "/lines.json")); r = np.random.default_rng(3); v = np.zeros(n); x = np.zeros(n)
def put(b, t, s, g=1.): i = int(t * SR); m = min(len(s), n - i); b[i:i + m] += g * s[:m]
def lp(s, f): k = np.fft.rfft(s); q = np.fft.rfftfreq(len(s), 1 / SR); return np.fft.irfft(k / (1 + (q / f) ** 4), len(s))
for key, L in J.items(): a, sr = sf.read(f"{d}/{key}.wav"); assert sr == SR; a = a / np.sqrt((a[np.abs(a) > .02] ** 2).mean()) * .11; put(v, L["at"], a)
t = np.arange(int(.35 * SR)) / SR
for i, k in enumerate(KNOCKS): put(x, k, sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, a, q in ((172, .5, 34), (318, .28, 48), (655, .10, 80))) + lp(r.normal(0, 1, len(t)), 1500) * np.exp(-t * 140) * .35, .62 + .1 * i)
put(x, THUD, sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, a, q in ((66, .8, 14), (118, .4, 20))) + lp(r.normal(0, 1, len(t)), 500) * np.exp(-t * 22) * .55, .62)
for i in range(6):
    g = np.zeros(int(.11 * SR)); [g.__setitem__(slice(q, q + 60), g[q:q + 60] + r.normal(0, 1, 60) * np.exp(-np.arange(60) / 12)) for q in r.integers(0, len(g) - 61, 26 if i == 0 else 9)]; put(x, CRUNCH - .02 + i * .20 * (i > 0), g, .16 if i == 0 else .045)
e = np.convolve(v, np.r_[np.zeros(int(.019 * SR)), .10, np.zeros(int(.012 * SR)), .06])[:n]; m = v + e + x + lp(r.normal(0, 1, n), 260) * .012; m = np.tanh(m * 1.15); sf.write(out, m / max(1, np.abs(m).max() / .9), SR); print("peak", np.abs(m).max())
