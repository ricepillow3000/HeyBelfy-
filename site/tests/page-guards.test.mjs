import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html, css, js } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node, flush } from './boot.mjs';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';

const worker = sayingYes(site);

const workerSource = readFileSync(new URL('../worker.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');

const sealBoot = ({ box = { left: 100, right: 180, top: 200, bottom: 290 }, desk = { left: 0, right: 1440, top: 0, bottom: 800 }, moved = false } = {}) => {
  const style = {};
  const seal = node({
    moved,
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; }, removeProperty: (k) => { delete style[k]; } },
    getAnimations: () => [],
    getBoundingClientRect: () => {
      const [dx, dy] = [parseFloat(style['--dx']) || 0, parseFloat(style['--dy']) || 0];
      return { left: box.left + dx, right: box.right + dx, top: box.top + dy, bottom: box.bottom + dy };
    },
    closest: (sel) => (sel === '.hero, .tile-body' ? { getBoundingClientRect: () => desk } : null),
    setPointerCapture() {},
    removeEventListener() {},
  });
  const env = boot({ lists: { '.hero .toy, .hero .time-machine, .px-seal': [seal] } });
  const key = (k) => seal.fire('keydown', { key: k });
  const drag = (from, to) => {
    const down = { pointerType: 'mouse', button: 0, pointerId: 1, clientX: from[0], clientY: from[1] };
    seal.fire('pointerdown', down);
    seal.fire('pointermove', { ...down, clientX: to[0], clientY: to[1] });
    seal.fire('pointerup', down);
  };
  return { env, seal, style, key, drag };
};

test('R7-1: the pixel seal moves 16px left, right, up and down by arrow keys, and a step sideways never shifts it up or down', () => {
  const m = sealBoot();
  m.key('ArrowRight');
  assert.equal(m.style['--dx'], '16px', 'right');
  assert.equal(m.style['--dy'], '0px', 'a sideways step stays level');
  m.key('ArrowLeft');
  m.key('ArrowLeft');
  assert.equal(m.style['--dx'], '-16px', 'left');
  m.key('ArrowUp');
  assert.equal(m.style['--dy'], '-16px', 'up');
  m.key('ArrowDown');
  m.key('ArrowDown');
  assert.equal(m.style['--dy'], '16px', 'down');
});

test('R7-1: a pixel seal that starts 40px below the window bottom is never pushed further down', () => {
  const m = sealBoot({ desk: { left: 0, right: 1440, top: 0, bottom: 250 } });
  m.key('ArrowDown');
  assert.equal(parseFloat(m.style['--dy']) || 0, 0, 'by keys');
  m.drag([140, 240], [140, 280]);
  assert.equal(parseFloat(m.style['--dy']) || 0, 0, 'by mouse');
});

test('R7-1: a 40px mouse drag moves the pixel seal exactly 40px, sideways and up', () => {
  const m = sealBoot();
  m.drag([140, 240], [180, 240]);
  assert.equal(m.style['--dx'], '40px');
  m.drag([140, 240], [140, 200]);
  assert.equal(m.style['--dy'], '-40px');
});

test('R7-8 and John 2026-12-27: the pixel seal lives in the stickers window, so the arrow keys stop at the bottom and the left edge of it, at exactly those edges', () => {
  const m = sealBoot();
  for (let i = 0; i < 80; i++) m.key('ArrowDown');
  assert.equal(m.style['--dy'], '510px', 'the window bottom is 800 and the box bottom 290');
  for (let i = 0; i < 80; i++) m.key('ArrowLeft');
  assert.equal(m.style['--dx'], '-100px', 'the box left is 100, so it can go 100px left');
});

