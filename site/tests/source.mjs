import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
export const html = read('index.html');
export const css = read('style.css');
export const js = read('app.js');
export const frame = html.replace(/<article class="update">[\s\S]*?<\/article>/g, '');

export const still = css.replace('  .hop,.wobble,.flicker,.squish,.poked{animation:tap-blink .15s}\n', '').replace('@keyframes tap-blink{from{filter:brightness(1.6)}}\n', '');

export const rule = (sel, text = css) => (text.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

export const blocks = (text, head) => {
  const out = [];
  let from = 0;
  for (;;) {
    const at = text.indexOf(head, from);
    if (at < 0) return out;
    const open = text.indexOf('{', at);
    if (open < 0) throw new Error(`blocks: no { after ${text.slice(at, at + 60)}`);
    let depth = 0;
    let end = -1;
    for (let i = open; i < text.length && end < 0; i++) {
      if (text[i] === '{') depth++;
      if (text[i] === '}' && --depth === 0) end = i;
    }
    if (end < 0) throw new Error(`blocks: ${text.slice(at, at + 60)} never closes`);
    out.push(text.slice(open + 1, end));
    from = end + 1;
  }
};
export const outsideMedia = blocks(css, '@media').reduce((rest, b) => rest.replace(b, ''), css);
export const offDesk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').reduce((rest, b) => rest.replace(b, ''), css);
export const motion = css.match(/@media \(prefers-reduced-motion:no-preference\)\{([\s\S]*?)\n\}/)?.[1] ?? '';

export const sections = (text = html.match(/<main[\s\S]*<\/main>/)[0]) => {
  const out = [];
  let depth = 0;
  let from = 0;
  for (const m of text.matchAll(/<(\/?)section\b([^>]*)>/g)) {
    if (!m[1] && depth++ === 0) from = m.index;
    if (m[1] && --depth === 0) {
      const whole = text.slice(from, m.index + m[0].length);
      out.push({ html: whole, cls: (whole.match(/^<section[^>]*class="([^"]*)"/)?.[1] ?? '').split(/\s+/)[0], id: whole.match(/^<section[^>]*\sid="([^"]*)"/)?.[1] });
    }
  }
  return out;
};
