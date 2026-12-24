"""Sound of the full episode, hung on the narrator's real words (ep/cues.json).  audio_tl.py SHOTS_JSON TIMELINE_JSON
Every cue has a job; no footsteps. Shape: explosion -> pressure -> silence as it evens out -> chase -> trapped quiet ->
under water (muffled, almost no music) -> storm -> warm."""
import json, os, sys
Q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cues.json")))["phrases"]; A = [a for a, b in Q]; END = Q[36][1] + 1.9
K = [(A[8] - .12, 2.04), (A[9] - .1, 3.7), (A[10] - .08, 4.75), (A[11] - .1, 5.95), (A[12] - .12, 7.3), (A[12] + 1.38, 8.68), (A[13] + .28, 10.32), (A[13] + .83, 10.86), (A[14] + .48, 12.3), (A[14] + 1.13, 13.02), (A[15] - .22, 14.2)]
def M(o):                                                    # a moment of the v4 action -> episode time
    for (a, p), (b, q) in zip(K, K[1:]):
        if o <= q: return a + (b - a) * (o - p) / (q - p)
    return K[-1][0]
door, dive, up = A[7] - .05, A[22] + .02, A[29] + .06; kick1, kick2 = A[26] + .33, A[28] + .42
S = []
def c(i, t, g, end=None, mx=None): S.append({"id": i, "t": round(max(0, t), 3), "gain": g, **({"t_end": round(end, 3)} if end else {}), **({"max": mx} if mx else {})})
c("glass", 0, -5, mx=1.4); c("crash", 0, -7, mx=2.2); c("water_pour", 0, -13, A[1] - .1); c("storm_sea", A[1] - .15, -14, A[2] - .15); c("shiphorn", A[1] - .1, -16, mx=1.7)
c("water_pour", A[2] - .2, -14, A[6] - .05); c("clunk", A[2] + .5, -11, mx=.5); c("clunk", A[2] + 1.3, -11, mx=.5); c("creak", A[4] + .3, -13, mx=1.6); c("creak", A[6] + .1, -12, mx=1.5)
c("door_open", door - .1, -10, mx=1.0); c("crash", door + .15, -10, mx=1.6)
c("alarm", door + .2, -23, M(13.2)); c("water_pour", M(2.04), -17, M(10.5)); c("spark", M(3.03), -11, mx=.7); c("spark", M(3.53), -9, mx=.9); c("clunk", M(5.17), -7, mx=.6); c("slide", M(5.25), -10, mx=.75)
c("clunk", M(5.94), -5, mx=.5); c("splash", M(5.97), -10, mx=1.2); c("cry", M(7.28), -10, mx=.5); c("cry", M(7.7), -18, M(8.9)); c("slam", M(8.72), -6, mx=1.2); c("crash", M(10.55), -7, mx=2.4); c("water_pour", M(10.6), -10, M(13.2))
c("slide", M(11.3), -9, mx=.9); c("clunk", M(12.84), -10, mx=.5); c("crash", M(13.05), -5, mx=1.1)
for k in range(4): c("rattle", A[15] + .05 + .5 * k, -9, mx=.42)                       # the chain, shaken
c("creak", A[16] + .1, -13, mx=1.6); c("slosh", A[16], -17, A[21]); c("squeak", A[17] + 1.35, -9, mx=.6); c("creak", A[19], -17, mx=2.0); c("squeak", A[20] + .7, -13, mx=.5)
c("splash", dive, -6, mx=1.2); c("underwater", dive + .2, -11, up); c("creak", A[24] - .1, -16, mx=1.8); c("clunk", kick1, -5, mx=.6); c("boom", kick1, -12, mx=1.0); c("clunk", kick2, -3, mx=.6); c("boom", kick2, -8, mx=1.6); c("crash", kick2 + .1, -10, mx=1.4)
c("splash", up, -4, mx=1.3); c("storm_sea", up, -13, A[33] + 1.0); c("wind", up, -16, A[33] + .5); c("thunder", up + .1, -14, mx=2.4); c("boom", A[30] + .2, -11, mx=2.5); c("creak", A[30] + .3, -11, mx=2.4); c("thunder", A[30] + 1.4, -17, mx=2.2)
c("engine", A[31] - .1, -20, A[33]); c("crash", A[31] + .5, -14, mx=1.6); c("splash", A[32] + .3, -12, mx=1.0); c("storm_sea", A[33] - .2, -25, END); c("squeak", Q[36][1] + .12, -6, mx=.6)
c("music_tense", 0, -18, A[22] + .4); c("music_warm", A[32] + .2, -16, END)
S.sort(key=lambda q: q["t"]); ess = ["glass", "crash", "water_pour", "storm_sea", "music_tense", "music_warm", "underwater", "splash", "clunk", "boom", "rattle", "door_open"]
json.dump({"sfx": [{"id": i} for i in ess + sorted({s["id"] for s in S} - set(ess))]}, open(sys.argv[1], "w")); json.dump({"end": END, "static": True, "voice_first": [2.0, 1.3], "sfx": S}, open(sys.argv[2], "w"), indent=1); print(len(S), "cues", END)
