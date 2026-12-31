import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
import { flush } from './boot.mjs';
import { Gain } from './fake-audio.mjs';
import { createSound, wire } from '../sound.js';
import { PHOTO, SPOTS, at, belfy, fill, length, moves, part, parts, style, visit } from './alarm-room.mjs';

const SAYS = {
  idle: "no off button on your phone. tap belfy's head.",
  ringing: "it's ringing! find belfy and tap her head.",
  nope: 'nope, no off button here. go find belfy!',
  quiet: "it's quiet. press ring the alarm.",
  found: "you found her! ring it again and she'll hide somewhere new.",
};
const hiding = (spot) => `Belfy hiding behind the ${spot}: tap her head to stop the alarm`;
const OUT = 'Belfy out of hiding: tap to give her a squish';
const mornings = () => html.match(/<article class="tile tile-alarm[\s\S]*?<\/article>/)[0].replaceAll('&#39;', "'");
const everywhere = (check) => { for (const wide of Object.keys(PHOTO).map(Number)) for (const spot of SPOTS) for (const motion of [true, false]) check(at(wide, { spot, motion }), `${spot} at ${wide}${motion ? '' : ' with reduced motion'}`); };

test('John 2026-12-30, "you have to find Belfie, and she\'s hiding somewhere, and tap her to turn it off": the window says it in order, words, room, phone, one line, one button, and it is quiet when you arrive', () => {
  const room = mornings();
  assert.match(room, /<h3 id="alarm-title">you'd have to find her to stop it<\/h3>/);
  assert.match(room, /<div class="tile-body ring-scene" data-alarm="idle">\s*<div class="say">\s*<h2>a reason to get out of bed<\/h2>\s*<p>she can't do this yet\.<\/p>\s*<\/div>/);
  const order = ['say', 'place', 'try', 'waves l', 'alarm-phone', 'clock', 'waves r', 'alarm-say', 'drawn ring-btn'].map((name) => room.indexOf(`class="${name}"`));
  assert.ok(order.every((spot) => spot > 0), `a part is missing: ${order}`);
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
  assert.match(room, /<div class="place" data-spot="door"/, 'she starts behind the door');
  assert.equal(visit().line, SAYS.idle);
  assert.equal(visit().rings, 0);
});

test('John 2026-12-30: the phone, the ring button and Belfy are real buttons with a name, so a keyboard and a screen reader can play too, and the line is read out when it changes', () => {
  const room = mornings();
  const buttons = [...room.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)].map(([, attrs, body]) => ({ attrs, body, name: attrs.match(/aria-label="([^"]+)"/)?.[1] ?? body.match(/ alt="([^"]+)"/)?.[1] }));
  assert.deepEqual(buttons.map((b) => b.name), ['Belfy hiding behind the door: tap to give her a squish', 'your phone, 7:00 am', 'ring the alarm']);
  for (const { attrs, body, name } of buttons) {
    assert.match(attrs, /type="button"/, name);
    assert.doesNotMatch(attrs, /disabled|tabindex|aria-hidden/, name);
    assert.doesNotMatch(body, /<(?:p|div|h\d|button|a)\b/, `${name} holds only what a button may hold`);
  }
  assert.match(buttons[1].body, /src="img\/phone-blank\.webp" width="296" height="380" alt=""[\s\S]*src="img\/clock\.svg" width="764" height="210" alt=""/, 'his phone with his 7:00 on it');
  assert.deepEqual(room.match(/<[^>]*role="status"[^>]*>/g), ['<p class="alarm-say" role="status">']);
  assert.doesNotMatch(room.slice(room.indexOf('class="place"')), /<div[^>]*aria-hidden|<p[^>]*aria-hidden/, 'nothing you can press or hear is hidden from a screen reader');
});

for (const motion of [true, false]) {
  const how = motion ? '' : ', with reduced motion too';
  test(`John 2026-12-30: press ring and the phone rings until you tap her, then ring again for a new round${how}`, () => {
    const v = visit({ motion });
    for (let round = 0; round < 3; round++) {
      v.press('ring');
      assert.deepEqual([v.state, v.line, v.name], ['ringing', SAYS.ringing, hiding(v.spot)], `round ${round}`);
      v.press('belfy');
      assert.deepEqual([v.state, v.line, v.name], ['found', SAYS.found, OUT], `round ${round}`);
    }
  });

  test(`John 2026-12-30, "you can't turn it off on your phone": tapping the phone or pressing ring again never stops it and never moves her${how}`, () => {
    const v = visit({ motion });
    v.press('ring');
    const { spot } = v;
    for (let i = 0; i < 20; i++) {
      v.press('phone');
      assert.deepEqual([v.state, v.spot, v.line, v.name], ['ringing', spot, SAYS.nope, hiding(spot)], `tap ${i} on the phone`);
      v.press('ring');
      assert.deepEqual([v.state, v.spot, v.line, v.name], ['ringing', spot, SAYS.ringing, hiding(spot)], `press ${i} on ring`);
    }
    v.press('belfy');
    assert.equal(v.state, 'found', 'only she stops it');
  });
}

test('John 2026-12-30: when nothing rings, the phone says it is quiet and nothing starts, and a tap on Belfy is only a squish', () => {
  const v = visit();
  for (const state of ['idle', 'found']) {
    const { spot } = v;
    v.press('phone');
    assert.deepEqual([v.state, v.spot, v.line], [state, spot, SAYS.quiet]);
    v.she.classList.remove('squish');
    v.press('belfy');
    assert.deepEqual([v.state, v.spot], [state, spot]);
    assert.ok(v.she.classList.contains('squish'), `${state}: she squishes`);
    v.press('ring');
    v.press('belfy');
  }
});

test('John 2026-12-30: nothing times it out: every timer, frame and animation can finish and it still rings', async () => {
  const waiting = [];
  const wait = (fn) => waiting.push(fn);
  const running = ['shake', 'flash', 'beep'].map((animationName) => ({ animationName, currentTime: 9000, playState: 'finished', effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: Promise.resolve() }));
  const v = visit({ running, extra: { setTimeout: wait, setInterval: wait, requestAnimationFrame: wait, requestIdleCallback: wait, clearTimeout() {}, clearInterval() {}, cancelAnimationFrame() {} } });
  v.press('ring');
  const { spot } = v;
  for (let i = 0; i < 20; i++) {
    for (const fn of waiting.splice(0)) fn(1e9);
    for (const piece of [...Object.values(v.pieces)]) for (const type of ['animationiteration', 'animationend', 'transitionend']) piece.fire(type, { target: piece });
    v.ctx.currentTime += 3600;
    await flush();
  }
  assert.deepEqual([v.state, v.spot, v.line, v.rings], ['ringing', spot, SAYS.ringing, 1]);
});

test('John 2026-12-30: she never hides in the same spot twice in a row, not even the one you saw her in first, and over many rounds she uses them all', () => {
  for (const roll of [undefined, 0, 0.5, 1 - Number.EPSILON]) {
    const v = visit({ extra: roll === undefined ? {} : { Math: Object.assign(Object.create(Math), { random: () => roll }) } });
    const seen = [v.spot];
    for (let round = 0; round < 60; round++) {
      v.press('ring');
      assert.ok(SPOTS.includes(v.spot), `${v.spot} is not a spot in the room`);
      assert.notEqual(v.spot, seen.at(-1), `round ${round}`);
      seen.push(v.spot);
      v.press('belfy');
    }
    if (roll === undefined) assert.deepEqual([...new Set(seen.slice(1))].sort(), SPOTS);
  }
});

test('John 2026-12-30: every press on ring brings the room into view, so on a phone you see where she hides', () => {
  const v = visit();
  v.press('ring');
  v.press('ring');
  assert.deepEqual(v.place.scrolled, ['{"block":"nearest"}', '{"block":"nearest"}']);
  assert.equal(html.match(/<div class="place" data-spot[\s\S]*?<\/div>\s*<div class="try">\s*<div class="clock-row">/)?.length, 1, 'and the phone comes right under the room');
  for (const wide of [320, 375]) {
    const now = at(wide, { alarm: 'ringing' });
    const phone = length(style(part('alarm-phone'), now).width, now.photo, part('alarm-phone'), now) * 380 / 296;
    assert.ok(now.photo * 0.6 + phone + 16 <= 568 - 44 - 44, `${wide}: the room and the phone fit on a short phone together`);
  }
});

const TUCKED = { door: ['right', 114.4], bed: ['bottom', 59.2], wall: ['left', 46] };
test('John 2026-12-30: each spot has its own place, and she is tucked behind something in the photo there: the door frame, the edge of the bed or the other door frame, with a good part of her always peeking out', () => {
  const places = new Set();
  everywhere((now, where) => {
    for (const alarm of now.spot === 'door' ? ['idle', 'ringing'] : ['ringing']) {
      const she = belfy({ ...now, alarm });
      const unit = now.photo / 160;
      const [side, line] = TUCKED[now.spot];
      assert.ok(Math.abs(she.cut[side] / unit - line) <= 1, `${where}: she is cut at ${(she.cut[side] / unit).toFixed(1)}, the edge she hides behind is at ${line}`);
      const half = she.wide / 2;
      const edge = { left: she.x - half, top: she.y - half, right: she.x + half, bottom: she.y + half };
      for (const other of ['left', 'top', 'right', 'bottom'].filter((s) => s !== side)) assert.ok(['left', 'top'].includes(other) ? she.cut[other] <= edge[other] : she.cut[other] >= edge[other], `${where}: nothing cuts her ${other} side`);
      const shows = she.body.wide * she.body.tall / she.wide ** 2;
      assert.ok(shows >= 0.45 && shows <= 0.75, `${where}: ${Math.round(shows * 100)}% of her shows`);
      places.add(`${now.spot} ${Math.round(she.x / unit)} ${Math.round(she.y / unit)}`);
    }
  });
  assert.equal(places.size, 3, [...places].join());
});

test('John 2026-12-30: wherever she hides, at least 44 by 44px of her can be tapped at 320, 375, 820 and 1440 wide', () => {
  const small = [];
  everywhere((now, where) => {
    for (const alarm of ['ringing', 'found']) {
      const { tap } = belfy({ ...now, alarm });
      if (Math.min(tap.wide, tap.tall) < 44) small.push(`${where}, ${alarm}: ${tap.wide.toFixed(1)} by ${tap.tall.toFixed(1)}px`);
    }
  });
  assert.deepEqual(small, []);
});

test('John 2026-12-30: when you find her all of her comes out to the same free spot in the room, upright, wherever she hid', () => {
  everywhere((now, where) => {
    const she = belfy({ ...now, alarm: 'found' });
    const unit = now.photo / 160;
    assert.deepEqual([she.x / unit, she.y / unit].map(Math.round), [94, 44], where);
    assert.ok(she.body.wide >= she.wide - 0.01 && she.body.tall >= she.wide - 0.01, `${where}: nothing cuts her`);
    assert.deepEqual([fill('var(--turn)', part('belfy-px'), { ...now, alarm: 'found' }), fill('var(--grow)', part('belfy-px'), { ...now, alarm: 'found' })], ['0deg', '1'], `${where}: she never flips or spins`);
  });
});

test('John 2026-12-30: her shadow is on the floor behind the door and when she is out, and never floats on the bed or the wall', () => {
  everywhere((now, where) => {
    const unit = now.photo / 160;
    for (const alarm of ['ringing', 'found']) for (const focus of [false, true]) {
      const { shadow } = belfy({ ...now, alarm, focus });
      if (alarm === 'ringing' && now.spot !== 'door') assert.equal(shadow.shows, 0, `${where}${focus ? ' on a keyboard' : ''}: no shadow`);
      else {
        assert.ok(shadow.shows > 0, `${where}, ${alarm}: her shadow shows`);
        assert.ok(Math.abs(shadow.at / unit - 82) <= 0.5, `${where}, ${alarm}: her shadow is at ${(shadow.at / unit).toFixed(1)}, the floor is at 82`);
      }
    }
  });
});

test('John 2026-12-30: a keyboard that lands on her shows all of her and her ring, in every spot', () => {
  everywhere((now, where) => {
    for (const alarm of ['idle', 'ringing', 'found']) {
      const { body, wide } = belfy({ ...now, alarm, focus: true });
      assert.ok(body.wide >= wide - 0.01 && body.tall >= wide - 0.01, `${where}, ${alarm}`);
      const look = style(part('belfy-px'), { ...now, alarm, focus: true });
      assert.match(look.outline, /^3px solid/, `${where}, ${alarm}`);
      assert.equal(look['clip-path'] ?? 'none', 'none', `${where}, ${alarm}: her ring is not cut`);
    }
  });
});

test('John 2026-12-30: with reduced motion nothing in the window moves in any state, she is just there, and the 7:00 stays pink while it rings', () => {
  for (const wide of [320, 1440]) for (const spot of SPOTS) for (const alarm of ['idle', 'ringing', 'found']) {
    const now = at(wide, { motion: false, spot, alarm });
    for (const n of parts) for (const drawn of ['', '::before', '::after']) {
      assert.deepEqual(moves(n, now, drawn), [], `${n.attrs.class ?? n.tag}${drawn} moves while ${alarm}`);
      assert.match(style(n, now, drawn).transition ?? 'none', /^none$/, `${n.attrs.class ?? n.tag}${drawn} slides while ${alarm}`);
    }
    const face = fill(style(part('clock'), now, '::before').background, part('clock'), now, '::before');
    assert.equal(face, alarm === 'ringing' ? '#FFA9BF' : '#DDE2FC', `the 7:00 while ${alarm}`);
  }
});

test('John 2026-12-30: the phone rings again and again, one ring and never two, and stops at once when she is found', () => {
  const v = visit();
  for (let round = 0; round < 10; round++) {
    v.press('ring', { pointerType: round % 2 ? 'touch' : 'mouse' });
    assert.equal(v.rings, 1, `round ${round}: it rings`);
    const [loop] = v.loops;
    v.ctx.currentTime += 600;
    v.press('ring');
    v.press('phone');
    assert.deepEqual(v.loops, [loop], `round ${round}: ten minutes later the same ring is still going`);
    v.press('belfy');
    assert.equal(v.rings, 0, `round ${round}: quiet`);
    assert.ok(loop.stops.every((t) => t === undefined || t <= v.ctx.currentTime + 0.1), `round ${round}: at once`);
  }
});

test('John 2026-12-30: the ring sounds like a phone, soft beeps with a rest after them, and it loops without a click', () => {
  const v = visit();
  v.press('ring');
  const [{ buffer, out }] = v.loops;
  const wave = buffer.getChannelData(0);
  const loudest = wave.reduce((most, x) => Math.max(most, Math.abs(x)), 0);
  let gain = loudest;
  let [next] = out;
  for (; next !== v.master; [next] = next.out) {
    assert.ok(next, 'it goes through the one volume, so the speaker button can mute it');
    if (next instanceof Gain) gain *= Math.max(...next.gain.calls.map((c) => c[1]));
  }
  assert.ok(gain > 0.02 && gain <= 0.6, `as soft as the other sounds: ${gain.toFixed(2)}`);
  assert.ok(buffer.duration >= 1 && buffer.duration <= 3, `${buffer.duration} seconds before it starts over`);
  const slice = Math.round(buffer.sampleRate * 0.02);
  const loud = Array.from({ length: Math.floor(wave.length / slice) }, (_, i) => wave.subarray(i * slice, (i + 1) * slice).some((x) => Math.abs(x) > loudest * 0.1));
  assert.ok(loud.filter((on, i) => on && !loud[i - 1]).length >= 2, 'two beeps or more');
  assert.ok(loud.filter((on) => !on).length / loud.length >= 0.3, 'and a rest between the rings');
  assert.ok(Math.abs(wave[0]) < 0.05 && Math.abs(wave.at(-1)) < 0.05, 'it starts and ends quiet');
});

test('John 2026-12-30: hiding the tab silences the phone, coming back brings the ring back, and not if you found her', () => {
  const v = visit();
  v.press('ring');
  for (let i = 0; i < 3; i++) {
    v.hide(true);
    assert.deepEqual([v.rings, v.state], [0, 'ringing'], 'silent, but not found');
    v.hide(false);
    assert.equal(v.rings, 1, 'back in the tab it rings again');
  }
  v.press('belfy');
  v.hide(true);
  v.hide(false);
  assert.equal(v.rings, 0, 'it stays quiet after she is found');
  const away = visit();
  away.hide(true);
  away.press('ring');
  assert.equal(away.rings, 0, 'a hidden tab never starts to ring');
  away.hide(false);
  assert.equal(away.rings, 1);
});

test('John 2026-12-30: the speaker button mutes the ringing phone, brings it back in the middle of a ring, and a saved mute stays muted', () => {
  const v = visit();
  v.press('ring');
  v.mute();
  assert.deepEqual([v.rings, v.state], [0, 'ringing']);
  v.mute();
  assert.equal(v.rings, 1, 'the sound is back and it is still one ring');
  v.mute();
  v.press('belfy');
  v.mute();
  assert.equal(v.rings, 0, 'found while muted: nothing rings when the sound comes back');
  const saved = visit({ saved: 'off' });
  saved.press('ring');
  assert.deepEqual([saved.rings, saved.state], [0, 'ringing'], 'a silent game still works');
  saved.mute();
  assert.equal(saved.rings, 1);
});

test('John 2026-12-30: a ring that starts before the browser lets the page make sound breaks nothing, and is heard from the next touch on', () => {
  const v = visit();
  v.bareClick('ring');
  assert.deepEqual([v.state, v.rings], ['ringing', 0]);
  v.press('phone');
  assert.equal(v.rings, 1);
  v.press('belfy');
  assert.equal(v.rings, 0);
});

test('John 2026-12-30: a page with no alarm on it loses no sound and breaks nothing', () => {
  const v = visit({ alarm: false });
  v.hide(true);
  v.hide(false);
  v.mute();
  v.mute();
  assert.equal(v.loops.length, 0);
  assert.ok(v.nodes > 0, 'the other sounds still play');
  const doc = { hidden: false, addEventListener() {}, removeEventListener() {}, querySelector: (sel) => (sel === '.speaker' ? { setAttribute() {} } : undefined), querySelectorAll: () => [] };
  assert.doesNotThrow(() => wire(doc, createSound(class {}, null), class { observe() {} }));
});

test('John 2026-12-30: the phone is the only thing that rings: finding her, squishing her and tapping the phone add no sound of their own', () => {
  for (const pointerType of ['mouse', 'touch']) {
    const v = visit();
    v.press('ring', { pointerType });
    const { nodes } = v;
    v.press('phone', { pointerType });
    v.press('belfy', { pointerType });
    v.press('belfy', { pointerType });
    v.press('phone', { pointerType });
    assert.equal(v.nodes, nodes, pointerType);
    const early = visit();
    early.engine.unlock();
    const ready = early.nodes;
    early.press('belfy', { pointerType });
    early.press('phone', { pointerType });
    assert.equal(early.nodes, ready, `${pointerType}: silent before the first ring too`);
  }
});

test('John 2026-12-30: the words are honest and few: she can\'t do this yet, nothing is called real, nobody is checked on, and no one says a phone can\'t be silenced', () => {
  const v = visit();
  const lines = [mornings().replace(/<img[^>]*alt="([^"]*)"[^>]*>/g, ' $1 ').replace(/<[^>]+>/g, ' '), ...mornings().match(/aria-label="[^"]+"/g), v.line];
  const said = (name) => { v.press(name); lines.push(v.line, v.name); };
  for (const name of ['phone', 'ring', 'phone', 'ring', 'belfy', 'phone', 'ring']) said(name);
  assert.deepEqual([...new Set(lines.filter((line) => Object.values(SAYS).includes(line)))].sort(), Object.values(SAYS).sort(), 'every line was heard');
  for (const line of lines) {
    assert.doesNotMatch(line, /\breal(?:ly)?\b|\bcheck(?:s|ed|ing)?(?: up)? on\b|[\u2013\u2014]|\bhums?\b/i, line);
    assert.doesNotMatch(line, /(?:can't|cannot|never|won't) (?:be )?(?:turn(?:ed)?|switch(?:ed)?|silenced?|stop(?:ped)?|muted?)/i, line);
  }
  for (const line of Object.values(SAYS)) {
    assert.equal(line, line.toLowerCase(), 'lowercase like the other windows');
    assert.ok(line.split(' ').length <= 12, `few words: ${line}`);
  }
});
