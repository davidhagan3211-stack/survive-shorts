// Generic Stickman Division episode: plays a STICKSCRIPT story (JSON, channel2/stickman/LIBRARY.md) with no per-episode code.
// The story comes from ?story=<path under channel2/history> (render_video.mjs --story), default stickstories/current.json.
import { episode } from '../engine/episode.js';
import { stickEpisode } from '../engine/stickscript.js';
const src = new URLSearchParams(globalThis.location?.search || '').get('story') || 'stickstories/current.json';
const story = await (await fetch('/' + src)).json();
const { build, P } = stickEpisode(story);
export const _P = P;
export const { T, setup, duration, events, draw, overlayAt } = episode({ overlayAt: 99, build });
