"""Sound + music timeline for the full episode v2 (times = shot starts in the paced narration, episode_shots.json).
    python3 episode_audio.py SHOTS_JSON TIMELINE_JSON      (formats of hybrid/audio.py fetch + mix)
Every cue has a job (owner: every sound must have a purpose, no footsteps). Music: one licensed tense bed under the
danger (0-45.8 s, out at the wave), one warm piece from the rescue (49 s-end); both ducked under the narrator.
"""
import json
import sys

END = 61.6
SFX = [
    {"id": "glass", "t": 0.0, "gain": -4, "max": 2.5},                        # 1 the porthole bursts
    {"id": "boom", "t": 0.0, "gain": -7, "max": 2.5},
    {"id": "water_pour", "t": 0.05, "t_end": 7.0, "gain": -7},               # 1 the jet floods the cabin
    {"id": "storm_sea", "t": 5.6, "t_end": 7.4, "gain": -7},                  # 2 the liner in the storm
    {"id": "wind", "t": 5.6, "t_end": 7.4, "gain": -13},
    {"id": "creak", "t": 6.0, "gain": -6, "max": 2.5},
    {"id": "rattle", "t": 7.5, "gain": -6, "max": 2.0},                       # 3 the handle won't give
    {"id": "rattle", "t": 9.6, "gain": -7, "max": 1.6},
    {"id": "water_pour", "t": 7.2, "t_end": 11.3, "gain": -13},               # 3 water under the door
    {"id": "slosh", "t": 11.2, "t_end": 15.1, "gain": -14},                   # 4 the room fills
    {"id": "underwater", "t": 15.0, "t_end": 18.9, "gain": -11},              # 5 at the neck: muffled
    {"id": "door_open", "t": 18.9, "gain": -6, "max": 3},                     # 6 the door drifts open
    {"id": "alarm", "t": 22.4, "t_end": 28.1, "gain": -19},                   # 7 red lights
    {"id": "creak", "t": 24.3, "gain": -4, "max": 3},                         # 8 the tilt
    {"id": "slide", "t": 25.0, "gain": -7, "max": 3},
    {"id": "crowd", "t": 28.0, "t_end": 30.1, "gain": -13},                   # 9 the crush at the stairs
    {"id": "cry", "t": 32.6, "t_end": 35.9, "gain": -10},                     # 11-12 the kid
    {"id": "knock", "t": 34.1, "gain": -8, "max": 1.8},
    {"id": "slam", "t": 37.6, "gain": -5, "max": 1.5},                        # 13 the uphill door slams back
    {"id": "creak", "t": 39.5, "gain": -6, "max": 3},                         # 14 the roll back
    {"id": "door_open", "t": 41.9, "gain": -6, "max": 2.5},                   # 15 it swings open
    {"id": "water_pour", "t": 44.2, "t_end": 45.8, "gain": -10},              # 16 water chasing up the stairs
    {"id": "storm_sea", "t": 45.7, "t_end": 51.1, "gain": -8},                # 17-20 deck in the storm
    {"id": "wind", "t": 45.7, "t_end": 51.1, "gain": -12},
    {"id": "crash", "t": 46.6, "gain": -3, "max": 4},                         # 17 the wave hits
    {"id": "shiphorn", "t": 49.0, "gain": -9, "max": 3},                      # 19 rescue
    {"id": "calm_sea", "t": 51.1, "t_end": END, "gain": -15},                 # 21-23 dawn
    {"id": "gulls", "t": 52.0, "t_end": END, "gain": -22},
    {"id": "music_tense", "t": 0.0, "t_end": 46.4, "gain": -17},
    {"id": "music_warm", "t": 49.2, "t_end": END, "gain": -15},
]
json.dump({"sfx": [{"id": i} for i in sorted({s["id"] for s in SFX})]}, open(sys.argv[1], "w"))
json.dump({"end": END, "sfx": SFX}, open(sys.argv[2], "w"), indent=1)
print(len(SFX), "cues")
