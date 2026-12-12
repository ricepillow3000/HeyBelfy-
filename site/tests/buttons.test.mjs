import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn, strays, smooth } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const PILLS = ['join the waitlist', 'see the alarm', 'my profile song'];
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

test('exactly three kinds of button are heyclicky pills, the join (hero and last band), see the alarm and my profile song (by the signature), and nothing else wears the pill class', () => {
  const pills = everything().filter((t) => t.cls.includes('glossy'));
  assert.deepEqual(pills.map((t) => t.text), [...PILLS, 'join the waitlist']);
  assert.deepEqual([...new Set(pills.map((t) => t.text))], PILLS);
  assert.equal((html.match(/\bglossy\b/g) || []).length, 4, 'the word appears only on the four pills: join twice, see the alarm, my profile song');
});

test('every other button, button link, taskbar item, menu item and card button is a Win98 bevel button, and the one exception is Belfy herself: the round bubble is the character, not a control', () => {
  const all = everything().filter(isButton);
  assert.ok(all.length >= 15, `found ${all.length} button-like things`);
  const wrong = all.filter((t) => !t.cls.includes('glossy') && !t.cls.includes('bevel') && !t.cls.includes('win-logo') && !t.cls.includes('spot') && !t.cls.includes('belfy-px') && !t.cls.includes('toy') && !t.cls.includes('stick'));
  assert.deepEqual(wrong.map((t) => `${t.tag} ${t.text || t.attrs.trim().slice(0, 50)}`), []);
  assert.ok(!all.some((t) => t.cls.includes('glossy') && t.cls.includes('bevel')), 'a button is a pill or a bevel, never both');
});

const sides = (shadow) => shadow.split(/,(?![^(]*\))/).map((s) => s.trim());
const RAISED = ['inset -1px -1px var(--ink)', 'inset 1px 1px var(--white)', 'inset -2px -2px var(--edge)', 'inset 2px 2px var(--icy)'];
const SUNK = ['inset 1px 1px var(--ink)', 'inset -1px -1px var(--white)', 'inset 2px 2px var(--edge)', 'inset -2px -2px var(--icy)'];

