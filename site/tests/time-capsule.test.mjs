import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js, outsideMedia } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { boot, node, flush } from './boot.mjs';
import { readFileSync } from 'node:fs';

const KEY = 'heybelfy-joined';
const BEFORE = "Join the list and I'll keep the day you joined.";
const worker = readFileSync(new URL('../worker.js', import.meta.url), 'utf8');

const setup = ({ fetch, ...rest } = {}) => {
  const phone = node();
  const note = node({ textContent: LABEL });
  return { phone, note, ...boot({ fetch, pieces: { '.nokia': phone, '.nokia-note': note }, ...rest }) };
};
const answer = (ok) => async () => ({ ok, json: async () => ({ message: 'saved', error: 'nope' }) });
const send = async (env) => { env.form.fire('submit'); await flush(); };
const press = (env) => { env.phone.fire('click'); return env.note.textContent; };

test('a join that fails saves nothing: not on a server no, not on a network error', async () => {
  for (const fetch of [answer(false), async () => { throw new TypeError('offline'); }]) {
    const env = setup({ fetch });
    await send(env);
    assert.deepEqual(env.storage, {});
  }
});

test('a join that works saves the join time once, as a date string, and never the email', async () => {
  const env = setup({ fetch: answer(true) });
  await send(env);
  const saved = env.storage[KEY];
  assert.ok(Math.abs(Date.parse(saved) - Date.now()) < 5000, `saved ${saved}`);
  assert.doesNotMatch(saved, /@/);
  assert.deepEqual(Object.keys(env.storage), [KEY]);
  const first = new Date(Date.now() - 5 * 86_400_000).toISOString();
  env.storage[KEY] = first;
  await send(env);
  assert.equal(env.storage[KEY], first, 'the first day is the one we keep');
});

const LABEL = 'press me: time capsule';
const joinedAt = (h, m) => {
  const when = new Date(Date.now() - 2 * 86_400_000);
  when.setHours(h, m, 0, 0);
  const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  return { iso: when.toISOString(), day: `${when.getDate()} ${months[when.getMonth()]} ${when.getFullYear()}` };
};

test('the phone says the day and time you joined, like 10 Dec 2026 at 7:42 PM, on a 12 hour clock with a zero in the minutes', () => {
  for (const [h, m, text] of [[19, 42, '7:42 PM'], [0, 5, '12:05 AM'], [9, 0, '9:00 AM'], [12, 30, '12:30 PM'], [23, 59, '11:59 PM']]) {
    const { iso, day } = joinedAt(h, m);
    assert.equal(press(setup({ storage: { [KEY]: iso } })), `You joined on ${day} at ${text}`);
  }
});

test('after the note closes the label goes back to press me: time capsule, joined or not', () => {
  for (const storage of [{}, { [KEY]: joinedAt(19, 42).iso }]) {
    const env = setup({ storage });
    press(env);
    assert.notEqual(env.note.textContent, LABEL);
    assert.equal(press(env), LABEL);
  }
});

