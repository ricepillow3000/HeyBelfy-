import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node } from './boot.mjs';

const jumpBoot = ({ spot = 'heading' } = {}) => {
  const order = [];
  const pushed = [];
  const heading = node({ focus: (o) => order.push(['focus', o]), matches: (sel) => spot === 'input' && sel.includes('input') });
  const target = node({ scrollIntoView: () => order.push(['scroll']), matches: () => false, querySelector: () => heading });
  if (spot === 'input') Object.assign(target, { focus: heading.focus, matches: (sel) => sel.includes('input') });
  const env = boot({ pieces: { '#alarm': target } });
  env.sandbox.history = { pushState: (...a) => pushed.push(a) };
  const click = (extra = {}) => {
    let prevented = false;
    const link = { hash: '#alarm', closest: () => null };
    env.windowEvents.click[0]({ target: { closest: (sel) => (sel === 'a[href^="#"]' ? link : null) }, preventDefault() { prevented = true; }, ...extra });
    return prevented;
  };
  return { order, pushed, heading, target, click };
};

test('an in page link moves focus first, which also settles a card that is still fading in, and then does the scroll itself, so the browser cannot take the focus away and the scroll lands on the settled card', () => {
  const j = jumpBoot();
  assert.equal(j.click(), true, 'the default jump is replaced, or it would clear the focus afterwards');
  assert.deepEqual(j.order.map(([what]) => what), ['focus', 'scroll'], 'focus first, scroll second');
  assert.equal(JSON.stringify(j.order[0][1]), '{"preventScroll":true}');
  assert.equal(j.heading.tabIndex, -1);
  assert.equal(JSON.stringify(j.pushed), '[[null,"","#alarm"]]', 'the address and the back button still follow');
});

test('a link to a field focuses the field itself and leaves it in the tab order', () => {
  const j = jumpBoot({ spot: 'input' });
  j.click();
  assert.deepEqual(j.order.map(([what]) => what), ['focus', 'scroll']);
  assert.equal(j.target.tabIndex, undefined, 'the field keeps its own tab order');
});

test('a click with a modifier key opens what the browser opens, and nothing is taken over', () => {
  for (const key of ['ctrlKey', 'metaKey', 'shiftKey', 'altKey']) {
    const j = jumpBoot();
    assert.equal(j.click({ [key]: true }), false, key);
    assert.deepEqual(j.order, [], key);
  }
});
