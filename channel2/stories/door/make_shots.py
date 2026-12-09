"""Episode 001 Wan clip list (channel2/phaseB/anim_job.py format) from the chosen keyframes.
python3 channel2/stories/door/make_shots.py   -> channel2/stories/door/shots_ep.json (all takes, in priority order)"""
import json
K = "channel2/stories/door/keyframes/"
TAIL = " Hand-painted cinematic 2D illustration, rich colours, the same young man in every frame, natural motion."
STATIC = " Static camera."
# id: (start, end or None, takes, prompt)
S = {
 "d1": ("d1_start", "d1_end", 2, "Wide shot. A free-standing arched wooden door stands alone between two huge trees. The young man in the olive jacket takes one firm step towards it and stops dead, boots planted, head tilting back to look up at the door, eyebrows rising in curiosity. Leaves drift down, light rays shimmer through the canopy, ferns sway."),
 "d2": ("d2_start", None, 2, "The young man leans round the edge of the free-standing door, looks behind it, finds only forest, then turns his head back to the door with a puzzled frown, his hand sliding along the door's edge. Ferns and leaves sway in a light breeze. The door does not move."),
 "d3": ("d3_start", None, 2, "Close insert of a hand on dark wooden planks. The open palm presses flat against the wood, then snaps back quickly as if the wood is hot. The thin line of warm light under the door pulses brighter, dust swirls in it. Only the hand, the sleeve and the door are in the frame."),
 "d4": ("d4_start", "d4_end", 3, "Gripping the black iron ring with his right hand, the young man braces his foot, leans back and pulls hard; the heavy wooden door swings towards him on its black iron hinges, a narrow glowing gap opening at its edge, dust drifting out of the gap. His face shows determination. The door keeps its shape and stays on its hinges."),
 "d5": ("d5_start", "d5_end", 3, "Over the shoulder of the young man: through the open forest doorway lies a dusty bedroom in cold grey light. He flinches, recoils half a step and grabs the door frame with his right hand, his shoulders rising in shock. Dust motes drift inside the room, forest light flickers on the frame."),
 "d6": ("d6_start", None, 2, "Low close shot at floor level. A brown hiking boot steps over the threshold from the mossy forest floor onto the dusty floorboards and plants; a puff of grey dust bursts up around it and settles, leaving a clean footprint. Only the boot and the trouser hem are in the frame."),
 "d7": ("d7_start", None, 2, "The young man drags two fingers slowly across the dusty desk, leaving a dark clean stripe, then lifts his hand and stares at his grey fingertips, frowning in confusion. Dust motes swirl in the cold window light."),
 "d8": ("d8_start", None, 2, "Close shot of a paper wall calendar covered in thick grey dust. A sleeve sweeps across the top panel of the calendar in one firm wipe, the dust falls away in a cloud, and the sleeve stops. Only the sleeve and the calendar are in the frame."),
 "d9": ("d9_start", None, 3, "In the dusty bedroom, the young man lifts the small picture frame he is holding up to his face and blows the dust off its glass in a puff of grey dust, his eyes narrowing in suspicion. The lamp, the bed and the room stay the same."),
 "d10": ("d10_start", None, 2, "Close insert of two hands holding a small picture frame. A thumb wipes slowly across the dusty glass, clearing more of the photograph. The photograph inside the frame is a printed still image and does not move. The hands tremble slightly, dust motes drift."),
 "d10b": ("d10b_start", None, 2, "Close insert of hands and chest. The left hand lifts the brass compass on its cord and holds it right beside the picture frame, trembling; the compass needle quivers. The photograph inside the frame is a still image and does not move."),
 "d11": ("d11_start", None, 2, "The young man freezes, holding the picture frame to his chest; his head turns sharply towards the door on the right, his eyes widen in fear. Thin streams of dust trickle down from the ceiling in rhythm, as if someone heavy is walking below."),
 "d12": ("d12_start", None, 3, "The young man backs away from the doorway, frightened; the falling picture frame drops to the floor and lands face up, its glass cracking; a small puff of dust rises from the floor."),
 "d13": ("d13_start", "d13_end", 3, "In panic the young man runs across the dusty bedroom to the forest door in the left wall; as he reaches it, the door and the sunlight fade away into plain dusty wallpaper, and his palms slam flat against the wall where the door was. A burst of dust. The room stays the same."),
 "d14": ("d14_start", None, 2, "Close insert of two hands on old dusty wallpaper. The fingers slide and press frantically over the wallpaper, searching; a faint door-shaped outline under them fades away completely. Only the hands, the sleeves and the wall are in the frame."),
 "d15": ("d15_start", "d15_end", 2, "Seen from behind, the young man stands still in the dark bedroom facing the doorway; on the landing wall a man's long dark shadow climbs the stairs, rising higher step by step; the warm lamplight flickers; his shoulders tense."),
 "d15b": ("d15b_start", None, 2, "Close-up of the young man's face in warm light from the doorway: terror; his eyes widen, he takes one shaky step back, breathing hard, lips trembling."),
 "d16": ("d16_start", None, 3, "The older man in the doorway lurches forward and grips the door frame with both hands, terrified, his eyes wide, his brows pinched with fear; he speaks urgently, his mouth opening and closing; dust swirls in the lamplight behind him on the stairs; the light flickers. The same older man in every frame."),
}
SEED = 5000
clips = []
for take in range(3):                                    # take 1 of every shot first, then takes 2, then 3
    for sid, (st, en, n, p) in S.items():
        if take < n:
            c = dict(id=f"{sid}_t{take + 1}", start=K + st + ".png", prompt=p + STATIC + TAIL, seed=SEED + 10 * len(clips))
            if en:
                c["end"] = K + en + ".png"
            clips.append(c)
json.dump({"_doc": "Episode 001 clips (user approval 2026-12-06, episode GPU <= $2.00). Wan 2.2 I2V A14B + lightx2v, Phase B v2 settings; first+last frame wherever the state changes. Priority order: take 1 of every shot, then takes 2, then 3.",
           "defaults": {"w": 720, "h": 1280, "frames": 49, "high_steps": 2, "low_steps": 2, "flow_shift": 5.0, "offload": True},
           "clips": clips}, open("channel2/stories/door/shots_ep.json", "w"), indent=1)
print(len(clips), "clips")
