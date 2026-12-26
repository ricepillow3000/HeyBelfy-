import { rng, picker } from './random.mjs';

const SIZES = [[1440, 900], [1280, 720], [1920, 1080], [1366, 768], [1280, 560], [1279, 800], [1024, 768], [768, 1024], [390, 844], [360, 640], [320, 568], [844, 390]];
const KEYS = ['Tab', 'Tab', 'Shift+Tab', 'Enter', 'Escape', 'ArrowLeft', 'ArrowDown', 'ArrowRight', 'ArrowUp', ' '];
const HASHES = ['#notes', '#founder', '#letter-mj', '#email', '#alarm', '#problem', '#ask', '#nope', ''];
const EMAILS = ['a@b.co', 'bad', 'x@y', ''];
const REPLIES = [
  (route) => route.fulfill({ json: { message: 'ok' } }),
  (route) => route.fulfill({ status: 400, json: { error: 'bad' } }),
  (route) => route.fulfill({ status: 500, body: 'oops' }),
  (route) => route.abort(),
];
const PIECES = '.stick, .gif, .toy, .mountain, .time-machine, .px-seal';

const broken = async (pieces) => {
  const bad = [];
  const all = (q) => [...document.querySelectorAll(q)];
  const one = (q) => document.querySelector(q);
  const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const is = (el, name) => el.getAttribute(name) === 'true';
  const root = document.documentElement;
  const inSight = await new Promise((done) => {
    const look = new IntersectionObserver((entries) => {
      look.disconnect();
      setTimeout(done, 0, entries.some((e) => e.isIntersecting && e.intersectionRect.height > 0));
    }, { rootMargin: '0px 0px -10% 0px' });
    all('.tile, .win-founder').forEach((w) => look.observe(w));
  });
  if (root.scrollWidth > root.clientWidth + 1) bad.push(`the page scrolls sideways, ${root.scrollWidth} over ${root.clientWidth}, because of ${all('body *').filter((el) => { const was = el.style.display; el.style.display = 'none'; const cured = root.scrollWidth <= root.clientWidth; el.style.display = was; return cured; }).map((el) => el.getAttribute('class') ?? el.tagName).join(' > ')}`);

  const lifted = all('.stick[popover], canvas.scrap');
  const long = root.scrollHeight;
  const spots = lifted.map((el) => el.style.inset);
  lifted.forEach((el) => { el.style.inset = '0px auto auto 0px'; });
  const own = root.scrollHeight;
  lifted.forEach((el, i) => { el.style.inset = spots[i]; });
  if (long > own + 1) bad.push(`a moved photo makes the page ${long - own} pixels longer`);

  const blue = all('.window-bar').filter((b) => shown(b) && !b.closest('dialog, .inactive'));
  if (blue.length > 1 || (!blue.length && inSight)) bad.push(`${blue.length} windows look active, not 1`);
  const pressed = all('.task[aria-current=true]');
  if (pressed.length > 1) bad.push('two task buttons are pressed');
  const task = all('.task').find((t) => shown(t) && one(t.hash) === blue[0]);
  if (task && !is(task, 'aria-current')) bad.push(`${task.hash} has the blue bar but its task is not pressed`);
  if (pressed[0] && shown(pressed[0]) && one(pressed[0].hash) !== blue[0]) bad.push(`the ${pressed[0].hash} task is pressed but another window has the blue bar`);
  if (pressed[0] && !shown(one(pressed[0].hash))) bad.push(`the ${pressed[0].hash} task is pressed but its window is hidden`);

  const menu = one('#start-menu');
  if (menu.hidden === is(one('.start'), 'aria-expanded')) bad.push('the start button and its menu disagree');
  const tabs = all('[role=tab]');
  if (tabs.filter((t) => is(t, 'aria-selected')).length !== 1) bad.push('not exactly one note tab is picked');
  if (tabs.some((t) => is(t, 'aria-selected') === one(`#${t.getAttribute('aria-controls')}`).hidden)) bad.push('a note tab and its page disagree');
  if (is(one('.time-machine'), 'aria-pressed') !== !!one('.capsule-line').textContent) bad.push('the time machine and its line disagree');

  const focus = document.activeElement;
  if (focus && focus !== document.body && !shown(focus)) bad.push('the focus is on something hidden');
  const note = one('.form-note').dataset.state;
  if (note === 'ok' && is(one('#email'), 'aria-invalid')) bad.push('joined, but the email is still marked wrong');
  if ((note === 'busy') !== one('.waitlist button').disabled) bad.push('the join button and the saving line disagree');

  const bar = one('.taskbar').getBoundingClientRect().top;
  if (menu.hidden && !one('dialog[open]')) for (const q of ['#email', '.join-row .button']) {
    const box = one(q).getBoundingClientRect();
    const y = box.top + box.height / 2;
    const top = y > 0 && y < bar && document.elementFromPoint(box.left + box.width / 2, y);
    if (top && !one(q).contains(top)) bad.push(`${q} is covered by ${top.className}`);
  }
  for (const piece of all(pieces).filter(shown)) {
    const box = piece.getBoundingClientRect();
    const x = box.left + box.width / 2;
    if (x < 0 || x > root.clientWidth || box.bottom + scrollY < 0) bad.push(`${piece.getAttribute('aria-label') ?? piece.getAttribute('class')} is off the page`);
  }
  return bad;
};