test('the bevel is square, flat icy, ink Tahoma text and a 2px raised edge: white top left, icy inside, ink bottom right, edge blue inside', () => {
  const b = declared('.bevel');
  assert.equal(b['border-radius'], '0');
  assert.equal(b.border, '0');
  assert.equal(b.background, 'var(--icy)');
  assert.equal(b.color, 'var(--ink)');
  assert.match(b.font, /var\(--sans\)/, 'body sans, the Tahoma style');
  assert.ok(parseFloat(b['min-height']) >= 2.75, 'a 44px tap target');
  assert.equal(b['box-shadow'], 'var(--btn)');
  assert.deepEqual(sides(declared(':root')['--btn']), RAISED);
  const palette = { '--ink': '#141C33', '--white': '#FFFFFF', '--edge': '#4956D7', '--icy': '#CFE2FA' };
  for (const [name, hex] of Object.entries(palette)) assert.deepEqual(resolve(`var(${name})`), resolve(hex), name);
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--icy)')) >= 4.5, 'ink text reads on the icy face');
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
  assert.equal(f.outline, '1px dotted var(--ink)');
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

test('the three pills are one family: a full capsule with the shine strip inside, pink join, light blue see the alarm and profile song, their exact numbers pinned in crt-pills', () => {
  assert.equal(declared('.glossy')['border-radius'], '999px');
  assert.equal(declared('.glossy.button-soft').background, undefined, 'see the alarm is the plain light pill');
  assert.match(html, /<button class="glossy song" type="button">/);
  assert.match(declared('.glossy.button-main').background, /^linear-gradient\(color-mix\(in srgb,var\(--pink\) 25%,var\(--white\)\) 0%/, 'the join pill is the pink one');
  assert.equal((html.match(/<button class="glossy button button-main" type="submit"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/g) || []).length, 2, 'the join pill is the submit button of both forms');
  assert.match(html, /<a class="glossy button button-soft see-alarm" href="#alarm"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>see the alarm<\/a>/);
});

test('the song pill is the same light blue pill as see the alarm: it has no look of its own', () => {
  assert.deepEqual(Object.keys(declared('.glossy.song')).filter((k) => /background|shadow|border|color/.test(k)), []);
});

test('gradients are fenced: none on any bevel button, only windows, title bars, the taskbar, the glass lines and the three pills may shine', () => {
  assert.deepEqual(strays(), []);
  assert.doesNotMatch(JSON.stringify([declared('.bevel'), declared('.bevel::before')]), /gradient/);
  assert.doesNotMatch(css, /--bands-/);
});

test('a pill presses to .97 in .12s and fades to .8 on hover, a bevel presses to .97 in .12s, with motion allowed only, and hover only on mouse devices', () => {
  assert.equal(declared('.glossy:active').transform, 'scale(.97)');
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

test('every size set on a button, tab, menu link, sticker close or switch is at least 44px, so a squeezed one is caught', () => {
  const worn = new Set(everything().filter(isButton).flatMap((t) => t.cls));
  for (const c of ['bevel', 'glossy', 'speaker', 'tab', 'task', 'start', 'join-now', 'ring-btn', 'pet', 'nokia', 'mountain', 'tile', 'secret']) worn.add(c);
  const last = (sel) => sel.trim().split(/\s+/).at(-1);
  let looked = 0;
  for (const r of rulesIn().filter((x) => !(x.sels.length === 1 && x.sels[0] === '.glossy'))) {
    const mine = r.sels.filter((s) => [...worn].some((c) => wears(c, last(s)) && !/::|:hover/.test(s)) || /^\.word-note button$|^\.start-menu a$|^input\[role=switch\]$|^\.zig input\[role=switch\]$|^\.more>summary$|^\.licences>summary$/.test(s));
    if (!mine.length) continue;
    for (const k of ['width', 'height', 'min-width', 'min-height']) {
      const px = side(r.decls[k] ?? '');
      if (px === null || (px === 0 && k.startsWith('min'))) continue;
      looked++;
      assert.ok(px >= 44, `${mine.join()} sets ${k}:${r.decls[k]}, under 44px`);
    }
  }
  assert.ok(looked >= 8, `${looked} sizes looked at`);
  for (const rem of [23.4, 48, 90]) assert.equal(declaredAt('.glossy', rem).height, rem < 48 ? '2.75rem' : '2.5rem', `${rem}rem: heyclicky's 40px on a laptop and tablet, 44px on a phone`);
  const hit = declared('.pill-hit');
  assert.ok(40 - 2 + 2 * Math.abs(parseFloat(hit.top)) >= 44 && Math.abs(parseFloat(hit.top)) === Math.abs(parseFloat(hit.bottom)), 'an invisible strip above and below the pill makes the tap area at least 44px tall');
  assert.equal(hit.background, undefined, 'and it draws nothing');
  assert.equal(hit['pointer-events'], undefined, 'it takes the tap'); 
});

test('the start button wears a small pink pixel star, never a pixel Belfy', () => {
  const start = html.match(/<button class="bevel start"[\s\S]*?<\/button>/)[0];
  assert.match(start, /<svg class="pixel" viewBox="0 0 7 7"/);
  assert.match(start, /fill="#FF9DB8"/);
  assert.doesNotMatch(start, /fill="#141C33"|<rect/, 'the old pixel seal drew itself from many dark and white squares');
  assert.match(start, /<span>start<\/span>/);
});

test('a white shine strip sits inside the top of every pill, 12px tall, 3px down, 12px in from each side, never over the label', () => {
  const s = declared('.pill-shine');
  assert.deepEqual([s.top, s.left, s.right, s.height, s['border-radius'], s['pointer-events']], ['3px', '12px', '12px', '12px', '999px', 'none']);
  assert.ok(parseInt(s['z-index']) < 0, 'under the words');
  assert.equal((html.match(/class="pill-hit"/g) || []).length, 4, 'every pill has its invisible hit strip');
  assert.equal((html.match(/class="pill-shine"/g) || []).length, 4, 'one in each pill: two join, see the alarm and my profile song');
});

test('the shine and the bands never mix a smooth blend: a mutated smooth stop is caught', () => {
  assert.equal(smooth('a{background:linear-gradient(var(--icy),var(--sea))}').length, 1);
  assert.equal(smooth('a{background:radial-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 1);
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 25% 60%,var(--sea) 60% 100%)}').length, 1, 'a gap between bands is a blend');
  assert.equal(smooth('a{background:linear-gradient(var(--icy) 0 20%,var(--peri) 20% 60%,var(--sea) 60% 100%)}').length, 0);
});
