import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('no rounded corners anywhere except the glossy pill buttons', () => {
  const radii = [...css.replace(/(^|})\s*\.button\{[^}]*\}/m, '').matchAll(/border-radius:\s*([^;}]+)/g)].map((m) => m[1].trim());
  assert.deepEqual(radii.filter((r) => r !== '0'), [], 'set every border-radius to 0');
});

test('only the four brand colors: navy, ink, pink and white', () => {
  const brand = { '120c9e': '18,12,158', '141c33': '20,28,51', 'ff9db8': '255,157,184', ffffff: '255,255,255' };
  const page = html.replace(/<figure class="window float win-logo">[\s\S]*?<\/figure>/, '').replace(/<figure class="window float win-aero"[\s\S]*?<\/figure>/, '');
  for (const [file, text] of [['style.css', css], ['index.html', page]]) {
    const hexes = [...text.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
    assert.deepEqual(hexes.filter((h) => !(h in brand)), [], `${file}: use only #120C9E, #141C33, #FF9DB8, #FFFFFF (lighter shades come from rgba of these)`);
    const rgbs = [...text.matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
    assert.deepEqual(rgbs.filter((r) => !Object.values(brand).includes(r)), [], `${file}: rgba() must be a brand color with some see-through`);
  }
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) {
    assert.match(mix, /^color-mix\(in srgb,var\(--(navy|ink|pink|white)\) \d+%,var\(--(navy|ink|pink|white)\)\)$/, `${mix}: only mix brand colors`);
  }
  assert.doesNotMatch(css, /%23(?!120C9E|141C33|FF9DB8|FFFFFF)[0-9a-f]{6}/i, 'the dot grid uses a brand color too');
});

test('windows are a light navy tint with raised edges', () => {
  const win = rule('.window');
  assert.match(win, /inset -1px -1px/, 'give .window a dark bottom-right edge (inset -1px -1px)');
  assert.match(win, /inset 1px 1px/, 'give .window a light top-left edge (inset 1px 1px)');
});

test('title bars are navy with the name on the left and the three buttons on the right', () => {
  assert.match(rule('.window-bar'), /background:\s*var\(--navy\)/, 'title bars are navy');
  for (const [bar] of html.matchAll(/<div class="window-bar">[\s\S]*?<\/div>/g)) {
    assert.ok(bar.indexOf('window-name') < bar.indexOf('<i '), 'put the window name first, then the 3 buttons');
  }
});

test('the heybelfy wordmark is hand-drawn pixel art, not a font', () => {
  const word = html.match(/<svg[^>]*class="pixel-word"[^>]*>[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.ok(word, 'draw the wordmark as an svg with class="pixel-word"');
  assert.match(word, /role="img"/);
  assert.match(word, /aria-label="heybelfy"/);
  assert.match(word, /shape-rendering="crispEdges"/, 'keep the pixels sharp');
  assert.ok((word.match(/<rect/g) || []).length >= 40, 'draw it square by square');
  assert.doesNotMatch(css, /@font-face/, 'no outside fonts');
});

test('a taskbar with a start button, window buttons and a clock', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)?.[0] ?? '';
  assert.ok(bar, 'add <nav class="taskbar">');
  assert.match(bar, /class="start"/, 'add a start button');
  assert.ok((bar.match(/href="#/g) || []).length >= 4, 'add buttons that jump to the windows');
  assert.match(bar, /class="tray-clock"/, 'add a clock in the corner');
  assert.match(bar, /<time class="tray-clock" datetime="07:00">7:00 AM<\/time>/, 'the clock shows the 7:00 AM alarm time, no ticking timer');
});

test('desktop icons on wide screens only', () => {
  const icons = html.match(/<div class="icons">[\s\S]*?<\/div>/)?.[0] ?? '';
  assert.ok((icons.match(/<a [^>]*>\s*<svg/g) || []).length >= 3, 'add at least 3 desktop icons, each a pixel svg with a label');
  assert.match(rule('.icons'), /display:\s*none/, 'hide icons on phones');
  assert.match(css, /@media\s*\(min-width:\s*\d+rem\)[\s\S]*\.icons\s*\{[^}]*display:\s*(flex|grid|block)/, 'show icons on wide screens');
});

test('boxes look pressed in, buttons sink when you press them', () => {
  assert.match(css, /(^|})\s*input,\s*select\s*\{[^}]*box-shadow:\s*inset 1px 1px/, 'text boxes look sunken');
  assert.match(rule('.button:active'), /box-shadow:\s*inset 1px 1px/, 'a pressed button flips its edges so it looks pushed in');
});

test('old computer fonts, from the computer itself', () => {
  assert.match(rule('body'), /font:[^;]*(Tahoma|"MS Sans Serif")/, 'use Tahoma / MS Sans Serif');
});

test('keyboard focus shows on every background', () => {
  assert.doesNotMatch(rule('.button-main'), /outline/, 'draw the pink button frame with box-shadow so the focus ring can show');
  assert.match(css, /\.desk :focus-visible,\s*footer :focus-visible\{outline-color:var\(--white\)\}/, 'use a white focus ring on the navy desk and footer');
});

test('stickers leave the title bar buttons clear', () => {
  for (const [s] of html.matchAll(/<span class="stick[^"]*" style="[^"]*"/g)) {
    const right = s.match(/right:(-?[\d.]+)rem/)?.[1];
    const top = s.match(/top:(-?[\d.]+)rem/)?.[1];
    if (top !== undefined) assert.ok(Number(right) >= 4, `${s}: a top sticker sits right:4rem or more, off the _ box x buttons`);
  }
});
