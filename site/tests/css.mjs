import { css, motion, html, js } from './source.mjs';

const split = (list) => list.split(/,(?![^(]*\))/).map((x) => x.trim()).filter(Boolean);

export const rulesIn = (text = css) => [...text.matchAll(/(?<=^|[};{])\s*([^{}@;][^{}]*)\{([^{}]*)\}/g)]
  .map((m) => ({ sels: split(m[1]), decls: Object.fromEntries(m[2].split(/;(?![^(]*\))/).map((d) => d.split(/:(.*)/s)).filter((d) => d[1] !== undefined).map(([k, v]) => [k.trim(), v.trim()])) }));

export const declared = (sel, text = css) => Object.assign({}, ...rulesIn(text).filter((r) => r.sels.includes(sel)).map((r) => r.decls));

const ms = (t) => (t.endsWith('ms') ? parseFloat(t) : parseFloat(t) * 1000);
export const anim = (sel, text = motion) => {
  const d = declared(sel, text);
  const tokens = (d.animation ?? '').split(/,(?![^(]*\))/)[0].match(/[\w.-]+(\([^)]*\))?/g) ?? [];
  const times = tokens.filter((t) => /^[\d.]+m?s$/.test(t)).map(ms);
  return {
    name: d['animation-name'] ?? tokens.find((t) => !/^[\d.]+m?s$/.test(t) && !/^(infinite|linear|ease|ease-in|ease-out|ease-in-out|backwards|forwards|both|none|steps\(.*\)|cubic-bezier\(.*\))$/.test(t)),
    ms: times[0],
    delay: times[1] ?? ms(d['animation-delay'] ?? '0s'),
    steps: tokens.find((t) => t.startsWith('steps('))?.replace(/\s/g, ''),
    infinite: tokens.includes('infinite'),
    fill: tokens.find((t) => ['backwards', 'forwards', 'both'].includes(t)),
  };
};

export const keyframes = (name, text = css) => {
  const at = text.indexOf(`@keyframes ${name}{`);
  if (at < 0) return [];
  let depth = 0;
  let end = at;
  for (let i = text.indexOf('{', at); i < text.length; i++) {
    if (text[i] === '{') depth++;
    if (text[i] === '}' && --depth === 0) { end = i; break; }
  }
  const body = text.slice(text.indexOf('{', at) + 1, end);
  return rulesIn(body).map((r) => ({ at: r.sels.map((s) => (s === 'from' ? 0 : s === 'to' ? 100 : parseFloat(s))), decls: r.decls }));
};

const parts = (text) => {
  const out = [];
  let depth = 0;
  let from = 0;
  for (let i = 0; i < text.length; i++) {
    if (text[i] === '(') depth++;
    if (text[i] === ')') depth--;
    if (text[i] === ',' && depth === 0) { out.push(text.slice(from, i).trim()); from = i + 1; }
  }
  out.push(text.slice(from).trim());
  return out;
};