test('R7-7 a03 a04: the join button is off while saving, back on after a join, and back on after an error', async () => {
  for (const reply of [{ ok: true, json: async () => ({ message: 'ok' }) }, { ok: false, json: async () => ({ error: 'no' }) }, null]) {
    let answer;
    const wait = new Promise((r) => { answer = r; });
    const env = boot({ fetch: () => wait.then(() => { if (!reply) throw new Error('offline'); return reply; }) });
    env.form.fire('submit');
    await flush();
    assert.equal(env.button.disabled, true, 'off while the request is out');
    answer();
    await flush();
    assert.equal(env.button.disabled, false, `on again after ${reply ? (reply.ok ? 'a join' : 'an error reply') : 'a network error'}`);
  }
});

test('R7-7 a20: a toy that was just dragged does not hop when the drag ends, a plain press hops it', () => {
  const run = (moved) => {
    const toy = node({ moved, getAnimations: () => [], classList: Object.assign(node().classList, { *[Symbol.iterator]() { yield 'toy'; yield 'toy-mine'; } }) });
    const env = boot({ lists: { '.secret': Array.from({ length: 6 }, () => node()) } });
    env.windowEvents.click[0]({ target: { closest: (sel) => (sel === '.prop, .time-machine, .px-seal, .toy, .gif' ? toy : null) } });
    return toy.classList.contains('hop');
  };
  assert.equal(run(false), true, 'a press hops it');
  assert.equal(run(true), false, 'a drop does not');
});

test('R7-7 w08: a bot that fills the trap field gets the same happy reply even with no email at all', async () => {
  const WAITLIST = { m: new Map(), get: async () => null, put: async (k, v) => { WAITLIST.m.set(k, v); } };
  const send = (body, form) => worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': form ? 'application/x-www-form-urlencoded' : 'application/json' }, body: form ? new URLSearchParams(body).toString() : JSON.stringify(body) }), { WAITLIST });
  const real = await send({ email: 'real@b.co' });
  const bot = await send({ website: 'http://spam' });
  assert.equal(bot.status, real.status);
  assert.deepEqual(await bot.json(), await real.json());
  const botForm = await send({ website: 'http://spam' }, true);
  const realForm = await send({ email: 'x@b.co' }, true);
  assert.equal(botForm.status, realForm.status);
  assert.equal(botForm.headers.get('location'), realForm.headers.get('location'));
  assert.equal(WAITLIST.m.size, 2, 'only the two real joins were saved');
});

test('R7-2: one short line stays under the form, privacy and terms both keep the mail promise and the way off, and the worker saves only the email and the two times', () => {
  const words = (text) => text.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'");
  assert.equal(words(html.match(/<p class="privacy">([\s\S]*?)<\/p>/)[1]), "by joining, you're 13+ and agree to our terms and privacy.");
  for (const page of ['privacy.html', 'terms.html']) {
    const text = words(readFileSync(new URL(`../${page}`, import.meta.url), 'utf8'));
    assert.match(text, /we email you a link first/, page);
    assert.match(text, /To leave the list, email hello@heybelfy\.com/, page);
  }
  assert.doesNotMatch(words(html), /your answer/);
  assert.match(workerSource, /\{ email, createdAt: new Date\(asked\.at\)\.toISOString\(\), \.\.\.readEntry\(saved\[at\]\) \};\n.*JSON\.stringify\(\{ \.\.\.entry, confirmedAt: new Date\(\)\.toISOString\(\) \}\)/, 'the worker saves those three things and nothing else');
  assert.doesNotMatch(workerSource, /USES|body\.use/, 'no leftover answer field');
});

test('R7-3: no picture points at a file that is not in the site folder, and the photo slots are gone', () => {
  const missing = [...html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)].map((m) => m[1]).filter((src) => !/^https?:/.test(src) && !existsSync(new URL(`../${src}`, import.meta.url)));
  assert.deepEqual(missing, []);
  for (const [name, text] of [['index.html', html], ['style.css', css], ['app.js', js]]) assert.doesNotMatch(text, /photo-slot|polaroid|clipping\b|godot-dec9|john-cat/, name);
});

