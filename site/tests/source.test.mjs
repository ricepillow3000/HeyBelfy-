import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks } from './source.mjs';

const counted = (text) => {
  let calls = 0;
  const copy = new String(text);
  copy.indexOf = (head, from) => {
    if (++calls > 100) throw new Error('looped');
    return text.indexOf(head, from);
  };
  return copy;
};

test('blocks finds every block of a head, and stops with an error that names the head when one is malformed, never looping', () => {
  assert.deepEqual(blocks(counted('@media (a){x{y:1}} p{} @media (b){z{}}'), '@media'), ['x{y:1}', 'z{}']);
  assert.throws(() => blocks(counted('p{} @media (min-width:1px)'), '@media'), /no \{ after @media \(min-width:1px\)/);
  assert.throws(() => blocks(counted('@media (b){ a{ color:red;'), '@media'), /@media \(b\).*never closes/);
});
