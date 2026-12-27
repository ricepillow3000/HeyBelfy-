import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks, css, html, js, outsideMedia } from './source.mjs';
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
  const machine = pressable();
  const line = node({ textContent: '' });
  return { machine, line, ...boot({ fetch, pieces: { '.time-machine': machine, '.capsule-line': line }, ...rest }) };
};
const answer = (ok) => async () => ({ ok, json: async () => ({ message: 'saved', error: 'nope' }) });
const send = async (env) => { env.form.fire('submit'); await flush(); };
const press = (env) => { env.machine.fire('click'); return env.line.textContent; };

test('a join that fails saves nothing: not on a server no, not on a network error', async () => {
  for (const fetch of [answer(false), async () => { throw new TypeError('offline'); }]) {
    const env = setup({ fetch });
    await send(env);
    assert.deepEqual(env.storage, {});
  }
});

test('a yes saves the join time once, as a date string, and never the email, and just sending the form saves nothing', async () => {
  const asked = setup({ fetch: answer(true) });
  await send(asked);
  assert.deepEqual(asked.storage, {});
  const env = setup({ search: '?joined=1' });
  const saved = env.storage[KEY];
  assert.ok(Math.abs(Date.parse(saved) - Date.now()) < 5000, `saved ${saved}`);
  assert.doesNotMatch(saved, /@/);
  assert.deepEqual(Object.keys(env.storage), [KEY]);
  const first = new Date(Date.now() - 5 * 86_400_000).toISOString();
  assert.equal(setup({ search: '?joined=1', storage: { [KEY]: first } }).storage[KEY], first, 'the first day is the one we keep');
});

const joinedAt = (h, m) => {
  const when = new Date(Date.now() - 2 * 86_400_000);
  when.setHours(h, m, 0, 0);
  const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  return { iso: when.toISOString(), day: `${when.getDate()} ${months[when.getMonth()]} ${when.getFullYear()}` };
};

test('John 2026-12-23: the toy phone is a clean time machine now, and it does the same job: it says the day and time you joined, like 10 Dec 2026 at 7:42 PM, on a 12 hour clock with a zero in the minutes', () => {
  for (const [h, m, text] of [[19, 42, '7:42 PM'], [0, 5, '12:05 AM'], [9, 0, '9:00 AM'], [12, 30, '12:30 PM'], [23, 59, '11:59 PM']]) {
    const { iso, day } = joinedAt(h, m);
    assert.equal(press(setup({ storage: { [KEY]: iso } })), `You joined on ${day} at ${text}`);
  }
});

test('HB-337: a second tap clears the line again, joined or not, and nothing is left pressed', () => {
  for (const storage of [{}, { [KEY]: joinedAt(19, 42).iso }]) {
    const env = setup({ storage });
    assert.ok(press(env), 'the first tap writes the day');
    assert.equal(env.machine.attrs['aria-pressed'], 'true');
    assert.equal(press(env), '', 'the second tap clears it');
    assert.equal(env.machine.attrs['aria-pressed'], 'false');
  }
});

