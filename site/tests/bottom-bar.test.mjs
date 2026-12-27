import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, outsideMedia } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';

const bar = html.slice(html.indexOf('<nav class="taskbar"'), html.indexOf('</nav>', html.indexOf('<nav class="taskbar"')));
const onBar = bar.replace(/<div class="start-menu"[\s\S]*?<\/div>/, '');

test('John 2026-12-27, "make the bottom bar exactly like this": start, a divider, four little icons, a divider, then the calendar and the clock, and nothing else', () => {
  assert.deepEqual([...onBar.matchAll(/class="(start|grip|quick|quick speaker|tray|tray-clock)"/g)].map((m) => m[1]), ['start', 'grip', 'quick', 'quick', 'quick', 'quick speaker', 'grip', 'tray', 'tray-clock']);
  assert.deepEqual([...onBar.matchAll(/<img src="img\/(bar-[\w-]+)\.svg"/g)].map((m) => m[1]), ['bar-start', 'bar-globe', 'bar-mail', 'bar-notes', 'bar-dish', 'bar-calendar']);
  assert.match(onBar, />Start<\/button>/);
  assert.doesNotMatch(onBar, /class="[^"]*\btask\b/);
});

test('John 2026-12-27: the bar is plain white in light and dark, and the start button is flat with a thin edge and the one weight of the Win98 font, thickened by one pixel', () => {
  const look = declared('.taskbar');
  assert.equal(look.background, '#fff');
  assert.doesNotMatch(css, /\[data-mode=dark\][^{}]*\.(?:taskbar|start|tray)\b[^{}]*\{/);
  assert.equal(declared('.start').background, 'none');
  assert.deepEqual([declared('.start').font, declared('.start')['letter-spacing'], declared('.start')['text-shadow']], ['400 .875rem/1 var(--sans)', '1px', '1px 0']);
  assert.equal(declared('.start')['box-shadow'], 'inset -1px -1px #C0C0C0,inset 1px 1px #F0F0F0');
});

test('every little icon does one real thing, says it out loud, and is big enough for a thumb on a phone', () => {
  const quick = [...onBar.matchAll(/<(?:a|button) class="quick[^>]*>/g)].map((m) => m[0]);
  for (const q of quick) assert.match(q, /aria-label="[^"]+"/);
  assert.deepEqual(quick.slice(0, 3).map((q) => q.match(/href="([^"]+)"/)[1]), ['#top', 'mailto:hello@heybelfy.com', '#notes']);
  assert.ok(html.includes('id="top"'));
  assert.match(quick[3], /aria-pressed="true"/);
  const size = declared('.quick', outsideMedia);
  assert.equal(size['min-width'], '2.75rem');
  assert.equal(size['min-height'], '2.75rem');
});

test('the six window buttons moved into the start menu, so no part of the page got harder to reach', () => {
  const menu = bar.match(/<div class="start-menu"[\s\S]*?<\/div>/)[0];
  assert.deepEqual([...menu.matchAll(/<a class="task" href="#([\w-]+)">/g)].map((m) => m[1]), ['so-far', 'who', 'problem', 'fix', 'ask', 'notes']);
});

test('the start menu never offers the same window twice', () => {
  const menu = bar.match(/<div class="start-menu"[\s\S]*?<\/div>/)[0];
  const words = [...menu.matchAll(/<a [^>]*>([\s\S]*?)<\/a>/g)].map((m) => m[1].replace(/<[^>]*>/g, ''));
  assert.deepEqual(words, ['updates', 'what she does', 'so far', 'who it&#39;s for', 'the problem', 'the fix', 'the ask', 'notes']);
});

test('the clock reads like his picture, two digits, colon, two digits, AM or PM', () => {
  const clock = node();
  boot({ pieces: { '.tray-clock': clock } });
  assert.match(clock.textContent, /^\d\d:\d\d [AP]M$/);
});

test('the bar pictures are small pixel art drawn in code', () => {
  for (const name of ['start', 'globe', 'mail', 'notes', 'dish', 'calendar']) {
    const svg = readFileSync(new URL(`../img/bar-${name}.svg`, import.meta.url), 'utf8');
    assert.match(svg, /viewBox="0 0 16 16" shape-rendering="crispEdges"/);
    assert.ok(svg.length < 6000, `${name} is ${svg.length}`);
  }
});
