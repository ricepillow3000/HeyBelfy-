import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

const picture = (name) => readFileSync(new URL(`../img/${name}.svg`, import.meta.url), 'utf8');

test('John 2026-12-22: the old CRT pillow is gone, and a faint vintage tape feel takes its place, in the same colours at the very end of the page', () => {
  assert.doesNotMatch(html, /class="crt"/);
  assert.doesNotMatch(css, /\.crt\b|pillow-(wide|tall)/);
  for (const f of ['pillow-wide', 'pillow-tall']) assert.equal(existsSync(new URL(`../img/${f}.svg`, import.meta.url)), false, `${f} is deleted`);
  const tail = html.slice(html.lastIndexOf('</nav>'));
  assert.match(tail, /<\/nav>\n<div class="film" aria-hidden="true"><\/div>\n<svg class="fx" aria-hidden="true" focusable="false">.*<\/svg>\n<\/body>/);
  const tape = declared('.film');
  assert.equal(tape.position, 'fixed');
  assert.equal(tape.inset, '0');
  assert.equal(tape['pointer-events'], 'none', 'never takes a tap');
  assert.ok(parseInt(tape['z-index']) > parseInt(declared('.start-menu')['z-index']), 'over the taskbar and the menu');
});

test('the tape is fine grain and a soft vignette, both pictures, faint enough that every word keeps 4.5 to 1', () => {
  assert.match(declared('.film').background, /url\(img\/grain\.svg\)/);
  const grain = picture('grain');
  assert.match(grain, /<feTurbulence /, 'real film grain, not a pattern');
  assert.doesNotMatch(grain, /<(script|animate|set)|feDisplacementMap/);
  const strength = Number(grain.match(/<rect [^>]*opacity="([\d.]+)"/)[1]);
  assert.ok(strength > 0 && strength <= 0.2, `grain stays a whisper, ${strength}`);
  const mix = (c, a) => c.map((v) => v * (1 - a));
  for (const [ink, page] of [['--ink', '--white'], ['--ink', '--desk'], ['--ink', '--icy'], ['--white', '--indigo']]) {
    const [f, b] = [resolve(`var(${ink})`), resolve(`var(${page})`)];
    assert.ok(ratio(mix(f, strength * 0.5), mix(b, strength * 0.5)) >= 4.5, `${ink} on ${page} under the grain`);
  }
});

