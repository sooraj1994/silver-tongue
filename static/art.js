// All pixel art is painted in code onto small canvases: items, customers and the shop.
export const W = 384, H = 216, COUNTER = 146;
export const SHELF = { x: 14, y: 44, cols: 4, cell: 25, row: 30 };

export function tone(hex, k) {           // k > 0 lighter, k < 0 darker
  const n = parseInt(hex.slice(1), 16), t = k > 0 ? 255 : 0, a = Math.abs(k);
  const f = s => { const v = (n >> s) & 255; return Math.round(v + (t - v) * a); };
  return '#' + ((f(16) << 16) | (f(8) << 8) | f(0)).toString(16).padStart(6, '0');
}
export function rng(seed) {
  return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export class Pix {
  constructor(w, h) {
    this.c = document.createElement('canvas'); this.c.width = w; this.c.height = h; this.w = w; this.h = h;
    this.g = this.c.getContext('2d', { willReadFrequently: true });
  }
  r(x, y, w, h, c) { this.g.fillStyle = c; this.g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); return this; }
  e(cx, cy, rx, ry, c) {                 // ellipse, one scanline at a time so edges stay crisp
    for (let y = Math.ceil(-ry); y <= ry; y++) {
      const x = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y * y) / (ry * ry + .01))));
      if (x > 0) this.r(cx - x, cy + y, x * 2, 1, c);
    }
    return this;
  }
  l(x0, y0, x1, y1, c, t = 1) {
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1);
    for (let i = 0; i <= n; i++) this.r(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, t, t, c);
    return this;
  }
  trap(cx, y, w0, w1, h, c) {            // a trapezoid widening from w0 to w1
    for (let i = 0; i < h; i++) { const w = w0 + (w1 - w0) * i / h; this.r(cx - w / 2, y + i, w, 1, c); }
    return this;
  }
  outline(c = '#1a1018') {
    const d = this.g.getImageData(0, 0, this.w, this.h).data, on = (x, y) => x >= 0 && y >= 0 && x < this.w && y < this.h && d[(y * this.w + x) * 4 + 3] > 0;
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++)
      if (!on(x, y) && (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1))) this.r(x, y, 1, 1, c);
    return this;
  }
}

