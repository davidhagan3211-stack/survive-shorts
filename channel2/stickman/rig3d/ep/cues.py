"""ep/cues.json from the real take (words.json) or, before it exists, an estimate.  python3 cues.py [words.json]"""
import json, os, re, sys
D = os.path.dirname(os.path.abspath(__file__)); OFF = 0.12        # the voice starts just after the window bursts
P = ["Your cabin window just exploded.", "The cruise ship is sinking...", "and the sea is holding your door shut.", "So you do something crazy.", "You wait.",
     "The water climbs to your chin.", "The pressure evens out...", "and the door swings open.", "The lights keep dying.", "You run...", "and slip.", "A door handle saves you.",
     "Behind it, a kid is screaming.", "You grab him and run uphill.", "The water misses you by one step.", "But the exit is chained shut.", "And the water keeps rising.",
     "Then you notice his rubber duck.", "It's drifting away, all by itself.", "Water only pulls like that toward a way out.", "So you follow the duck.", "One breath...", "and you dive.",
     "It's black.", "It's freezing.", "Then, a light.", "You kick the hatch.", "Nothing.", "You kick again.", "You burst out into the storm,", "and the whole ship goes down behind you.",
     "One last lifeboat.", "One hand reaching out.", "It's his mum.", "She asks how you found the way out.", "You didn't.", "The duck did."]
out = []
if len(sys.argv) > 1:
    w = json.load(open(sys.argv[1])); i = 0; words = []
    for p in P:
        n = len(p.split()); seg = w[i:i + n]; i += n
        assert re.sub(r"\W", "", seg[0]["w"]).lower() == re.sub(r"\W", "", p.split()[0]).lower(), (p, seg[0])
        out.append([round(seg[0]["s"] + OFF, 3), round(seg[-1]["e"] + OFF, 3)])
    assert i == len(w), (i, len(w)); src = "take"
else:
    t = OFF; src = "estimate"
    for p in P:
        d = 0.3 * len(p.split()) + 0.1; out.append([round(t, 3), round(t + d, 3)]); t += d + (0.42 if p[-1] == "." else 0.25)
json.dump({"source": src, "offset": OFF, "phrases": out, "text": P}, open(os.path.join(D, "cues.json"), "w"), indent=0)
for k, (a, b) in enumerate(out): print(f"{k:2d} {a:6.2f} {b:6.2f} {P[k]}")
