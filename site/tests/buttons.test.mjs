import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion, blocks, offDesk, outsideMedia } from './source.mjs';
import { declared, declaredAt, rulesIn, strays, smooth, gradients } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const clean = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<img[^>]*\salt="([^"]*)"[^>]*>/g, '$1').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();

const everything = () => {
  const found = [];
  for (const m of html.matchAll(/<(button|a|summary)\b([^>]*)>([\s\S]*?)<\/\1>/g)) {
    const cls = (m[2].match(/class="([^"]*)"/)?.[1] ?? '').split(/\s+/);
    found.push({ tag: m[1], attrs: m[2], cls, text: clean(m[3]), at: m.index });
  }
  return found;
};
const region = (head, tail) => {
  const start = html.indexOf(head);
  return [start, html.indexOf(tail, start)];
};
const inNav = (t, name) => {
  const [a, b] = name === 'taskbar' ? region('<nav class="taskbar"', '</nav>') : region('<div class="start-menu"', '</ul>');
  return t.at > a && t.at < b;
};
const isButton = (t) =>
  t.tag === 'button' ||
  t.tag === 'summary' ||
  /role="button"/.test(t.attrs) ||
  t.cls.some((c) => ['button', 'task', 'start'].includes(c)) ||
  (t.cls.includes('tile') && /secret/.test(t.attrs)) ||
  inNav(t, 'start-menu') ||
  (inNav(t, 'taskbar') && !t.cls.includes('download'));

test('John 2026-12-27: these buttons are his drawings, in this order, and nothing else is: the join, ring the alarm, read our notes, a profile song on each note, the join on the ask, the three in the footer, and a play on each update with the last join', () => {
  const drawn = everything().filter((t) => t.cls.includes('drawn'));
  assert.deepEqual(drawn.map((t) => t.text), ['join the waitlist', 'ring the alarm', 'read our notes', 'my profile song', 'my profile song', 'join the waitlist', 'privacy', 'terms', 'licences', 'play', 'play', 'join the waitlist']);
  assert.equal((html.match(/class="[^"]*\bdrawn\b/g) || []).length, drawn.length);
});

