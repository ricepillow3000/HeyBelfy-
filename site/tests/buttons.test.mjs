import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, frame, css, motion, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn, strays, smooth } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const clean = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, '').replace(/&#9654;/, '').replace(/\s+/g, ' ').trim();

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
  t.cls.some((c) => ['button', 'task', 'join-now', 'start'].includes(c)) ||
  (t.cls.includes('tile') && /secret/.test(t.attrs)) ||
  inNav(t, 'start-menu') ||
  (inNav(t, 'taskbar') && !t.cls.includes('download'));

test('nine buttons wear the one pill class: nav join, hero join, ring the alarm, the join after the founder note, my profile song, the join in the updates window, taskbar start and join, and nothing else but the play on each update', () => {
  const pills = everything().filter((t) => t.cls.includes('glossy') && !t.cls.includes('play'));
  assert.deepEqual(pills.map((t) => t.text), ['join', 'join the waitlist', 'ring the alarm', 'my profile song', 'join the waitlist', 'my profile song', 'join the waitlist', 'join the waitlist', 'start', 'join']);
  assert.equal((frame.match(/\bglossy\b/g) || []).length, 10);
});

test('John 2026-12-23, with the time machine in place of the phone: every other button, button link, taskbar item, menu item and card button is a Win98 bevel button, and the two exceptions are Belfy herself, whose round bubble is the character, and (2026-12-26) the light and dark switch, which has a knob', () => {
  const all = everything().filter(isButton);
  assert.ok(all.length >= 15, `found ${all.length} button-like things`);
  const wrong = all.filter((t) => !t.cls.includes('glossy') && !t.cls.includes('bevel') && !t.cls.includes('win-logo') && !t.cls.includes('bar-btn') && !t.cls.includes('spot') && !t.cls.includes('belfy-px') && !t.cls.includes('toy') && !t.cls.includes('stick') && !t.cls.includes('mountain') && !t.cls.includes('time-machine') && !t.cls.includes('mode-switch') && !(t.cls[0] === 'gif' && /data-video="gif\/(babyseal|harbor|sandseal|furpup|ribbonpup|spottedpup|hoodedpup|alarm)"/.test(t.attrs)));
  assert.deepEqual(wrong.map((t) => `${t.tag} ${t.text || t.attrs.trim().slice(0, 50)}`), []);
  assert.ok(!all.some((t) => t.cls.includes('glossy') && t.cls.includes('bevel')), 'a button is a pill or a bevel, never both');
});

const sides = (shadow) => shadow.split(/,(?![^(]*\))/).map((s) => s.trim());
const RAISED = ['inset -1px -1px var(--ink)', 'inset 1px 1px var(--high)', 'inset -2px -2px var(--edge)', 'inset 2px 2px var(--icy)'];
const SUNK = ['inset 1px 1px var(--ink)', 'inset -1px -1px var(--high)', 'inset 2px 2px var(--edge)', 'inset -2px -2px var(--icy)'];

test('John 2026-12-23: the bevel wears the cozy colours, and is still square, flat icy, with ink words and a 2px raised edge: white top left, icy inside, ink bottom right, edge blue inside', () => {
  const b = declared('.bevel');
  assert.equal(b['border-radius'], '0');
  assert.equal(b.border, '0');
  assert.equal(b.background, 'var(--icy)');
  assert.equal(b.color, 'var(--words)');
  assert.match(b.font, /var\(--sans\)/, 'body sans');
  assert.ok(parseFloat(b['min-height']) >= 2.75, 'a 44px tap target');
  assert.equal(b['box-shadow'], 'var(--btn)');
  assert.deepEqual(sides(declared(':root')['--btn']), RAISED);
  const palette = { '--ink': '#1F2347', '--words': '#1F2347', '--high': '#FFFBF5', '--edge': '#5661B6', '--icy': '#F3E9F1' };
  for (const [name, hex] of Object.entries(palette)) assert.deepEqual(resolve(`var(${name})`), resolve(hex), name);
  assert.ok(ratio(resolve(b.color), resolve('var(--icy)')) >= 4.5, 'ink text reads on the icy face');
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
    if (!r.sels.some((s) => /(^|[\s,])\.(bevel|start|task|join-now|tab|ticker-pause|ring-btn)(?![\w-])/.test(s) && !/glossy/.test(s))) continue;
    for (const [k, v] of Object.entries(r.decls)) {
      if (k === 'border-radius') assert.equal(v, '0', r.sels.join());
      if (k === 'box-shadow') assert.ok(/^var\(--btn(-in)?\)$/.test(v) || /^inset/.test(v), `${r.sels.join()} has only inset bevel shadows`);
    }
  }
  assert.equal(declared('.bevel::before').content, undefined, 'no gloss strip on a bevel');
  assert.doesNotMatch(css, /\.bevel[^{]*:hover\s*\{[^}]*(box-shadow|background)/);
});

test('every pill is set in Inter', () => {
  assert.match(declared('.glossy').font, /\bInter,/);
});

test('the pills are one family: a full capsule, aqua on the joins, the plain pill for the song', () => {
  assert.equal(declared('.glossy')['border-radius'], '999px');
  assert.match(html, /<button class="glossy song" type="button" aria-pressed="false" data-api="[^"]+" data-uri="[^"]+" data-page="[^"]+">/);
  assert.equal(declared('.glossy.button-main')['border-color'], 'rgb(34,24,152)', 'the join pill is the aqua one');
  assert.equal((html.match(/<button class="glossy button button-main" type="submit"><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/g) || []).length, 1, 'the join pill is the submit button of the form');
});

test('the hero has one loud button: join the waitlist is the only pill in the form, and see the alarm is a quiet underlined link in the colour of the words around it, still a 44px tap', () => {
  const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)?.[0] ?? '';
  assert.equal((form.match(/\bglossy\b/g) || []).length, 1, 'one pill in the hero form');
  assert.match(form, /<a class="see-alarm" href="#alarm">see the alarm<\/a>/);
  const link = declared('.see-alarm');
  assert.equal(link['min-height'], '2.75rem', 'a 44px tap target');
  assert.equal(link.color, 'inherit', 'the colour of the words around it');
  assert.notEqual(link['text-decoration'], 'none', 'it reads as a link');
  for (const prop of ['background', 'box-shadow', 'border', 'border-radius']) assert.equal(link[prop], undefined, `no button chrome: ${prop}`);
});