// ---- items, 18x18 ----------------------------------------------------------
const GOLD = '#f2c14e', WOOD = '#8a5a34', STEEL = '#c3ccd8';
const ICON = {
  sword(p, c) { p.l(6, 11, 14, 3, c, 2).l(7, 11, 14, 4, tone(c, .5)).l(4, 9, 8, 13, GOLD, 2).l(3, 14, 5, 12, WOOD, 2); },
  dagger(p, c) { p.l(8, 9, 13, 4, c, 2).l(9, 9, 13, 5, tone(c, .5)).l(6, 8, 9, 11, GOLD, 2).l(4, 13, 6, 11, WOOD, 2); },
  axe(p, c) { p.l(4, 14, 12, 4, WOOD, 2).e(11, 5, 4, 4, c).r(12, 2, 3, 4, tone(c, .4)).r(7, 3, 2, 3, tone(c, -.3)); },
  bow(p, c) { p.l(5, 2, 11, 5, c, 2).l(11, 5, 13, 9, c, 2).l(13, 9, 11, 13, c, 2).l(11, 13, 5, 15, c, 2).l(5, 3, 5, 15, '#e8e0cc').r(11, 8, 3, 3, tone(c, -.4)); },
  shield(p, c) { p.r(3, 2, 12, 7, STEEL).trap(9, 9, 12, 2, 7, STEEL).r(5, 4, 8, 5, c).trap(9, 9, 8, 1, 5, c).r(8, 4, 2, 9, GOLD).r(5, 7, 8, 1, GOLD); },
  helm(p, c) { p.e(9, 8, 6, 6, c).r(3, 8, 12, 6, c).r(4, 4, 2, 5, tone(c, .45)).r(5, 9, 8, 2, '#231a24').r(8, 9, 2, 5, tone(c, -.25)); },
  armour(p, c) { p.r(4, 3, 10, 12, c).r(1, 3, 4, 5, tone(c, -.2)).r(13, 3, 4, 5, tone(c, -.2)).r(7, 2, 4, 3, '#231a24').r(5, 6, 2, 6, tone(c, .4)).r(4, 11, 10, 1, tone(c, -.4)).r(8, 11, 2, 2, GOLD); },
  boots(p, c) { for (const x of [2, 9]) p.r(x + 1, 3, 4, 10, c).r(x + 1, 11, 6, 3, c).r(x + 1, 3, 4, 2, tone(c, .35)).r(x + 1, 14, 6, 1, tone(c, -.5)); },
  potion(p, c) { p.r(7, 1, 4, 2, '#a87545').r(7, 3, 4, 4, '#dfeaf0').e(9, 11, 5, 5, '#dfeaf0').e(9, 12, 4, 4, c).r(6, 10, 2, 2, tone(c, .6)); },
  scroll(p, c) { p.r(3, 3, 12, 11, '#efe0b8').r(2, 2, 14, 2, '#cdb27a').r(2, 13, 14, 2, '#cdb27a').r(5, 6, 8, 1, c).r(5, 8, 6, 1, c).r(5, 10, 7, 1, c); },
  book(p, c) { p.r(3, 2, 12, 14, c).r(3, 2, 2, 14, tone(c, -.4)).r(6, 13, 9, 2, '#efe6cf').r(7, 5, 5, 5, GOLD).r(8, 6, 3, 3, tone(c, .4)); },
  ring(p, c) { p.e(9, 11, 5, 5, GOLD); p.g.clearRect(6, 9, 6, 5); p.r(7, 2, 4, 5, c).r(7, 2, 2, 2, tone(c, .6)); },
  amulet(p, c) { p.l(3, 1, 8, 9, GOLD).l(14, 1, 9, 9, GOLD).e(9, 11, 4, 4, GOLD).e(9, 11, 3, 3, c).r(7, 9, 2, 2, tone(c, .6)); },
  gem(p, c) { p.trap(9, 3, 8, 14, 4, tone(c, .3)).trap(9, 7, 14, 1, 8, c).r(6, 4, 3, 3, tone(c, .7)).l(6, 7, 9, 14, tone(c, -.3)); },
  staff(p, c) { p.l(4, 15, 11, 6, WOOD, 2).e(12, 4, 3, 3, c).r(11, 3, 2, 2, '#ffffff').r(8, 6, 2, 2, GOLD); },
  bread(p, c) { p.e(9, 10, 7, 5, c).e(9, 8, 6, 3, tone(c, .3)).l(5, 8, 7, 6, tone(c, -.4)).l(9, 8, 11, 6, tone(c, -.4)); },
  cheese(p, c) { p.trap(9, 5, 2, 14, 5, tone(c, .3)).r(2, 10, 14, 5, c).r(5, 11, 2, 2, tone(c, -.3)).r(10, 12, 3, 2, tone(c, -.3)); },
  mug(p, c) { p.r(4, 5, 8, 11, c).r(3, 3, 10, 3, '#fff6e0').r(12, 7, 3, 1, tone(c, -.3)).r(14, 7, 1, 6, tone(c, -.3)).r(12, 12, 3, 1, tone(c, -.3)).r(4, 8, 8, 1, STEEL).r(4, 13, 8, 1, STEEL); },
  lantern(p, c) { p.r(7, 1, 4, 1, STEEL).r(5, 3, 8, 2, '#5b6270').r(5, 5, 8, 8, c).r(8, 7, 2, 4, '#fff8d8').r(5, 5, 1, 8, '#5b6270').r(12, 5, 1, 8, '#5b6270').r(4, 13, 10, 2, '#5b6270'); },
  rope(p, c) { p.e(9, 9, 7, 6, c).e(9, 9, 5, 4, tone(c, -.3)).e(9, 9, 4, 3, c); p.g.clearRect(7, 8, 4, 2); p.l(12, 14, 15, 16, c, 2); },
  herb(p, c) { p.l(9, 16, 9, 7, '#3d7a45', 1).l(9, 12, 4, 6, c, 2).l(9, 12, 13, 6, c, 2).l(8, 9, 8, 2, tone(c, .3), 2).r(6, 12, 6, 2, '#c94f4f').r(3, 4, 2, 2, '#e8f0ff').r(13, 4, 2, 2, '#e8f0ff'); },
  goblet(p, c) { p.r(4, 2, 10, 6, c).trap(9, 8, 8, 2, 3, c).r(8, 10, 2, 4, c).r(5, 14, 8, 2, c).r(5, 3, 2, 4, tone(c, .6)).r(8, 4, 2, 2, '#c93a5a'); },
  pelt(p, c) { p.e(9, 9, 6, 6, c).l(2, 3, 5, 6, c, 2).l(14, 3, 11, 6, c, 2).l(3, 15, 6, 12, c, 2).l(14, 15, 11, 12, c, 2).r(7, 6, 4, 6, tone(c, .3)).r(8, 14, 2, 3, tone(c, -.3)); },
  crown(p, c) { p.r(3, 10, 12, 5, c).l(3, 4, 3, 10, c, 2).l(8, 3, 8, 10, c, 2).l(13, 4, 13, 10, c, 2).trap(9, 8, 6, 12, 3, c).r(5, 12, 2, 2, '#e02d4f').r(8, 12, 2, 2, '#4a7de0').r(11, 12, 2, 2, '#e02d4f').r(3, 10, 12, 1, tone(c, .5)); },
};
const icons = new Map();
export function icon(kind, colour) {
  const k = kind + colour;
  if (!icons.has(k)) { const p = new Pix(18, 18); (ICON[kind] || ICON.scroll)(p, colour); icons.set(k, p.outline().c); }
  return icons.get(k);
}