const missed = (hash) => {
  const target = document.querySelector(hash);
  const focus = document.activeElement;
  const box = focus.getBoundingClientRect();
  const home = target.closest('.win-founder, .tile') ?? target;
  if (![target, ...target.querySelectorAll('h2, h3')].some((el) => el.getClientRects().length)) return 'its target is hidden';
  if (![home, target].some((el) => el.contains(focus) || focus.contains(el))) return `the focus went to ${focus.id || focus.className || focus.tagName}`;
  return box.bottom > 0 && box.top < innerHeight ? '' : 'the place it focused is off the screen';
};

const still = () => new Promise((done) => {
  let last = -1;
  let same = 0;
  const tick = () => {
    same = scrollY === last ? same + 1 : 0;
    last = scrollY;
    if (same > 4) done();
    else requestAnimationFrame(tick);
  };
  tick();
});
const painted = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
const nameOf = (el) => el.evaluate((e) => (e.getAttribute('aria-label') ?? (e.textContent.trim() || e.getAttribute('class') || e.id)).slice(0, 40) + (e.hash ?? ''));

const visit = async ({ browser, base, seed, steps }) => {
  const random = rng(seed);
  const pick = picker(random);
  const [width, height] = pick(SIZES);
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 800, reducedMotion: random() < 0.7 ? 'reduce' : 'no-preference' });
  const page = await context.newPage();
  const trail = [`${width}x${height}`];
  const found = [];
  let jumps = 0;
  page.on('pageerror', (e) => found.push(`the page threw ${e.message}`));
  await page.route((url) => !url.href.startsWith(base), (route) => route.abort());
  await page.route('**/{terms,privacy}.html', (route) => route.fulfill({ status: 204 }));
  await page.route('**/api/waitlist', (route) => pick(REPLIES)(route));
  await page.goto(base);

  const acts = {
    async click() {
      const live = [];
      for (const el of await page.$$('a[href^="#"], button, summary, #email')) if (await el.isVisible()) live.push(el);
      const el = pick(live);
      trail.push(`click ${await nameOf(el)}`);
      const hash = await el.evaluate((e) => e.hash ?? '');
      const notes = await page.locator('.win-founder').isVisible();
      const landed = await el.click({ timeout: 700 }).then(() => true, () => false);
      if (!landed || !hash) return;
      jumps++;
      await page.evaluate(still);
      const why = await page.evaluate(missed, hash);
      if (why) found.push(`the ${hash} link did not arrive: ${why}`);
      if (!notes && !['#founder', '#notes'].includes(hash) && await page.locator('.win-founder').isVisible()) found.push(`the ${hash} link opened the notes nobody asked for`);
    },
    async key() {
      const key = pick(KEYS);
      trail.push(`press ${key}`);
      await page.keyboard.press(key);
    },
    async drag() {
      const el = pick(await page.$$(PIECES));
      if (!(await el.isVisible())) return;
      await el.evaluate((e) => e.scrollIntoView({ block: 'center', behavior: 'instant' }));
      const box = await el.boundingBox();
      const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
      const [dx, dy] = [(random() - 0.5) * 900, (random() - 0.5) * 700];
      trail.push(`drag ${await nameOf(el)} by ${Math.round(dx)},${Math.round(dy)}`);
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x + dx, y + dy, { steps: 3 });
      await page.mouse.up();
    },
    async resize() {
      const [w, h] = pick(SIZES);
      trail.push(`resize ${w}x${h}`);
      await page.setViewportSize({ width: w, height: h });
    },
    async back() {
      if (!jumps) return;
      jumps--;
      trail.push('back');
      await page.evaluate(() => new Promise((done) => { addEventListener('popstate', done, { once: true }); history.back(); }));
    },
    async open() {
      const hash = pick(HASHES);
      trail.push(`open the page at ${hash || 'the top'}`);
      jumps = 0;
      await page.goto('about:blank');
      await page.goto(base + hash);
      if (['#notes', '#founder', '#letter-mj'].includes(hash) && !(await page.locator('.win-founder').isVisible())) found.push(`a shared ${hash} link opens with the notes hidden`);
    },
    async type() {
      const email = pick(EMAILS);
      trail.push(`type "${email}"`);
      if (await page.locator('dialog[open]').count()) return;
      await page.fill('#email', email);
    },
  };
  const odds = ['click', 'click', 'click', 'click', 'click', 'key', 'key', 'drag', 'drag', 'resize', 'back', 'open', 'type'];
  for (let i = 0; i < steps && !found.length; i++) {
    await acts[pick(odds)]();
    await page.evaluate(still);
    found.push(...await page.evaluate(broken, PIECES));
  }
  await context.close();
  return found.length ? `seed ${seed}: ${found.join('; ')} after ${trail.join(' > ')}` : '';
};

