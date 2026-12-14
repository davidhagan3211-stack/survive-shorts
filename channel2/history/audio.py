"""Generic episode sound: the episode's own events (render_video.mjs --events) -> synthesised SFX + music bed
(studio/director/music.py moods) + narration, sidechain-ducked and loudness-normalised to -14 LUFS. numpy + ffmpeg, $0.
    node render_video.mjs EP WORDS.json x --events EV.json
    python3 channel2/history/audio.py EV.json VO.mp3 DURATION OUT.wav
"""
import json, os, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio/director"))
import music  # noqa: E402

SR = 48000
ev = json.load(open(sys.argv[1])); vo, DUR, out = sys.argv[2], float(sys.argv[3]), sys.argv[4]
rng = np.random.default_rng(3); N = int(DUR * SR); fx = np.zeros(N)


def tt(d): return np.arange(int(d * SR)) / SR
def noise(d, k=30): return np.convolve(rng.standard_normal(int(d * SR)), np.ones(k) / k, "same")
def tone(f, d, tau): t = tt(d); return np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
def sweep(f0, f1, d): t = tt(d); f = f0 + (f1 - f0) * t / d; return np.sin(2 * np.pi * np.cumsum(f) / SR)


def thump(d=0.35, f=70): t = tt(d); return np.sin(2 * np.pi * f * np.exp(-t * 6) * t) * np.exp(-t / 0.09) + rng.standard_normal(len(t)) * np.exp(-t / 0.015) * 0.3
def whoosh(d=0.4): t = tt(d); return noise(d) * np.sin(np.pi * t / d) ** 2 * 2
def boing(d=0.5): t = tt(d); f = 180 + 220 * np.exp(-t * 4) * np.sin(2 * np.pi * 9 * t); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.25)
def ding(f=1320, d=0.7): t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t / 0.22)
def clonk(f=420): t = tt(0.3); return (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.48 * t)) * np.exp(-t / 0.06)
def pop(): t = tt(0.12); return np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-t / 0.03)
def tick(): t = tt(0.03); return np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.006)
def drum(): return thump(0.3, 95) * 0.8 + noise(0.3, 4) * np.exp(-tt(0.3) / 0.05) * 0.6          # snare-ish march hit
def skid(): t = tt(0.5); return noise(0.5, 6) * np.exp(-t / 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * 40 * t))
def oink():                                                                                  # two nasal grunts
    s = np.zeros(int(0.45 * SR))
    for o in (0, 0.22):
        t = tt(0.16); f = 220 + 120 * np.sin(np.pi * t / 0.16); g = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / 0.16) * 0.5
        s[int(o * SR):int(o * SR) + len(g)] += np.convolve(g, np.ones(6) / 6, "same")
    return s
def creak(): t = tt(0.6); return np.sign(np.sin(2 * np.pi * (60 + 40 * t) * t)) * (rng.random(len(t)) < 0.15) * np.sin(np.pi * t / 0.6) * 0.6
def splash(): t = tt(0.7); return noise(0.7, 3) * np.exp(-t / 0.18) * 0.8
def bang(): t = tt(0.8); return rng.standard_normal(len(t)) * np.exp(-t / 0.05) * 0.9 + thump(0.8, 50) * 0.8
def birds():
    s = np.zeros(int(1.2 * SR))
    for i in range(9):
        o = int(rng.random() * 0.9 * SR); c = sweep(2600 + rng.random() * 900, 1800, 0.08) * np.sin(np.pi * tt(0.08) / 0.08); s[o:o + len(c)] += c * 0.4
    return s + noise(1.2, 60) * np.exp(-tt(1.2) / 0.4) * 1.5                                    # wing flutter
def chain(): s = np.zeros(int(0.5 * SR)); [s.__setitem__(slice(int(i * 0.07 * SR), int(i * 0.07 * SR) + int(0.05 * SR)), tone(3200 + 300 * i, 0.05, 0.01)) for i in range(6)]; return s
def horn(): t = tt(1.0); return (np.sin(2 * np.pi * 110 * t) + 0.5 * np.sin(2 * np.pi * 220 * t) + 0.3 * np.sin(2 * np.pi * 165 * t)) * np.minimum(1, t / 0.08) * np.exp(-np.maximum(0, t - 0.7) / 0.1) * 0.5
def thunder(): t = tt(2.2); return np.convolve(rng.standard_normal(len(t)), np.ones(120) / 120, "same") * 9 * np.exp(-t / 0.7) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
def clink(): return tone(2800, 0.4, 0.08) + tone(4100, 0.4, 0.05) * 0.5
def rip(): t = tt(0.5); return rng.standard_normal(len(t)) * (rng.random(len(t)) < 0.4) * np.sin(np.pi * t / 0.5) * 0.6
def cheer(): t = tt(1.4); return sum(np.sin(2 * np.pi * np.cumsum(300 + 80 * k + 40 * np.sin(2 * np.pi * (5 + k) * t)) / SR) for k in range(5)) * 0.1 * np.sin(np.pi * t / 1.4) + noise(1.4, 10) * 0.6 * np.sin(np.pi * t / 1.4)
def stamp(): s = thump(0.5, 60) * 1.2; s[:int(0.3 * SR)] += clonk(300) * 0.3; return s
def harp(): s = np.zeros(int(1.4 * SR)); [s.__setitem__(slice(int(i * 0.07 * SR), int(i * 0.07 * SR) + int(0.8 * SR)), tone(523.25 * 2 ** (n / 12), 0.8, 0.3)) for i, n in enumerate((0, 4, 7, 12, 16, 19, 24))]; return s * 0.4

def rewind(): t = tt(0.8); return sweep(1400, 200, 0.8) * 0.3 * np.sin(np.pi * t / 0.8) + noise(0.8, 8) * np.sin(np.pi * t / 0.8) * 0.8


KIND = dict(rewind=rewind, thump=thump, whoosh=whoosh, boing=boing, ding=ding, clonk=clonk, pop=pop, tick=tick, drum=drum, skid=skid, oink=oink,
            creak=creak, splash=splash, bang=bang, birds=birds, chain=chain, horn=horn, thunder=thunder, clink=clink, rip=rip,
            cheer=cheer, stamp=stamp, harp=harp)
for at, kind, g in ev["sfx"]:
    sig = KIND[kind](); s = int(at * SR); e = min(N, s + len(sig))
    if 0 <= s < N: fx[s:e] += sig[:e - s] * g

bed = music.render(DUR, 112, ev["music"]); bed = bed / (np.abs(bed).max() + 1e-9)
fx = fx / (np.abs(fx).max() + 1e-9)
mix = bed * float(os.environ.get("BED_GAIN", 0.16)) + fx * float(os.environ.get("FX_GAIN", 0.45))   # wordless stickman: louder bed
tmp = Path(out).with_suffix(".bed.wav")
with wave.open(str(tmp), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", str(tmp), "-filter_complex",
    "[0:a]aresample=48000,asplit=2[v][sc];[1:a][sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=300[b];"
    "[v][b]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]",
    "-map", "[o]", "-ac", "2", "-t", str(DUR), out], check=True)
tmp.unlink(); print("wrote", out)