test('a Nokia press while the matterhorn sticker hides the note never writes the label: close the sticker and the label is back', () => {
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const sticker = node({ hidden: true, querySelector: () => node({ textContent: 'matterhorn words' }) });
  const env = boot({ storage: { [KEY]: joinedAt(21, 0).iso }, pieces: { '.nokia': phone, '.nokia-note': note, '.word-note': sticker, '#note-hero': slot }, extra: { getComputedStyle: (e) => (e === note && !sticker.hidden ? { display: 'none' } : { display: 'block', position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  for (const key of 'matterhorn') env.windowEvents.keydown.forEach((fn) => fn({ key, target: { closest: () => null } }));
  assert.equal(sticker.hidden, false);
  phone.fire('click');
  assert.match(slot.textContent, /at 9:00 PM$/);
  sticker.fire('click', { target: { closest: () => true } });
  assert.equal(note.textContent, LABEL);
});

test('before joining, or with bad or blocked storage, the phone gives the join line', () => {
  assert.equal(press(setup()), BEFORE);
  assert.equal(press(setup({ storage: { [KEY]: 'not a date' } })), BEFORE);
  assert.equal(press(setup({ storage: { [KEY]: '' } })), BEFORE);
  assert.equal(press(setup({ brokenStorage: true })), BEFORE);
});

test('a blocked storage never breaks a join: the thank you still shows', async () => {
  const env = setup({ fetch: answer(true), brokenStorage: true });
  await send(env);
  assert.equal(press(env), BEFORE);
});

test('the save sits only inside the res.ok branch, and the server sees nothing new', () => {
  const ok = js.slice(js.indexOf('if (res.ok) {'), js.indexOf('} else {', js.indexOf('if (res.ok) {')));
  assert.match(ok, /localStorage\.setItem\(JOINED,/);
  assert.equal(js.split('setItem(JOINED,').length - 1, 1);
  assert.match(js, /const JOINED = 'heybelfy-joined';/);
  assert.equal(js.split('fetch(form.action').length - 1, 1, 'still one post, to the same place');
  assert.doesNotMatch(worker, /heybelfy-joined|localStorage/, 'worker.js knows nothing about it');
  assert.match(js, /body: JSON\.stringify\(Object\.fromEntries\(new FormData\(form\)\)\)/, 'the body is the form and nothing else');
});

test('the time capsule is a real labelled button with a flat pixel Nokia in logo colours, and a note that always has words', () => {
  const art = html.match(/<button class="nokia"[^>]*>[\s\S]*?<\/button>/)?.[0] ?? '';
  assert.match(art, /type="button"/);
  assert.match(art, /aria-label="[^"]*time capsule[^"]*"/i);
  assert.match(art, /aria-describedby="nokia-note"/);
  const fills = new Set([...art.matchAll(/fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]));
  assert.deepEqual([...fills].sort(), ['#141C33', '#23207A', '#6086F2', '#87A0FF', '#CFE2FA', '#FF9DB8'].sort(), 'body, screen, pixels, keys, antenna and call key');
  assert.match(art, /shape-rendering="crispEdges"/);
  assert.match(html, /<p class="nokia-note" id="nokia-note" role="status">[^<]+<\/p>/, 'a live note that already says something');
});

test('the capsule is a layer over the hero that lets every touch through to the page, the Nokia shows from tablets up and the matterhorn on every width', () => {
  const layer = declared('.capsule', outsideMedia);
  assert.equal(layer.position, 'absolute', 'on a tablet or laptop; phones lay the toys in a row instead');
  assert.equal(layer.inset, '0');
  assert.equal(layer['pointer-events'], 'none');
  assert.equal(declared('.capsule>*')['pointer-events'], 'auto', 'its pieces still take presses');
  assert.equal(declaredAt('.nokia', 23.4).display, 'grid', 'the Nokia is a 44px button at the bottom right of a phone hero');
  for (const sel of ['.nokia', '.nokia-note']) {
    if (sel === '.nokia-note') assert.equal(declaredAt(sel, 23.4).display, 'none', `${sel} waits for a bigger screen than a phone`);
    for (const rem of [48, 63.9]) if (sel === '.nokia-note') assert.equal(declaredAt(sel, rem).display, 'none', `${sel} lives in the message slot below 64rem`);
    for (const rem of [64, 79.9, 80]) assert.equal(declaredAt(sel, rem).display, sel === '.nokia' && rem >= 64 ? 'grid' : 'block', `${sel} shows at ${rem}rem`);
  }
  assert.equal(declaredAt('.nokia svg', 48).height, '4.3125rem', 'a tablet sized Nokia');
  assert.equal(declaredAt('.nokia svg', 23.4).height, '2.875rem', 'and a smaller one on a phone');
  assert.equal(declaredAt('.nokia', 48).top, 'var(--my)');
  assert.equal(declaredAt('.nokia', 48).right, 'var(--mx)');
  assert.equal(declaredAt('.mountain', 23.4).top, 'var(--my)');
  assert.equal(declaredAt('.mountain', 23.4).left, 'var(--mx)');
  assert.equal(declaredAt('.nokia-note', 48).width, 'max-content', 'the label is one line on a tablet');
  assert.equal(declaredAt('.nokia-note', 90).width, 'max-content', 'on a laptop it is one line, centred over the tile');
  assert.notEqual(declared('.mountain', outsideMedia).display, 'none');
});

test('pressing the Nokia lights it up and opens its note: on a laptop the note opens beside it, on a phone it shows in the one reserved message slot, a join message gives way to it, and a save in progress does not', () => {
  const env = setup();
  const attrs = {};
  env.phone.setAttribute = (k, v) => { attrs[k] = v; };
  env.phone.fire('click');
  assert.equal(attrs['aria-pressed'], 'true', 'first press: lit');
  assert.equal(env.note.flags['data-open'], true, 'and the note is open');
  env.phone.fire('click');
  assert.equal(attrs['aria-pressed'], 'false', 'second press: back to rest');
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const pressed = {};
  phone.setAttribute = (k, v) => { pressed[k] = v; };
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '#note-hero': slot }, extra: { getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.state, pressed['aria-pressed'], note.flags?.['data-open']], [BEFORE, 'capsule', 'true', undefined], 'on a phone the note shows in the slot');
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.state, pressed['aria-pressed']], ['', undefined, 'false'], 'and the second press clears the slot');
  for (const state of ['ok', 'error']) {
    slot.dataset.state = state;
    slot.textContent = 'You are on the list';
    phone.fire('click');
    assert.deepEqual([slot.textContent, slot.dataset.state, pressed['aria-pressed']], [BEFORE, 'capsule', 'true'], `a ${state} message in the slot gives way to the note`);
    phone.fire('click');
    assert.deepEqual([slot.textContent, slot.dataset.state, pressed['aria-pressed']], ['', undefined, 'false'], 'and the second press closes it');
  }
  slot.dataset.state = 'busy';
  slot.textContent = 'Saving your spot on the list...';
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.state], ['Saving your spot on the list...', 'busy'], 'a save in progress is never cut off by the note');
  assert.match(html, /<button class="nokia" type="button" aria-pressed="false"/);
});