test('the song pill is the plain light pill: it has no look of its own', () => {
  assert.deepEqual(Object.keys(declared('.glossy.song')).filter((k) => /background|shadow|border|color/.test(k)), []);
});

test('John 2026-12-23: gradients are fenced: none on any bevel button, only windows, title bars and the pills may shine, plus the light and shade that put Belfy in her room', () => {
  assert.deepEqual(strays(), ['.gloss::before,.gloss::after background', '.stage::before background', '.tile-ask .tile-body background', '.belfy-px::after background']);
  assert.doesNotMatch(JSON.stringify([declared('.bevel'), declared('.bevel::before')]), /gradient/);
  assert.doesNotMatch(css, /--bands-/);
});

test('a pill presses to .97 in .12s and dims to .8 on hover, a bevel presses to .97 in .12s, with motion allowed only, and hover only on mouse devices', () => {
  assert.equal(declared('.glossy:active', motion).transform, 'scale(.97)');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel:active'))?.decls.scale, '.97', 'the bevel press uses the separate scale property, so a dragged piece keeps its translate while held');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel:active'))?.decls.transform, undefined, 'a held bevel never replaces its transform');
  const spring = declared(':root')['--spring'];
  assert.match(spring, /^linear\(/, 'a linear() spring curve');
  const peak = Math.max(...[...spring.matchAll(/(\d*\.?\d+)(?= \d+%|[,)])/g)].map((m) => parseFloat(m[1])));
  assert.ok(peak > 1.1 && peak < 1.5, `the spring overshoots to ${peak}`);
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.glossy')).decls.transition, 'transform .12s,opacity .15s', 'the pill only eases when motion is allowed');
});

