import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js, outsideMedia } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { boot, node, flush } from './boot.mjs';
import { readFileSync } from 'node:fs';

const KEY = 'heybelfy-joined';
const BEFORE = "Join the list and I'll keep the day you joined.";
const worker = readFileSync(new URL('../worker.js', import.meta.url), 'utf8');

const pressable = () => {
  const attrs = { 'aria-pressed': 'false' };
  return node({ attrs, getAttribute: (k) => attrs[k] ?? null, setAttribute: (k, v) => { attrs[k] = v; } });
};
const setup = ({ fetch, ...rest } = {}) => {
  const phone = pressable();
  const line = node({ textContent: '' });
  return { phone, line, ...boot({ fetch, pieces: { '.nokia': phone, '.capsule-line': line }, ...rest }) };
};
const answer = (ok) => async () => ({ ok, json: async () => ({ message: 'saved', error: 'nope' }) });
const send = async (env) => { env.form.fire('submit'); await flush(); };
const press = (env) => { env.phone.fire('click'); return env.line.textContent; };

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

test('HB-337: a second tap clears the line again, joined or not, and nothing is left pressed', () => {
  for (const storage of [{}, { [KEY]: joinedAt(19, 42).iso }]) {
    const env = setup({ storage });
    assert.ok(press(env), 'the first tap writes the day');
    assert.equal(env.phone.attrs['aria-pressed'], 'true');
    assert.equal(press(env), '', 'the second tap clears it');
    assert.equal(env.phone.attrs['aria-pressed'], 'false');
  }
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

test('HB-337: the time capsule is a real labelled button with a flat pixel Nokia in logo colours, and no words painted beside it', () => {
  const art = html.match(/<button class="nokia"[^>]*>[\s\S]*?<\/button>/)?.[0] ?? '';
  assert.match(art, /type="button"/);
  assert.match(art, /aria-label="[^"]*time capsule[^"]*"/i, 'a screen reader still hears what it does');
  assert.doesNotMatch(art, /\stitle=/, 'no tooltip label: the phone speaks for itself');
  const fills = new Set([...art.matchAll(/fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]));
  assert.deepEqual([...fills].sort(), ['#141C33', '#23207A', '#6086F2', '#87A0FF', '#CFE2FA', '#FF9DB8'].sort(), 'body, screen, pixels, keys, antenna and call key');
  assert.match(art, /shape-rendering="crispEdges"/);
});

test('HB-337: the day lands in one live line under the privacy paragraph, in the small mono type', () => {
  assert.match(html, /<p class="privacy">[\s\S]*?<\/p>\s*<p class="capsule-line" id="capsule-note" role="status"><\/p>/);
  const line = declared('.capsule-line');
  assert.equal(line['font-family'], 'var(--mono)');
  assert.equal(line['font-size'], '.875rem', 'the same small type as the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'an empty line takes no room, so the page never grows for it');
  assert.match(js, /capsuleLine\.textContent = ''/, 'tapping again empties it');
});

test('the capsule is a layer over the hero that lets every touch through to the page, the Nokia shows from tablets up and the matterhorn on every width', () => {
  const layer = declared('.capsule', outsideMedia);
  assert.equal(layer.position, 'absolute', 'on a tablet or laptop; phones lay the toys in a row instead');
  assert.equal(layer.inset, '0');
  assert.equal(layer['pointer-events'], 'none');
  assert.equal(declared('.capsule>*')['pointer-events'], 'auto', 'its pieces still take presses');
  assert.equal(declaredAt('.nokia', 23.4).display, 'grid', 'the Nokia is a 44px button at the bottom right of a phone hero');
  for (const rem of [64, 79.9, 80]) assert.equal(declaredAt('.nokia', rem).display, 'grid', `the Nokia shows at ${rem}rem`);
  assert.equal(declaredAt('.nokia svg', 48).height, '4.3125rem', 'a tablet sized Nokia');
  assert.equal(declaredAt('.nokia svg', 23.4).height, '2.875rem', 'and a smaller one on a phone');
  assert.equal(declaredAt('.nokia', 48).top, 'var(--my)');
  assert.equal(declaredAt('.nokia', 48).right, 'var(--mx)');
  assert.equal(declaredAt('.mountain', 23.4).top, 'var(--my)');
  assert.equal(declaredAt('.mountain', 23.4).left, 'var(--mx)');
  assert.notEqual(declared('.mountain', outsideMedia).display, 'none');
});

test('HB-337: the phone lights up while its line shows, and the line is the only place the day is written', () => {
  const env = setup();
  env.phone.fire('click');
  assert.equal(env.phone.attrs['aria-pressed'], 'true', 'first press: lit');
  assert.equal(env.line.textContent, BEFORE);
  env.phone.fire('click');
  assert.equal(env.phone.attrs['aria-pressed'], 'false', 'second press: back to rest');
  assert.match(html, /<button class="nokia" type="button" aria-pressed="false"/);
  assert.doesNotMatch(js, /data-open|nokia-note|slotNote/, 'the old floating bubble is gone from the script');
});

test('HB-337: nothing styles a bubble beside the phone any more', () => {
  assert.doesNotMatch(css, /nokia-note|data-state=capsule/, 'no bubble rules are left');
  assert.doesNotMatch(css, /\.nokia::after/, 'and no label is painted on the phone');
});

test('from 64rem the two props stand in the side gutters at Belfy height, 2rem in, clear of the nav', () => {
  for (const rem of [64, 70, 79.9]) {
    assert.equal(declaredAt('.hero', rem)['--gutter'], '2rem', `${rem}rem`);
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.5rem)', 'they stand on the globe line');
  }
});

test('HB-337: a tap on the phone brings its line into view, nearest, and closing it scrolls nothing', () => {
  const env = setup();
  env.phone.fire('click');
  assert.equal(JSON.stringify(env.line.scrolled), '["{\\"block\\":\\"nearest\\"}"]');
  env.phone.fire('click');
  assert.equal(env.line.scrolled.length, 1, 'closing it scrolls nothing');
});

test('HB-337: the join message and the capsule line are two separate lines, so neither erases the other', async () => {
  const env = setup({ fetch: answer(true) });
  env.phone.fire('click');
  assert.equal(env.line.textContent, BEFORE);
  await send(env);
  assert.deepEqual([env.formNote.textContent, env.formNote.dataset.state], ["you're in. 1. joined. 2. news only. 3. tap the phone.", 'ok']);
  assert.equal(env.line.textContent, BEFORE, 'the capsule line is left alone');
  assert.doesNotMatch(js, /data-from/, 'nobody has to own the message slot any more');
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

test('tapping the matterhorn plants its flag and never writes into the capsule line', () => {
  const mountain = node();
  const phone = pressable();
  const line = node({ textContent: '' });
  boot({ pieces: { '.nokia': phone, '.capsule-line': line, '.mountain': mountain } });
  mountain.fire('click', { detail: 1 });
  assert.ok(mountain.classList.contains('planted'), 'the flag is up');
  assert.equal(line.textContent, '', 'no words in the capsule line');
  mountain.fire('click', { detail: 1 });
  assert.ok(mountain.classList.contains('planted'), 'a found flag stays up');
});