test('the opened note wraps instead of running left under the bubble: in the message slot below 64rem, 14rem under the tile from 64rem and above it from 80rem', () => {
  const open = (rem) => declaredAt('.nokia-note[data-open]', rem);
  assert.deepEqual([open(90).width, declaredAt('.nokia-note', 90).left], ['min(18rem,calc(50vw - var(--belfy) * .78 - 1rem))', 'calc(100% - var(--mx) - 5rem)'], 'it opens above the tile, from the tile edge outward, never wider than the room to the screen edge, so it never meets Belfy');
  assert.equal(declaredAt('.nokia-note', 23.4).display, 'none', 'a phone never shows the note itself, it uses the message slot');
  assert.equal(declared('.nokia-note[data-open]')['white-space'], 'normal');
});

test('from 64rem the two props stand in the side gutters at Belfy height, 2rem in, clear of the nav, and the opened note sits under its tile, 14rem wide', () => {
  for (const rem of [64, 70, 79.9]) {
    assert.equal(declaredAt('.hero', rem)['--gutter'], '2rem', `${rem}rem`);
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.5rem)', 'high enough that the opened note ends above the pills');
    assert.equal(declaredAt('.nokia-note[data-open]', rem).width, '18rem', 'wide enough for two lines, so it ends above the form');
    assert.equal(declaredAt('.nokia-note[data-open]', rem).top, undefined, 'it starts where the label does, under the tile');
  }
});

test('on a phone the matterhorn note goes into the same one message slot as the Nokia note: the last tap wins, a second tap clears it, and a join message gives way to either', () => {
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const mountain = node();
  const span = node({ textContent: "john's favorite word right now: matterhorn" });
  const sticker = node({ hidden: true, querySelector: () => span });
  const pressed = [];
  phone.setAttribute = (k, v) => pressed.push(['nokia', k, v]);
  mountain.setAttribute = (k, v) => pressed.push(['matter', k, v]);
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '.mountain': mountain, '.word-note': sticker, '#note-hero': slot }, extra: { getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  mountain.fire('click', { detail: 1 });
  assert.deepEqual([slot.textContent, slot.dataset.state, slot.dataset.from, sticker.hidden], [span.textContent, 'capsule', 'matter', true], 'the sticker itself stays hidden on a phone');
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.from], [BEFORE, 'nokia'], 'the last tap wins');
  mountain.fire('click', { detail: 1 });
  mountain.fire('click', { detail: 1 });
  assert.deepEqual([slot.textContent, slot.dataset.state], ['', undefined], 'a second tap on the same one clears it');
  slot.dataset.state = 'ok';
  slot.textContent = 'You are on the list';
  mountain.fire('click', { detail: 1 });
  assert.deepEqual([slot.textContent, slot.dataset.state, slot.dataset.from], [span.textContent, 'capsule', 'matter'], 'a join message gives way to the matterhorn note');
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.from], [BEFORE, 'nokia'], 'and to the Nokia note after it');
});

