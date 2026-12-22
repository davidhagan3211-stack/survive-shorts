"""Sound timeline for the cinematic benchmark v3 (screen seconds; the narrator take plays from 0.30 s).
    python3 audio_tl.py SHOTS_JSON TIMELINE_JSON      (formats of hybrid/audio.py fetch + mix)
Every cue has a job (no footsteps): the storm and the liner's horn outside, the alarm + rushing water inside, the
panels blowing, the slip, the handle, the scream, the door, the surge, the suitcase, the wave slam, the duck.
"""
import json
import sys

END = 15.0
SFX = [
    {"id": "storm_sea", "t": 0.0, "t_end": 2.3, "gain": -11},                  # EXT the liner in the storm
    {"id": "crash", "t": 0.0, "gain": -16, "max": 2.2},                        # a sea breaking over the bow
    {"id": "wind", "t": 0.0, "t_end": 2.3, "gain": -12},
    {"id": "shiphorn", "t": 0.05, "gain": -15, "max": 2.2},                     # a distress blast
    {"id": "creak", "t": 1.3, "gain": -13, "max": 2.0},                        # the hull groans
    {"id": "alarm", "t": 2.04, "t_end": 13.3, "gain": -21},                    # inside: the alarm, cut off by the wave
    {"id": "water_pour", "t": 2.04, "t_end": 10.6, "gain": -15},              # the flood below
    {"id": "spark", "t": 3.03, "gain": -9, "max": 0.7},                       # panels blowing
    {"id": "spark", "t": 3.53, "gain": -7, "max": 0.9},
    {"id": "splash", "t": 3.45, "gain": -11, "max": 0.9},                     # he bursts out of the water
    {"id": "clunk", "t": 5.17, "gain": -6, "max": 0.6},                       # the slam on the floor
    {"id": "slide", "t": 5.25, "gain": -9, "max": 0.75},                      # the slide toward the water
    {"id": "clunk", "t": 5.94, "gain": -4, "max": 0.5},                       # the hand hits the handle
    {"id": "splash", "t": 5.97, "gain": -9, "max": 1.2},                      # feet in the water
    {"id": "cry", "t": 7.28, "gain": -8, "max": 0.5},
    {"id": "cry", "t": 7.7, "t_end": 8.9, "gain": -17},                        # the kid screaming
    {"id": "thunder", "t": 7.4, "gain": -17, "max": 2.5},                      # lightning at the porthole
    {"id": "slam", "t": 8.72, "gain": -4, "max": 1.2},                        # the door bursts open
    {"id": "crash", "t": 10.55, "gain": -5, "max": 2.5},                      # the surge
    {"id": "water_pour", "t": 10.6, "t_end": 13.2, "gain": -8},
    {"id": "slide", "t": 11.3, "gain": -8, "max": 0.9},                       # the suitcase rockets past
    {"id": "clunk", "t": 12.84, "gain": -9, "max": 0.5},                      # landing on the steel stairs
    {"id": "crash", "t": 13.08, "gain": -4, "max": 0.9},                      # the wave slams one step below
    {"id": "slosh", "t": 13.5, "t_end": END, "gain": -20},                    # the water settles
    {"id": "creak", "t": 13.7, "gain": -16, "max": 1.3},
    {"id": "squeak", "t": 14.05, "gain": -7, "max": 0.6},                     # the duck
    {"id": "music_tense", "t": 0.0, "t_end": 13.2, "gain": -17},
]
json.dump({"sfx": [{"id": i} for i in ["thunder", "wind", "storm_sea"] + sorted({s["id"] for s in SFX} - {"storm_sea", "thunder", "wind"})]}, open(sys.argv[1], "w"))
json.dump({"end": END, "static": True, "sfx": SFX}, open(sys.argv[2], "w"), indent=1)
print(len(SFX), "cues")
