import { declared } from './css.mjs';

export const logo = { '120c9e': 'indigo', '23207a': 'deep', '6086f2': 'sea', '4956d7': 'edge', '87a0ff': 'peri', cfe2fa: 'icy', ff9db8: 'pink', '141c33': 'ink', ffffff: 'white', e8dc9e: 'wall' };

const root = declared(':root');
const hex = (h) => [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));

export const resolve = (value) => {
  const v = value.trim();
  const h = v.match(/^#([0-9a-f]{6})$/i);
  if (h) return hex(h[1]);
  const ref = v.match(/^var\(--([\w-]+)\)$/);
  if (ref) return resolve(root[`--${ref[1]}`]);
  if (v.startsWith('color-mix(')) {
    const [, a, pa, b] = v.match(/^color-mix\(in srgb,(.+?) (\d+)%,(.+)\)$/);
    const [x, y] = [resolve(a), resolve(b)];
    return x.map((c, i) => c * (pa / 100) + y[i] * (1 - pa / 100));
  }
  throw new Error(`cannot resolve ${v}`);
};

const lin = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export const lum = (rgb) => rgb.reduce((s, c, i) => s + lin(c) * [0.2126, 0.7152, 0.0722][i], 0);
export const ratio = (a, b) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
export const grey = (rgb) => {
  const [r, g, b] = rgb.map((c) => c / 255);
  const [hi, lo] = [Math.max(r, g, b), Math.min(r, g, b)];
  const l = (hi + lo) / 2;
  const s = hi === lo ? 0 : (hi - lo) / (1 - Math.abs(2 * l - 1));
  return l > 0.15 && l < 0.92 && s < 0.25;
};
export const rootVars = () => Object.entries(root).filter(([k]) => k.startsWith('--') && !/^--(bevel|btn|sans|serif|mono|hand|pixel|lcd|s\d+|wrap|measure|section|lead|toy-band|nav|bar|lift|spring|boot)/.test(k));

export const faces = (value) => {
  const painted = value.trim().match(/^(var\(--\w+\)) url\(/);
  if (painted) return [resolve(painted[1])];
  const g = value.trim().match(/^(?:linear|radial)-gradient\((.*)\)$/);
  if (!g) return [resolve(value)];
  return [...g[1].matchAll(/color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)|#[0-9a-fA-F]{6}/g)].map((m) => resolve(m[0]));
};