export const gradients = (text = css) => {
  const found = [];
  for (const m of text.matchAll(/([\w-]*gradient)\(/g)) {
    let depth = 0;
    let end = m.index + m[0].length - 1;
    for (let i = end; i < text.length; i++) {
      if (text[i] === '(') depth++;
      if (text[i] === ')' && --depth === 0) { end = i; break; }
    }
    found.push({ fn: m[1], args: text.slice(m.index + m[0].length, end), at: m.index });
  }
  return found;
};

const bands = ({ args }) => parts(args).map((s) => {
  const m = s.match(/^(.*\S)\s+(-?[\d.]+%?)\s+(-?[\d.]+%?)$/);
  return m ? { color: m[1], from: m[2], to: m[3] } : null;
});

const isHard = (g) => {
  if (g.fn !== 'linear-gradient') return false;
  const b = bands(g);
  if (b.length < 3 || b.length > 5 || b.includes(null)) return false;
  const pct = (v) => (v === '0' ? '0%' : v);
  if (pct(b[0].from) !== '0%' || b.at(-1).to !== '100%') return false;
  return b.every((x, i) => parseFloat(x.to) > parseFloat(x.from) && (i === 0 || pct(x.from) === b[i - 1].to) && (i === 0 || x.color !== b[i - 1].color));
};

export const smooth = (text = css) => gradients(text).filter((g) => !isHard(g));

const topLevel = (text) => {
  const items = [];
  let depth = 0;
  let from = 0;
  let open = 0;
  for (let i = 0; i < text.length; i++) {
    if (text[i] === '{' && depth++ === 0) open = i;
    if (text[i] === '}' && --depth === 0) {
      items.push({ head: text.slice(from, open).trim(), body: text.slice(open + 1, i) });
      from = i + 1;
    }
  }
  return items;
};

const fits = (head, rem) => {
  const query = head.replace(/^@media\s*/, '');
  if (/prefers-|hover|orientation|pointer|height/.test(query)) return false;
  const min = query.match(/min-width:\s*([\d.]+)rem/);
  const max = query.match(/max-width:\s*([\d.]+)rem/);
  return (!min || rem >= parseFloat(min[1])) && (!max || rem <= parseFloat(max[1]));
};

export const declaredAt = (sel, rem, text = css) => {
  const out = {};
  for (const item of topLevel(text)) {
    const body = item.head.startsWith('@media') ? (fits(item.head, rem) ? item.body : '') : item.head.startsWith('@') ? '' : `${item.head}{${item.body}}`;
    for (const r of rulesIn(body)) if (r.sels.includes(sel)) Object.assign(out, r.decls);
  }
  return out;
};

export const GLASS = ['.window', '.window-bar', '.inactive>.window-bar', '.taskbar'];
export const SCAN = [];
export const PILL = ['.glossy', '.glossy.button-main', '.glossy.nav-join', '.glossy.join-now', '.pill-shine'];
export const noPills = (text = css) => text.replace(/(^|})\s*(?:\.glossy[^{}]*|\.google|\.pill-shine)\{[^}]*}/gm, '$1');
export const gradientRules = (text = css) => rulesIn(text).flatMap((r) => Object.entries(r.decls).filter(([, v]) => /gradient\(/.test(v)).map(([prop, value]) => ({ sels: r.sels, prop, value })));
export const strays = (text = css) => {
  const own = gradientRules(text);
  const hidden = gradients(text).length - own.reduce((n, g) => n + gradients(g.value).length, 0);
  return [...own.filter((g) => !g.sels.every((s) => GLASS.includes(s) || SCAN.includes(s) || PILL.includes(s))).map((g) => `${g.sels.join()} ${g.prop}`), ...(hidden ? [`${hidden} gradient(s) outside a plain rule`] : [])];
};

const GRADIENT = /gradient\(|<(linear|radial)Gradient|<meshgradient/i;
const unpack = (text) => [text, ...[...text.matchAll(/url\("data:image\/svg\+xml,(.*?)"\)/g)].map((m) => { try { return decodeURIComponent(m[1]); } catch { return m[1]; } })];
export const looseGradients = (htmlText = html, cssText = css, jsText = js) => {
  const found = [];
  for (const m of htmlText.matchAll(/\sstyle="([^"]*)"/g)) if (GRADIENT.test(m[1])) found.push(`style attribute: ${m[1].slice(0, 50)}`);
  for (const m of htmlText.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)) if (/gradient\(/.test(m[1])) found.push('a style element in the page');
  const page = htmlText.replace(/<span class="logo-body">[\s\S]*?<\/span>/, '');
  if (/<(linear|radial)Gradient|<meshgradient/i.test(page)) found.push('html: a drawn gradient outside Belfy');
  for (const [where, text] of [['css', cssText], ['html', htmlText], ['js', jsText]]) {
    for (const part of unpack(text).slice(where === 'js' ? 0 : 1)) if (GRADIENT.test(part)) found.push(`${where}: a picture or script holds a gradient`);
  }
  if (/gradient\(/.test(jsText)) found.push('js: a gradient string');
  return found;
};
