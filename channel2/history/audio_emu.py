"""Sound for the Great Emu War demo: music bed (studio/director/music.py moods) + synthesised SFX on the picture's
word-anchored events + Joey's narration, mixed and loudness-normalised. Pure numpy + ffmpeg, no samples, $0.
    python3 channel2/history/audio_emu.py WORDS.json VO.mp3 DURATION OUT.wav
"""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio/director"))
import music  # noqa: E402

SR = 48000
words = json.load(open(sys.argv[1])); words = words.get("words", words) if isinstance(words, dict) else words
vo, DUR, out = sys.argv[2], float(sys.argv[3]), sys.argv[4]
rng = np.random.default_rng(3)
N = int(DUR * SR); fx = np.zeros(N)


def T(w, after=0.0):
    return next(x["s"] for x in words if x["s"] >= after - 1e-3 and re.sub(r"[^a-z0-9]", "", x["w"].lower()) == w)


def add(sig, at, g=1.0):
    s = int(at * SR); e = min(N, s + len(sig))
    if 0 <= s < N: fx[s:e] += sig[:e - s] * g


def tt(d): return np.arange(int(d * SR)) / SR
def thump(d=0.35, f=70): t = tt(d); return np.sin(2 * np.pi * f * np.exp(-t * 6) * t) * np.exp(-t / 0.09) + rng.standard_normal(len(t)) * np.exp(-t / 0.015) * 0.3
def whoosh(d=0.4): t = tt(d); n = np.convolve(rng.standard_normal(len(t)), np.ones(30) / 30, "same"); return n * np.sin(np.pi * t / d) ** 2 * 2
def boing(d=0.5): t = tt(d); f = 180 + 220 * np.exp(-t * 4) * np.sin(2 * np.pi * 9 * t); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.25)
def ding(f=1320, d=0.7): t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t / 0.22)
def clonk(f=420): t = tt(0.3); return (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.48 * t)) * np.exp(-t / 0.06)
def pop(): t = tt(0.12); return np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-t / 0.03)
def pew(): t = tt(0.09); return rng.standard_normal(len(t)) * np.exp(-t / 0.018) * 0.7     # a soft muffled pop, not gunfire realism
def tick(): t = tt(0.03); return np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.006)

V2 = __import__("os").environ.get("EMU_V2") == "1"
if V2:   # v2 hook + loop: the Lewis-gun team fires in bursts (soft cartoon pops), a hat whooshes off; crates x3; overhead scatter
    for t0, t1 in ((0.0, T("against")), (T("because"), T("against", 60))):
        k = 0.0
        while t0 + k < t1 - 0.1:
            if (k % 1.4) < 0.9: add(pew(), t0 + k, 0.3)
            k += 0.085
        add(whoosh(0.5), t0 + 2.2, 0.5); add(boing(0.4), t0 + 2.4, 0.3)
    for i in range(3): add(thump(0.4, 60), T("ten") + 0.17 + i * 0.22, 0.7)
add(thump(), 0.05, 0.9)
b1 = T("against"); add(whoosh(), b1 - 0.2, 0.5); add(boing(), b1 + 0.05, 0.6)
for i in range(16): add(tick(), T("twenty") + i * 0.08, 0.25)
add(ding(1760), T("western") + 0.05, 0.25)
ev = T("everything"); add(whoosh(0.3), ev, 0.5); add(boing(0.4), ev + 0.15, 0.3)
add(thump(0.25, 110), T("major") + 1.1, 0.4)
add(pop(), T("machine"), 0.5); add(pop(), T("machine") + 0.2, 0.5)
add(whoosh(0.3), T("ten") - 0.3, 0.5); add(thump(0.5, 55), T("ten") + 0.05, 1.0)
add(ding(), T("easy") + 0.1, 0.35)
sp = T("split"); [add(whoosh(0.35), sp + i * 0.12, 0.35) for i in range(4)]
add(boing(0.8), T("fifty"), 0.4)
for i in range(10): add(pop(), T("flock") + i * 0.35, 0.08)
fire, jam = T("opened"), T("jammed")
t = fire
while t < jam - 0.35: add(pew(), t, 0.45); t += 0.085
add(clonk(260), jam, 1.0); add(clonk(180), jam + 0.18, 0.6)
for w in ("bolted", "machine", "truck"): add(clonk(700), T(w, 36), 0.45)
ride = T("the", 38); rt = tt(T("after") - ride); add(np.sin(2 * np.pi * (52 + 6 * np.sin(2 * np.pi * 3 * rt)) * rt) * 0.5 + np.convolve(rng.standard_normal(len(rt)), np.ones(80) / 80, "same") * 3, ride, 0.35)
for k in range(int((T("after") - ride) / 0.35)): add(thump(0.2, 90), ride + k * 0.35, 0.35)
for w in ("pulled", "came", "gave"): add(thump(0.3, 80), T(w, 44) + 0.05, 0.8)
add(pop(), T("these") - 0.1, 0.5); add(thump(0.6, 45), T("tanks"), 0.8)
st = T("stayed"); [add(pop(), st + 0.05 + i * 0.07, 0.35) for i in range(7)]
add(thump(), T("1932", 56), 0.9)
b2 = T("against", 60); add(whoosh(), b2 - 0.2, 0.5); add(boing(), b2 + 0.05, 0.6)

cues = [[0.0, "playful"], [T("at", 26), "tense"], [jam, "hit"], [T("so", 35), "playful"], [T("meredith", 49), "mystery"], [T("and", 53), "playful"]]
bed = music.render(DUR, 112, cues); bed = bed / (np.abs(bed).max() + 1e-9)
fx = fx / (np.abs(fx).max() + 1e-9)
mix = bed * 0.16 + fx * 0.45
tmp = Path(out).with_suffix(".bed.wav")
with wave.open(str(tmp), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
# voice on top, bed ducked under it (sidechain), then -14 LUFS
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", str(tmp), "-filter_complex",
    "[0:a]aresample=48000,asplit=2[v][sc];[1:a][sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=300[b];"
    "[v][b]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]",
    "-map", "[o]", "-ac", "2", "-t", str(DUR), out], check=True)
tmp.unlink(); print("wrote", out)