// ---- customers ---------------------------------------------------------------
const CLOTH = { peasant: ['#8c6b43', '#6f7d4a', '#7a5a48'], towns: ['#4f7a8c', '#a3563f', '#5d7d4a', '#8c5a86'], merchant: ['#8a3b6b', '#2f7a6d', '#a8642a'],
  rogue: ['#3f4a45', '#54404a', '#3d4560'], fighter: ['#8a3f35', '#3a5a86', '#4c6b43'], mage: ['#4a3b8c', '#2d5f86', '#7a2f5c'],
  soldier: ['#2f5597'], captain: ['#a12e35'], noble: ['#6d2f86', '#1f6b5c', '#a23a5c'], highnoble: ['#7a1230', '#1f2f7a', '#4a1b6b'] };

// state: { talk: 0..1 mouth, blink, mood }
export function person(c, state) {
  const p = new Pix(96, 124), r = rng(c.seed), pick = a => a[Math.floor(r() * a.length)];
  const cloth = pick(CLOTH[c.look]), trim = pick([GOLD, '#e8e0cc', '#c94f4f', '#7ab0c9']), f = c.gender === 'f', roll = r(), roll2 = r();
  const small = c.race === 'dwarf' || c.race === 'halfling', big = c.race === 'orc';
  const X = 48, top = c.race === 'halfling' ? 40 : small ? 34 : big ? 18 : 22, wide = (big ? 52 : c.race === 'dwarf' ? 50 : f ? 38 : 44);
  const hy = top + 14, sy = top + 32, skin = c.skin, dark = tone(skin, -.22), hair = c.hair, L = c.look, metal = L === 'captain' ? '#d5dce6' : '#9aa5b3';

  // behind the body
  if (L === 'mage') { p.r(80, top - 4, 3, 124, WOOD).e(81, top - 6, 5, 5, '#7ad0ff').r(79, top - 9, 2, 2, '#ffffff'); }
  if (L === 'fighter') { p.l(20, top + 12, 34, sy + 14, WOOD, 3).l(16, top + 16, 26, top + 10, GOLD, 3); }
  if (L === 'captain' || L === 'highnoble') p.trap(X, sy + 1, wide - 4, wide + 22, 124 - sy, L === 'captain' ? '#7d1f28' : tone(cloth, -.35));
  const hood = L === 'rogue' && roll < .65;
  if (f && !hood) { p.e(X, hy + 3, 15, 17, tone(hair, -.2)).r(X - 14, hy + 4, 28, roll > .5 ? 28 : 16, tone(hair, -.2)); }

  // torso and arms
  p.trap(X, sy, wide - 14, wide, 7, cloth).r(X - wide / 2, sy + 7, wide, 124, cloth);
  p.r(X - wide / 2, sy + 9, 8, 124, tone(cloth, -.18)).r(X + wide / 2 - 8, sy + 9, 8, 124, tone(cloth, -.3));
  p.r(X - wide / 2 + 8, sy + 12, 1, 90, tone(cloth, -.45)).r(X + wide / 2 - 9, sy + 12, 1, 90, tone(cloth, -.45));
  p.r(X - 5, sy - 6, 10, 9, dark).trap(X, sy, 14, 4, 6, skin);

  if (L === 'peasant') p.r(X - 11, sy + 8, 3, 90, '#5a4030').r(X + 8, sy + 8, 3, 90, '#5a4030').r(X - 11, sy + 32, 22, 60, '#6b5038');
  if (L === 'towns') p.r(X - 13, sy + 4, 7, 90, tone(cloth, -.4)).r(X + 6, sy + 4, 7, 90, tone(cloth, -.4)).r(X - 1, sy + 14, 2, 2, trim).r(X - 1, sy + 22, 2, 2, trim).r(X - 1, sy + 30, 2, 2, trim);
  if (L === 'merchant') { p.r(X - 3, sy + 6, 6, 90, trim).l(X - 16, sy + 6, X + 10, sy + 44, '#5a3a22', 3).e(X + 13, sy + 40, 6, 6, '#a8743a').r(X + 11, sy + 34, 5, 2, GOLD); }
  if (L === 'rogue') { p.l(X - 16, sy + 5, X + 14, sy + 40, '#2a2028', 4).r(X - 3, sy + 18, 5, 5, STEEL).r(X - 14, sy + 34, 28, 4, '#2a2028'); for (let i = 0; i < 3; i++) p.r(X - 11 + i * 9, sy + 12 + i * 10, 2, 5, STEEL); }
  if (L === 'fighter' || L === 'captain') {
    p.trap(X, sy + 4, 26, 28, 28, metal).r(X - 11, sy + 8, 4, 18, tone(metal, .45)).r(X, sy + 6, 1, 26, tone(metal, -.4)).r(X - 14, sy + 32, 28, 3, tone(metal, -.4));
    p.e(X - wide / 2 + 3, sy + 9, 8, 7, metal).e(X + wide / 2 - 3, sy + 9, 8, 7, tone(metal, -.15)).r(X - wide / 2 - 2, sy + 5, 5, 2, tone(metal, .5));
    if (L === 'captain') p.r(X - 14, sy + 4, 28, 2, GOLD).e(X - 7, sy + 15, 3, 3, GOLD).r(X - 8, sy + 18, 3, 5, '#c93a4a');
  }
  if (L === 'mage') { p.r(X - 4, sy + 5, 8, 90, tone(cloth, -.35)); for (const [a, b] of [[-14, 16], [11, 12], [-11, 34], [13, 30], [9, 44]]) p.r(X + a, sy + b, 2, 2, GOLD); p.r(X - 13, sy + 38, 26, 3, trim); }
  if (L === 'soldier') { p.r(X - 13, sy + 2, 26, 8, metal); for (let i = 0; i < 6; i++) p.r(X - 12 + i * 4, sy + 4 + (i % 2) * 2, 2, 1, tone(metal, -.4)); p.r(X - 11, sy + 10, 22, 90, tone(cloth, .1)).r(X - 2, sy + 15, 4, 16, GOLD).r(X - 6, sy + 19, 12, 4, GOLD).e(X - wide / 2 + 4, sy + 9, 6, 6, metal).e(X + wide / 2 - 4, sy + 9, 6, 6, metal); }
  if (L === 'noble') { p.e(X, sy + 6, 11, 6, '#f5f0e6'); for (let i = -9; i < 10; i += 4) p.r(X + i, sy + 6, 1, 5, '#cfc6b8'); p.r(X - 1, sy + 12, 2, 80, GOLD).e(X, sy + 22, 4, 4, GOLD).r(X - 1, sy + 21, 3, 3, '#e02d4f').r(X - wide / 2, sy + 9, wide, 1, GOLD); }
  if (L === 'highnoble') { p.e(X, sy + 8, wide / 2 - 1, 8, '#f7f2ea'); for (const [a, b] of [[-14, 7], [-8, 12], [-2, 9], [5, 12], [12, 8]]) p.r(X + a, sy + b, 2, 3, '#2a2028'); p.e(X, sy + 22, 6, 5, GOLD).e(X, sy + 22, 3, 3, '#4a7de0').r(X - 1, sy + 28, 2, 80, GOLD); }

  // head
  const rx = big ? 14 : 12;
  if (c.race === 'elf') { p.l(X - 12, hy + 2, X - 19, hy - 5, skin, 3).l(X + 10, hy + 2, X + 17, hy - 5, dark, 3); }
  else { p.r(X - rx - 2, hy, 4, 6, skin).r(X + rx - 2, hy, 4, 6, dark); }
  p.e(X, hy, rx, 14, skin).r(X + rx - 4, hy - 4, 3, 12, dark).r(X - 7, hy + 12, 14, 2, dark);
  if (c.race === 'halfling' || c.race === 'dwarf') p.r(X - 9, hy + 4, 4, 2, tone('#e06a5a', .15)).r(X + 5, hy + 4, 4, 2, tone('#e06a5a', .15));

  // hair and beard
  const beard = !f && (c.race === 'dwarf' || roll2 < .35);
  if (!hood) { p.e(X, hy - 9, rx, 6, hair).r(X - rx, hy - 9, 3, 9, hair).r(X + rx - 3, hy - 9, 3, 9, tone(hair, -.25)).r(X - 6, hy - 13, 6, 2, tone(hair, .3)); if (f) p.r(X - rx - 1, hy - 6, 4, 18, hair).r(X + rx - 3, hy - 6, 4, 18, tone(hair, -.2)); }
  if (beard) { const len = c.race === 'dwarf' ? 22 : 7; p.r(X - rx + 1, hy + 4, 3, 7, hair).r(X + rx - 4, hy + 4, 3, 7, tone(hair, -.2)).trap(X, hy + 8, 20, len > 10 ? 8 : 12, len, hair).r(X - 6, hy + 6, 12, 3, hair); if (len > 10) p.r(X - 3, hy + 22, 6, 3, GOLD).r(X - 4, hy + 12, 1, 9, tone(hair, -.3)).r(X + 3, hy + 12, 1, 9, tone(hair, -.3)); }

  // face
  const brow = tone(hair, -.35), m = state.mood;
  for (const s of [-1, 1]) {
    const ex = X + s * 5 - 1;
    if (state.blink) p.r(ex - 1, hy + 1, 4, 1, tone(skin, -.5));
    else p.r(ex - 1, hy - 1, 4, 4, '#fbf7ef').r(ex + (s < 0 ? 1 : 0), hy - 1, 2, 4, big ? '#7a1f1f' : ['#2d4a6b', '#3f5a2f', '#4a3020'][Math.floor(roll * 3)]).r(ex - 1, hy - 2, 4, 1, tone(skin, -.6));
    const inner = m < 0 ? 2 : 0, outer = m > 1 ? -1 : 0;
    p.r(ex - 1 + (s < 0 ? 2 : 0), hy - 5 + inner, 2, 2, brow).r(ex - 1 + (s < 0 ? 0 : 2), hy - 5 + outer, 2, 2, brow);
  }
  p.r(X - 1, hy + 2, 3, 4, dark).r(X - 1, hy + 2, 1, 3, tone(skin, .15));
  const my = hy + 9, lip = f ? '#b0404a' : tone(skin, -.5);
  if (state.talk > .55) p.r(X - 3, my - 1, 6, 4, '#4a1a20').r(X - 2, my - 1, 4, 1, '#ffffff');
  else if (state.talk > .18) p.r(X - 3, my, 6, 2, '#4a1a20');
  else { p.r(X - 3, my, 6, 1, lip); if (m > 1) p.r(X - 4, my - 1, 1, 1, lip).r(X + 3, my - 1, 1, 1, lip); if (m < 0) p.r(X - 4, my + 1, 1, 1, lip).r(X + 3, my + 1, 1, 1, lip); }
  if (big) p.r(X - 5, my - 2, 2, 3, '#f5efdc').r(X + 3, my - 2, 2, 3, '#f5efdc');

  // headgear
  if (hood) p.e(X, hy - 8, 16, 11, tone(cloth, -.2)).r(X - 16, hy - 8, 5, 26, tone(cloth, -.2)).r(X + 11, hy - 8, 5, 26, tone(cloth, -.35)).r(X - 10, hy - 6, 20, 3, tone(cloth, -.5));
  if (L === 'peasant' && roll < .7) p.e(X, hy - 9, 22, 3, '#d9b764').e(X, hy - 13, 11, 6, '#e6c878').r(X - 11, hy - 11, 22, 2, '#a3563f');
  if (L === 'towns' && roll < .4) p.e(X, hy - 11, 14, 6, tone(cloth, -.35)).r(X - 14, hy - 8, 28, 2, tone(cloth, -.55));
  if (L === 'merchant') p.e(X, hy - 11, 16, 7, tone(cloth, .15)).r(X - 15, hy - 9, 30, 3, trim).l(X + 9, hy - 14, X + 19, hy - 24, '#e8e0cc', 3).e(X - 1, hy - 12, 2, 2, '#e02d4f');
  if (L === 'mage') { p.e(X, hy - 8, 23, 3, tone(cloth, -.2)); for (let i = 0; i < 24; i++) p.r(X - 13 + i * .5 + (i > 14 ? i - 14 : 0) * .6, hy - 9 - i, 26 - i * 1.05, 1, cloth); p.r(X - 13, hy - 12, 26, 3, GOLD); }
  if (L === 'soldier') p.e(X, hy - 9, 14, 8, metal).e(X, hy - 6, 19, 2, tone(metal, -.2)).r(X - 8, hy - 15, 3, 7, tone(metal, .5)).r(X - 1, hy - 18, 2, 4, tone(metal, -.3));
  if (L === 'captain') { p.e(X, hy - 9, 14, 9, metal).r(X - 14, hy - 9, 4, 15, metal).r(X + 10, hy - 9, 4, 15, tone(metal, -.2)).r(X - 14, hy - 8, 28, 2, GOLD).r(X - 8, hy - 15, 3, 6, tone(metal, .5)); for (let i = 0; i < 13; i++) p.r(X - 3 + i, hy - 22 + i * i * .12, 5, 7, i % 2 ? '#d8404a' : '#b02832'); }
  if (L === 'noble' && roll < .6) p.e(X, hy - 11, 18, 4, tone(cloth, -.3)).e(X, hy - 14, 12, 5, cloth).r(X - 12, hy - 12, 24, 2, GOLD).l(X + 8, hy - 14, X + 24, hy - 20, '#fbf7ef', 3);
  if (L === 'highnoble') { p.r(X - 11, hy - 14, 22, 5, GOLD); for (const a of [-11, -4, 3, 9]) p.r(X + a, hy - 19, 2, 5, GOLD).r(X + a, hy - 20, 2, 2, '#fff2c0'); p.r(X - 7, hy - 13, 2, 2, '#e02d4f').r(X - 1, hy - 13, 2, 2, '#4a7de0').r(X + 5, hy - 13, 2, 2, '#e02d4f'); }
  return p.outline().c;
}

