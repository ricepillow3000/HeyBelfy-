import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { existsSync, readFileSync } from 'node:fs';
import { declared, rulesIn } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

const tail = html.slice(html.lastIndexOf('</nav>'));

test('the glass is one fixed layer at the very end of the page, hidden from screen readers, over the taskbar and the menu, never taking a tap', () => {
  assert.match(tail, /<\/nav>\n<div class="crt" aria-hidden="true"><\/div>\n<\/body>/);
  const glass = declared('.crt');
  assert.deepEqual(Object.keys(glass).sort(), ['background', 'inset', 'pointer-events', 'position', 'z-index']);
  assert.equal(glass.position, 'fixed');
  assert.equal(glass.inset, '0');
  assert.equal(glass['pointer-events'], 'none');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.taskbar')['z-index']), 'over the taskbar');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.start-menu')['z-index']), 'and over the start menu');
  assert.doesNotMatch(css, /\.crt[^{]*\{[^}]*pointer-events:(?!none)/, 'never switched to take presses');
});

test('the glass reads as a curved tube by its shape: a pillow of page with only a thin near-black sliver outside it, bowed scanlines, a faint rim shadow, a soft dark vignette toward the corners and a faint lit-glass glow', () => {
  assert.doesNotMatch(css, /\.crt \.|\.bend|\.lines|--tube/);
  assert.doesNotMatch(html, /class="lines"|class="bend"|data-map=/);
  assert.equal(existsSync(new URL('../img/tube.svg', import.meta.url)), false, 'no casing or frame picture');
  const [clear, dark, glow] = declared('.crt').background.match(/^radial-gradient\(ellipse 100% 62% at 50% 50%,rgba\(20,28,51,0\) (\d+)%,rgba\(20,28,51,([\d.]+)\)\),radial-gradient\(ellipse 55% 50% at 50% 42%,rgba\(255,255,255,([\d.]+)\),rgba\(255,255,255,0\)\)$/).slice(1).map(Number);
  assert.ok(glow >= 0.02 && glow <= 0.03, 'a wide soft glow in the middle, never more than a whisper');
  assert.ok(clear >= 60 && dark >= 0.12 && dark <= 0.22, 'the vignette leaves the middle clear and darkens only toward the corners, softly');
  const vignette = (x, y) => dark * Math.min(1, Math.max(0, (Math.hypot(x - 0.5, (y - 0.5) / 0.62) - clear / 100) / (1 - clear / 100)));
  assert.ok(vignette(0.06, 0.35) <= 0.02, 'no darkening where words sit near the side edges');
  assert.ok(vignette(0, 0) >= dark * 0.8, 'the corners get the most');
  const frame = declared('.crt::after');
  assert.deepEqual(Object.keys(frame).sort(), ['background', 'background-image', 'content', 'inset', 'position']);
  assert.equal(frame.background, 'url(img/pillow-wide.svg) 0 0/100% 100%');
  assert.match(css, /@media \(orientation:portrait\)\{\.crt::after\{background-image:url\(img\/pillow-tall\.svg\)\}\}/, 'a phone gets the tall pillow');
  const stack = (...a) => 1 - a.reduce((p, v) => p * (1 - v), 1);
  const mix = (c, to, a) => c.map((v, i) => v * (1 - a) + to[i] * a);
  const ink = [20, 28, 51];
  const pair = (p) => p.map((v) => resolve(`var(${v})`));
  const inner = [['--ink', '--sea'], ['--ink', '--icy'], ['--ink', '--peri'], ['--white', '--indigo'], ['--white', '--deep']].map(pair);
  const rim = inner.slice(1);
  const holds = (name, lay, pairs = inner) => { for (const [f, b] of pairs) assert.ok(ratio(lay(f), lay(b)) >= 4.5, `${name}: text still holds 4.5 to 1`); };
  for (const [file, W, H] of [['pillow-wide', 1440, 900], ['pillow-tall', 390, 844]]) {
    const svg = readFileSync(new URL(`../img/${file}.svg`, import.meta.url), 'utf8');
    assert.match(svg, new RegExp(`viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"`), `${file} stretches to the screen`);
    assert.deepEqual([...new Set(svg.match(/#[0-9A-Fa-f]{6}/g))].sort(), ['#141C33', '#FFFFFF'], `${file} uses logo colours only`);
    assert.doesNotMatch(svg, /<(script|animate|set)|feDisplacementMap/);
    const top = svg.match(new RegExp(`M0 0H${W}V${H}H0ZM(\\d+) (\\d+)Q${W / 2} -(\\d+) `));
    const [reach, bow] = [Number(top[1]), Number(top[3])];
    assert.ok(bow / W >= (W < H ? 0.025 : 0.01) && bow / W <= 0.05, `${file}: each edge bows out by 1 to 5 percent of the width at the middle, and a phone by at least 2.5`);
    const radius = (reach - bow) / Math.min(W, H);
    assert.ok(radius >= 0.03 && radius <= 0.05, `${file}: corners are 3 to 5 percent of the short side`);
    assert.doesNotMatch(svg, /fill="#FFFFFF" fill-rule/, `${file} has no white casing`);
    const shade = Number(svg.match(/fill="#141C33" fill-opacity="([\d.]+)" fill-rule="evenodd" filter="url\(#s\)"/)[1]);
    assert.ok(shade >= 0.04 && shade <= 0.07, `${file}: a faint shadow along the curved edge`);
    assert.match(svg, /<feGaussianBlur stdDeviation="\d+"\/>/, `${file}: the shadow is soft`);
    const lines = svg.match(/stroke="#141C33" stroke-opacity="([\d.]+)"/);
    const scan = Number(lines[1]);
    assert.ok(scan >= 0.05 && scan <= 0.08, `${file}: dark scanlines strong enough to read on a light page, never heavy`);
    const drawn = svg.match(/<path d="((?:M0 [-\d.]+Q\d+ [-\d.]+ \d+ [-\d.]+)+)" fill="none"/)[1].split('M0 ').slice(1).map((l) => l.match(/^([-\d.]+)Q\d+ ([-\d.]+) /).slice(1).map(Number));
    assert.ok(drawn.length >= H / 4 - 1, `${file}: a line every 4 pixels`);
    assert.ok(drawn[0][0] > drawn[0][1] + 1 && drawn.at(-1)[0] < drawn.at(-1)[1] - 1, `${file}: top lines sag at the ends and bottom lines the other way, like a bulge`);
    assert.ok(Math.abs(drawn[Math.floor(drawn.length / 2)][0] - drawn[Math.floor(drawn.length / 2)][1]) < 2, `${file}: the middle lines stay flat`);
    const shine = Number(svg.match(/stop-opacity="([\d.]+)"/)[1]);
    assert.ok(shine <= 0.02, `${file}: the reflection is a faint glint, so words under it as they scroll keep 4.5 to 1`);
    holds(`${file} in the middle`, (c) => mix(mix(c, [255, 255, 255], glow), ink, stack(scan, vignette(0.06, 0.35))));
    holds(`${file} at the rim`, (c) => mix(mix(c, ink, stack(shade / 2, dark)), ink, scan), rim);
    holds(`${file} under the reflection`, (c) => mix(mix(c, [255, 255, 255], shine), ink, scan));
  }
});

test('nothing in the glass moves: no animation, transition or keyframes on it, so no flicker, roll, pulse or moving glare', () => {
  for (const r of rulesIn(css).filter((r) => r.sels.some((s) => /(^|[ .])crt($|[ .:[])/.test(s)))) {
    assert.equal(Object.keys(r.decls).filter((k) => /animation|transition/.test(k)).length, 0, `${r.sels.join()} does not move`);
  }
  assert.doesNotMatch(css, /@keyframes [\w-]*(flicker|roll|scan|crt|glare|pulse)/i);
});

test('nothing a visitor can tap or read is bent: no displacement filter anywhere, no tap remap in the script', () => {
  assert.doesNotMatch(html, /feDisplacementMap|id="barrel"/);
  assert.doesNotMatch(css, /backdrop-filter|url\(#barrel\)/);
  assert.doesNotMatch(js, /elementFromPoint|redirected|drawnAt|dispatchEvent\(copy|new e\.constructor|pressedBox|pointerup', 'click'/);
});

test('the email field is a plain field under the glass: no remapped focus', () => {
  const input = declared('input');
  assert.equal(input.position, 'relative');
  assert.equal(input['z-index'], undefined, 'under the glass, not over it');
});
