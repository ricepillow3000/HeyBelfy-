import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

test('the whole page turns off the dark tap box iOS draws on a touch', () => {
  assert.equal(declared('html')['-webkit-tap-highlight-color'], 'transparent');
});

test('a plain :focus never draws anything, only :focus-visible does, so a tap leaves no ring; the laptop desk icons light up when picked, like Windows 98', () => {
  const plain = rulesIn().flatMap((r) => r.sels).filter((s) => /:focus(?![-\w])/.test(s) && !/^\.desk-icons?(?: \.toy)?:is\(:focus,\.picked\) (?:span|img)$/.test(s));
  assert.deepEqual(plain, []);
});

test('pressing a button or toy never draws an outline or a filled box, only a small move or squish', () => {
  const pressed = rulesIn().filter((r) => r.sels.some((s) => /:active/.test(s)));
  assert.ok(pressed.length >= 3);
  for (const r of pressed) for (const key of Object.keys(r.decls)) assert.doesNotMatch(key, /^(outline|background|border)/, `${r.sels} sets ${key} on press`);
});

test('John 2026-12-23: a keyboard user still gets a ring on every toy, sticker and photo: 2px or more, and 3 to 1 on the new darker blues behind it', () => {
  for (const [sel, behind] of [['.toy', '.toys'], ['.gif', '.sheet'], ['.mountain', '.sheet'], ['.stick', '.note']]) {
    const rule = rulesIn().find((r) => r.sels.includes(`${sel}:focus-visible`));
    assert.ok(rule, `${sel} has a ring rule`);
    const ring = (rule.decls.outline ?? '').match(/^(?:[2-9]|\d\d+)px solid (var\(--[\w-]+\))$/);
    assert.ok(ring, `${sel} ring`);
    const got = ratio(resolve(ring[1]), resolve(declared(behind).background));
    assert.ok(got >= 3, `${sel}: ring ${ring[1]} on ${declared(behind).background} is ${got.toFixed(2)}`);
  }
});