test('John 2026-12-23, with the time machine in place of the phone: every other button, button link, taskbar item and card button is one of his drawings or a Win98 bevel button, the flat ones sit only on the white bar, the start menu holds only flat rows with their own picture (2026-12-27, "make it look exactly like that"), and the two exceptions are Belfy herself, whose round bubble is the character, and (2026-12-26) the light and dark switch, which has a knob', () => {
  const all = everything().filter(isButton);
  assert.ok(all.length >= 15, `found ${all.length} button-like things`);
  const rows = all.filter((t) => inNav(t, 'start-menu'));
  assert.deepEqual(rows.map((t) => [t.tag, t.cls.join(' ')]), ['', 'task', 'task', 'task', '', 'task', 'task', 'task'].map((cls) => ['a', cls]));
  for (const t of rows) assert.match(html.slice(t.at), /^<a[^>]*><img src="img\/menu-[\w-]+\.svg" width="24" height="24" alt="" decoding="async"><span>/, t.text);
  const wrong = all.filter((t) => !rows.includes(t) && !t.cls.includes('drawn') && !t.cls.includes('bevel') && !(['start', 'quick'].includes(t.cls[0]) && inNav(t, 'taskbar') && !inNav(t, 'start-menu')) && !t.cls.includes('win-logo') && !t.cls.includes('bar-btn') && !t.cls.includes('belfy-px') && !t.cls.includes('phone') && !t.cls.includes('toy') && !t.cls.includes('stick') && !t.cls.includes('time-machine') && !t.cls.includes('mode-switch') && !(t.cls[0] === 'gif' && /data-(video="gif\/(babyseal|harbor|sandseal|furpup|ribbonpup|spottedpup|hoodedpup|swimseal)|moves="gif\/alarm-moves\.webp)"/.test(t.attrs)));
  assert.deepEqual(wrong.map((t) => `${t.tag} ${t.text || t.attrs.trim().slice(0, 50)}`), []);
  assert.ok(!all.some((t) => t.cls.includes('drawn') && t.cls.includes('bevel')), 'a button is a drawing or a bevel, never both');
});

const sides = (shadow) => shadow.split(/,(?![^(]*\))/).map((s) => s.trim());
const RAISED = ['inset -1px -1px #000000', 'inset 1px 1px #FFFFFF', 'inset -2px -2px #808080', 'inset 2px 2px #DFDFDF'];
const SUNK = ['inset 1px 1px #000000', 'inset -1px -1px #FFFFFF', 'inset 2px 2px #808080', 'inset -2px -2px #DFDFDF'];

test('John 2026-12-27, "I like the gray on that": the bevel is square, flat Win98 gray, with ink words and a 2px raised edge: white top left, light gray inside, black bottom right, dark gray inside', () => {
  const b = declared('.bevel');
  assert.equal(b['border-radius'], '0');
  assert.equal(b.border, '0');
  assert.equal(b.background, 'var(--icy)');
  assert.equal(b.color, 'var(--words)');
  assert.match(b.font, /var\(--sans\)/, 'body sans');
  assert.ok(parseFloat(b['min-height']) >= 2.75, 'a 44px tap target');
  assert.equal(b['box-shadow'], 'var(--btn)');
  assert.deepEqual(sides(declared(':root')['--btn']), RAISED);
  const palette = { '--ink': '#1F2347', '--words': '#1F2347', '--icy': '#C0C0C0' };
  for (const [name, hex] of Object.entries(palette)) assert.deepEqual(resolve(`var(${name})`), resolve(hex), name);
  assert.ok(ratio(resolve(b.color), resolve('var(--icy)')) >= 4.5, 'ink text reads on the gray face');
  for (const bad of ['text-shadow', 'background-image', 'filter', 'backdrop-filter']) assert.equal(b[bad], undefined, bad);
});

test('pressed and switched on bevels are sunk: the bevel flips and the label moves one pixel down and right', () => {
  const sunk = rulesIn().filter((r) => r.decls['box-shadow'] && r.sels.some((s) => s.startsWith('.bevel') && /:active|aria-pressed=true/.test(s)));
  const sels = sunk.flatMap((r) => r.sels);
  for (const need of ['.bevel:active', '.bevel[aria-pressed=true]']) assert.ok(sels.includes(need), need);
  for (const r of sunk) {
    assert.equal(r.decls['box-shadow'], 'var(--btn-in)', r.sels.join());
    assert.deepEqual(sides(declared(':root')['--btn-in']), SUNK);
    assert.match(r.decls.padding, /^2px /, 'the label is nudged 1px down');
    assert.match(r.decls.padding, /calc\(.*\+ 2px\)/, 'and 1px right');
  }
});

test('a focused bevel shows a 1px dotted Win98 ring inside the face, and nothing turns it off', () => {
  const f = declared('.bevel:focus-visible');
  assert.equal(f.outline, '1px dotted var(--words)');
  assert.ok(parseFloat(f['outline-offset']) < 0, 'drawn inside the face');
  assert.doesNotMatch(css, /outline:\s*(none|0)/);
});

test('bevels never get a pill radius, a shine, a drop shadow or a hover glow, so they stay old Windows', () => {
  for (const r of rulesIn()) {
    if (!r.sels.some((s) => /(^|[\s,])\.(bevel|start|quick|task|note-tab|start-menu a)(?![\w-])/.test(s))) continue;
    for (const [k, v] of Object.entries(r.decls)) {
      if (k === 'border-radius') assert.equal(v, '0', r.sels.join());
      if (k === 'box-shadow') for (const s of sides(v.replace(/var\((--[\w-]+)\)/g, (_, name) => declared(':root')[name]))) assert.match(s, /^inset -?\d+px -?\d+px #(?:[0-9A-F]{6}|fff)$/, `${r.sels.join()} has only hard inset bevel shadows`);
    }
  }
  assert.equal(declared('.bevel::before').content, undefined, 'no gloss strip on a bevel');
  assert.doesNotMatch(css, /\.bevel[^{]*:hover\s*\{[^}]*(box-shadow|background)/);
});

const spans = (file) => {
  const svg = readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');
  const [, w, h] = svg.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
  return [...svg.matchAll(/\sd="([^"]+)"/g)].flatMap((m) => m[1].split('M').slice(1)).map((d) => {
    const n = d.match(/-?[\d.]+/g).map(Number);
    const [xs, ys] = [n.filter((_, i) => i % 2 === 0), n.filter((_, i) => i % 2)];
    return { wide: (Math.max(...xs) - Math.min(...xs)) / w, tall: (Math.max(...ys) - Math.min(...ys)) / h, top: Math.min(...ys) / h };
  });
};

test('the hero has one loud button: join the waitlist is the only drawn button in the form, and see the alarm is a quiet underlined link in the colour of the words around it, still a 44px tap', () => {
  const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)?.[0] ?? '';
  assert.equal((form.match(/class="[^"]*\b(drawn|bevel)\b/g) || []).length, 1, 'one loud button in the hero form');
  assert.match(form, /<button class="drawn" type="submit">/);
  assert.match(form, /<a class="see-alarm" href="#alarm"><span class="sr">see the alarm<\/span>/);
  const link = declared('.see-alarm');
  assert.equal(link['min-height'], '2.75rem', 'a 44px tap target');
  assert.equal(link.color, 'inherit', 'the colour of the words around it');
  assert.ok(spans('img/see-alarm.svg').some((s) => s.wide > 0.9 && s.tall < 0.2 && s.top > 0.7), 'it reads as a link: his line runs under all the words');
  for (const prop of ['background', 'box-shadow', 'border', 'border-radius']) assert.equal(link[prop], undefined, `no button chrome: ${prop}`);
});