// ---- the shop -----------------------------------------------------------------
export function backdrop() {
  const p = new Pix(W, H), r = rng(7);
  p.r(0, 0, W, H, '#4a3340');
  for (let y = 0; y < 150; y += 10) for (let x = -(y / 10 % 2) * 11; x < W; x += 22) {     // stone wall
    const k = (r() - .5) * .12; p.r(x, y, 21, 9, tone('#5e4450', k)).r(x, y, 21, 1, tone('#5e4450', k + .1));
  }
  p.r(0, 0, W, 9, '#3a2320').r(0, 9, W, 2, '#24151a');                                        // beams
  for (const x of [4, 126, 284]) p.r(x, 0, 7, 150, '#4e3026').r(x, 0, 2, 150, '#6b4433').r(x + 6, 0, 1, 150, '#2a1819');
  // shelves
  const S = SHELF; p.r(S.x - 3, S.y - 8, S.cols * S.cell + 6, S.row * 3 + 10, '#2e1c1f');
  for (let i = 0; i < 3; i++) { const y = S.y + i * S.row + 20; p.r(S.x - 4, y, S.cols * S.cell + 8, 4, '#8a5a34').r(S.x - 4, y, S.cols * S.cell + 8, 1, '#b57f4c').r(S.x - 4, y + 4, S.cols * S.cell + 8, 2, '#1c1014'); }
  p.r(S.x - 6, S.y - 11, S.cols * S.cell + 12, 4, '#8a5a34').r(S.x - 6, S.y - 11, S.cols * S.cell + 12, 1, '#b57f4c');
  // door
  p.r(232, 36, 50, 114, '#24151a').r(235, 39, 44, 111, '#7a4a2c');
  for (let x = 235; x < 279; x += 11) p.r(x, 39, 1, 111, '#4e2d1e');
  p.r(235, 56, 44, 4, '#3c3a44').r(235, 118, 44, 4, '#3c3a44').e(272, 94, 2, 2, GOLD).e(257, 78, 9, 9, '#3c2418');
  // sign
  p.r(292, 18, 1, 8, '#24151a').r(372, 18, 1, 8, '#24151a');
  // window frame (the sky is painted live)
  p.r(140, 28, 44, 46, '#6b4433').r(140, 28, 44, 1, '#8f6248').r(136, 74, 52, 4, '#8a5a34').r(136, 74, 52, 1, '#b57f4c');
  return p.c;
}
export function counter() {
  const p = new Pix(W, H);
  p.r(0, COUNTER, W, 9, '#a8703f').r(0, COUNTER, W, 1, '#d9a066').r(0, COUNTER + 9, W, 2, '#3a2018').r(0, COUNTER + 11, W, 80, '#6b4128');
  for (let x = 6; x < W; x += 47) p.r(x, COUNTER + 14, 41, 60, '#7d4d30').r(x, COUNTER + 14, 41, 1, '#945f3d').r(x, COUNTER + 14, 1, 60, '#945f3d');
  const r = rng(3); for (let i = 0; i < 40; i++) p.r(r() * W, COUNTER + 2 + r() * 6, 5 + r() * 14, 1, '#96613a');
  // scales
  p.r(300, 142, 16, 4, '#8f7434').r(307, 122, 2, 20, GOLD).r(294, 122, 28, 2, GOLD).l(294, 124, 291, 134, '#d8c890').l(294, 124, 298, 134, '#d8c890').l(320, 124, 317, 134, '#d8c890').l(320, 124, 324, 134, '#d8c890').r(289, 134, 11, 2, GOLD).r(315, 134, 11, 2, GOLD);
  return p.c;
}

