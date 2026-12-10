import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('no rounded corners anywhere except the glossy pill buttons', () => {
  const rest = css.replace(/(^|})\s*\.button(::before)?\{[^}]*\}/gm, '$1');
  const radii = [...rest.matchAll(/border-radius:\s*([^;}]+)/g)].map((m) => m[1].trim());
  assert.deepEqual(radii.filter((r) => r !== '0'), [], 'set every border-radius to 0 (only .button and its shine are pills)');
});

test('only Belfy colors: sea, mist, deep navy, ink, pink and white', () => {
  const brand = { '6086f2': '96,134,242', '9fabcf': '159,171,207', '25335c': '37,51,92', '141c33': '20,28,51', ff9db8: '255,157,184', ffffff: '255,255,255' };
  const page = html.replace(/<figure class="window float win-logo">[\s\S]*?<\/figure>/, '');
  for (const [file, text] of [['style.css', css], ['index.html', page]]) {
    const hexes = [...text.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
    assert.deepEqual(hexes.filter((h) => !(h in brand)), [], `${file}: use only #6086F2, #9FABCF, #25335C, #141C33, #FF9DB8, #FFFFFF`);
    const rgbs = [...text.matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
    assert.deepEqual(rgbs.filter((r) => !Object.values(brand).includes(r)), [], `${file}: rgba() must be a brand color with some see-through`);
  }
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) {
    assert.match(mix, /^color-mix\(in srgb,var\(--(sea|mist|navy|ink|pink|white)\) \d+%,var\(--(sea|mist|navy|ink|pink|white)\)\)$/, `${mix}: only mix brand colors`);
  }
  assert.doesNotMatch(css, /%23(?!6086F2|9FABCF|25335C|141C33|FF9DB8|FFFFFF)[0-9a-f]{6}/i, 'data url colors are brand colors too');
});

test('the palette comes from the golden ratio on Belfy\'s orb blue', () => {
  const root = rule(':root');
  assert.match(root, /--sea:#6086F2/, 'main color: the blue of the belfy-peek orb');
  assert.match(root, /--mist:#9FABCF/, 'light shade: saturation x 0.382, brightness 81%');
  assert.match(root, /--navy:#25335C/, 'dark shade: brightness x 0.382');
  assert.doesNotMatch(css, /120C9E/i, 'the old purple navy is gone');
});

test('the desk is Belfy blue like looking up from under the sea, without gradients', () => {
  assert.match(rule('body'), /background-color:\s*var\(--sea\)/, 'page background is the orb blue');
  const glow = rule('body::before');
  assert.match(glow, /position:\s*fixed/);
  assert.match(glow, /pointer-events:\s*none/);
  assert.match(glow, /filter:\s*blur\(/, 'soft edges come from a CSS blur, not a gradient (the SVG blur left seams)');
  assert.doesNotMatch(glow, /feGaussianBlur/, 'the SVG blur draws seams in Chrome, use CSS filter:blur instead');
  assert.match(glow, /viewBox='-10 -10 120 120'/, 'draw 10% past each edge so the side ovals are not cut off before the blur');
  assert.match(glow, /inset:\s*-\d+vh -\d+vw/, 'the blurred layer reaches past the screen edges so the deep water does not fade at the edges');
  const ovals = [...glow.matchAll(/%3Cellipse cx='(-?[\d.]+)' cy='(-?[\d.]+)' rx='[\d.]+' ry='[\d.]+' fill='%23(25335C|FFFFFF)' fill-opacity='([\d.]+)'/g)].map((m) => ({ x: +m[1], y: +m[2], dark: m[3] === '25335C', a: +m[4] }));
  const deep = ovals.filter((o) => o.dark), light = ovals.filter((o) => !o.dark);
  assert.ok(deep.some((o) => o.y > 90), 'deeper water at the bottom');
  assert.ok(deep.some((o) => o.x > 90) && deep.some((o) => o.x < 10), 'deeper at both sides');
  assert.ok(light.length >= 8 && light.every((o) => o.y <= 32 && o.a <= .2), 'soft light ripples near the surface at the top');
  assert.ok(light.every((o) => o.x < 26 || o.x > 74), 'keep ripples out of the middle so the white heading stays readable');
  assert.ok(deep.filter((o) => o.y <= 90).every((o) => o.a <= .25), 'side shading stays light so ink text near the edges stays readable');
  const sides = [...glow.matchAll(/%3Cellipse cx='(-?[\d.]+)' cy='[\d.]+' rx='([\d.]+)' ry='[\d.]+' fill='%2325335C'/g)].map((m) => ({ x: +m[1], rx: +m[2] })).filter((o) => o.x < 10 || o.x > 90);
  assert.ok(sides.every((o) => o.x + o.rx <= 0 || o.x - o.rx >= 100), 'side ovals sit fully off screen so only their blur shows, no hard edge line');
  assert.doesNotMatch(css, /gradient\(/, 'no gradients');
});

test('small text on the blue desk is ink so it is easy to read', () => {
  assert.match(css, /\.lede\{[^}]*color:var\(--ink\)/, 'the intro text on the desk is ink');
  assert.match(css, /\.icons a\{[^}]*color:var\(--ink\)/, 'desktop icon names are ink');
  assert.match(css, /\.fine\{[^}]*color:var\(--ink\)/, 'the small line under the buttons is ink');
  assert.match(css, /(^|})footer\{[^}]*color:var\(--ink\)/m, 'footer text is ink');
  assert.match(css, /\.credits a\{[^}]*color:var\(--ink\)/, 'photo credit links are ink');
  for (const [, sel, body] of css.matchAll(/(?:^|})([^{}]*)\{([^}]*)\}/g)) if (/footer/.test(sel)) assert.doesNotMatch(body, /outline-color:\s*(var\(--white\)|#fff(fff)?\b)/i, 'the footer is light now, so its focus ring must stay ink, not white');
  assert.match(css, /(^|})footer\{[^}]*background:var\(--light\)/m, 'the footer sits on a light status bar so its small text stays readable over the deep water');
  assert.match(css, /\.icons a span\{[^}]*background:var\(--light\)/, 'icon names sit on little light labels, like an old desktop');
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
  assert.match(css, /\.desk :focus-visible\{outline-color:var\(--white\)\}/, 'use a white focus ring on the blue desk');
});

test('stickers leave the title bar buttons clear', () => {
  for (const [s] of html.matchAll(/<span class="stick[^"]*" style="[^"]*"/g)) {
    const right = s.match(/right:(-?[\d.]+)rem/)?.[1];
    const top = s.match(/top:(-?[\d.]+)rem/)?.[1];
    if (top !== undefined) assert.ok(Number(right) >= 4, `${s}: a top sticker sits right:4rem or more, off the _ box x buttons`);
  }
});