test('John 2026-12-27, a bigger join button: on a laptop the join in the first window is wider than the one on a phone', () => {
  const laptop = blocks(css, '@media (min-width:80rem) and (min-height:35rem){').join('\n');
  const [wide, phone] = [declared('.hero .join-row .drawn', laptop).width, declaredAt('.join-row .drawn', 23.4).width];
  assert.deepEqual([wide, phone], ['15.5rem', '13rem']);
  assert.ok(parseFloat(wide) > parseFloat(phone));
});

test('the song and play buttons are the plain light drawings: they get no look of their own', () => {
  const look = (sel) => Object.keys(declared(sel)).filter((k) => /background|shadow|border|filter|opacity/.test(k));
  assert.deepEqual(['.drawn.song', '.song', '.play', '.drawn-notes', '.ring-btn'].flatMap(look), []);
  assert.deepEqual(Object.keys(declared('.drawn.song')), ['width'], 'the song really is styled by this rule');
});

test('John 2026-12-23: gradients are fenced: none on any bevel button, only title bars may shine, plus the shade that puts Belfy in her room the hard red slash on a muted sound dish, and the flat black mask that cuts out the notepad scrollbars', () => {
  const bars = '.tile-body::after,.letter::after,.legal .window-body::after,.gallery .note-pages::after,.welcome-page::after';
  assert.deepEqual(strays(), [`${bars} mask`, '.stage::before background', '.tile-ask .tile-body background', '.belfy-px::after background', '.speaker[aria-pressed=false] background']);
  assert.match(declared('.speaker[aria-pressed=false]').background, /^linear-gradient\(to top right,#0000 calc\(50% - 1px\),var\(--mute\) 0 calc\(50% \+ 1px\),#0000 0\) /, 'the slash is a flat 2px line, not a fade');
  assert.deepEqual(gradients(declared('.tile-body::after').mask).map((g) => `${g.fn} ${g.args}`), Array(4).fill('linear-gradient #000 0 0'), 'the mask is one flat colour, not a fade');
  assert.doesNotMatch(JSON.stringify([declared('.bevel'), declared('.bevel::before')]), /gradient/);
  assert.doesNotMatch(css, /--bands-/);
});

test('a bevel presses to .97 in .12s, with motion allowed only', () => {
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel:active'))?.decls.scale, '.97', 'the bevel press uses the separate scale property, so a dragged piece keeps its translate while held');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel:active'))?.decls.transform, undefined, 'a held bevel never replaces its transform');
  const spring = declared(':root')['--spring'];
  assert.match(spring, /^linear\(/, 'a linear() spring curve');
  const peak = Math.max(...[...spring.matchAll(/(\d*\.?\d+)(?= \d+%|[,)])/g)].map((m) => parseFloat(m[1])));
  assert.ok(peak > 1.1 && peak < 1.5, `the spring overshoots to ${peak}`);
  assert.equal(declared('.bevel:active', outsideMedia).scale, undefined, 'no press motion for reduced motion');
});

