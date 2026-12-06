"""Procedural music bed (reference ref01, 2026-12-04; studio/references/STYLE_GUIDE.md "Sound"): the reference never
lets the track go quiet; a light bed sits under the narration the whole time. Ours is synthesised here (numpy, no
samples, no licences, nothing to buy), so every production gets an original score that follows the story's moods.

    python studio/director/music.py BOARD.json OUT.wav

Board key (from the spec, times resolved by compose.py):
  "music": {"bpm": 116, "cues": [[t, mood], ...]}     moods: playful | tense | hit | stop
    playful  bouncy major plucks + walking bass + soft hats (comedy, wonder)
    tense    low minor pulse on every 8th + a rising drone (danger, suspense)
    mystery  slow D-minor pads, a sub drone and a sparse music-box motif (mystery, discovery; Channel 2, 2026-12-06)
    hit      one big low boom + cymbal swell, then silence until the next cue (the crash)
    stop     silence (a comic pause: the beat before a punchline)
Without "music" the bed is playful from 0 to the end. Written 48 kHz mono 16-bit; finish.py ducks it under the voice.
"""
import json, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)
NOTE = lambda m: 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.004, d=0.25):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1.0) * np.exp(-t / d)


def pluck(f, dur, d=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    return s * env(n, 0.003, d)


def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * env(n, 0.006, 0.22)


def hat(dur=0.05):
    n = int(dur * SR); x = rng.standard_normal(n)
    x = np.diff(x, prepend=0)                           # crude high-pass
    return x * env(n, 0.001, 0.018)


def add(buf, at, s, g):
    i = int(at * SR)
    if i >= len(buf):
        return
    s = s[:len(buf) - i]
    buf[i:i + len(s)] += g * s


# I-vi-IV-V in C (playful); i-VI in A minor (tense)
PLAY = [(60, [72, 76, 79, 76]), (57, [72, 76, 81, 76]), (53, [72, 77, 81, 77]), (55, [71, 74, 79, 74])]
TENSE = [(45, [57, 60, 64]), (41, [57, 60, 65])]
# Dm - Bb - Gm - A (mystery); the music-box motif walks the D minor scale
MYST = [(50, [62, 65, 69]), (46, [62, 65, 70]), (43, [62, 67, 70]), (45, [61, 64, 69])]
MOTIF = [74, 77, 81, 79, 77, 76, 74, None, 81, 82, 81, 77, 76, None, 73, 74]


def pad(notes, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * NOTE(m) * t) + 0.6 * np.sin(2 * np.pi * NOTE(m) * 1.004 * t) for m in notes)
    a = np.minimum(t / 0.8, 1.0) * np.minimum((dur - t) / 0.8, 1.0).clip(0, 1)
    return s * a * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t))


def render(dur, bpm, cues):
    buf = np.zeros(int((dur + 1) * SR))
    beat = 60.0 / bpm
    cues = sorted(cues) or [[0.0, "playful"]]
    if cues[0][0] > 0:
        cues = [[0.0, "playful"]] + cues
    for ci, (t0, mood) in enumerate(cues):
        t1 = cues[ci + 1][0] if ci + 1 < len(cues) else dur
        if mood == "playful":
            k = 0; t = t0
            while t < t1 - 1e-6:
                bar = int(k // 8) % 4; root, arp = PLAY[bar]
                add(buf, t, pluck(NOTE(arp[k % 4]), beat * 0.9, 0.16), 0.20)
                if k % 2 == 0:
                    add(buf, t, bass(NOTE(root - 12 + (7 if k % 4 == 2 else 0)), beat), 0.34)
                add(buf, t + beat / 4, hat(), 0.05 if k % 2 else 0.03)
                t += beat / 2; k += 1
        elif mood == "tense":
            k = 0; t = t0; span = max(t1 - t0, 0.1)
            while t < t1 - 1e-6:
                root, ch = TENSE[int(k // 8) % 2]
                rise = (t - t0) / span
                add(buf, t, bass(NOTE(root - 12), beat * 0.5), 0.40 + 0.25 * rise)
                if k % 4 == 0:
                    for m in ch:
                        add(buf, t, pluck(NOTE(m), beat * 2, 0.5), 0.06 + 0.06 * rise)
                t += beat / 2; k += 1
            n = int(span * SR); tt = np.arange(n) / SR          # rising drone under the danger
            f = NOTE(57) * (1 + 0.12 * tt / span)
            add(buf, t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(tt / span, 1) * 0.10, 1.0)
        elif mood == "hit":
            n = int(1.6 * SR); tt = np.arange(n) / SR
            boom = np.sin(2 * np.pi * (48 * np.exp(-tt * 1.5)) * tt) * np.exp(-tt / 0.55)
            crash = np.diff(rng.standard_normal(n), prepend=0) * np.exp(-tt / 0.7) * 0.25
            add(buf, t0, boom + crash, 0.55)
        elif mood == "mystery":
            bar = beat * 8; k = 0; t = t0
            while t < t1 - 1e-6:
                root, ch = MYST[k % 4]; d = min(bar + 0.8, t1 - t + 0.4)
                add(buf, t, pad(ch, d), 0.05)
                add(buf, t, pad([root - 12], d), 0.10)                  # sub drone
                t += bar; k += 1
            k = 0; t = t0 + beat
            while t < t1 - 1e-6:                                        # music box, one note every 2 beats
                m = MOTIF[k % len(MOTIF)]
                if m is not None:
                    add(buf, t, pluck(NOTE(m), 2.2, 0.9), 0.07)
                t += beat * 2; k += 1
        # "stop": nothing
    # short fades at every cue so moods never click
    return buf[:int(dur * SR)]


def main(board_path, out):
    b = json.load(open(board_path))
    m = b.get("music", {})
    dur = float(b["duration"])
    x = render(dur, float(m.get("bpm", 116)), [list(c) for c in m.get("cues", [])])
    x = x / (np.abs(x).max() + 1e-9) * 0.7
    fade = int(0.6 * SR); x[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("music", out, f"{dur:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
