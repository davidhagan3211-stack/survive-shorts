"""Sound timeline for the 9-second opening (bible: cold low hit + water; deep creak + storm; splash; rushing water).
    python3 opening_audio.py SHOTS_JSON TIMELINE_JSON      (formats of hybrid/audio.py fetch + mix)
Times are the cut points of the paced narration (shot 1 0-1.99, 2 1.99-4.62, 3 4.62-6.73, 4 6.73-9.08 s).
"""
import json
import sys

END = 9.083
SFX = [
    {"id": "boom", "t": 0.02, "gain": -8, "max": 3},                        # 1: the cold low hit
    {"id": "underwater", "t": 0.0, "t_end": 2.05, "gain": -9},              # 1: muffled sea behind the glass
    {"id": "storm_sea", "t": 1.95, "t_end": 4.7, "gain": -8},               # 2: waves on the hull
    {"id": "wind", "t": 1.95, "t_end": 4.7, "gain": -15},
    {"id": "creak", "t": 2.3, "gain": -7, "max": 2.5},                      # 2: the deep creak of the heel
    {"id": "slosh", "t": 4.62, "t_end": 6.8, "gain": -13},                  # 3: water moving in the cabin
    {"id": "splash", "t": 4.621 + 26 / 24, "gain": -5, "max": 1.6},         # 3: feet hit the water (LAND frame 26)
    {"id": "water_pour", "t": 6.7, "t_end": END, "gain": -9},               # 4: rushing under the door
]
json.dump({"sfx": [{"id": s["id"]} for s in SFX]}, open(sys.argv[1], "w"))
json.dump({"end": END, "sfx": SFX}, open(sys.argv[2], "w"), indent=1)
print(len(SFX), "cues")
