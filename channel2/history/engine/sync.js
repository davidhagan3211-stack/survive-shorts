// Audio-first choreography: picture events are placed ON the narration's word times (and the same time registers
// the sound), so a hit, a cut and its SFX can never drift apart. Words come from the voice's words.json
// ({ w, s, e, end, comma }). Index: engine/CAPABILITIES.md. Additions only.
import { clamp } from './kit.js';

// hit(api, word, sfx, after): the time of `word` (after `after` s), with its SFX registered at the same instant.
//   const slam = hit(api, 'slammed', 'bang');  ...  impactFrame(c, t, slam, x, y)
export function hit(api, word, sfx, after = 0, gain = 1) { const at = api.T(word, after); if (sfx) api.sfx(at, sfx, gain); return at; }
// anticipation lead: the wind-up starts `lead` s BEFORE the word, the contact lands on it (animators' rule: the
// eye needs ~3-6 frames of wind-up; the sound sits on the contact, never on the wind-up)
export const lead = (at, lead = 0.2) => [at - lead, at];
// pulse 0..1 that jumps on each time in `times` and decays (scale pops, flashes, light flickers on beats)
export function accent(t, times, dur = 0.3) { let v = 0; for (const s of times) if (t >= s && t < s + dur) v = Math.max(v, 1 - (t - s) / dur); return v; }
// music beat grid (bpm) for cut rhythm or background bobbing: beats between a and b
export const beats = (bpm, a, b, offset = 0) => { const out = [], d = 60 / bpm; for (let x = a + ((offset - a) % d + d) % d; x < b; x += d) out.push(+x.toFixed(3)); return out; };
// the word being spoken at t (or null): drive lip-sync (rig.speak), highlighted props or a pointing hand
export const wordAt = (words, t) => words.find(x => t >= x.s && t <= (x.e ?? x.s + 0.3)) || null;
// stressed words: written with ! or ?, ALL CAPS, or followed by a sentence end; their times are natural hit points
export const stresses = words => words.filter(x => /[!?]/.test(x.w) || (x.w.length > 2 && x.w === x.w.toUpperCase() && /[A-Z]/.test(x.w)) || x.end).map(x => x.s);
// pauses in the voice >= min s: where a held breath, a silent beat or a reveal fits (rule 19 "a held breath")
export function pauses(words, min = 0.35) { const out = []; for (let i = 1; i < words.length; i++) { const e = words[i - 1].e ?? words[i - 1].s + 0.3; if (words[i].s - e >= min) out.push([e, words[i].s]); } return out; }
// stagger: item i of n starts gap s after the previous (cascades: crowds turning, dominoes, flags popping up)
export const stagger = (t, at, i, gap = 0.08, dur = 0.4) => clamp((t - at - i * gap) / dur);
// cut list from word cues: [['word', shotFn, opts], ...] -> consecutive shots that start exactly on the words
export function cutsOn(api, list, end) { const at = list.map(([w, , , after]) => api.T(w, after || 0));
  list.forEach(([, f, o], i) => api.shot(i ? at[i] : 0, i + 1 < list.length ? at[i + 1] : end, f, o || {})); return at; }
// hit-stop (PixelFX's acting principle, MIT, adapted): the picture freezes for `stop` s on each contact, then
// continues; plug into a shot as  { time: lt => hitStop(lt, [slam - shotStart], 0.12) }  (sound keeps running).
export function hitStop(lt, hits, stop = 0.12) { let x = lt; for (const h of hits) if (lt > h) x -= Math.min(lt - h, stop); return x; }
// the struck one rocks back and recovers (angle for lean or a prop's rotation): use after a hit-stop
export const rockBack = (t, at, amp = 0.35, dir = 1) => t < at ? 0 : -dir * amp * Math.exp(-(t - at) * 5) * Math.cos((t - at) * 9);
