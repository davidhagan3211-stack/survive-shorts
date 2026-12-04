"""THE animation catalogue: every reusable movement, its parameters, its three acting stages and its validation
status. Single source of truth (plain Python): check_board.py validates boards against it, motion.py must
implement exactly these names, and `python3 studio/director/catalogue.py` writes studio/catalogue.json.

status: validated  = passed the numerical validator (0 FAIL) + visual animatic review in the listed boards
        built      = implemented, not yet validated in a board
"""
import json, sys
from pathlib import Path

P = lambda typ, default, desc: {"type": typ, "default": default, "desc": desc}
TO = P("xy", None, "world target [x, y] (or use 'by')")
BY = P("m", 1.0, "distance along the current facing")
FACE = P("deg", None, "keep/turn to this facing while moving (0 = toward -Y, 90 = toward +X)")
BLEND = P("frames", None, "blend-in frames (defaults per action)")
AT = P("target", None, "a mark ('tent', 'plow', 'nina.torch'...), a prop id, or [x, y] / [x, y, z]")

CATALOGUE = {
    # ------------------------------------------------------------------ legs (one at a time; feet planted)
    "walk": {"layer": "legs", "desc": "Walk with planted feet, heel-toe pitch, pelvis bob/sway/twist, counter-swinging arms.",
             "params": {"to": TO, "by": BY, "face": FACE, "stride": P("m", 0.55, "step length")},
             "stages": {"anticipation": "turns toward the path over the first step", "action": "alternating planted steps",
                        "reaction": "closing step brings the feet together, weight settles"},
             "events": ["step"], "status": "validated", "boards": ["library_reel_1"]},
    "trudge": {"layer": "legs", "desc": "Deep-snow walk: high lifted steps, strong forward lean, feet sink 8 cm, snow kicks.",
               "params": {"to": TO, "by": BY, "face": FACE}, "events": ["step", "kick"],
               "stages": {"anticipation": "leans into the wind", "action": "high steps pulled out of the snow",
                          "reaction": "settles into the snow"}, "status": "validated", "boards": ["flashlight_v2"]},
    "run": {"layer": "legs", "desc": "Run: long fast strides, lean, big arm swing.", "params": {"to": TO, "by": BY, "face": FACE},
            "stages": {"anticipation": "lean forward", "action": "strides", "reaction": "closing step"}, "events": ["step", "kick"], "status": "built"},
    "sneak": {"layer": "legs", "desc": "Careful low steps.", "params": {"to": TO, "by": BY, "face": FACE},
              "stages": {"anticipation": "crouches slightly", "action": "small careful steps", "reaction": "freezes"}, "events": ["step"], "status": "built"},
    "back": {"layer": "legs", "desc": "Step/stagger backwards keeping the facing.",
             "params": {"to": TO, "by": BY, "stumble": P("bool", False, "irregular, overshooting steps (off balance)")},
             "stages": {"anticipation": "torso tips back first", "action": "backward steps", "reaction": "last step overshoots when stumbling"},
             "events": ["step", "kick"], "status": "validated", "boards": ["flashlight_v2"]},
    "turn": {"layer": "legs", "desc": "Step round on the spot.", "params": {"face": FACE, "toward": P("xy", None, "turn to face this point")},
             "stages": {"anticipation": "head/eyes turn first (use look)", "action": "two re-planting steps", "reaction": "settle"},
             "events": ["step"], "status": "built"},
    "crouch": {"layer": "legs", "desc": "Squat down, knees forward, hips back.", "params": {"depth": P("m", 0.38, "how far the hips drop"), "down": P("frames", 8, "time to get down")},
               "stages": {"anticipation": "glance down", "action": "hips drop back and down", "reaction": "hold low"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    "rise": {"layer": "legs", "desc": "Stand up from crouch/kneel/sit (from sitting the feet pull in first; pair with push_up).", "params": {},
             "stages": {"anticipation": "feet pull in, lean forward", "action": "push up over the feet", "reaction": "straighten"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    "fall_back": {"layer": "legs", "desc": "Lose balance backwards and land on the backside; one boot kicks up. Camera kick + snow burst + thud on impact.",
                  "params": {"impact": P("0..1", 0.55, "when in the action the seat hits"), "back": P("m", 0.32, "how far behind the feet she lands"),
                             "strength": P("0..2", 1.0, "impact size")},
                  "stages": {"anticipation": "pair with back(stumble)+flail: the failed recovery", "action": "accelerating fall, boot kicks up",
                             "reaction": "bounce, slump forward (pair with dazed)"}, "events": ["whoosh", "impact"],
                  "status": "validated", "boards": ["flashlight_v2"]},
    "sit": {"layer": "legs", "desc": "Sit down on the ground under control.", "params": {},
            "stages": {"anticipation": "glance down", "action": "lowers onto the seat", "reaction": "settles"}, "events": ["impact"], "status": "built"},
    "jump": {"layer": "legs", "desc": "Jump on the spot (joy, startle).", "params": {"height": P("m", 0.25, "jump height"), "times": P("int", 1, "number of jumps")},
             "stages": {"anticipation": "crouch", "action": "launch + air", "reaction": "land with a knee bend"}, "events": ["step"], "status": "validated", "boards": ["library_reel_1"]},
    "stumble": {"layer": "legs", "desc": "Trip, lurch forward off balance, two quick catch steps, recover.", "params": {"by": BY, "to": TO},
                "stages": {"anticipation": "lead foot snags", "action": "torso pitches, fast catch steps", "reaction": "straightens (pair: flail, surprised -> relief)"},
                "events": ["whoosh", "step"], "status": "validated", "boards": ["library_reel_1"]},
    "fall_forward": {"layer": "legs", "desc": "Fall forward onto hands and knees (pair with catch_fall; or use the trip_fall macro).",
                     "params": {"impact": P("0..1", 0.55, "knee contact time"), "forward": P("m", 0.35, "how far she pitches"), "strength": P("0..2", 0.8, "impact size")},
                     "stages": {"anticipation": "pitches past balance", "action": "drops, hands shoot out", "reaction": "impact, holds on all fours"},
                     "events": ["whoosh", "impact"], "status": "validated", "boards": ["library_reel_1"]},
    "kneel": {"layer": "legs", "desc": "Down onto the right knee, left foot forward (ground work: plant, dig, pick up).", "params": {"down": P("frames", 12, "time to get down")},
              "stages": {"anticipation": "left foot steps forward", "action": "lowers onto the knee", "reaction": "settles, leans in"}, "events": ["step"], "status": "built"},
    "stand": {"layer": "legs", "desc": "Hold the stance with weight shifts (use sparingly: never static).", "params": {}, "stages": {}, "events": [], "status": "built"},
    # ------------------------------------------------------------------ body (blend in, hold until replaced)
    "aim": {"layer": "body", "desc": "Point the held torch; optional sweep.", "params": {"phi": P("deg", 0, "+ = her right"), "tilt": P("rad", -0.15, "+ = up"),
            "sweep": P("deg", 0, "sweep amplitude"), "rate": P("Hz", 0.6, "sweep speed"), "reach": P("m", 0.42, "arm extension"), "blend": BLEND},
            "stages": {"anticipation": "-", "action": "beam searches", "reaction": "-"}, "events": [], "status": "validated", "boards": ["flashlight_v2"]},
    "shake": {"layer": "body", "desc": "Shake the held object hard (rattle).", "params": {"period": P("frames", 3.6, "shake period"), "blend": BLEND},
              "stages": {"anticipation": "raises it", "action": "violent shakes", "reaction": "shakes die down"}, "events": ["rattle"],
              "status": "validated", "boards": ["flashlight_v2"]},
    "peer": {"layer": "body", "desc": "Turn the torch round and peer into the lens.", "params": {"blend": BLEND},
             "stages": {"anticipation": "-", "action": "brings the lens to her eye", "reaction": "holds, studying it"}, "events": [],
             "status": "validated", "boards": ["flashlight_v2"]},
    "smack": {"layer": "body", "desc": "Free palm smacks the top of the held torch (exact contact).",
              "params": {"hit": P("0..1", 0.65, "contact time within the action"), "fixes": P("bool", False, "the torch flares back on"), "blend": BLEND},
              "stages": {"anticipation": "wind-up high and wide", "action": "swing onto the torch top (contact frame exact)",
                         "reaction": "palm bounces off, settles"}, "events": ["smack", "flare"], "status": "validated", "boards": ["flashlight_v2"]},
    "recoil": {"layer": "body", "desc": "Jerk head and torso back from a flash/scare; free hand shields the eyes.", "params": {"torch_away": P("bool", True, "held torch flung aside"), "blend": BLEND},
               "stages": {"anticipation": "-", "action": "head snaps back", "reaction": "hand shields eyes"}, "events": [], "status": "validated", "boards": ["flashlight_v2"]},
    "flail": {"layer": "body", "desc": "Arms windmill for balance.", "params": {"blend": BLEND},
              "stages": {"anticipation": "-", "action": "windmilling", "reaction": "-"}, "events": [], "status": "validated", "boards": ["flashlight_v2"]},
    "dazed": {"layer": "body", "desc": "Head wobbles in slow circles (after a fall/hit).", "params": {}, "stages": {"action": "wobble that calms"}, "events": [],
              "status": "validated", "boards": ["flashlight_v2"]},
    "hold_up": {"layer": "body", "desc": "Thrust the held object high overhead.", "params": {}, "stages": {"anticipation": "-", "action": "fast thrust with overshoot", "reaction": "holds high"},
                "events": [], "status": "validated", "boards": ["flashlight_v2"]},
    "wave": {"layer": "body", "desc": "Wave overhead to be seen.", "params": {"arms": P("R|L|both", "both", "which arms"), "period": P("frames", 15, "wave period")},
             "stages": {"anticipation": "arms rise", "action": "waving with a body bounce", "reaction": "-"}, "events": [], "status": "validated", "boards": ["flashlight_v2"]},
    "hug": {"layer": "body", "desc": "Free arm hugs the body against the cold.", "params": {}, "stages": {"action": "hugging, shivering"}, "events": [], "status": "built"},
    "brace": {"layer": "body", "desc": "Forearm in front of the face against wind/glare.", "params": {}, "stages": {"action": "shielding"}, "events": [], "status": "built"},
    "point": {"layer": "body", "desc": "Point at a target with the free arm.", "params": {"at": AT}, "stages": {"anticipation": "-", "action": "arm shoots out with overshoot"},
              "events": [], "status": "built"},
    "reach": {"layer": "body", "desc": "Reach a hand to a world point (touch/press).", "params": {"hand": P("R|L", "L", "which hand"), "at": AT, "arrive": P("0..1", 0.6, "arrival time"),
              "event": P("str", "touch", "event name at contact")}, "stages": {"action": "hand travels to the target", "reaction": "contact event"},
              "events": ["touch"], "status": "built"},
    "push_up": {"layer": "body", "desc": "Both palms on the ground beside the hips (to get up from sitting).", "params": {},
                "stages": {"action": "palms plant on the snow"}, "events": [], "status": "built"},
    "plant": {"layer": "body", "desc": "Plant the held torch upright in the snow at a point.", "params": {"at": AT}, "stages": {"action": "push it into the snow"},
              "events": ["plant"], "status": "built"},
    "flash": {"layer": "body", "desc": "Raise the torch to signal (pair with torch state flash).", "params": {"phi": P("deg", 0, "direction")}, "stages": {"action": "arm raised, thumb clicks"},
              "events": [], "status": "built"},
    "shrug": {"layer": "body", "desc": "Shrug.", "params": {}, "stages": {"action": "shoulders up, palm out", "reaction": "drop"}, "events": [], "status": "built"},
    "grab": {"layer": "body", "desc": "Reach for a prop and take it (palm-down contact, the prop attaches to the hand).",
             "params": {"prop": P("id", None, "prop id"), "hand": P("R|L", "R", "which hand"), "arrive": P("0..1", 0.6, "contact time")},
             "stages": {"anticipation": "eyes on it, hand travels", "action": "contact (event grab)", "reaction": "lifts it to carry"}, "events": ["grab"], "status": "validated", "boards": ["library_reel_1"]},
    "drop": {"layer": "body", "desc": "Let go of a held prop: it falls, bounces, settles.", "params": {"prop": P("id", None, "prop id"), "hand": P("R|L", "R", "which hand")},
             "stages": {"action": "fingers open (event release)", "reaction": "hand flicks up"}, "events": ["release", "thud"], "status": "built"},
    "throw": {"layer": "body", "desc": "Throw a held prop at a target (aimed ballistic flight, bounces, settles).",
              "params": {"prop": P("id", None, "prop id"), "at": AT, "hand": P("R|L", "R", "which hand"), "release": P("0..1", 0.62, "release time"), "speed": P("m/s", 7.0, "throw speed")},
              "stages": {"anticipation": "weight back, arm cocks behind the head, torso twists away", "action": "whip forward, release on the frame",
                         "reaction": "follow-through across the body"}, "events": ["throw", "thud"], "status": "validated", "boards": ["library_reel_1"]},
    "push_hands": {"layer": "body", "desc": "Palms on a prop's near side; it slides with her (use the push/pull macros).", "params": {"prop": P("id", None, "prop id")},
                   "stages": {"anticipation": "hands plant", "action": "leans in, it slides", "reaction": "-"}, "events": ["push_start", "push_end", "scrape"], "status": "built"},
    "catch_fall": {"layer": "body", "desc": "Hands shoot forward, palms flat on the snow (breaking a forward fall).", "params": {},
                   "stages": {"action": "arms shoot out", "reaction": "palms take the weight"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    "fists_up": {"layer": "body", "desc": "Celebrate: fists punch up with a dip first, then pumps.", "params": {},
                 "stages": {"anticipation": "dip", "action": "punch up with overshoot", "reaction": "pumps"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    "clutch": {"layer": "body", "desc": "Pain: hand clutches the hurt place, body hunches, rocks.", "params": {"part": P("head|belly|arm|knee", "belly", "where it hurts")},
               "stages": {"anticipation": "-", "action": "grabs it", "reaction": "hunches and rocks"}, "events": [], "status": "built"},
    "cower": {"layer": "body", "desc": "Fear: hunch, forearms over the head, shivering.", "params": {}, "stages": {"action": "hunches and covers"}, "events": [], "status": "built"},
    "scratch_head": {"layer": "body", "desc": "Confusion: head tilt, hand scratches the side of the head.", "params": {}, "stages": {"action": "tilt + scratch"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    "jolt": {"layer": "body", "desc": "Surprise/startle: shoulders and open hands jump up, torso pulls back.", "params": {},
             "stages": {"anticipation": "-", "action": "jump of the shoulders", "reaction": "settles but stays tense"}, "events": [], "status": "validated", "boards": ["library_reel_1"]},
    # ------------------------------------------------------------------ meta (instant keys)
    "look": {"layer": "meta", "desc": "Eyes lead, head and chest follow with lag + a blink on big turns. Holds until the next look.",
             "params": {"at": AT, "side": P("L|R", None, "for targets behind her: over which shoulder"), "amount": P("0..1", 1.0, "how much she turns"),
                        "rel": P("deg", None, "look at an angle relative to her facing instead of a target (+ = her left)"), "up": P("0..1", 0.0, "with rel: look up")},
             "status": "validated", "boards": ["flashlight_v2"]},
    "face": {"layer": "meta", "desc": "Expression (blends; shock/surprise/joy pop with overshoot).",
             "params": {"face": P("enum", "neutral", "neutral cold strain determined surprised shock scared annoyed curious wince dazed joy relief deadpan smug confused suspicious embarrassed disgust panic exhausted pain sarcastic concentrating mischievous disappointed nervous_laugh"),
                        "blend": P("frames", 4, "transition")}, "status": "validated", "boards": ["flashlight_v2"]},
    "torch": {"layer": "meta", "desc": "Torch light state.", "params": {"state": P("enum", "on", "on off die flare flash"), "count": P("int", 3, "flash: flashes per burst"),
              "period": P("frames", 8, "flash period"), "gap": P("frames", 14, "pause between bursts"), "times": P("int", 1, "bursts")}, "status": "validated", "boards": ["flashlight_v2"]},
    "blink": {"layer": "meta", "desc": "An extra blink (automatic blinks always run).", "params": {}, "status": "built"},
}

MACROS = {   # story events -> coordinated performances (director/macros.py); used in boards like actions
    "pick_up": {"params": {"prop": P("id", None, "prop id"), "hand": P("R|L", "R", "hand"), "depth": P("m", 0.42, "crouch depth")},
                "expands": "look at it -> crouch -> grab (contact) -> rise -> look away", "status": "validated", "boards": ["library_reel_1"]},
    "look_around": {"params": {"angle": P("deg", 70, "scan angle each side"), "face": P("enum", "scared", "expression while searching")},
                    "expands": "eyes lead a scan left, right, back to centre", "status": "validated", "boards": ["library_reel_1"]},
    "celebrate": {"params": {"times": P("int", 2, "jumps"), "height": P("m", 0.22, "jump height")}, "expands": "joy face + jumps + fists up + joy sting", "status": "validated", "boards": ["library_reel_1"]},
    "push": {"params": {"prop": P("id", None, "prop id"), "to": TO, "face": FACE}, "expands": "palms on it, strain face, leaning slow walk; it slides", "status": "built"},
    "pull": {"params": {"prop": P("id", None, "prop id"), "to": TO}, "expands": "grip, strain, walk backwards; it slides", "status": "built"},
    "trip_fall": {"params": {}, "expands": "surprised -> flail -> fall forward onto hands (catch_fall) -> wince -> dazed", "status": "validated", "boards": ["library_reel_1"]},
}
# ---- additions 2026-12-04 (visual-storytelling phase): status "built" until a board validates them
CATALOGUE.update({
    "click": {"layer": "body", "desc": "Left mitten thumb presses the red switch on top of the held torch (extreme close-up).",
              "params": {"hit": P("0..1", 0.55, "press moment")}, "stages": {"anticipation": "torch comes up in front of the chest, mitten reaches over",
              "action": "thumb presses the switch (it sinks)", "reaction": "mitten lifts off"}, "events": ["click"], "status": "built"},
    "dig": {"layer": "body", "desc": "Kneeling: scoop snow out of a hole at a point and fling it aside (alternating or one hand).",
            "params": {"at": AT, "strokes": P("int", 4, "scoops"), "hands": P("enum", None, "L | R | both")},
            "stages": {"anticipation": "reach into the hole", "action": "drag the snow back", "reaction": "flick it aside (snow flies)"},
            "events": ["dig"], "status": "built"},
    "pat": {"layer": "body", "desc": "Firm pats packing snow round something (or presses on it), p.times beats.",
            "params": {"at": AT, "times": P("int", 3, "pats"), "hand": P("enum", None, "L | R | both")}, "events": ["pat"], "status": "built"},
    "cover_head": {"layer": "body", "desc": "Both arms snap over the head, shoulders up (something collapses/falls), then peeks out.",
                   "params": {}, "status": "built"},
    "look_hands": {"layer": "body", "desc": "Both mittens up in front of the face, in and out, turning: he can't see them (made for POV).",
                   "params": {}, "status": "built"},
    "eat": {"layer": "body", "desc": "Spoon from the bowl to the mouth; p.stop freezes the last lift (something is wrong).",
            "params": {"times": P("int", 1, "bites"), "stop": P("0..1", None, "freeze the last lift here")}, "status": "built"},
    "swim": {"layer": "body", "desc": "Breaststroke through the air (zero-g).", "params": {"period": P("s", 0.9, "stroke")}, "status": "built"},
    "snatch": {"layer": "body", "desc": "Hands alternately shoot forward-up and grab at air (chasing floating things; body-relative).", "params": {"rate": P("Hz", 1.6, "snatches per second"), "up": P("m", 0.0, "extra height")}, "status": "built"},
    "pump": {"layer": "body", "desc": "Running arms, fists pumping (a jogger running on air; extras).", "params": {"rate": P("Hz", 2.4, "arm swings per second")}, "status": "built"},
    "hold_under": {"layer": "body", "desc": "Both hands at the hips gripping what's wedged under him (cushion), braced.", "params": {}, "status": "built"},
    "brush_shoulder": {"layer": "body", "desc": "Smug: brushes the dust off his shoulder.", "params": {"times": P("int", 2, "brushes")}, "status": "built"},
    "sit_chair": {"layer": "legs", "desc": "Sitting on a chair (pelvis at p.seat), feet on the floor.", "params": {"seat": P("m", 0.47, "seat height")}, "status": "built"},
    "float": {"layer": "legs", "desc": "Weightless: pelvis follows a path, body tumbles (spin), legs dangle/kick.",
              "params": {"path": P("[[t,x,y,z]]", None, "pelvis keys"), "spin": P("[[t,pitch,roll,yaw]]", None, "body turn"),
                         "kick": P("0..1", 0.3, "swimming kicks"), "tuck": P("0..1", 0.15, "knees up")}, "status": "built"},
    "ride": {"layer": "legs", "desc": "Sitting on a moving platform (robot vacuum lid): follows the platform's mover path, sways against its turns.",
             "params": {"path": P("[[t,x,y,z,yaw]]", None, "the platform's mover keys"), "top": P("m", 0.0, "platform top"),
                        "at": P("xy", [0, 0], "seat point on the platform"), "face": P("deg", 0, "facing vs the platform"),
                        "seat": P("m", 0.2, "pelvis above the top")}, "status": "built"},
    "land": {"layer": "legs", "desc": "Gravity returns: falls onto a seat on the floor (p.seat), rights itself, impact, settle.",
             "params": {"seat": P("m", 0.26, "pelvis height when landed"), "at": P("xy", None, "landing point")}, "events": ["impact"], "status": "built"},
    "ask": {"layer": "body", "desc": "Open palm up and out with little beats on the stressed words (asking, explaining).",
            "params": {"hand": P("enum", "L", "L | R"), "beats": P("int", 3, "word beats")}, "status": "built"},
})
CATALOGUE["face"]["params"]["face"]["desc"] += " asleep unimpressed talking fear_collapse disbelief wonder"
CATALOGUE["reach"]["params"]["lean"] = P("rad", 0.0, "bend the spine toward a low target")
CATALOGUE["sit"]["params"]["instant"] = P("bool", False, "already sitting for the whole span (a story opens on him seated)")

SHOTS = {
    "wide": "establish space; never a static opening", "full": "whole body action", "medium": "waist up: gesture + face",
    "close": "face (emotion); camera at/below eye level", "xclose": "eyes/mouth", "insert": "the key object",
    "low": "hero / threat / big physical action", "high": "isolation, overview", "ots": "what she sees, with her in frame",
    "pov": "her eyes", "track": "follows travel", "fixed": "locked-off position",
}
SHOT_PARAMS = ["on", "az", "dist", "height", "lens", "aim_dz", "look", "move", "amount", "rack", "rack_at", "follow", "handheld",
               "shake_on", "fstop", "focus", "side", "pos", "roll", "dx", "fill", "whoosh", "t", "type", "subject", "ahead", "eye_dz", "rel", "ref_h"]
MOVES = ["none", "push", "pull", "orbit", "crane_up", "crane_down", "zoom"]
SFX = ["sting", "joy", "horn", "whoosh", "impact", "smack", "rattle", "flare", "step", "thud",
       "click", "dig", "pat", "collapse", "window", "brake"]


def export(path):
    Path(path).write_text(json.dumps({"version": 1, "actions": CATALOGUE, "macros": MACROS, "shots": SHOTS, "shot_params": SHOT_PARAMS,
                                      "moves": MOVES, "sfx": SFX}, indent=1))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[1] / "catalogue.json")
    export(out)
    v = sum(1 for a in CATALOGUE.values() if a["status"] == "validated")
    print(f"wrote {out}: {len(CATALOGUE)} actions ({v} validated)")