test('John 2026-12-23: the time machine took over from the phone, so before joining, or with bad or blocked storage, it gives the join line', () => {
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

test('the save happens only on the way back from the yes, and the server sees nothing new', () => {
  const ok = js.slice(js.indexOf("if (params.get('joined') === '1') {"), js.indexOf('\n}', js.indexOf("if (params.get('joined') === '1') {")));
  assert.match(ok, /localStorage\.setItem\(JOINED,/);
  assert.equal(js.split('setItem(JOINED,').length - 1, 1);
  assert.match(js, /const JOINED = 'heybelfy-joined';/);
  assert.equal(js.split('fetch(form.action').length - 1, 1, 'still one post, to the same place');
  assert.doesNotMatch(worker, /heybelfy-joined|localStorage/, 'worker.js knows nothing about it');
  assert.match(js, /body: JSON\.stringify\(Object\.fromEntries\(new FormData\(form\)\)\)/, 'the body is the form and nothing else');
});

test('John 2026-12-23: he wanted a clean time machine, not a toy phone, so it is one clock drawing in the cozy colours on a real button, and HB-337 still holds: no words beside it', () => {
  const button = html.match(/<button class="time-machine"[^>]*>[\s\S]*?<\/button>/)?.[0] ?? '';
  assert.match(button, /type="button"/);
  assert.match(button, /><img src="img\/time-machine\.svg" width="96" height="96" alt="" decoding="async"><\/button>$/, 'one picture inside and no words');
  const art = readFileSync(new URL('../img/time-machine.svg', import.meta.url), 'utf8');
  const colours = new Set([...art.matchAll(/(?:fill|stroke)="(#[0-9A-F]{6})"/g)].map((m) => m[1]));
  assert.deepEqual([...colours].sort(), ['#120C9E', '#8C97C9', '#C5CCE8', '#FFFAF1'], 'the clock rim and hands, the small ticks, the far side of the ring and the face');
  assert.doesNotMatch(art, /<text|Gradient/, 'flat, with no letters');
  assert.doesNotMatch(button, /\stitle=/, 'no tooltip label: the time machine speaks for itself');
});

test('HB-337: the day lands in one live line under the privacy paragraph, in the small page type', () => {
  assert.match(html, /<p class="privacy">[\s\S]*?<\/p>\s*<p class="capsule-line" id="capsule-note" role="status"><\/p>/);
  const line = declared('.capsule-line');
  assert.equal(line['font-family'], undefined, 'John 2026-12-27: Arial everywhere, so it takes the page font');
  assert.equal(line['font-size'], '.875rem', 'the same small type as the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'an empty line takes no room, so the page never grows for it');
  assert.match(js, /capsuleLine\.textContent = ''/, 'tapping again empties it');
});

test('John 2026-12-23: the time machine stands beside Belfy at every width, in a layer that lets every touch through to the page, and the stickers live in their own window so the first screen is calm (2026-12-27: a swimming seal took the place of the matterhorn)', () => {
  const layer = declared('.capsule', outsideMedia);
  assert.equal(layer.position, 'absolute', 'on a tablet or laptop; a phone gives it a spot beside Belfy instead');
  assert.equal(layer.inset, '0');
  assert.equal(layer['pointer-events'], 'none');
  assert.equal(declared('.capsule>*')['pointer-events'], 'auto', 'it still takes presses');
  const phone = declaredAt('.time-machine', 23.4);
  assert.deepEqual([phone.display, phone['grid-area'], phone['min-width'], phone['min-height']], ['grid', '3 / 1', '2.75rem', '2.75rem'], 'a phone puts it left of Belfy, never under 44px');
  assert.equal(declaredAt('.time-machine img', 23.4).height, '4.5rem');
  for (const rem of [48, 64, 79.9, 80]) {
    const wide = declaredAt('.time-machine', rem);
    assert.deepEqual([wide.display, wide.width, wide.height, wide.top, wide.right], ['grid', '5rem', '5rem', 'var(--my)', 'var(--mx)'], `it shows at ${rem}rem`);
  }
  const laptop = blocks(css, '@media (min-width:80rem) and (min-height:35rem){').join('\n');
  assert.deepEqual([declared('.capsule', laptop)['--my'], declared('.capsule', laptop)['--mx'], declared('.time-machine', laptop).bottom], ['auto', '.75rem', '.5rem'], 'on a laptop it stands in the bottom right corner of the room');
  const stickers = html.match(/<article class="tile tile-stickers[\s\S]*?<\/article>/)[0];
  assert.match(stickers, /<button class="gif"[^>]* data-video="gif\/swimseal"/);
  assert.doesNotMatch(html + css + js, /mountain|matterhorn/i, 'the matterhorn is gone for good');
  for (const rem of [23.4, 48, 80]) assert.equal(declaredAt('.gif', rem).display, 'grid', `the stickers show at ${rem}rem`);
});

test('John 2026-12-23: the time machine stays pressed in while its line shows, like the phone did, and the line is the only place the day is written', () => {
  const env = setup();
  env.machine.fire('click');
  assert.equal(env.machine.attrs['aria-pressed'], 'true', 'first press: in');
  assert.equal(env.line.textContent, BEFORE);
  env.machine.fire('click');
  assert.equal(env.machine.attrs['aria-pressed'], 'false', 'second press: back to rest');
  assert.match(html, /<button class="time-machine" type="button" aria-pressed="false"/);
  assert.doesNotMatch(js, /data-open|nokia-note|slotNote/, 'the old floating bubble is gone from the script');
});

test('HB-337, John 2026-12-23: the time machine gets no bubble and no painted label, just like the phone before it', () => {
  assert.doesNotMatch(css, /nokia-note|data-state=capsule/, 'no bubble rules are left');
  assert.doesNotMatch(css, /\.time-machine::(before|after)/, 'and no label is painted on it');
});

test('John 2026-12-23: from 64rem the time machine stands in the side gutter at Belfy height, 2rem in, clear of the nav', () => {
  for (const rem of [64, 70, 79.9]) {
    assert.equal(declaredAt('.hero', rem)['--gutter'], '2rem', `${rem}rem`);
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.5rem)', 'it stands on the globe line');
  }
});

test('HB-337, John 2026-12-23: a tap on the time machine brings its line into view, nearest, and closing it scrolls nothing', () => {
  const env = setup();
  env.machine.fire('click');
  assert.equal(JSON.stringify(env.line.scrolled), '["{\\"block\\":\\"nearest\\"}"]');
  env.machine.fire('click');
  assert.equal(env.line.scrolled.length, 1, 'closing it scrolls nothing');
});

test('HB-337: the form message and the capsule line are two separate lines, so neither erases the other', async () => {
  const env = setup({ fetch: answer(true) });
  env.machine.fire('click');
  assert.equal(env.line.textContent, BEFORE);
  await send(env);
  assert.deepEqual([env.formNote.textContent, env.formNote.dataset.state], ['almost there! we just emailed you a link. tap it to join. if it\'s not there, check spam or try tomorrow.', 'ok']);
  assert.equal(env.line.textContent, BEFORE, 'the capsule line is left alone');
  assert.doesNotMatch(js, /data-from/, 'nobody has to own the message slot any more');
});

test('a join message scrolls its slot into view, nearest, when a join is sent and when the page opens with a message already in the address, so a small phone never hides it', async () => {
  const send = async (env) => { env.form.fire('submit'); await flush(); return env.formNote.scrolled; };
  assert.deepEqual(await send(boot({ fetch: answer(true) })), ['{"block":"nearest"}'], 'a saved join scrolls the message into view');
  assert.deepEqual(await send(boot({ fetch: answer(false) })), ['{"block":"nearest"}'], 'so does a failed one');
  assert.deepEqual(await send(boot({ fetch: async () => { throw new TypeError('offline'); } })), ['{"block":"nearest"}'], 'and a network error');
  const bad = boot({ fetch: answer(true) });
  bad.form.email.validity.valid = false;
  assert.deepEqual(await send(bad), ['{"block":"nearest"}'], 'and a bad email, which never reaches the network');
  for (const search of ['?sent=1', '?joined=1', '?error=email']) {
    const env = boot({ search });
    assert.ok(env.formNote.dataset.state, `${search} shows its message`);
    assert.deepEqual(env.formNote.scrolled, ['{"block":"nearest"}'], `${search} moves the page only if its message is hidden`);
  }
});

test('tapping a sticker or a toy makes it hop and never writes into the capsule line', () => {
  const machine = pressable();
  const line = node({ textContent: '' });
  const env = boot({ pieces: { '.time-machine': machine, '.capsule-line': line } });
  for (const cls of ['.gif', '.toy']) {
    const toy = node({ matches: (sel) => sel === cls });
    const target = { closest: (sel) => (sel.split(', ').includes(cls) ? toy : null) };
    for (const fn of env.windowEvents.click) fn({ target, detail: 1 });
    assert.ok(toy.classList.contains('hop'), `${cls} hops`);
    assert.equal(line.textContent, '', 'no words in the capsule line');
  }
});
