import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, motion, still } from './source.mjs';

test('poking a seal or the ring button restarts its animation without a forced reflow', () => {
  assert.doesNotMatch(js, /offsetWidth;|void el\./, 'no read of layout just to restart a class');
  assert.match(js, /getAnimations\(/, 'the running animation is restarted directly');
});

test('the toy hop moves only for people who allow motion: one stepped hop when you poke a toy', () => {
  assert.match(motion, /\.hop\{animation:hop \.45s steps\(4,start\)\}/, 'a poke makes the toy hop');
  assert.match(css, /@keyframes hop\{40%\{translate:0 -\.6rem\}\}/);
  const rest = still.replace(/@keyframes [\w-]+\{[\s\S]*?\}\}?\n/g, '').replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(rest.replace(/animation:none/g, ''), /\.hop[^{]*\{[^}]*animation/, 'nothing outside the motion block animates it');
});

test('reduced motion switched on after load pauses every Rive player and keeps them paused on later wake ups', () => {
  assert.match(js, /const rest = \(canvas\) => pieces\.get\(canvas\)\?\.\[[^\]]*&& !still\.matches \? 'play' : 'pause'\]\(\);/, 'a player only plays while the visitor still allows motion');
  assert.match(js, /still\.addEventListener\('change', \(\) => pieces\.forEach\(\(_, canvas\) => rest\(canvas\)\)\);/, 'and the change itself pauses them all');
});
