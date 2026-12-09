"""Write channel2/artgen/master_stage2.json: every view/pose/expression generated FROM the chosen master image
(reference-conditioned editing with FLUX.2 klein 4B, Apache-2.0), plus mannequin pose guides for the action poses.
python3 make_stage2.py MASTER_PNG_REPO_PATH [seed]"""
import json, sys
master = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 200
KEEP = ("Keep the exact same character from image 1: identical face, eyes, eyebrows, spiky navy-blue hair with the tall "
        "curled cowlick, olive-green field jacket with rolled sleeves over the burnt-orange hoodie, brass compass, "
        "leather satchel strap, dark grey cargo trousers, brown boots, same colours, same proportions, same illustrated style")
BG = "plain light warm-grey background with a soft floor shadow, whole figure visible from hair to boots, no text"
jobs = [
 ("v_front",   "Character turnaround: front view, standing straight, arms relaxed at the sides, neutral calm expression. " + BG),
 ("v_side",    "Character turnaround: exact side profile view facing right, standing straight, arms relaxed. " + BG),
 ("v_back",    "Character turnaround: back view, seen from directly behind, standing straight, the hood and satchel visible from behind. " + BG),
 ("v_34",      "Character turnaround: three-quarter front view facing left, standing, relaxed. " + BG),
 ("ill_forest","Cinematic illustration: the same character walking along a mossy path in a lush detailed forest, golden afternoon sun rays through the trees, warm light and soft shadows on him, leaves drifting, rich saturated colours, painterly detailed background"),
 ("portrait",  "Close-up head and shoulders portrait, three-quarter view, confident slight smile, soft cinematic key light from the left, plain dark teal background"),
]
EX = {
 "fear":          "terrified: eyebrows pulled up and together, eyes wide with tiny pupils, mouth stretched open in a grimace showing teeth, one hand raised near his face, leaning back",
 "surprise":      "shocked surprise: eyebrows shot up high, eyes huge and round, jaw dropped in a big round open mouth",
 "confusion":     "confused: one eyebrow raised high and the other pulled down, head tilted, mouth twisted to one side, scratching the back of his head",
 "determination": "fiercely determined: low straight eyebrows, narrowed focused eyes, jaw set, a small fist raised",
 "happiness":     "overjoyed: huge open grin, eyes squeezed into happy arcs, eyebrows raised, cheeks lifted",
 "suspicion":     "suspicious: one eyebrow lowered, eyes narrowed and glancing sideways, lips pressed together and pulled to one side",
}
for k, v in EX.items():
    jobs.append((f"x_{k}", f"Close-up head and shoulders, exaggerated asymmetric cartoon facial expression, {v}. Plain light warm-grey background"))
POSE = {
 "walk":   "walking forward in mid stride, side view facing right, arms swinging naturally",
 "run":    "running fast in mid stride, side view facing right, leaning forward, arms pumping",
 "reach":  "reaching his right arm straight out to grab something just out of reach, side view facing right",
 "crouch": "crouching low on one knee, side view facing right, one hand reaching down toward the ground, alert",
}
out = {"_doc": f"Master character stage 2: all views from the master reference {master}. klein4b = FLUX.2 klein 4B (Apache-2.0); "
               "image 1 = identity reference, image 2 (poses) = grey mannequin pose guide drawn by us.",
       "style": "", "chars": {}, "jobs": []}
for i, (jid, p) in enumerate(jobs):
    out["jobs"].append({"id": jid, "model": "klein4b", "w": 832 if not jid.startswith("x_") and jid != "portrait" else 1024,
                        "h": 1248 if not jid.startswith("x_") and jid != "portrait" else 1024, "seed": seed + i,
                        "refs": [master], "p": f"{KEEP}. {p}"})
for i, (k, v) in enumerate(POSE.items()):
    out["jobs"].append({"id": f"p_{k}", "model": "klein4b", "w": 832, "h": 1248, "seed": seed + 50 + i,
                        "refs": [master, f"channel2/character/poses/{k}.png"],
                        "p": f"{KEEP}. Show him in exactly the body pose of the grey mannequin in image 2: {v}. Do not draw the mannequin. {BG}"})
json.dump(out, open("../artgen/master_stage2.json", "w"), indent=1)
print(len(out["jobs"]), "jobs")
