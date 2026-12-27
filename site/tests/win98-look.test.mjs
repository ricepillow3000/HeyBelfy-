import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { declared, rulesIn } from './css.mjs';
import { palette, ratio, resolve } from './colour.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('John 2026-12-23: no rounded corners anywhere except the founder photos, the round edge of the big Belfy button, and the soft shadows on the floor', () => {
  const round = rulesIn().filter((r) => Object.entries(r.decls).some(([k, v]) => /^border-.*radius$/.test(k) && v !== '0')).flatMap((r) => r.sels);
  assert.deepEqual(round.sort(), ['.belfy-px::after', '.founder-photo', '.stage::before', '.win-logo'], 'set every other border-radius to 0');
  assert.equal(css.match(/border-[\w-]*radius:\s*(?!0[;}])/g).length, round.length, 'and none hides outside a plain rule');
});

const COZY = { sea: '7F8FE0', peri: 'A9B4EE', edge: '41498A', deep: '34387F', indigo: '120C9E', link: '3C4697', ink: '1F2347', pink: 'FFA9BF', white: 'FFFBF5', desk: 'B4BFF5' };
const WIN98 = { icy: 'C0C0C0', glow: '000080', 'glow-to': '1084D0', shade: '808080', light: 'DFDFDF', black: '000000' };
const BAR = { type: '000000', etch: 'FFFFFF', 'bar-face': 'FFFFFF', 'bar-line': 'DFDFDF', 'bar-soft': '5A5A5A', 'bar-grip': 'D0D0D0', mute: 'C2413B' };
const BAR_LINES = '--start:inset -1px -1px #C0C0C0,inset 1px 1px #F0F0F0;';
const OWN = { '.google': ['1F1F1F'], '.clock::before': ['DDE2FC'], '.start-menu>span': ['FFF', '00207C'], '.start-menu a:hover': ['FFF', '000080'], '.start-menu a:focus-visible': ['FFF', '000080'], '.desk-icon:is(:focus,.picked) span,.desk-icons .toy:is(:focus,.picked) span': ['FFFFFF', '000080', 'FFF'] };
const commas = (hex) => [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16)).join();

test('John 2026-12-27: only the cozy colors he picked, the gray and blue of a Win98 window, plain white and the pixel art; his alarm clock, his white bottom bar, his start menu, the Google button and a picked desk icon name their few extra colors one by one', () => {
  const cozy = [...Object.values(COZY), ...Object.values(WIN98), 'FFFFFF'];
  const pixels = ['141C33', 'DDE2FC'];
  const hexIn = (text) => [...text.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-z])/gi)].map((m) => m[1].toUpperCase());
  const page = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="(?:toy |px-seal")[\s\S]*?<\/svg>/g, '');
  const peak = page.match(/<symbol id="peak"[\s\S]*?<\/symbol>/)[0];
  const night = css.match(/^:root\[data-mode=dark\]\{[^}]*\}/m)[0];
  let styles = css.replace(night, '');
  for (const line of [BAR_LINES, ...Object.entries(BAR).map(([name, hex]) => `--${name}:#${hex};`)]) {
    assert.ok(styles.includes(line), `${line} is the light bar as he picked it`);
    styles = styles.replace(line, '');
  }
  for (const [sel, own] of Object.entries(OWN)) {
    const body = rule(sel);
    assert.ok(body, `${sel} is still there`);
    assert.deepEqual([...new Set(hexIn(body))].filter((h) => !own.includes(h)), [], `${sel}: only its own named colors`);
    styles = styles.replace(`${sel}{${body}}`, '');
  }
  for (const [file, text, brand] of [['style.css', styles, cozy], ['index.html', page.replace(' data-dark="#3D4677"', '').replace(peak, peak.replace(/#5661B6/g, '')), [...cozy, ...pixels]]]) {
    assert.deepEqual([...new Set(hexIn(text))].filter((h) => !brand.includes(h)), [], `${file}: use only the cozy colors`);
  }
  const shade = ['20,28,51', '20,13,34'];
  const rgbs = [...styles.matchAll(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
  assert.deepEqual([...new Set(rgbs)].filter((r) => ![...cozy.map(commas), ...shade].includes(r)), [], 'a see-through color is a cozy color, or the dark behind a pop-up and under Belfy');
  assert.doesNotMatch(page, /rgba?\(/, 'the page itself mixes no colors of its own');
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) {
    assert.match(mix, /^color-mix\(in srgb,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|high)\) \d+%,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|white|high)\)\)$/, `${mix}: only mix cozy colors`);
  }
  const inUrls = [...css.replace(night, '').matchAll(/%23([0-9a-f]{6})/gi)].map((m) => m[1].toUpperCase());
  assert.deepEqual([...new Set(inUrls)].filter((h) => !cozy.includes(h)), [], 'data url colors come from the same list');
});

