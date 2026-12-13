import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, rule, motion } from './source.mjs';

test('hidden pieces sit 22px low and clear, at full size, only when js says motion is fine', () => {
  const hidden = rule('.js-reveal .reveal');
  assert.match(hidden, /opacity:0(;|$)/, 'hidden means opacity 0');
  assert.match(hidden, /translate:0 22px/, '22px lower');
  assert.doesNotMatch(hidden, /scale:/, 'never smaller, so a button inside is always its full 44px to tap');
  assert.doesNotMatch(css.replace(/\.js-reveal \.reveal[^{]*\{[^}]*\}/g, ''), /(^|[},])\.reveal[^{]*\{[^}]*opacity:0/, 'no hiding without the js-reveal class, so a page without js shows everything');
});

test('they come in with heyclicky timing', () => {
  const hidden = rule('.js-reveal .reveal');
  assert.match(hidden, /transition:[^;]*opacity \.55s/, 'opacity takes .55s');
  assert.match(hidden, /transition:[^;]*translate \.7s cubic-bezier\(\.2,\.7,\.25,1\)/, 'rise takes .7s on the heyclicky curve');
  assert.match(hidden, /transition:[^;]*transform \.12s ease/, 'the hover lift stays quick while a card is a reveal');
  assert.match(rule('.js-reveal .rv-late'), /transition-delay:\.12s/);
  assert.match(rule('.js-reveal .reveal.in'), /opacity:1;translate:none$/, 'the shown state');
});

test('one observer adds in on entry and removes it when fully gone, so it replays', () => {
  assert.equal(js.split("classList.toggle('in'").length - 1, 1, 'one observer for every reveal');
  assert.match(js, /rootMargin: '0px 0px -10% 0px', threshold: \[0, 0\.03\]/, 'the line sits 10% up from the bottom and 3% showing turns a piece on, like heyclicky measured');
  assert.match(js, /classList\.toggle\('in', entry\.intersectionRatio >= 0\.03\)/, 'in follows the 3% ratio both ways, so it is removed again on the way out and replays');
  const branch = js.slice(js.indexOf("if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {"));
  assert.match(branch, /classList\.add\('js-reveal'\)/, 'js-reveal is added inside the no-preference branch');
  assert.ok(branch.indexOf("classList.add('js-reveal')") < branch.indexOf('new IntersectionObserver'), 'hide first, then watch');
  assert.ok(js.indexOf('new IntersectionObserver') > js.indexOf("if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {"), 'reduced motion never watches');
});

test('a focused control is never hidden', () => {
  assert.match(rule('.js-reveal .reveal:focus-within'), /opacity:1;translate:none;transition:none/, 'a piece with focus inside shows at once, with no fade, so focus never sits on something still see-through');
});

test('scroll-driven motion: windows open, text settles and the pixel Belfy pops as they enter, only inside @supports and no-preference, ease-out, no wobble', () => {
  const guarded = css.match(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?@supports \(animation-timeline:view\(\)\)\{([\s\S]*?)\n  \}\n/)?.[1] ?? '';
  assert.match(guarded, /\.window,\.tile\{[^}]*animation:open ease-out both,edge-bend linear both;animation-timeline:view\(\),view\(block var\(--nav\) var\(--bar\)\);animation-range:entry 0% cover 30%,cover 0% cover 100%/, 'windows and cards open from the title bar');
  assert.match(guarded, /\.belfy-px\{[^}]*animation:pop-in ease-out both;animation-timeline:view\(\)/, 'the pixel Belfy pops');
  assert.match(guarded, /animation:settle ease-out both;animation-timeline:view\(\)/, 'text settles');
  const outside = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(outside, /animation-timeline/, 'no scroll timeline outside the motion block');
  assert.match(css, /@keyframes open\{from\{opacity:\.5;scale:1 \.94\}\}/, 'a short settle: half faded and a little flat, never fully hidden');
  assert.doesNotMatch(css, /@keyframes (open|settle|pop-in)\{[^}]*(rotate|wobble)/, 'no wobble');
  assert.match(css, /@supports not \(animation-timeline:view\(\)\)\{\s*\.js-reveal \.reveal\{opacity:0/, 'the script fade only runs where scroll timelines are missing');
});

test('a window you jump to from a link is shown at once, it never waits for the reveal while the page scrolls there', () => {
  assert.match(rule('.js-reveal .reveal:target'), /opacity:1;translate:none;transition:none/, 'shown with no fade, because the fade would start only once the browser knows the target and the page is busy by then');
});

test('the reveal is observed through an untransformed holder, so hiding a piece can never change what is watched', () => {
  assert.match(js, /\.map\(\(el\) => el\.parentElement\)/, 'the observer watches each reveal parent');
  assert.match(js, /entry\.target\.querySelectorAll\('\.reveal'\)/, 'and flips in on the reveals inside it');
  assert.doesNotMatch(js, /seen\.observe\(el\)/, 'the piece itself is not observed');
});

test('poking a seal or the ring button restarts its animation without a forced reflow', () => {
  assert.doesNotMatch(js, /offsetWidth;|void el\./, 'no read of layout just to restart a class');
  assert.match(js, /getAnimations\(/, 'the running animation is restarted directly');
});

test('the toy hop moves only for people who allow motion: one stepped hop when you poke a toy', () => {
  assert.match(motion, /\.hop\{animation:hop \.45s steps\(4,start\)\}/, 'a poke makes the toy hop');
  assert.match(css, /@keyframes hop\{40%\{translate:0 -\.6rem\}\}/);
  const rest = css.replace(/@keyframes [\w-]+\{[\s\S]*?\}\}?\n/g, '').replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(rest.replace(/animation:none/g, ''), /\.hop[^{]*\{[^}]*animation/, 'nothing outside the motion block animates it');
});

test('reduced motion switched on after load pauses every Rive player and keeps them paused on later wake ups', () => {
  assert.match(js, /const rest = \(canvas\) => pieces\.get\(canvas\)\?\.\[[^\]]*&& !still\.matches \? 'play' : 'pause'\]\(\);/, 'a player only plays while the visitor still allows motion');
  assert.match(js, /still\.addEventListener\('change', \(\) => pieces\.forEach\(\(_, canvas\) => rest\(canvas\)\)\);/, 'and the change itself pauses them all');
});