test('a note or a join message that lands in the slot scrolls it into view, nearest, so a slot under the taskbar is lifted', () => {
  const seen = [];
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; }, scrollIntoView(o) { seen.push(o); } });
  const note = node({ textContent: LABEL });
  const phone = node();
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '#note-hero': slot }, extra: { getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  phone.fire('click');
  assert.equal(JSON.stringify(seen), '[{"block":"nearest"}]');
  phone.fire('click');
  assert.equal(seen.length, 1, 'closing it scrolls nothing');
});

test('the slot swaps a join error for a note and tells each button whether its note is showing: the matterhorn is pressed only while its note is in the slot', () => {
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const mountain = node();
  const sticker = node({ hidden: true, querySelector: () => node({ textContent: 'matterhorn words' }) });
  const states = { nokia: [], matter: [] };
  phone.setAttribute = (k, v) => states.nokia.push(v);
  mountain.setAttribute = (k, v) => states.matter.push(v);
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '.mountain': mountain, '.word-note': sticker, '#note-hero': slot }, extra: { getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  mountain.fire('click', { detail: 1 });
  phone.fire('click');
  mountain.fire('click', { detail: 1 });
  assert.deepEqual(states.matter, ['true', 'false', 'true'], 'pressed, replaced by the Nokia note, pressed again');
  assert.deepEqual(states.nokia, ['false', 'true', 'false']);
  slot.dataset.state = 'error';
  slot.textContent = 'That email does not look right.';
  phone.fire('click');
  assert.deepEqual([slot.textContent, slot.dataset.state, states.nokia.at(-1)], [BEFORE, 'capsule', 'true'], 'an error gives way to the Nokia note');
  slot.dataset.state = 'error';
  delete slot.dataset.from;
  slot.textContent = 'That email does not look right.';
  mountain.fire('click', { detail: 1 });
  assert.deepEqual([slot.textContent, slot.dataset.state, states.matter.at(-1)], ['matterhorn words', 'capsule', 'true'], 'and to the matterhorn note');
});