test('John 2026-12-27: the palette is his cozy blues, dusty pink and warm white, with gray Win98 windows and their navy to blue bar, each one exactly as he picked it', () => {
  const root = rule(':root');
  const { icy, glow, 'glow-to': glowTo } = WIN98;
  for (const [name, hex] of Object.entries({ ...COZY, icy, glow, 'glow-to': glowTo })) assert.match(root, new RegExp(`--${name}:#${hex};`), name);
});

test('John 2026-12-27: title bars are the Win98 navy to blue with the name on the left and the three buttons on the right', () => {
  assert.match(rule('.window-bar'), /background:\s*linear-gradient\(90deg,var\(--glow\),var\(--glow-to\)\)/, 'title bars fade from navy on the left to the lighter blue, like a Win98 Notepad');
  const bars = [...html.matchAll(/<div class="window-bar"[^>]*>[\s\S]*?<\/div>/g)];
  assert.ok(bars.length >= 12, `${bars.length} title bars`);
  for (const [bar] of bars) {
    assert.ok(bar.indexOf('window-name') < bar.search(/<(?:i|button)[ >]/), 'put the window name first, then the buttons');
  }
});

test('a taskbar with a start button, a start menu that jumps to the windows and a clock that waits empty; the small pages wear the same bar with a home button and the same three little pictures, and no sound or clock because no script runs them', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)?.[0] ?? '';
  assert.ok(bar, 'add <nav class="taskbar">');
  assert.match(bar, /<button class="start" type="button" aria-expanded="false" aria-controls="start-menu">/, 'add a start button');
  const jumps = [...(bar.match(/<div class="start-menu" id="start-menu"[\s\S]*?<\/div>/)?.[0] ?? '').matchAll(/href="#([\w-]+)"/g)].map((m) => m[1]);
  assert.ok(jumps.length >= 4, 'the start menu jumps to the windows');
  for (const id of jumps) assert.ok(html.includes(`id="${id}"`), `#${id} is on the page`);
  assert.match(bar, /class="tray-clock"/, 'add a clock in the corner');
  assert.match(bar, /<time class="tray-clock"><\/time>/, 'the clock waits empty for the real time, no ticking timer');
  const pieces = [...bar.matchAll(/^  (<i class="grip"[^\n]*|<a class="quick"[^\n]*)$/gm)].map((m) => m[1]).slice(0, 4);
  assert.deepEqual(pieces.map((p) => p.match(/bar-\w+|grip/)[0]), ['grip', 'bar-globe', 'bar-mail', 'bar-notes']);
  const small = pieces.map((p) => p.replace('href="#top" aria-label="back to the top" title="back to the top"', 'href="/" aria-label="back home" title="back home"').replace('href="#notes"', 'href="/#notes"'));
  const home = '<a class="start" href="/"><img src="img/bar-start.svg" width="16" height="16" alt="" decoding="async">Home</a>';
  for (const f of ['privacy.html', 'terms.html', 'confirm.html']) assert.deepEqual(read(f).match(/<nav class="taskbar" aria-label="Taskbar">\n([\s\S]*?)\n<\/nav>/)[1].split('\n').map((line) => line.trim()), [home, ...small], f);
});

