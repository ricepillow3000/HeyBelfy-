import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

const root = declared(':root');
const PAGES = ['.tile-body', '.letter', '.legal .window-body', '.gallery .note-pages'];
const onScreen = css.replace(/@media print\{[\s\S]*$/, '');
const art = (value) => decodeURIComponent(value);

test('John 2026-12-27, "the blue on the notepad, exactly like that": every title bar fades from deep navy on the left to the lighter blue at the three buttons, on every window', () => {
  assert.equal(root['--glow'], '#000080');
  assert.equal(root['--glow-to'], '#1084D0');
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.doesNotMatch(css, /\.inactive/, 'no window fades to lilac: on the page he sent every bar is blue');
  assert.match(declared('.window-bar::after').content ?? '', /^$/);
});

test('John 2026-12-27, "I like the gray on that": windows are Win98 gray with a light top left and a gray then black bottom right, and no blue line around them', () => {
  assert.equal(root['--icy'], '#C0C0C0');
  assert.equal(root['--bevel'], 'inset -1px -1px #000000,inset 1px 1px #DFDFDF,inset -2px -2px #808080,inset 2px 2px #FFFFFF');
  assert.equal(root['--bevel-in'], 'inset 1px 1px #808080,inset -1px -1px #FFFFFF,inset 2px 2px #000000,inset -2px -2px #DFDFDF');
  for (const [sel, rem] of [['.window', 90], ['.tile', 90]]) {
    const win = declaredAt(sel, rem);
    assert.equal(win.background, 'var(--icy)', sel);
    assert.equal(win['box-shadow'], 'var(--bevel)', sel);
    assert.ok(!win.border || win.border === '0', `${sel} has no line of its own`);
  }
  const night = declared(':root[data-mode=dark]');
  assert.equal(night['--icy'], '#4A5488', 'John 2026-12-27, "what Windows 98 dark mode looked like": the frames are his own blue in the dark');
  assert.equal(night['--bevel'], 'inset -1px -1px #000000,inset 1px 1px #8C97C9,inset -2px -2px #2D3160,inset 2px 2px #A9B4EE', 'the same raised edge, light top left, dark then black bottom right');
  assert.equal(night['--bevel-in'], 'inset 1px 1px #2D3160,inset -1px -1px #A9B4EE,inset 2px 2px #000000,inset -2px -2px #8C97C9', 'the same sunk edge, dark top left, light bottom right');
  for (const line of ['#8C97C9', '#A9B4EE']) assert.ok(ratio(resolve(line), resolve(night['--desk'])) >= 3, `the light line ${line} stands out from the dark desk`);
  for (const same of ['--glow', '--glow-to']) assert.equal(night[same], undefined, 'the title bar keeps its navy to blue');
});

test('John 2026-12-27, "a gray grid on the right and the bottom, and where they meet a darker gray with streaks": both strips are a one pixel checkerboard of white and gray, the corner is solid gray with streaks, on phones too', () => {
  const grid = art(root['--track']);
  assert.match(grid, /<svg [^>]*width='2' height='2' shape-rendering='crispEdges'><path fill='#FFFFFF' d='M0 0h2v2H0z'\/><path fill='#C0C0C0' d='M0 0h1v1H0zM1 1h1v1H1z'\/><\/svg>/);
  const corner = art(root['--grip']);
  assert.match(corner, /M0 0h16v16H0z' fill='#C0C0C0'/);
  assert.match(corner, /fill='#808080'/);
  for (const sel of PAGES) for (const rem of [23.4, 90]) {
    const strip = declaredAt(`${sel}::after`, rem, onScreen);
    assert.notEqual(strip.display, 'none', `${sel} at ${rem}rem`);
    assert.match(strip.background, /^var\(--grip\) right 2px bottom 2px\/16px 16px no-repeat,var\(--track\)/, sel);
    assert.equal(strip['pointer-events'], 'none');
  }
});

test('John 2026-12-27: the dots of the notepad grid are whole screen pixels at every zoom, set when the page opens and again when the window changes, and the grid is painted two dots wide in light and dark', () => {
  const pin = readFileSync(new URL('../pin.js', import.meta.url), 'utf8').replaceAll('\r', '');
  const [, body] = pin.match(/^  const dots = \(\) => (.+);$/m);
  assert.match(pin, /^  dots\(\);$/m, 'set as the page opens');
  assert.match(pin, /^  addEventListener\('resize', dots\);$/m, 'and again after a zoom');
  const dotAt = (devicePixelRatio) => {
    const set = {};
    const document = { documentElement: { style: { setProperty: (name, value) => { set[name] = value; } } } };
    new Function('document', 'devicePixelRatio', body)(document, devicePixelRatio);
    assert.deepEqual(Object.keys(set), ['--dot']);
    assert.match(set['--dot'], /^[\d.]+px$/);
    return parseFloat(set['--dot']);
  };
  for (const [zoom, pixels] of [[1, 1], [1.25, 1], [1.5, 1], [2, 2]]) assert.ok(Math.abs(dotAt(zoom) * zoom - pixels) < 1e-9, `at ${zoom} a dot is ${dotAt(zoom) * zoom} screen pixels, want ${pixels}`);
  for (const sel of PAGES) assert.match(declared(`${sel}::after`, onScreen).background, /,var\(--track\) 0 0\/calc\(var\(--dot,1px\)\*2\) calc\(var\(--dot,1px\)\*2\)$/, sel);
  assert.doesNotMatch(css, /\[data-mode=dark\][^{}]*::after\{[^}]*background/, 'dark mode only swaps the two colours');
  for (const [mode, [paper, dot]] of [[':root', ['#FFFFFF', '#C0C0C0']], [':root[data-mode=dark]', ['#4A5488', '#3D4677']]]) {
    const track = art(declared(mode)['--track']);
    assert.match(track, / width='2' height='2' /, mode);
    assert.deepEqual([...track.matchAll(/fill='([^']+)' d='([^']+)'/g)].map((m) => [m[1], m[2]]), [[paper, 'M0 0h2v2H0z'], [dot, 'M0 0h1v1H0zM1 1h1v1H1z']], mode);
  }
});

test('John 2026-12-27, "the fonts exactly like the Nostalgia website": title bars are small white words, bold the Windows 98 way with each letter drawn twice 1px apart, and no headline is squeezed', () => {
  for (const rem of [23.4, 90]) {
    const name = declaredAt('.window-name', rem);
    assert.equal(name['font-size'], '.8125rem');
    assert.deepEqual([name['font-weight'], name['text-shadow'], name['letter-spacing']], ['400', '1px 0', '1px'], `${rem}rem wide`);
    assert.equal(name.color, 'var(--name)');
  }
  for (const sel of ['h1', 'h2']) assert.equal(declared(sel)['letter-spacing'], undefined, sel);
});

test('John 2026-12-27: the song and play buttons are his drawings, and the updates window has his join button too', () => {
  const songs = [...html.matchAll(/<button class="drawn song"[^>]*><img src="img\/song\.svg" width="\d+" height="\d+" alt="my profile song"><\/button>/g)];
  assert.equal(songs.length, 2);
  const gallery = html.match(/<dialog class="window photo gallery"[\s\S]*?<\/dialog>/)[0];
  assert.equal([...gallery.matchAll(/<button class="drawn play" type="button"><img src="img\/play\.svg" width="\d+" height="\d+" alt=""><span class="sr" role="status">play<\/span><\/button>/g)].length, 2);
  assert.match(gallery, /<a class="drawn" href="#email"><img src="img\/join-square\.svg"[^>]*alt="join the waitlist"><\/a>/);
});

test('John 2026-12-27, "the updates to exactly match": every pop-up has the same thin title bar with three small buttons, the last one really closes it and is still 44px to tap, and the tabs have gray edges', () => {
  const bars = [...html.matchAll(/<dialog class="window photo[^>]*>\s*<div class="window-bar">([\s\S]*?)<\/div>/g)].map((m) => m[1]);
  assert.equal(bars.length, 6);
  for (const bar of bars) assert.match(bar, /<\/span><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><button class="bevel" type="button" aria-label="Close [^"]+">×<\/button>$/);
  assert.equal(declared('.photo .window-bar').height, undefined, 'same height as every other bar');
  const shut = declared('.photo .window-bar .bevel');
  assert.deepEqual([shut.width, shut.height, shut['min-height']], ['1rem', '.875rem', '0']);
  const reach = declared('.photo .window-bar .bevel::after').inset.split(' ').map((v) => -parseFloat(v));
  assert.ok(14 + reach[0] + reach[2] >= 44 && 16 + reach[1] + reach[3] >= 44, reach.join());
  for (const sel of ['.note-tab', '[role="tabpanel"]']) assert.doesNotMatch(declared(sel)['border-color'], /--edge/, sel);
  assert.equal(declared('.note-tab')['font-size'], '1rem');
  assert.equal(declared('.photo .bevel')['font-size'], undefined, 'nothing blows the tab words up');
});
