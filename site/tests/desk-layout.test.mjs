import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, blocks } from './source.mjs';
import { declared } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const tracks = (v = '') => v.split(/\s+(?![^(]*\))/);
const rem = (v) => (/^[\d.]+rem$/.test(v) ? parseFloat(v) : NaN);

test('John 2026-12-22, "not a list that just goes down": on a laptop the windows sit side by side in two equal columns with a thin gutter, centred like the Win98 blog', () => {
  const main = declared('main', desk);
  assert.equal(main.display, 'grid');
  const [left, a, gutter, b, right] = tracks(main['grid-template-columns']);
  assert.equal(left, right, 'the same desk margin on both sides, so the pair is centred');
  assert.equal(a, b, 'both window columns are the same width');
  const column = rem(a.match(/([\d.]+rem)\)?$/)?.[1]);
  assert.ok(column >= 28 && column <= 32, `each column is about 480px, like the blog: ${a}`);
  assert.ok(rem(gutter) > 0 && rem(gutter) <= 1.5, `a thin gutter between the columns: ${gutter}`);
  assert.equal(main.background, 'var(--desk)', 'the gutter is the desk, not a gap in it');
  assert.equal(declared('.hero', desk)['grid-column'], '1/-1', 'the hero still spans the whole screen');
  assert.deepEqual([declared('.meet', desk)['grid-column'], declared('.note', desk)['grid-column']], ['2', '4'], 'the rooms on the left, the notes on the right');
  assert.equal(declared('.note', desk)['grid-row'], '2', 'the notes sit beside the rooms, not under them');
});

test('John 2026-12-22: in the left column the bedroom is a full width window with its art stacked under the words, the desk and shelf share a row, and the hallway is full width again', () => {
  assert.equal(declared('.bento', desk)['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
  for (const wide of ['.tile-alarm', '.tile-checkin']) assert.equal(declared(wide, desk)['grid-column'], 'span 2', `${wide} fills the column`);
  assert.equal(declared('.tile-alarm .tile-body', desk).display, 'flex', 'the bedroom stacks, so its art is not squeezed into a side slot');
});

test('John 2026-12-22: the room heading leaves the middle of the desk free for the Explorer pop-up, so the pop-up never sits on its words', () => {
  const box = declared('.explorer');
  const [, , gutter] = tracks(declared('main', desk)['grid-template-columns']);
  const reach = rem(box.width) / 2 - rem(gutter) / 2;
  for (const sel of ['.meet>h2', '.meet-sub']) {
    const d = declared(sel, desk);
    const kept = rem(d['max-width']?.match(/100% - ([\d.]+rem)/)?.[1]);
    assert.ok(kept >= reach + 0.5, `${sel} keeps ${kept}rem clear, the pop-up reaches ${reach}rem into the column`);
    assert.equal(d['text-align'], 'left');
  }
});