test('boxes look pressed in, buttons sink when you press them, and John 2026-12-27, "make it look exactly like that": start stays pushed in two pixels deep while its menu is open', () => {
  assert.match(css, /(^|})\s*input\s*\{[^}]*box-shadow:\s*var\(--bevel-in\)/, 'text boxes look sunken');
  assert.match(rule('.drawn:active'), /scale:\s*\.97/, 'a pressed drawing shrinks a little too');
  assert.match(rule('.bevel:active,.bevel[aria-pressed=true]'), /box-shadow:\s*var\(--btn-in\)/, 'a pressed bevel is sunk');
  assert.equal(rule('.start[aria-expanded=true]'), 'box-shadow:inset 2px 2px var(--low),inset -2px -2px var(--etch)', 'start stays sunk while its menu is open: gray on the top and left, white on the bottom and right');
  assert.match(rule('.quick:active img'), /translate:\s*1px 1px/, 'a pressed little icon moves in');
});

test('keyboard focus is a dotted ink ring in the light windows, and white on the dark footer', () => {
  for (const sel of ['.bevel', '.drawn', '.google', '.start', '.start,.quick']) assert.doesNotMatch(rule(sel) || 'outline', /outline/, `${sel} never turns its focus ring off`);
  assert.match(css, /:focus-visible\{outline:2px dotted var\(--words\);outline-offset:2px\}/);
  assert.match(css, /\.foot a:focus-visible,\.foot summary:focus-visible\{outline-color:var\(--white\)\}/, 'a white ring on the dark footer links and its licences drawer');
});

test('the join drawing in the dark ask window has a ring you can see, 3 to 1 on its navy, in light and dark', () => {
  assert.match(html, /<div class="tile tile-ask reveal">[\s\S]*?<a class="drawn" href="#email">/);
  assert.match(declared('.tile-ask .tile-body').background, /^linear-gradient\(rgb\(52 56 127\/\.76\)/, 'the ask is navy behind the button');
  const own = rulesIn().find((r) => r.sels.some((s) => /^\.tile-ask (?:a|\.drawn|a\.drawn):focus-visible$/.test(s)))?.decls ?? {};
  const ring = (own['outline-color'] ?? own.outline ?? declared(':focus-visible').outline).match(/var\(--[\w-]+\)/)[0];
  const low = [];
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    const got = ratio(resolve(ring, vars), resolve('#34387F'));
    if (got < 3) low.push(`${mode}: the ring ${ring} on the navy is ${got.toFixed(2)}`);
  }
  assert.deepEqual(low, []);
});

test('stickers leave the title bar buttons clear', () => {
  for (const [s] of html.matchAll(/<span class="stick[^"]*" style="[^"]*"/g)) {
    const right = s.match(/right:(-?[\d.]+)rem/)?.[1];
    const top = s.match(/top:(-?[\d.]+)rem/)?.[1];
    if (top !== undefined) assert.ok(Number(right) >= 4, `${s}: a top sticker sits right:4rem or more, off the _ box x buttons`);
  }
});

test('the retro texture is a pixel dither of two colours at each step, not a dot tile: the body itself carries no picture', () => {
  assert.doesNotMatch(rule('body'), /background-image/, 'the dither lives in body::before, fixed to the screen');
  assert.doesNotMatch(rule('body'), /image-rendering/, 'image-rendering on body passes down to every photo and clipping and makes them jagged');
});

test('nothing on the desk casts a shadow: windows, clippings, seals and toys keep their bevels and nothing else', () => {
  for (const sel of ['.window', '.mountain', '.time-machine', '.prop', '.cat']) {
    const exact = new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'gm');
    const bodies = [...css.matchAll(exact)].map((m) => m[2]);
    assert.ok(bodies.length > 0, `${sel} should still have a rule`);
    for (const body of bodies) {
      assert.doesNotMatch(body, /drop-shadow/, `${sel} has a drop-shadow filter: ${body}`);
      const shadows = (body.match(/box-shadow:([^;}]*)/) || [])[1] || '';
      const outer = shadows.split(/,(?![^(]*\))/).map((x) => x.trim()).filter((x) => x && !x.startsWith('inset') && !/^var\(--bevel(-in|-tab)?\)$/.test(x));
      assert.deepEqual(outer, [], `${sel} has an outer box-shadow: ${outer.join(' | ')}`);
    }
  }
});