const photo = async ({ browser, base, check, width, height, slow }) => {
  const context = await browser.newContext({ viewport: { width, height }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  let release = () => {};
  const held = new Promise((done) => { release = done; });
  await page.route((url) => !url.href.startsWith(base), (route) => route.abort());
  if (slow) await page.route('**/*.riv', async (route) => { await held; await route.continue(); });
  await page.goto(base);
  const stick = page.locator('.stick-tr');
  const drawn = () => page.waitForFunction(() => document.querySelector('.stick-tr.rive-on'));
  if (!slow) await drawn();
  return { page, stick, release, drawn, done: () => context.close(), rule: async (name) => { await page.evaluate(painted); const why = (await page.evaluate(broken, PIECES)).join('; '); check(name, !why, why); } };
};

export const movedPhotos = async (kit) => {
  const early = await photo({ ...kit, width: 1024, height: 768, slow: true });
  await early.stick.focus();
  for (let i = 0; i < 12; i++) await early.page.keyboard.press('ArrowRight');
  await early.rule('a photo moved to the edge before its art loads never widens the page');
  early.release();
  await early.drawn();
  await early.rule('when the art of a moved photo loads, the photo still fits the page');
  await early.done();

  const tall = await photo({ ...kit, width: 1024, height: 768 });
  await tall.stick.focus();
  await tall.page.keyboard.press('ArrowDown');
  await tall.page.evaluate(() => { document.querySelector('.stick-tr').style.top = `${document.documentElement.scrollHeight - 200}px`; });
  await tall.page.setViewportSize({ width: 1440, height: 900 });
  await tall.page.evaluate(painted);
  kit.check('John 2026-12-23, phones have no taped photos now, so a tablet moves one: turning it into a laptop keeps the moved photo on screen with its notes', await tall.stick.isVisible());
  await tall.rule('a photo left at the bottom of a tall page comes along when the page gets shorter');
  await tall.done();

  const again = await photo({ ...kit, width: 1440, height: 900 });
  await again.page.click('.task[href="#notes"]');
  await again.stick.focus();
  await again.page.keyboard.press('ArrowRight');
  await again.page.waitForFunction(() => !document.querySelector('.stick-tr').getAnimations().length);
  const before = await again.stick.boundingBox();
  await again.page.click('[aria-label="close notes"]');
  await again.page.setViewportSize({ width: 1430, height: 890 });
  await again.page.evaluate(painted);
  await again.page.click('.task[href="#notes"]');
  const landing = await again.stick.evaluate((el) => el.getAnimations().map((a) => a.animationName).join());
  kit.check('a photo you moved does not land a second time when the notes open again', !landing.includes('stick-on'), landing);
  await again.page.waitForFunction(() => !document.querySelector('.stick-tr').getAnimations().length);
  const after = await again.stick.boundingBox();
  kit.check('a photo you moved is still where you left it after a resize with the notes closed', Math.abs(after.x - before.x) < 12, `it went from ${Math.round(before.x)} to ${Math.round(after.x)}`);
  await again.done();
};

export const notesManners = async ({ browser, base, check }) => {
  const visit = async (hash, width, height, ready = () => {}) => {
    const context = await browser.newContext({ viewport: { width, height }, reducedMotion: 'reduce' });
    const page = await context.newPage();
    await page.route((url) => !url.href.startsWith(base), (route) => route.abort());
    await ready(page);
    return { page, open: () => page.goto(base + hash, { waitUntil: 'commit' }), shown: () => page.locator('.win-founder').isVisible(), done: () => context.close() };
  };

  let release;
  const held = new Promise((go) => { release = go; });
  const typing = await visit('#founder', 1440, 900, (page) => page.route('**/*.{jpg,png,webp,gif,avif}', async (route) => { await held; await route.continue(); }));
  await typing.open();
  await typing.page.waitForFunction(() => document.querySelector('.tray-clock')?.textContent);
  await typing.page.click('#email');
  await typing.page.keyboard.type('pat@');
  release();
  await typing.page.waitForLoadState('load');
  await typing.page.evaluate(painted);
  await typing.page.keyboard.type('b.co');
  const typed = await typing.page.inputValue('#email');
  check('a shared notes link never takes the cursor from someone typing their email', typed === 'pat@b.co', typed);
  await typing.done();

  const closed = await visit('', 1440, 900);
  await closed.open();
  await closed.page.waitForLoadState('load');
  await closed.page.click('.task[href="#notes"]');
  await closed.page.click('[aria-label="close notes"]');
  await closed.page.reload();
  await closed.page.evaluate(painted);
  check('notes you closed stay closed after a refresh', !(await closed.shown()), closed.page.url());
  await closed.done();

  const turned = await visit('', 1024, 1366);
  await turned.open();
  await turned.page.waitForLoadState('load');
  await turned.page.locator('.win-founder').scrollIntoViewIfNeeded();
  await turned.page.evaluate(painted);
  await turned.page.setViewportSize({ width: 1366, height: 1024 });
  await turned.page.evaluate(painted);
  check('turning a tablet sideways keeps the notes you were reading', await turned.shown(), 'the notes are hidden');
  await turned.done();
};

export const properties = async ({ browser, base, check, seeds = 40, steps = 30, from = 1 }) => {
  const queue = Array.from({ length: seeds }, (_, i) => from + i);
  const lane = async () => {
    for (let seed = queue.shift(); seed; seed = queue.shift()) {
      const why = await visit({ browser, base, seed, steps });
      check(`property ${seed}: ${steps} random taps, keys, drags and resizes keep every rule of the page true`, !why, why);
    }
  };
  await Promise.all(Array.from({ length: 4 }, lane));
};