const SKY = [['#7fc3e8', '#cfeaf2'], ['#6db4ea', '#bfe3f5'], ['#6aa9e0', '#f0e2b8'], ['#e08a5a', '#f5c987'], ['#5a4a86', '#d9785a'], ['#141a3c', '#2a2f5c']];
export function windowView(g, hour, t) {     // hour: 0 morning .. 5 night
  const [a, b] = SKY[Math.min(5, Math.floor(hour))];
  for (let i = 0; i < 4; i++) { g.fillStyle = i < 2 ? a : b; g.globalAlpha = i % 2 ? .75 : 1; g.fillRect(143, 31 + i * 10, 38, 10); }
  g.globalAlpha = 1;
  if (hour >= 5) { g.fillStyle = '#f5f0d0'; for (const [x, y] of [[148, 36], [160, 42], [172, 35], [166, 50]]) g.fillRect(x, y, 1, 1); g.fillRect(170, 40, 5, 5); }
  else { g.fillStyle = '#ffffff'; const x = 143 + (t / 900) % 50 - 12; g.save(); g.beginPath(); g.rect(143, 31, 38, 40); g.clip(); g.fillRect(x, 40, 12, 3); g.fillRect(x + 3, 38, 6, 2); g.restore(); }
  const k = hour >= 4 ? '#2a2440' : '#4a6b5a';
  g.fillStyle = k; g.fillRect(143, 62, 38, 9); g.fillRect(148, 54, 8, 8); g.fillRect(150, 51, 4, 3); g.fillRect(164, 48, 6, 14); g.fillRect(166, 44, 2, 4); g.fillRect(174, 57, 7, 6);
  g.fillStyle = '#ffd98a'; if (hour >= 3) { g.fillRect(150, 57, 2, 2); g.fillRect(166, 52, 2, 3); g.fillRect(177, 60, 2, 2); }
  g.fillStyle = '#6b4433'; g.fillRect(161, 31, 2, 40); g.fillRect(143, 50, 38, 2);
}
