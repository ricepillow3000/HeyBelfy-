import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { noPills } from './css.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('John 2026-12-23: no rounded corners anywhere except the glossy pill buttons, the founder photos and the round glass bubble with its shine, and the soft shadows on the floor', () => {
  const round = ['\.glossy', '\.glossy::before,\.glossy::after', '\.pill-shine', '\.founder-photo', '\.win-logo', '\.logo-body', '\.rim,\.gloss', '\.gloss::before,\.gloss::after', '\.stage::before', '\.belfy-px::after'];
  const rest = round.reduce((text, sel) => text.replace(new RegExp(String.raw`(^|})\s*${sel}\{[^}]*\}`, 'gm'), '$1'), css);
  const radii = [...rest.matchAll(/border-radius:\s*([^;}]+)/g)].map((m) => m[1].trim());
  assert.deepEqual(radii.filter((r) => r !== '0'), [], 'set every border-radius to 0 (only the pills and the round bubble Belfy lives in are round)');
});

const COZY = { sea: '7F8FE0', peri: 'A9B4EE', edge: '5661B6', deep: '34387F', indigo: '120C9E', icy: 'F3E9F1', link: '414CA0', ink: '1F2347', pink: 'FFA9BF', idle: 'D3D8F8', white: 'FFFBF5', desk: 'B4BFF5' };
const commas = (hex) => [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16)).join();

test('John 2026-12-23: only the cozy colors he picked, plus plain white, the logo sticker and the pixel art (buttons are an exact heyclicky copy, so pill rules alone are exempt)', () => {
  const cozy = [...Object.values(COZY), 'FFFFFF'];
  const logoAndPixels = ['141C33', '6086F2', 'FF9DB8', 'DDE2FC'];
  const page = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="(?:toy |px-seal")[\s\S]*?<\/svg>/g, '');
  const night = css.match(/^:root\[data-mode=dark\]\{[^}]*\}/m)[0];
  const styles = noPills(css.replace(night, '')).replace(/\[(?:fill|stroke)="#[0-9A-F]{6}"\]/g, '');
  for (const [file, text, brand] of [['style.css', styles, cozy], ['index.html', page.replace(' data-dark="#3D4677"', ''), [...cozy, ...logoAndPixels]]]) {
    const hexes = [...text.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-z])/gi)].map((m) => m[1].toUpperCase());
    assert.deepEqual([...new Set(hexes)].filter((h) => !brand.includes(h)), [], `${file}: use only the cozy colors`);
  }
  const glassAndShade = ['20,28,51', '45,40,104', '36,28,72', '20,13,34'];
  const rgbs = [...styles.matchAll(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
  assert.deepEqual([...new Set(rgbs)].filter((r) => ![...cozy.map(commas), ...glassAndShade].includes(r)), [], 'a see-through color is a cozy color, or the dark of her glass and its shadow');
  assert.doesNotMatch(page, /rgba?\(/, 'the page itself mixes no colors of its own');
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) {
    assert.match(mix, /^color-mix\(in srgb,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|high)\) \d+%,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|white|high)\)\)$/, `${mix}: only mix cozy colors`);
  }
  const inUrls = [...css.replace(night, '').matchAll(/%23([0-9a-f]{6})/gi)].map((m) => m[1].toUpperCase());
  assert.deepEqual([...new Set(inUrls)].filter((h) => !cozy.includes(h) && h !== '6086F2'), [], 'data url colors are cozy colors too, plus the logo blue on the tiny notepad icon');
});

test('John 2026-12-23: the palette is cozy, not bright pink: a soft sea blue, dusty pink, warm white and a soft lilac for the windows you are not in, each one exactly as he picked it', () => {
  const root = rule(':root');
  for (const [name, hex] of Object.entries(COZY)) assert.match(root, new RegExp(`--${name}:#${hex};`), name);
});

test('windows are a light ice with raised edges, like a Win98 window on the teal desk', () => {
  const win = rule('.window');
  assert.match(win, /box-shadow:var\(--bevel\)/, 'give .window the raised edge');
  assert.match(win, /background:linear-gradient\(var\(--page\),var\(--icy\)\)/);
});

test('John 2026-12-23: title bars are the cozy deep blue with the name on the left and the three buttons on the right', () => {
  assert.match(rule('.window-bar'), /background:\s*linear-gradient\(90deg,var\(--glow\),var\(--glow-to\)\)/, 'title bars fade from deep blue on the left to the edge blue, like a Win98 Notepad');
  const bars = [...html.matchAll(/<div class="window-bar"[^>]*>[\s\S]*?<\/div>/g)];
  assert.ok(bars.length >= 12, `${bars.length} title bars`);
  for (const [bar] of bars) {
    assert.ok(bar.indexOf('window-name') < bar.search(/<(?:i|button)[ >]/), 'put the window name first, then the buttons');
  }
});

test('a taskbar with a start button, window buttons and a clock', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)?.[0] ?? '';
  assert.ok(bar, 'add <nav class="taskbar">');
  assert.match(bar, /class="glossy start"/, 'add a start button');
  assert.ok((bar.match(/href="#/g) || []).length >= 4, 'add buttons that jump to the windows');
  assert.match(bar, /class="tray-clock"/, 'add a clock in the corner');
  assert.match(bar, /<time class="tray-clock"><\/time>/, 'the clock waits empty for the real time, no ticking timer');
});

test('boxes look pressed in, buttons sink when you press them', () => {
  assert.match(css, /(^|})\s*input\s*\{[^}]*box-shadow:\s*var\(--bevel-in\)/, 'text boxes look sunken');
  assert.match(rule('.glossy:active'), /transform:\s*scale\(\.97\)/, 'a pressed pill shrinks a little');
  assert.match(rule('.bevel:active,.bevel[aria-pressed=true],.bevel[aria-current=true],.licences[open]>.bevel'), /box-shadow:\s*var\(--btn-in\)/, 'a pressed bevel is sunk');
});

test('keyboard focus is a dotted ink ring in the light windows, and white on the dark footer', () => {
  assert.doesNotMatch(rule('.button-main'), /outline/, 'draw the pink button frame with box-shadow so the focus ring can show');
  assert.match(css, /:focus-visible\{outline:2px dotted var\(--words\);outline-offset:2px\}/);
  assert.match(css, /\.foot a:focus-visible\{outline-color:var\(--white\)\}/, 'a white ring on the dark footer links only');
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
      const outer = shadows.split(/,(?![^(]*\))/).map((x) => x.trim()).filter((x) => x && !x.startsWith('inset') && !/^var\(--bevel(-in|-tab)?\)$/.test(x) && !(sel === '.window' && x === 'var(--lift)'));
      assert.deepEqual(outer, [], `${sel} has an outer box-shadow: ${outer.join(' | ')}`);
    }
  }
});

