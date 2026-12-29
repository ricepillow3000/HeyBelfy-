import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname } from 'node:path';

const skip = !process.env.PLAYWRIGHT && 'set PLAYWRIGHT to the playwright module to run these in a real browser';
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };
let browser;
let server;
let base;
let slow = 0;

before(async () => {
  if (skip) return;
  const { chromium } = await import(process.env.PLAYWRIGHT);
  server = createServer(async (req, res) => {
    const { pathname: path } = new URL(req.url, 'http://localhost');
    const pathname = path === '/' ? '/index.html' : path;
    try {
      const body = await readFile(new URL(`..${pathname}`, import.meta.url));
      if (/\.(webp|png)$/.test(pathname)) await new Promise((r) => { setTimeout(r, slow); });
      res.writeHead(200, { 'content-type': kinds[extname(pathname)] ?? 'application/octet-stream' }).end(body);
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise((r) => { server.listen(0, '127.0.0.1', r); });
  base = `http://127.0.0.1:${server.address().port}/`;
  browser = await chromium.launch({ ignoreDefaultArgs: ['--hide-scrollbars'] });
});
after(async () => {
  await browser?.close();
  server?.close();
});

const visit = async (t, [width, height], { path = '', mode = 'light', waitUntil = 'load' } = {}) => {
  const context = await browser.newContext({ viewport: { width, height } });
  t.after(() => context.close());
  await context.route((url) => url.hostname !== '127.0.0.1', (route) => route.abort());
  await context.addInitScript((m) => localStorage.setItem('heybelfy-mode', m), mode);
  const page = await context.newPage();
  await page.goto(base + path, { waitUntil });
  if (waitUntil === 'load') await page.evaluate(() => document.fonts.ready);
  return page;
};
const box = (page, sel) => page.locator(sel).first().evaluate((el) => {
  const { left, right, top, bottom, width } = el.getBoundingClientRect();
  return { left, right, top, bottom, width };
});

test('a shared notes link never steals the cursor from someone typing their email', { skip }, async (t) => {
  t.after(() => { slow = 0; });
  for (const path of ['#founder', '#notes', '#updates']) {
    slow = 1000;
    const page = await visit(t, [1366, 768], { path, waitUntil: 'domcontentloaded' });
    await page.focus('#email');
    await page.keyboard.type('sam');
    await page.waitForLoadState('load');
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    await page.keyboard.type('my');
    assert.equal(await page.inputValue('#email'), 'sammy', path);
    assert.equal(await page.locator('dialog:modal').count(), 0, path);
    slow = 0;
    const calm = await visit(t, [1366, 768], { path });
    await calm.locator(path === '#updates' ? '#updates[open]' : '.win-founder.open').waitFor({ timeout: 5000 });
  }
});

test('turning a dark phone never lets the page slide sideways', { skip }, async (t) => {
  const page = await visit(t, [844, 390], { mode: 'dark' });
  await page.evaluate(() => {
    window.most = 0;
    const look = () => {
      const { scrollWidth, clientWidth } = document.documentElement;
      window.most = Math.max(window.most, scrollWidth - clientWidth);
      requestAnimationFrame(look);
    };
    look();
  });
  await page.setViewportSize({ width: 360, height: 800 });
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  await page.waitForFunction(() => innerWidth === 360 && document.getAnimations().every((a) => !a.effect.target?.matches('.mode-switch') || a.playState === 'finished'), null, { timeout: 5000 });
  assert.equal(await page.evaluate(() => window.most), 0);
});

test('John 2026-12-27, "one main thing you want people to tap": on laptops Google sits small under the big join button', { skip }, async (t) => {
  for (const mode of ['light', 'dark']) for (const size of [[1280, 640], [1366, 768], [1440, 900], [1920, 1080]]) {
    const page = await visit(t, size, { mode });
    const [google, join] = [await box(page, '.google'), await box(page, '.join-row .drawn')];
    assert.ok(google.top >= join.bottom, `${size} ${mode}: under it`);
    assert.ok(join.width >= google.width * 1.4, `${size} ${mode}: join ${join.width}, Google ${google.width}`);
  }
});

test('the small print keeps 8px or more above the bottom bar on tablets', { skip }, async (t) => {
  for (const path of ['', '?error=email', '?error=busy', '?joined=1']) for (const size of path ? [[1024, 768]] : [[1024, 768], [1024, 744], [768, 744], [768, 768], [768, 784], [912, 768]]) {
    const page = await visit(t, size, { path });
    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    const gap = (await box(page, '.taskbar')).top - (await box(page, '.hero .privacy')).bottom;
    assert.ok(gap >= 8, `${size} ${path}: ${gap}px`);
  }
});

test('the time machine and join never touch on a short laptop', { skip }, async (t) => {
  for (const size of [[1280, 480], [1366, 480], [1440, 480]]) {
    const page = await visit(t, size);
    const [join, clock] = [await box(page, '.join-row .drawn'), await box(page, '.time-machine')];
    const gap = Math.max(join.top - clock.bottom, clock.left - join.right);
    assert.ok(gap >= 1, `${size}: ${gap}px`);
  }
});

test('closing a window after scrolling away marks the window you can see', { skip }, async (t) => {
  const page = await visit(t, [1366, 768]);
  await page.locator('#so-far').evaluate((el) => el.scrollIntoView({ behavior: 'instant' }));
  await page.locator('.tile-sofar a[href="#updates"]').first().click();
  await page.evaluate(() => document.querySelector('.tile-ask').scrollIntoView({ behavior: 'instant' }));
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  await page.mouse.click(5, 300);
  await page.locator('#updates[open]').waitFor({ state: 'detached', timeout: 5000 });
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  const marked = await page.locator('.task[aria-current=true]').evaluateAll((all) => all.map((a) => a.hash));
  assert.ok(!marked.includes('#so-far'), `marked ${marked}`);
});

test('the clock stays on a 360px screen at every minute, even beside a scroll bar', { skip }, async (t) => {
  const page = await visit(t, [360, 800]);
  const over = await page.evaluate(() => {
    const clock = document.querySelector('.tray-clock');
    const tray = document.querySelector('.tray');
    const ends = Array.from({ length: 1440 }, (_, i) => {
      clock.textContent = new Date(2026, 0, 1, 0, i).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
      return tray.getBoundingClientRect().right;
    });
    return Math.max(...ends) - document.documentElement.clientWidth;
  });
  assert.ok(over <= 0, `${over}px past the edge`);
});

test('John 2026-12-27: pressing back then forward very fast keeps the address, so the updates and notes windows can open again', { skip }, async (t) => {
  for (const [hash, sel] of [['#updates', '#updates'], ['#notes', '.win-founder']]) {
    const page = await visit(t, [1440, 900]);
    const kept = await page.evaluate(async ([hash, sel]) => {
      const win = document.querySelector(sel);
      const next = (on, kind) => new Promise((done) => { on.addEventListener(kind, done, { once: true }); });
      const came = next(window, 'popstate');
      location.hash = hash;
      await came;
      const opened = win.open;
      const closed = next(win, 'close');
      window.addEventListener('popstate', () => history.pushState(null, '', hash), { once: true });
      history.back();
      await closed;
      return [opened, location.hash];
    }, [hash, sel]);
    assert.deepEqual(kept, [true, hash]);
    await page.reload();
    await page.waitForFunction((s) => document.querySelector(s).matches(':modal'), sel);
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => location.hash === '');
  }
});

test('John 2026-12-27: a window that opened again ignores the late news that it closed', { skip }, async (t) => {
  for (const [hash, sel] of [['#updates', '#updates'], ['#notes', '.win-founder']]) {
    const page = await visit(t, [1440, 900], { path: hash });
    await page.waitForFunction((s) => document.querySelector(s).matches(':modal'), sel);
    const kept = await page.evaluate((s) => {
      const win = document.querySelector(s);
      win.dispatchEvent(new Event('close'));
      return [location.hash, win.matches(':modal'), s === '#updates' || win.classList.contains('open')];
    }, sel);
    assert.deepEqual(kept, [hash, true, true]);
  }
});