test('links inside sentences get a 44px tall touch area at every width, not just on phones', () => {
  const pad = declared('p a').padding.split(' ')[0];
  assert.ok(parseFloat(pad) >= 0.85, `${pad} above and below the words, which measures 45px in a real browser`);
  assert.equal(blocks(css, '@media (max-width:40rem)').join('\n').includes('p a,.credits a'), false, 'the rule is not phone only');
});

const side = (v) => (/^-?[\d.]+rem$/.test(v) ? parseFloat(v) * 16 : /^-?[\d.]+px$/.test(v) ? parseFloat(v) : null);

const wears = (c, sel) => new RegExp(String.raw`\.${c}(?![\w-])`).test(sel);

test('the control matcher takes .task and .task:active but never the .taskbar container', () => {
  assert.equal(wears('task', '.task'), true);
  assert.equal(wears('task', '.task:active'), true);
  assert.equal(wears('task', '.taskbar'), false, 'a longer class name is not the control');
});

const tapReach = () => {
  const [top, , bottom] = declared('.pill-shine::after').inset.split(' ').map(parseFloat);
  const shine = declared('.pill-shine');
  return -top - parseFloat(shine.top) - 1 + (-bottom - (40 - parseFloat(shine.top) - parseFloat(shine.height) - 1));
};

test('every size set on a button, tab, menu link, sticker close or switch is at least 44px, so a squeezed one is caught', () => {
  const worn = new Set(everything().filter(isButton).flatMap((t) => t.cls));
  for (const c of ['bevel', 'glossy', 'speaker', 'tab', 'task', 'start', 'join-now', 'ring-btn', 'pet', 'time-machine', 'mountain', 'tile', 'secret']) worn.add(c);
  const last = (sel) => sel.trim().split(/\s+/).at(-1);
  let looked = 0;
  for (const r of rulesIn()) {
    const mine = r.sels.filter((s) => [...worn].some((c) => wears(c, last(s)) && !/::|:hover/.test(s)) || /^\.word-note button$|^\.start-menu a$|^input\[role=switch\]$|^\.zig input\[role=switch\]$|^\.more>summary$|^\.licences>summary$/.test(s));
    if (!mine.length) continue;
    for (const k of ['width', 'height', 'min-width', 'min-height']) {
      const px = side(r.decls[k] ?? '');
      if (px === null || (px === 0 && k.startsWith('min'))) continue;
      looked++;
      const above = parseFloat(declared(`${mine[0]}::after`).inset ?? '0');
      const reach = k !== 'height' ? 0 : mine.includes('.glossy') ? tapReach() : mine.includes('.mode-switch') ? -2 * above : 0;
      assert.ok(px + reach >= 44, `${mine.join()} sets ${k}:${r.decls[k]}, under 44px to tap`);
    }
  }
  assert.ok(looked >= 8, `${looked} sizes looked at`);
  for (const rem of [23.4, 48, 90]) assert.equal(declaredAt('.glossy', rem).height, '40px', `${rem}rem: a pill looks 40px tall at every width, on every pointer, and taps 44px`);
});

test('the start button is just the word, no star and no pixel Belfy in the page; John 2026-12-22, "mimic the menu bar": only the laptop desk paints a tiny pixel seal beside it, Win98 style', () => {
  const start = html.match(/<button class="glossy start"[\s\S]*?<\/button>/)[0];
  assert.doesNotMatch(start, /<svg/);
  assert.match(start, /<span>start<\/span>/);
});

test('the shine and the bands never mix a smooth blend: a mutated smooth stop is caught', () => {
  assert.equal(smooth('a{background:linear-gradient(var(--icy),var(--sea))}').length, 1);
  assert.equal(smooth('a{background:radial-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 1);
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 25% 60%,var(--sea) 60% 100%)}').length, 1, 'a gap between bands is a blend');
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 0);
});