test('links inside sentences get a 44px tall touch area at every width, not just on phones', () => {
  const pad = declared('p a').padding.split(' ')[0];
  const words = parseFloat(declared('.privacy')['font-size']) * 16;
  const line = Math.round(words * 0.905) + Math.round(words * 0.212);
  assert.ok(parseFloat(pad) * 16 * 2 + line >= 44, `${pad} above and below ${words}px Arial words, which are ${line}px tall, is ${(parseFloat(pad) * 32 + line).toFixed(1)}px`);
  assert.equal(blocks(css, '@media (max-width:40rem)').join('\n').includes('p a,.credits a'), false, 'the rule is not phone only');
});

const side = (v) => (/^-?[\d.]+rem$/.test(v) ? parseFloat(v) * 16 : /^-?[\d.]+px$/.test(v) ? parseFloat(v) : null);

const wears = (c, sel) => new RegExp(String.raw`\.${c}(?![\w-])`).test(sel);

test('the control matcher takes .task and .task:active but never the .taskbar container', () => {
  assert.equal(wears('task', '.task'), true);
  assert.equal(wears('task', '.task:active'), true);
  assert.equal(wears('task', '.taskbar'), false, 'a longer class name is not the control');
});

const spill = (sel) => {
  const inset = declared(`${sel}::after`).inset?.split(' ').map((v) => -parseFloat(v));
  if (!inset) return { width: 0, height: 0 };
  const [t, r = t, b = t, l = r] = inset;
  return { width: r + l, height: t + b };
};

test('every size set on a button, tab, menu link, pop-up close or switch is at least 44px to tap, so a squeezed one is caught; John 2026-12-27, "make the bottom bar exactly like this": on the laptop desk only the thin bar is less, never under 24px, and the start menu rows, which are exactly 36px', () => {
  const worn = new Set(everything().filter(isButton).flatMap((t) => t.cls));
  for (const c of ['google', 'see-alarm', 'wordmark']) worn.add(c);
  for (const c of ['bevel', 'drawn', 'speaker', 'task', 'start', 'quick', 'ring-btn', 'song', 'play', 'time-machine', 'gif', 'toy', 'mode-switch']) assert.ok(worn.has(c), `.${c} is on the page`);
  const thin = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  const last = (sel) => sel.trim().split(/\s+/).at(-1);
  let looked = 0;
  for (const [text, r] of [offDesk, thin].flatMap((t) => rulesIn(t).map((rule) => [t, rule]))) {
    const slim = text === thin && r.sels.every((s) => s === '.start-menu a');
    if (slim) assert.equal(r.decls['min-height'], '2.25rem');
    const least = slim ? 36 : text === thin && r.sels.every((s) => s === '.start' || s === '.quick') ? 24 : 44;
    const mine = r.sels.filter((s) => [...worn].some((c) => wears(c, last(s)) && !/::|:hover/.test(s)) || /^\.start-menu a$|^\.nav-links a$|^\.licences>summary$/.test(s));
    if (!mine.length) continue;
    for (const k of ['width', 'height', 'min-width', 'min-height']) {
      const px = side(r.decls[k] ?? '');
      if (px === null || (px === 0 && k.startsWith('min'))) continue;
      looked++;
      const reach = Math.min(...mine.map((s) => spill(s)[k.replace('min-', '')]));
      assert.ok(px + reach >= least, `${mine.join()} sets ${k}:${r.decls[k]}, under ${least}px to tap`);
    }
  }
  assert.ok(looked >= 8, `${looked} sizes looked at`);
  for (const rem of [23.4, 48, 90]) assert.equal(declaredAt('.bevel', rem)['min-height'], '2.75rem', `${rem}rem: a bevel is 44px tall at every width`);
});

