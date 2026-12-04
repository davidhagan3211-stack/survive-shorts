"""Mix the narration into an assembled video, sound effects ducked under the voice (local or in CI from secrets).

python studio/director/finish.py VIDEO.mp4 VOICE.mp3 OUT.mp4 [--voice-at 0.0] [--music BED.wav [--music-gain 0.30]]
--music (studio/director/music.py) adds a continuous bed under everything, ducked harder than the sfx under the voice.
The picture is copied (no re-encode); voice files stay out of git (see CLAUDE.md).
"""
import subprocess, sys

video, voice, out = sys.argv[1:4]
at = float(sys.argv[sys.argv.index("--voice-at") + 1]) if "--voice-at" in sys.argv else 0.0
ms = int(at * 1000)
flt = (f"[1:a]adelay={ms}|{ms},apad,volume=1.6,asplit=2[vo][key];"
       "[0:a][key]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck];"
       "[duck][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
music = sys.argv[sys.argv.index("--music") + 1] if "--music" in sys.argv else None
extra = []
if music:
    g = float(sys.argv[sys.argv.index("--music-gain") + 1]) if "--music-gain" in sys.argv else 0.30
    extra = ["-i", music]
    flt = (f"[1:a]adelay={ms}|{ms},apad,volume=1.6,asplit=3[vo][key][key2];"
           "[0:a][key]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck];"
           f"[2:a]volume={g},apad[m0];[m0][key2]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=500[mus];"
           "[duck][vo][mus]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", voice, *extra, "-filter_complex", flt, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out], check=True)
print("finished", out)
