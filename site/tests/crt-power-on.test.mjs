import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { html, css, js, motion } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { logo } from './colour.mjs';

const rml = readFileSync(new URL('../../rive/crt/scene.rml', import.meta.url), 'utf8');
const frames = (name) => [...rml.matchAll(new RegExp(`<KeyedObject objectId="([\\d:]+)">([\\s\\S]*?)</KeyedObject>`, 'g'))].flatMap(([, id, body]) => [...body.matchAll(/<KeyedProperty property="(\w+)">([\s\S]*?)<\/KeyedProperty>/g)].map(([, prop, keys]) => ({ id, prop, keys: [...keys.matchAll(/value="([-\d.]+)"[^>]*?(?:frame="(\d+)")?\/>/g)].map((k) => [Number(k[2] ?? 0), Number(k[1])]) })));

test('the power on is a Rive scene, one small file, and the old css boot is gone: no boot element, no boot keyframes, no crt animation anywhere in the css', () => {
  assert.ok(statSync(new URL('../rive/crt.riv', import.meta.url)).size < 2000, 'a few hundred bytes of shapes and one animation');
  assert.doesNotMatch(html, /crt-boot|crt-line/, 'the page holds no boot element: the script makes the one canvas when it plays');
  assert.doesNotMatch(css, /@keyframes crt-|crt-line|crt-gone|crt-open/);
  assert.equal(rulesIn(motion).some((r) => r.sels.some((s) => s.includes('crt') && !s.startsWith('html.booting'))), false, 'the motion block has nothing for the glass but the start black');
  assert.doesNotMatch(js, /crt\.riv.*(setTimeout|setInterval|requestAnimationFrame)/s);
});

test('the boot canvas covers the window above the taskbar and the menu but under the glass, so the power on is curved and framed from its first frame, and never takes a tap or a key', () => {
  const d = declared('.crt-boot');
  assert.deepEqual([d.position, d.inset, d['pointer-events'], d.width, d.height], ['fixed', '0', 'none', '100%', '100%']);
  assert.ok(parseInt(d['z-index']) < parseInt(declared('.crt')['z-index']), 'under the curved glass: the bezel, the bend and the shine sit over the opening line');
  assert.ok(parseInt(d['z-index']) > parseInt(declared('.start-menu')['z-index']));
  assert.equal(declared('input')['z-index'], undefined, 'the email box sits under the glass like everything else, so it bends with the page and never needs hiding');
  assert.doesNotMatch(css, /:has\(\.crt-boot\)[^{]*input/, 'no rule hides the email box: a stalled boot can never leave it hidden');
  assert.equal(d.animation, undefined, 'the scene does the moving, never css');
  assert.deepEqual(Object.keys(d).sort(), ['height', 'inset', 'pointer-events', 'position', 'width', 'z-index'], 'nothing else: no opacity, no tint, no blend, no filter on the boot canvas');
  assert.match(js, /glass\.className = 'crt-boot'/);
  assert.match(js, /play\(document\.body\.lastElementChild, glass,/, 'it goes through the same play helper, which hides the canvas from screen readers until it has loaded');
  assert.match(js, /canvas\.setAttribute\('aria-hidden', 'true'\)/);
});

test('the power on is only fetched and played inside the no-preference block, so reduced motion has no boot', () => {
  assert.ok(js.indexOf("matchMedia('(prefers-reduced-motion: no-preference)')") < js.indexOf("riv('rive/crt.riv'"));
  assert.ok(js.indexOf("riv('rive/crt.riv'") > js.indexOf('const startRive'));
  assert.match(js, /layout: new rive\.Layout\(\{ fit: rive\.Fit\.Fill \}\)/, 'stretched over any window');
  assert.match(js, /trigger\('done'\)\.on\(\(\) => Promise\.resolve\(\)\.then\(\(\) => retire\(piece, glass\)\)\)/, 'when the scene says done, the player is retired one microtask later so the frame being drawn can finish first');
  assert.match(js, /const retire = \(piece, canvas\) => \{\s*piece\.cleanup\(\);\s*pieces\.delete\(canvas\);\s*watching\.unobserve\(canvas\);\s*shown\.delete\(canvas\);\s*canvas\.remove\(\);\s*\};/, 'one teardown, shared with the scraps');
  assert.equal((js.match(/watching\.unobserve/g) || []).length, 1, 'written once');
});

test('the scene is black, then a bright line, then a lens that swells into the picture, about a second, in two logo colours, and it says done itself', () => {
  const colours = [...rml.matchAll(/colorValue="([0-9A-F]{8})"/g)].map((m) => m[1]);
  assert.deepEqual([...new Set(colours)].sort(), ['FF141C33', 'FFFFFFFF'], 'ink and white only');
  for (const c of colours) assert.ok(c.slice(2).toLowerCase() in logo);
  const boot = rml.match(/<LinearAnimation loopValue="(\w+)" duration="(\d+)" name="Boot"/);
  assert.equal(boot[1], 'oneShot', 'it plays once');
  assert.ok(Number(boot[2]) >= 50 && Number(boot[2]) <= 72, `${boot[2]} frames at 60 a second, about one second`);
  const all = frames('Boot');
  const beam = all.find((f) => f.prop === 'width' && f.id === '1:13');
  assert.deepEqual(beam.keys[0], [0, 0], 'the line starts from nothing on the first frame');
  assert.ok(beam.keys.at(-1)[0] <= 12 && beam.keys.at(-1)[1] >= 1000, 'and has crossed the whole glass within a fifth of a second');
  const hole = all.filter((f) => f.id === '1:11');
  assert.equal(hole.length, 2, 'the picture hole grows in width and in height');
  for (const f of hole) {
    assert.equal(f.keys[0][1], 0, 'it starts closed');
    const opening = f.keys.find(([, v]) => v > 0);
    assert.ok(opening[0] <= 30, `${f.prop}: the glass starts opening by frame ${opening[0]}, so the page is never black for most of the second`);
    assert.ok(f.keys.at(-1)[1] >= 1700, `${f.prop}: it ends bigger than the corners of the window`);
  }
  assert.ok(hole.find((f) => f.prop === 'height').keys.some(([, v]) => v > 0 && v < 100), 'through a thin lens first, the bulge, before it swells');
  assert.match(rml, /<StateTransition stateToId="1:21" enableExitTime="true" exitTimeIsPercetange="true" exitTime="100"\/>/, 'the end of the boot is what moves the machine on');
  assert.match(rml, /<AnimationState[^>]*id="1:21">\s*<StateMachineFireTrigger viewModelPathIds="0:20-0:21" occursValue="atStart"\/>/, 'and the next state fires done');
  assert.match(rml, /<ViewModelPropertyTrigger name="done" id="0:21"\/>/);
  assert.doesNotMatch(rml, /loopValue="loop"|pingPong|<Event\b|FireEvent/, 'nothing loops, nothing uses the deprecated events');
});

test('the glass is listed before the beam because Rive draws later children on top, so the beam draws out over the dark screen (a screen recording showed the reverse order loses the power-on)', () => {
  const order = [...rml.matchAll(/<Shape [^>]*name="(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(order, ['Glass', 'Line']);
});