test('John 2026-12-27: every drawn button is at least 44px tall and wide at every width, measured from the size it is given and the shape of the picture', () => {
  const thin = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  const inside = (head, tail) => { const [a, b] = region(head, tail); return (at) => at > a && at < b; };
  const homes = { '.join-row': inside('<div class="join-row">', '</div>'), '.foot-links': inside('<div class="foot-links">', '</footer>'), '.gallery-foot': inside('<div class="gallery-foot">', '</div>') };
  const rems = (v) => parseFloat(v.replace(/^min\(/, '')) * 16;
  const slim = new Set();
  let looked = 0;
  for (const m of html.matchAll(/class="(drawn[^"]*)"[^>]*><img src="img\/([\w-]+)\.svg" width="(\d+)" height="(\d+)"/g)) {
    const cls = m[1].split(' ');
    const home = Object.keys(homes).find((h) => homes[h](m.index));
    const sels = [...cls.map((c) => `.${c}`), ...cls.slice(1).map((c) => `.drawn.${c}`), ...(home ? [`${home} .drawn`] : [])];
    for (const rem of [20, 23.4, 30, 48, 64, 90, 'desk']) {
      const got = Object.assign({}, ...sels.map((s) => declaredAt(s, rem === 'desk' ? 90 : rem)), ...(rem === 'desk' ? sels.map((s) => declared(s, thin)) : []));
      const fixed = home && declaredAt(`${home} .drawn img`, rem === 'desk' ? 90 : rem).height;
      const tall = fixed ? rems(fixed) : (rems(got.width) * m[4]) / m[3];
      const wide = fixed ? (tall * m[3]) / m[4] : rems(got.width);
      assert.ok(tall > 0 && wide > 0, `${m[2]} at ${rem}: ${got.width}`);
      looked++;
      if (tall < 44 || wide < 44) slim.add(`${home ?? ''} ${m[2]} is ${tall.toFixed(1)}px tall and ${wide.toFixed(1)}px wide`.trim());
    }
  }
  assert.equal(looked, 12 * 7);
  assert.deepEqual([...slim], []);
});

test('the start button is just his little flag and the word, the home button on the small pages is the same button, and no star or seal sits on it at any width', () => {
  const flag = '<img src="img/bar-start.svg" width="16" height="16" alt="" decoding="async">';
  assert.equal(html.match(/<button class="start"[^>]*>([\s\S]*?)<\/button>/)[1], `${flag}Start`);
  for (const page of ['privacy.html', 'terms.html', 'confirm.html']) assert.equal(readFileSync(new URL(`../${page}`, import.meta.url), 'utf8').match(/<a class="start" href="\/">([\s\S]*?)<\/a>/)[1], `${flag}Home`, page);
  for (const r of rulesIn().filter((x) => x.sels.some((s) => wears('start', s)))) assert.doesNotMatch(`${r.decls.background ?? ''}${r.decls.content ?? ''}`, /url\(/, r.sels.join());
});

test('the shine and the bands never mix a smooth blend: a mutated smooth stop is caught', () => {
  assert.equal(smooth('a{background:linear-gradient(var(--icy),var(--sea))}').length, 1);
  assert.equal(smooth('a{background:radial-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 1);
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 25% 60%,var(--sea) 60% 100%)}').length, 1, 'a gap between bands is a blend');
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 0);
});
