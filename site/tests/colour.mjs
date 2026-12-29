import { declared } from './css.mjs';

export const logo = { '120c9e': 'indigo', '23207a': 'deep', '6086f2': 'sea', '4956d7': 'edge', '87a0ff': 'peri', e9e7f3: 'icy', ff9db8: 'pink', '141c33': 'ink', ffffff: 'white', c3c8e4: 'idle', '475078': 'idle-ink', '3a46c4': 'link' };
export const art = ['cfe2fa'];

const root = declared(':root');
export const palette = (mode) => (mode === 'dark' ? { ...root, ...declared(':root[data-mode=dark]') } : root);
const hex = (h) => [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));

export const resolve = (value, vars = root) => {
  const v = value.trim();
  const h = v.match(/^#([0-9a-f]{6})$/i);
  if (h) return hex(h[1]);
  const ref = v.match(/^var\(--([\w-]+)\)$/);
  if (ref) return resolve(vars[`--${ref[1]}`], vars);
  if (v.startsWith('color-mix(')) {
    const [, a, pa, b] = v.match(/^color-mix\(in srgb,(.+?) (\d+)%,(.+)\)$/);
    const [x, y] = [resolve(a, vars), resolve(b, vars)];
    return x.map((c, i) => c * (pa / 100) + y[i] * (1 - pa / 100));
  }
  throw new Error(`cannot resolve ${v}`);
};

export const flat = (value, vars = root) => value.replace(/var\((--[\w-]+)\)/g, (whole, name) => (name in vars ? flat(vars[name], vars) : whole));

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
export const rootVars = () => Object.entries(root).filter(([k]) => k.startsWith('--') && !/^--(bevel|btn|start|sans|serif|mono|hand|pixel|lcd|s\d+|wrap|measure|section|lead|toy-band|nav|bar|track|grip|lift|spring|boot)/.test(k));

export const faces = (value, vars = root) => {
  const g = value.trim().match(/^(?:linear|radial)-gradient\((.*)\)$/);
  if (!g) return [resolve(value, vars)];
  return [...g[1].matchAll(/color-mix\(in srgb,var\(--[\w-]+\) \d+%,var\(--[\w-]+\)\)|var\(--[\w-]+\)|#[0-9a-fA-F]{6}/g)].map((m) => resolve(m[0], vars));
};