test('R7-8: the old optional label and the select leftovers are gone, the worker still takes a use field', () => {
  assert.doesNotMatch(css, /\.optional/);
  assert.doesNotMatch(css, /input, select|select\{/);
  assert.doesNotMatch(js, /input, select|select, textarea/);
  assert.doesNotMatch(html, /<\/div>\s*\n\s*\n\s*<\/div>\s*\n\s*<\/section>\s*\n<\/main>/, 'no stray closing div before the end of the join section');
});

test('R7-8: every landmark has its own name, so a reader never hears two regions called the same', () => {
  const names = [...html.matchAll(/<(?:section|nav|aside|footer|header|main)\b[^>]*\saria-label="([^"]+)"/g)].map((m) => m[1]);
  const labelled = [...html.matchAll(/<section\b[^>]*aria-labelledby="([^"]+)"/g)].map((m) => html.match(new RegExp(`id="${m[1]}"[^>]*>([^<]+)<`))?.[1]);
  const all = [...names, ...labelled].filter(Boolean);
  assert.deepEqual(all.filter((n, i) => all.indexOf(n) !== i), []);
});

test('R7-5: a phone rule that hides something is never undone by a later plain rule of the same weight', () => {
  const heads = [...new Set(css.match(/@media \(max-width:[\d.]+rem\)\{/g))];
  assert.ok(heads.length >= 1);
  let checked = 0;
  for (const head of heads) {
    for (let at = css.indexOf(head); at >= 0; at = css.indexOf(head, at + 1)) {
      let depth = 0;
      let end = at;
      for (let i = css.indexOf('{', at); i < css.length; i++) {
        if (css[i] === '{') depth++;
        if (css[i] === '}' && --depth === 0) { end = i; break; }
      }
      const hidden = [...css.slice(at, end).matchAll(/(?:^|[{}])\s*([^{}@]+)\{[^{}]*\bdisplay:none[^{}]*\}/g)].flatMap((m) => m[1].split(',').map((s) => s.trim())).filter((s) => /^\.[\w-]+$/.test(s));
      const later = css.slice(end);
      for (const sel of hidden) {
        checked++;
        const wearers = [...html.matchAll(/<(\w+)\b[^>]*class="([^"]*)"/g)].filter((m) => m[2].split(/\s+/).includes(sel.slice(1))).map((m) => m.index);
        const spots = [['<div class="start-menu"', '</ul>'], ['<form', '</form>'], ['<div class="actions">', '</div>']].map(([a, b]) => [html.indexOf(a), html.indexOf(b, html.indexOf(a))]).filter(([a]) => a >= 0);
        assert.deepEqual(wearers.filter((at) => spots.some(([a, b]) => at > a && at < b)), [], `${sel} is hidden on phones but worn by something in the start menu, the form or the hero buttons`);
        const mates = new Set([...html.matchAll(/<\w+[^>]*\sclass="([^"]*)"/g)].map((m) => m[1].split(/\s+/)).filter((c) => c.includes(sel.slice(1))).flat());
        const shown = [...later.matchAll(/(?:^|[{}])\s*([^{}@]+)\{([^{}]*)\}/g)].filter((m) => m[1].split(',').map((s) => s.trim()).some((s) => /^\.[\w-]+$/.test(s) && mates.has(s.slice(1))) && /\bdisplay:(?!none)/.test(m[2]));
        assert.deepEqual(shown.map((m) => m[0].trim()), [], `${sel} is hidden in ${head} but a later rule on the same element shows it again`);
      }
    }
  }
  assert.ok(checked >= 1, `${checked} hiding rules checked`);
});

test('R7-6: a picture that Rive took over is hidden, so nothing is drawn twice', () => {
  assert.equal(declared('.rive-on>img').visibility, 'hidden');
  assert.equal(declared('.stick.rive-on .clip').opacity, '0');
  assert.equal(declared('.stick.rive-on .clip').animation, 'none', 'and the hidden picture stands still');
});