test('one tracking band rolls down the screen once when the page opens, only for people who are fine with motion, and nothing loops', () => {
  const band = rulesIn(css).filter((r) => r.sels.includes('.film::after'));
  assert.ok(band.length, 'the band is the after layer of the tape');
  const motion = css.slice(css.indexOf('@media (prefers-reduced-motion:no-preference){'));
  assert.match(motion, /\.film::after\{animation:track [\d.]+s [\w-]+ [\d.]+s (both|backwards|forwards)\}/, 'rolls once, after a short wait');
  assert.doesNotMatch(css, /\.film[^{]*\{[^}]*infinite/, 'the tape never loops');
});



test('the hero stops asking you to play: no psst note, and on a phone no stickers crowd the join button', () => {
  assert.doesNotMatch(html, /class="psst"/);
  assert.doesNotMatch(css, /\.psst/);
  assert.match(css, /\n\.gifs\{display:none\}\n/, 'hidden unless a wide screen asks for them');
  const shown = [...css.matchAll(/(@media [^{]*)\{(?:[^{}]*\{[^}]*\})*?[^{}]*\.gifs\{[^}]*display:block/g)].map((m) => m[1]);
  assert.deepEqual(shown, ['@media (min-width:80rem) and (min-height:35rem)'], 'only a wide desktop shows the stickers');
});

test('John 2026-12-22: the feeling, not a copy: no camcorder overlay, no hallway picture, and the page sits on one faded teal desk, teal like nostalgiasoup', () => {
  assert.doesNotMatch(html, /class="(osd|rec|stamp|mark)"/);
  assert.equal(existsSync(new URL('../img/hall.svg', import.meta.url)), false);
  assert.equal(declared('.hero')['background-color'], 'var(--desk)');
  for (const sel of ['.meet', '.note']) assert.equal(declared(sel).background, 'var(--desk)');
  assert.equal(declared('.js-reveal .reveal.in::after').background, 'var(--desk)', 'the wipe cover is the same teal, so a window opens out of the desk');
  assert.equal(declared(':root')['--sea'], '#6086F2', 'the buttons and windows keep their blues');
  assert.equal(declared(':root')['--icy'], '#CFE2FA');
});

test('John 2026-12-22 tweak: a stronger tape, a warm faded wash, and a VHS colour edge on the stickers only', () => {
  assert.ok(Number(picture('grain').match(/baseFrequency="([\d.]+)"/)[1]) <= 0.7, 'bigger grain specks show more without dimming the words');
  const edge = Number(picture('vignette').match(/stop-opacity="([\d.]+)"\/><\/radialGradient>/)[1]);
  assert.ok(edge >= 0.24, `corners darken, ${edge}`);
  assert.match(declared('.film').background, /url\(img\/warm\.svg\)/, 'a warm faded wash sits in the tape');
  assert.match(picture('warm'), /<rect [^>]*fill="#[0-9A-F]{6}" opacity="0?\.[1-3]\d*"/i, 'the wash stays faint');
  const fringe = /url\(#vhs\)/;
  assert.match(html, /<filter id="vhs"[^>]*>.*<feOffset dx="1\.5"/, 'red slides right like old tape');
  assert.match(html, /<feOffset dx="-1\.5"\/>.*mode="screen"/, 'blue-green slides left, and they add back up');
  for (const sel of ['.gif img']) assert.match(declared(sel).filter ?? '', fringe, `${sel} gets the VHS edge`);
  for (const r of rulesIn(css).filter((r) => fringe.test(r.decls.filter ?? ''))) {
    assert.doesNotMatch(r.sels.join(','), /button|\.btn|h1|h2|p\b|input|\.cta/, 'never on words or buttons');
  }
});

test('John 2026-12-22 nostalgia: photos look faded like old prints, and a soft overhead light pools at the top of the hero', () => {
  assert.match(html, /<filter id="vhs"[^>]*>.*<feColorMatrix type="saturate" values="0?\.[6-8]\d*"\/><\/filter>/, 'the VHS split ends in a faded print');
  const hero = declared('.hero');
  assert.equal(hero['background-color'], 'var(--desk)', 'the light pools on the teal desk');
  assert.match(hero['background-image'] ?? '', /^url\(img\/glow\.svg\)$/);
  const glow = picture('glow');
  assert.match(glow, /<radialGradient/);
  assert.doesNotMatch(glow, /<(script|animate|set)/);
  const peak = Math.max(...[...glow.matchAll(/stop-opacity="([\d.]+)"/g)].map((m) => Number(m[1])));
  assert.ok(peak > 0 && peak <= 0.3, `a soft light, not a spotlight, ${peak}`);
  assert.match(glow, /stop-color="#FFFFFF"/i, 'white light only lifts the blue, so dark words get more contrast');
});

test('John 2026-12-22, from Hey Clicky and nostalgiasoup: every sticker shows its filename like a file on an old desktop, and the desk is flat teal with no dot grid', () => {
  const stickers = [...html.matchAll(/<button class="gif[^"]*"[^>]*>/g)].map((m) => m[0]);
  assert.ok(stickers.length >= 8);
  for (const s of stickers) {
    assert.match(s, /data-file="[\w-]+\.(gif|jpg)"/, 'every sticker shows its filename');
  }
  const cap = declared('.gif::after');
  assert.equal(cap.content, 'attr(data-file)');
  assert.equal(cap.color, 'var(--ink)', 'ink reads on every background');
  assert.match(cap.font ?? '', /var\(--mono\)/);
  assert.equal(cap['pointer-events'], 'none');
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel).background, 'var(--desk)', 'John 2026-12-22: teal like nostalgiasoup');
    assert.equal(declared(sel)['background-image'], undefined, 'a Win98 desk is flat');
  }
  assert.equal(existsSync(new URL('../img/dots.svg', import.meta.url)), false, 'the dot grid picture is deleted');
});

test('John 2026-12-22, "similar color scheme of the color palette": the desk is mixed only from Belfy\'s own blues, never an outside teal, and ink stays readable on it', async () => {
  const desk = css.match(/--desk:([^;}]+)/)[1];
  assert.match(desk, /^color-mix\(in srgb,var\(--(sea|peri|edge|deep|indigo|icy)\) \d+%,var\(--(sea|peri|edge|deep|indigo|icy|white)\)\)$/, `--desk is ${desk}, not a mix of the logo blues`);
  const { ratio, resolve } = await import('./colour.mjs');
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--desk)')) >= 4.5, 'ink on the desk holds 4.5 to 1');
});

test('the photo stickers are never pinned by the full-screen tape: no fixed full-screen rule matches a class the stickers wear, so they stay draggable in the notes', () => {
  const worn = new Set([...html.matchAll(/<button class="(stick[^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)));
  assert.ok(worn.size, 'the stickers are on the page');
  for (const r of rulesIn(css).filter((r) => /position:fixed/.test(r.body ?? '') || declared(r.sels[0])?.position === 'fixed')) {
    for (const sel of r.sels) {
      const only = sel.match(/^\.([\w-]+)$/);
      assert.ok(!only || !worn.has(only[1]), `${sel} is fixed full screen and the stickers wear .${only?.[1]}, so they get pinned`);
    }
  }
});

test('on a tall phone the hero keeps its top room, so tapping the Nokia never makes the page jump', () => {
  const block = css.match(/@media \(max-width:37\.49rem\) and \(min-height:44rem\)\{([\s\S]*?)\n\}/);
  assert.ok(block, 'the tall phone block is there');
  assert.match(block[1], /\.hero\{padding-top:4rem\}/);
});
