import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { noPills } from './css.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('no rounded corners anywhere except the glossy pill buttons, the taskbar capsules, the hero panel curve, and the bubble tail and speech parts', () => {
  const round = ['\.glossy', '\.glossy::before,\.glossy::after', '\.pill-shine', '\.founder-photo', '\.win-logo', '\.logo-body', '\.rim,\.gloss', '\.shadow', '\.glow', '\.dent'];
  const rest = round.reduce((text, sel) => text.replace(new RegExp(String.raw`(^|})\s*${sel}\{[^}]*\}`, 'gm'), '$1'), css);
  const radii = [...rest.matchAll(/border-radius:\s*([^;}]+)/g)].map((m) => m[1].trim());
  assert.deepEqual(radii.filter((r) => r !== '0'), [], 'set every border-radius to 0 (only the pills and the round bubble Belfy lives in are round)');
});

test('only the logo colors: the page uses the nine colors measured from the Instagram logo (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt)', () => {
  const brand = { '120c9e': '18,12,158', '23207a': '35,32,122', '6086f2': '96,134,242', '4956d7': '73,86,215', '87a0ff': '135,160,255', cfe2fa: '207,226,250', e9e7f3: '233,231,243', c3c8e4: '195,200,228', '475078': '71,80,120', '3a46c4': '58,70,196', ff9db8: '255,157,184', '141c33': '20,28,51', ffffff: '255,255,255', f8f8ff: '248,248,255', '3d9c9c': '61,156,156' };
  const page = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="toy [\s\S]*?<\/svg>/g, '');
  for (const [file, text] of [['style.css', noPills(css)], ['index.html', page]]) {
    const hexes = [...text.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
    assert.deepEqual(hexes.filter((h) => !(h in brand)), [], `${file}: use only the nine logo colors`);
    const rgbs = [...text.matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
    assert.deepEqual(rgbs.filter((r) => !Object.values(brand).includes(r)), [], `${file}: rgba() must be a logo color with some see-through`);
  }
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) {
    assert.match(mix, /^color-mix\(in srgb,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|white)\) \d+%,var\(--(sea|peri|edge|deep|indigo|icy|ink|pink|white)\)\)$/, `${mix}: only mix logo colors`);
  }
  assert.doesNotMatch(css, /%23(?!6086F2|87A0FF|4956D7|23207A|120C9E|CFE2FA|E9E7F3|141C33|FF9DB8|FFFFFF)[0-9a-f]{6}/i, 'data url colors are logo colors too');
});

test('the palette is the Instagram logo: its blue bubble is the sea, its background the indigo', () => {
  const root = rule(':root');
  assert.match(root, /--sea:#6086F2/, 'main color: the blue of the belfy-peek orb');
  assert.match(root, /--indigo:#120C9E/, 'the logo background');
  assert.match(root, /--deep:#23207A/, 'title bars');
});

test('windows are a light ice with raised edges, like a Win98 window on the teal desk', () => {
  const win = rule('.window');
  assert.match(win, /box-shadow:var\(--bevel\)/, 'give .window the raised edge');
  assert.match(win, /background:linear-gradient\(var\(--white\),var\(--icy\)\)/);
});

test('title bars are deep indigo with the name on the left and the three buttons on the right', () => {
  assert.match(rule('.window-bar'), /background:\s*linear-gradient\(90deg,var\(--ink\),var\(--deep\),var\(--edge\)\)/, 'John 2026-12-23: title bars fade from navy on the left to the edge blue, like a Win98 Notepad');
  for (const [bar] of html.matchAll(/<div class="window-bar">[\s\S]*?<\/div>/g)) {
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

test('keyboard focus shows on every background: a dotted ink ring on the light map and the ice, white on the dark footer', () => {
  assert.doesNotMatch(rule('.button-main'), /outline/, 'draw the pink button frame with box-shadow so the focus ring can show');
  assert.match(css, /:focus-visible\{outline:2px dotted var\(--ink\);outline-offset:2px\}/);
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
  for (const sel of ['.window', '.mountain', '.nokia', '.prop', '.cat']) {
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