test('a new join takes the slot back from the note: the note goes, the button lets go, and the result shows in its place', async () => {
  const note = node({ textContent: LABEL });
  const phone = node();
  const pressed = [];
  phone.setAttribute = (k, v) => pressed.push(v);
  const env = boot({ fetch: answer(true), pieces: { '.nokia': phone, '.nokia-note': note }, extra: { getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  const slot = env.formNote;
  slot.removeAttribute = function (k) { delete this.dataset[k.replace('data-', '')]; };
  slot.dataset.state = 'ok';
  phone.fire('click');
  assert.equal(slot.dataset.state, 'capsule');
  env.form.fire('submit');
  assert.deepEqual([slot.textContent, slot.dataset.state, slot.dataset.from, pressed.at(-1)], ['Saving your spot on the list...', 'busy', undefined, 'false']);
  await flush();
  assert.deepEqual([slot.textContent, slot.dataset.state], ['saved', 'ok']);
});

test('widening a phone to a laptop clears a note left in the message slot, so the note is never shown twice', () => {
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const changes = [];
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '#note-hero': slot }, extra: { matchMedia: (q) => ({ matches: false, addEventListener: (t, fn) => changes.push([q, fn]) }), getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  phone.fire('click');
  assert.equal(slot.dataset.state, 'capsule');
  const wide = changes.find(([q]) => q === '(min-width:80rem) and (min-height:30.01rem),(min-width:64rem) and (min-height:48.01rem)');
  assert.ok(wide, 'the script listens for the laptop width');
  wide[1]({ matches: false });
  assert.equal(slot.dataset.state, 'capsule', 'narrowing leaves it alone');
  slot.dataset.state = 'ok';
  wide[1]({ matches: true });
  assert.equal(slot.dataset.state, 'ok', 'a join message is never cleared by a resize');
  slot.dataset.state = 'capsule';
  wide[1]({ matches: true });
  assert.deepEqual([slot.textContent, slot.dataset.state], ['', undefined]);
});

test('a join message scrolls its slot into view, nearest, when a join is sent, and never when the page opens with a message already in the address', async () => {
  const send = async (env) => { env.form.fire('submit'); await flush(); return env.formNote.scrolled; };
  assert.deepEqual(await send(boot({ fetch: answer(true) })), ['{"block":"nearest"}'], 'a saved join scrolls the message into view');
  assert.deepEqual(await send(boot({ fetch: answer(false) })), ['{"block":"nearest"}'], 'so does a failed one');
  assert.deepEqual(await send(boot({ fetch: async () => { throw new TypeError('offline'); } })), ['{"block":"nearest"}'], 'and a network error');
  const bad = boot({ fetch: answer(true) });
  bad.form.email.validity.valid = false;
  assert.deepEqual(await send(bad), ['{"block":"nearest"}'], 'and a bad email, which never reaches the network');
  for (const search of ['?joined=1', '?error=email']) {
    const env = boot({ search });
    assert.ok(env.formNote.dataset.state, `${search} shows its message`);
    assert.equal(env.formNote.scrolled, undefined, `${search} never moves the page`);
  }
});

test('clearing the slot also forgets who put the note there and resets both buttons, on a second tap and on a resize', () => {
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const note = node({ textContent: LABEL });
  const phone = node();
  const mountain = node();
  const sticker = node({ hidden: true, querySelector: () => node({ textContent: 'matterhorn words' }) });
  const pressed = { nokia: null, matter: null };
  phone.setAttribute = (k, v) => { pressed.nokia = v; };
  mountain.setAttribute = (k, v) => { pressed.matter = v; };
  const changes = [];
  boot({ pieces: { '.nokia': phone, '.nokia-note': note, '.mountain': mountain, '.word-note': sticker, '#note-hero': slot }, extra: { matchMedia: (q) => ({ matches: false, addEventListener: (t, fn) => changes.push([q, fn]) }), getComputedStyle: (e) => (e === note ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  phone.fire('click');
  phone.fire('click');
  assert.deepEqual([slot.dataset.from, slot.dataset.state, pressed.nokia, pressed.matter], [undefined, undefined, 'false', 'false'], 'a second tap clears everything');
  mountain.fire('click', { detail: 1 });
  assert.equal(slot.dataset.from, 'matter');
  changes.find(([q]) => q === '(min-width:80rem) and (min-height:30.01rem),(min-width:64rem) and (min-height:48.01rem)')[1]({ matches: true });
  assert.deepEqual([slot.dataset.from, slot.dataset.state, slot.textContent, pressed.nokia, pressed.matter], [undefined, undefined, '', 'false', 'false'], 'a resize clears everything too');
});

test('on a short laptop screen the note waits in the message slot too, because the opened note would reach the pills: the label hides below 80rem when the screen is 48rem tall or less', async () => {
  const { css } = await import('./source.mjs');
  assert.match(css, /@media \(min-width:64rem\) and \(max-width:79\.99rem\) and \(max-height:48rem\)\{\n  \.nokia-note\{display:none\}\n\}/);
});

const LAPTOP = '(min-width:80rem) and (min-height:30.01rem),(min-width:64rem) and (min-height:48.01rem)';
const capsuleEnv = ({ phone: onPhone }) => {
  const nokia = node();
  const note = node({ textContent: LABEL });
  const mountain = node();
  const sticker = node({ hidden: true, querySelector: () => node({ textContent: 'matterhorn words' }) });
  const slot = node({ textContent: '', dataset: {}, removeAttribute(k) { delete this.dataset[k.replace('data-', '')]; } });
  const pressed = { nokia: null, matter: null };
  nokia.setAttribute = (k, v) => { pressed.nokia = v; };
  mountain.setAttribute = (k, v) => { pressed.matter = v; };
  const changes = [];
  const env = boot({ pieces: { '.nokia': nokia, '.nokia-note': note, '.mountain': mountain, '.word-note': sticker, '#note-hero': slot }, extra: { matchMedia: (q) => ({ matches: false, addEventListener: (t, fn) => changes.push([q, fn]) }), getComputedStyle: (e) => (e === note && onPhone ? { display: 'none' } : { position: 'absolute', rotate: 'none', getPropertyValue: () => '' }) } });
  return { env, nokia, note, mountain, sticker, slot, pressed, narrow: () => changes.find(([q]) => q === LAPTOP)[1]({ matches: false }) };
};

test('a join message that takes over the slot also ends a capsule note that was there: nobody owns the slot, both buttons rest, and the join text stays, for pending, error and saved alike', async () => {
  for (const [name, fetch, valid] of [['pending', () => new Promise(() => {}), true], ['saved', async () => ({ ok: true, json: async () => ({ message: 'saved' }) }), true], ['failed', async () => ({ ok: false, json: async () => ({ error: 'nope' }) }), true], ['bad email', null, false]]) {
    const c = capsuleEnv({ phone: true });
    const form = c.env.form;
    form.email.validity.valid = valid;
    const note = c.env.formNote;
    note.removeAttribute = (k) => { delete note.dataset[k.replace('data-', '')]; };
    Object.assign(note.dataset, { state: 'capsule', from: 'nokia' });
    c.pressed.nokia = 'true';
    if (fetch) c.env.sandbox.fetch = fetch;
    form.fire('submit');
    await flush();
    assert.equal(note.dataset.from, undefined, `${name}: the slot is nobody's`);
    assert.equal(c.pressed.nokia, 'false', `${name}: the Nokia rests`);
    assert.equal(c.pressed.matter, 'false', `${name}: the matterhorn rests`);
    assert.notEqual(note.dataset.state, 'capsule', `${name}: the join message shows`);
    assert.ok(note.textContent, `${name}: and has words`);
  }
});

test('a join message that lands in an empty slot leaves the matterhorn flag and both buttons alone', async () => {
  const c = capsuleEnv({ phone: true });
  let touched = 0;
  c.mountain.setAttribute = () => { touched++; };
  c.nokia.setAttribute = () => { touched++; };
  c.env.form.fire('submit');
  await flush();
  assert.equal(touched, 0, 'a slot nobody owns resets nothing');
});

test('tapping the matterhorn on a phone plants its flag like a laptop does, while the sticker stays hidden and the note goes to the slot', () => {
  const c = capsuleEnv({ phone: true });
  c.mountain.fire('click', { detail: 1 });
  assert.ok(c.mountain.classList.contains('planted'), 'the flag is up');
  assert.equal(c.sticker.hidden, true, 'the sticker is not used on a phone');
  assert.equal(c.slot.dataset.from, 'matter');
  c.mountain.fire('click', { detail: 1 });
  assert.ok(c.mountain.classList.contains('planted'), 'a second tap clears the note, the flag stays up like on a laptop');
});

test('tapping the matterhorn on a laptop still plants the flag and shows the sticker', () => {
  const c = capsuleEnv({ phone: false });
  c.mountain.fire('click', { detail: 1 });
  assert.ok(c.mountain.classList.contains('planted'));
  assert.equal(c.sticker.hidden, false);
});

test('narrowing a laptop to a phone closes an open time capsule note and lets its button rest, so the hidden note never leaves the button pressed', () => {
  const c = capsuleEnv({ phone: false });
  c.nokia.fire('click');
  assert.deepEqual([c.pressed.nokia, c.note.flags['data-open']], ['true', true]);
  c.narrow();
  assert.deepEqual([c.pressed.nokia, c.note.flags['data-open']], ['false', false]);
});

test('on a wide screen, planting the matterhorn flag while the Nokia note is open closes the Nokia: it rests and its note is not left open behind the flag note', () => {
  const c = capsuleEnv({ phone: false });
  c.nokia.fire('click');
  assert.equal(c.pressed.nokia, 'true', 'the note is open');
  assert.equal(c.note.flags['data-open'], true);
  c.mountain.fire('click', { detail: 1 });
  assert.equal(c.sticker.hidden, false, 'the flag note shows');
  assert.equal(c.pressed.nokia, 'false', 'the Nokia rests');
  assert.equal(c.note.flags['data-open'], false, 'and its note is closed');
});
