import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { decodePng } from './png.mjs';

const { chromium, webkit } = await (process.env.PLAYWRIGHT ? import(process.env.PLAYWRIGHT.startsWith('file:') ? process.env.PLAYWRIGHT : pathToFileURL(process.env.PLAYWRIGHT).href) : import('playwright'));
const root = fileURLToPath(new URL('..', import.meta.url));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.ttf': 'font/ttf', '.jpg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp', '.webm': 'video/webm', '.mp4': 'video/mp4' };
const safety = Object.fromEntries((await readFile(new URL('../_headers', import.meta.url), 'utf8')).split(/\r?\n(?=\S)/)[0].split(/\r?\n/).slice(1).filter(Boolean).map((l) => [l.slice(0, l.indexOf(':')).trim().toLowerCase(), l.slice(l.indexOf(':') + 1).trim()]));
const server = createServer(async (req, res) => {
  const asked = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const path = asked === '/' ? '/index.html' : asked;
  try {
    const full = resolve(root, `.${path}`);
    if (!full.startsWith(root.endsWith(sep) ? root : root + sep)) throw new Error('outside site/');
    const file = await readFile(full);
    const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? '');
    const from = range?.[1] ? Number(range[1]) : 0;
    const to = range?.[2] ? Number(range[2]) : file.length - 1;
    res.writeHead(range ? 206 : 200, { ...safety, 'content-type': types[extname(path)] ?? 'application/octet-stream', 'accept-ranges': 'bytes', ...(range && { 'content-range': `bytes ${from}-${to}/${file.length}` }) });
    res.end(range ? file.subarray(from, to + 1) : file);
  } catch {
    res.writeHead(404);
    res.end();
  }
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));
const base = `http://127.0.0.1:${server.address().port}/`;

const failures = [];
const check = (name, ok, detail = '') => {
  if (!ok) failures.push(`${name} ${detail}`);
  console.log(ok ? 'ok  ' : 'FAIL', name, ok ? '' : detail);
};
const outside = await fetch(`${base}..%2FCLAUDE.md`);
check('the test server only serves files inside site/', outside.status === 404, `got ${outside.status}`);
const browser = await chromium.launch();

const frames = (page, n) => page.evaluate((n) => new Promise((done) => { let left = n; const tick = () => (--left > 0 ? requestAnimationFrame(tick) : done()); requestAnimationFrame(tick); }), n);
const after = (page, ms) => page.evaluate((ms) => new Promise((done) => { const t0 = performance.now(); const tick = () => (performance.now() - t0 >= ms ? done() : requestAnimationFrame(tick)); tick(); }), ms);
const scrolled = (page, y) => page.evaluate((y) => new Promise((done) => {
  if (y !== undefined) scrollTo(0, y);
  let last = -1;
  let still = 0;
  const tick = () => { if (scrollY === last) { if (++still > 3) return done(); } else { still = 0; last = scrollY; } requestAnimationFrame(tick); };
  tick();
}), y);
const settled = (page) => page.waitForFunction(() => document.getAnimations().every((a) => a.timeline !== document.timeline || a.effect.getComputedTiming().iterations === Infinity || a.playState === 'finished'));
const centre = async (page, sel, nth = 0, dy = null) => {
  await page.locator(sel).nth(nth).evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await scrolled(page);
  const b = await page.locator(sel).nth(nth).boundingBox();
  return [b.x + b.width / 2, b.y + (dy ?? b.height / 2)];
};
const click = async (page, sel, nth = 0) => {
  const [x, y] = await centre(page, sel, nth);
  await page.mouse.click(x, y);
};

const firstScreen = async (page, tag) => {
  const g = await page.evaluate(() => {
    const box = (e) => e.getBoundingClientRect();
    const lines = ['.hero h1', '.hero .lede'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; });
    const tiles = ['.hero .mountain', '.hero .nokia'].map((q) => box(document.querySelector(q)));
    const hit = tiles.some((t) => lines.some((l) => t.right > l.left && t.left < l.right && t.bottom > l.top && t.top < l.bottom));
    const reach = ['.hero .mountain', '.hero .nokia'].every((q) => { const e = document.querySelector(q); const r = box(e); return e.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); });
    const ring = box(document.querySelector('.win-logo'));
    const level = tiles.map((t) => Math.round(Math.abs((t.top + t.bottom) / 2 - (ring.top + ring.bottom) / 2)));
    return { privacy: box(document.querySelector('.taskbar')).top - box(document.querySelector('.hero .privacy')).bottom, level, reach, gap: box(document.querySelector('.taskbar')).top - box(document.querySelector('.hero .join-row')).bottom, hit, feet: tiles.map((t) => Math.round(t.bottom)) };
  });
  check(`${tag} the join pills end 16px or more above the taskbar on the first screen`, g.gap >= 16, `${Math.round(g.gap)}px`);
  check(`${tag} the tiles never touch the headline or lede`, !g.hit);
  check(`${tag} the hero footnote ends 8px or more above the taskbar on the first screen`, g.privacy >= 8, `${Math.round(g.privacy)}px`);
  const edge = await page.evaluate(() => { const r = document.querySelector('.hero .privacy').getBoundingClientRect(); return Math.round(Math.min(r.left, innerWidth - r.right)); });
  check(`${tag} the hero footnote keeps 20px clear of the screen edges`, edge >= 20, `${edge}px`);
  if (page.viewportSize().width >= 700 && page.viewportSize().width <= 1100) check(`${tag} the middles of both tiles are within 8px of the middle of the globe`, g.level.every((d) => d <= 8), JSON.stringify(g.level));
  check(`${tag} both tiles can be pressed, nothing covers them`, g.reach);
  check(`${tag} the two sprites stand on one line`, Math.abs(g.feet[0] - g.feet[1]) <= 2, JSON.stringify(g.feet));
};

const slotNoteCheck = async (page, tag) => {
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await scrolled(page, 0);
  await click(page, '.nokia');
  await page.waitForFunction(() => document.querySelector('#note-hero').dataset.from === 'nokia');
  await frames(page, 30);
  const seen = await page.evaluate(() => document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('#note-hero').getBoundingClientRect().bottom);
  check(`${tag} after the tap the note slot is fully above the taskbar`, seen >= 0, `${Math.round(seen)}px`);
  const slot = await page.evaluate(() => {
    const n = document.querySelector('#note-hero').getBoundingClientRect();
    const hit = [...document.querySelectorAll('.hero h1, .hero .lede, .hero .eyebrow, .belfy-hum, .win-logo, .nav, .mountain, .nokia')]
      .filter((e) => e.offsetWidth)
      .filter((e) => { const range = document.createRange(); range.selectNodeContents(e); const boxes = e.matches('h1, .lede, .eyebrow') ? [...range.getClientRects()] : [e.getBoundingClientRect()]; return boxes.some((r) => n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom); })
      .map((e) => e.tagName);
    return { hit, shown: getComputedStyle(document.querySelector('.nokia-note')).display, box: [n.left, n.top, n.right, n.bottom].map(Math.round) };
  });
  check(`${tag} the Nokia note shows in the message slot, and covers no heading, lede or globe`, slot.hit.length === 0 && slot.shown === 'none', JSON.stringify(slot));
};

const noteOpen = async (page, tag, w) => {
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await scrolled(page, 0);
  await click(page, '.nokia');
  await page.waitForFunction(() => document.querySelector('.nokia-note').hasAttribute('data-open'));
  await settled(page);
  const bad = await page.evaluate(() => {
    const n = document.querySelector('.nokia-note').getBoundingClientRect();
    const hit = [...document.querySelectorAll('.hero h1, .hero .lede, .hero .eyebrow, .belfy-hum, .win-logo, .hero .waitlist, .nav, .mountain, .hero .toy, .nokia')]
      .filter((e) => e.offsetWidth)
      .filter((e) => {
        const range = document.createRange();
        range.selectNodeContents(e);
        const boxes = e.matches('h1, .lede, .eyebrow') ? [...range.getClientRects()] : [e.getBoundingClientRect()];
        return boxes.some((r) => n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom);
      })
      .map((e) => `${e.tagName}.${e.className.baseVal ?? e.className}`);
    return { hit, onscreen: n.left >= 0 && n.right <= innerWidth && n.top >= 0 && n.bottom <= innerHeight, box: [n.left, n.top, n.right, n.bottom].map(Math.round) };
  });
  check(`${tag} the opened time capsule note overlaps nothing and is fully on screen`, bad.hit.length === 0 && bad.onscreen, JSON.stringify(bad));
};

for (const [w, h] of [[1440, 900], [375, 812], [360, 740]]) {
  const tag = `${w}`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  const errors = [];
  const posts = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.route('**/api/waitlist', (route) => {
    posts.push(route.request().method());
    route.fulfill({ status: 200, contentType: 'application/json', body: '{"message":"saved"}' });
  });
  await page.goto(base);
  await page.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
  await page.waitForFunction((laptop) => document.querySelectorAll('.stick.rive-on').length >= (laptop ? 3 : 2), w >= 1280, { timeout: 30000 });
  await settled(page);
  const limit = { 1440: 2740, 375: 3600, 360: 3600 }[w];
  if (w < 500) {
    const fold = await page.evaluate(() => document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('.hero .privacy').getBoundingClientRect().bottom);
    check(`${tag} the hero footnote ends 16px or more above the taskbar on the first screen`, fold >= 16, `${Math.round(fold)}px`);
  }
  await firstScreen(page, tag);
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  check(`${tag} page height when it opens ${height} is within ${limit}`, height <= limit);

  await centre(page, '.ring-btn');
  await settled(page);
  await click(page, '.ring-btn');
  const onSpot = ([x, y]) => Math.abs(x - 132) < 3 && Math.abs(y - 70) < 3;
  await page.waitForFunction(() => document.querySelector('.tile-alarm .belfy-px').getAnimations().some((a) => a.animationName === 'wake'));
  const marks = await page.evaluate(async () => {
    const place = document.querySelector('.tile-alarm .place');
    const sprite = document.querySelector('.tile-alarm .belfy-px');
    const wake = sprite.getAnimations().find((a) => a.animationName === 'wake');
    await wake.ready;
    const started = wake.startTime;
    const units = (ms) => {
      wake.currentTime = ms;
      const p = place.getBoundingClientRect();
      const s = sprite.getBoundingClientRect();
      return [(s.left + s.width / 2 - p.left) / p.width * 160, (s.top + s.height / 2 - p.top) / p.width * 160];
    };
    const at = [800, 1500, 2500].map(units);
    wake.startTime = started;
    return at;
  });
  check(`${tag} ring: Belfy lands back where she hides`, onSpot(marks[0]), JSON.stringify(marks[0]));
  check(`${tag} ring: she is still at her hiding spot at 1.5s and 2.5s`, marks.slice(1).every(onSpot), JSON.stringify(marks.slice(1)));
  await page.waitForFunction(() => document.querySelector('.tile-alarm .belfy-px').getAnimations().some((a) => a.animationName === 'wake' && a.currentTime >= 800));
  const pointing = await page.evaluate(() => new Promise((done) => {
    const scene = document.querySelector('.ring-scene');
    const place = document.querySelector('.tile-alarm .place');
    const sprite = document.querySelector('.tile-alarm .belfy-px');
    const bubble = document.querySelector('.tile-alarm .n2');
    const bad = [];
    const until = performance.now() + 8000;
    const look = () => {
      const p = place.getBoundingClientRect();
      const s = sprite.getBoundingClientRect();
      const away = Math.hypot((s.left + s.width / 2 - p.left) / p.width * 160 - 132, (s.top + s.height / 2 - p.top) / p.width * 160 - 70) > 4;
      if (away && getComputedStyle(bubble).visibility === 'visible') bad.push(1);
      if (!scene.classList.contains('ringing')) return done(bad.length);
      if (performance.now() > until) return done(-1);
      requestAnimationFrame(look);
    };
    look();
  }));
  check(`${tag} ring: her bubble is hidden whenever she is off her hiding spot`, pointing === 0, pointing < 0 ? 'the ring was still going after 8s' : `${pointing} frames pointing at air`);
  check(`${tag} ring: no page error`, errors.length === 0, errors.join('|'));
  const ended = await page.waitForFunction(() => !document.querySelector('.ring-scene').classList.contains('ringing'), null, { timeout: 8000 }).then(() => true, () => false);
  check(`${tag} ring: the ringing class goes away when the ring is over`, ended);
  const names = () => page.evaluate(() => document.querySelector('.ring-scene').getAnimations({ subtree: true }).map((a) => a.animationName));
  await click(page, '.ring-btn');
  await page.waitForFunction(() => { const n = document.querySelector('.ring-scene').getAnimations({ subtree: true }).map((a) => a.animationName); return n.includes('wake') && !n.includes('flash'); });
  await click(page, '.ring-btn');
  const again = await names();
  check(`${tag} ring: a second press after the clock flash is over flashes the clock again`, again.includes('flash') && again.includes('wake'), again.join());
  await page.waitForFunction(() => !document.querySelector('.ring-scene').classList.contains('ringing'), null, { timeout: 8000 });
  const squished = await page.evaluate(() => {
    const scene = document.querySelector('.ring-scene');
    scene.querySelector('.belfy-px').click();
    const before = scene.getAnimations({ subtree: true }).map((a) => a.animationName);
    scene.querySelector('.ring-btn').click();
    return { before, after: scene.getAnimations({ subtree: true }).map((a) => a.animationName) };
  });
  check(`${tag} ring: pressing the alarm mid squish rings, and the ring takes over from her squish`, squished.before.includes('squish') && squished.after.includes('wake') && !squished.after.includes('squish'), JSON.stringify(squished));
  await page.waitForFunction(() => !document.querySelector('.ring-scene').classList.contains('ringing'), null, { timeout: 8000 });

  const clear = await page.evaluate(() => { const c = document.querySelector('.win-logo').getBoundingClientRect(); const b = document.querySelector('.belfy-hum').getBoundingClientRect(); const [cx, cy, r] = [c.left + c.width / 2, c.top + c.height / 2, c.width / 2]; return Math.hypot(Math.max(b.left - cx, cx - b.right, 0), Math.max(b.top - cy, cy - b.bottom, 0)) - r; });
  check(`${tag} the hum bubble is outside the globe, ${Math.round(clear)}px clear`, clear >= 10);
  for (let i = 0; i < 4; i++) {
    await page.waitForFunction((i) => !document.querySelectorAll('.belfy-px')[i].getAnimations({ subtree: true }).some((a) => a.animationName === 'squish'), i);
    await page.evaluate((i) => { window.squishStarted = false; document.querySelectorAll('.belfy-px')[i].addEventListener('animationstart', (e) => { if (e.animationName === 'squish') window.squishStarted = true; }); }, i);
    await click(page, '.belfy-px', i);
    const squish = await page.waitForFunction(() => window.squishStarted, null, { timeout: 5000 }).then(() => true, () => false);
    check(`${tag} pixel Belfy ${i} squishes`, squish);
    const shown = await page.evaluate((i) => { const p = document.querySelectorAll('.belfy-px')[i]; const card = p.closest('.place'); const bubble = card.querySelector('.noise'); const r = p.getBoundingClientRect(); return { bubble: getComputedStyle(bubble).visibility === 'visible', belfy: getComputedStyle(p).opacity === '1' && r.width > 0 && r.bottom > 0 && r.top < innerHeight }; }, i);
    check(`${tag} pixel Belfy ${i} is visible whenever her bubble is`, !shown.bubble || shown.belfy, JSON.stringify(shown));
  }

  const [sx, sy] = await centre(page, '.stick', 0, -8);
  for (let k = 0; k < 2; k++) {
    await page.mouse.move(sx, sy);
    await page.mouse.down();
    await page.mouse.move(sx + 14, sy, { steps: 3 });
    await page.mouse.up();
    await frames(page, 30);
  }
  const lb = await page.locator('div.letter').boundingBox();
  await page.mouse.move(sx, sy);
  await page.mouse.down();
  await page.mouse.move(lb.x + lb.width / 2, lb.y + lb.height / 2, { steps: 15 });
  const lifted = await page.evaluate(() => document.querySelector('.stick').matches(':popover-open'));
  const where = () => page.evaluate(() => { const r = document.querySelector('.stick').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  check(`${tag} clipping: three pulls rip it and it lifts`, lifted);
  const first = await where();
  const moveTo = [lb.x + lb.width / 2 - 60, lb.y + lb.height / 2 + 40];
  await page.mouse.move(moveTo[0], moveTo[1], { steps: 10 });
  const next = await where();
  const off = Math.hypot(next[0] - first[0] - (moveTo[0] - (lb.x + lb.width / 2)), next[1] - first[1] - (moveTo[1] - (lb.y + lb.height / 2)));
  check(`${tag} clipping: it follows the pointer while carried, within 8px`, off < 8, `off by ${off.toFixed(1)}`);
  await page.mouse.up();
  await frames(page, 20);
  const coversNow = () => page.evaluate(() => {
    const s = document.querySelector('.stick');
    const a = (s.querySelector('canvas') ?? s).getBoundingClientRect();
    const slack = 5;
    const spot = (el) => { let left = 0; let top = 0; for (let n = el; n; n = n.offsetParent) { left += n.offsetLeft; top += n.offsetTop; } return [left - scrollX, top - scrollY, left - scrollX + el.offsetWidth, top - scrollY + el.offsetHeight]; };
    return [...document.querySelectorAll('.win-founder, div.letter, .byline, h1, h2, h3, .lede, input, .glossy, .privacy')]
      .filter((e) => e.offsetWidth)
      .map((e) => [e.className || e.tagName, ...spot(e)])
      .filter(([, l, t, r, b]) => a.right > l - slack && a.left < r + slack && a.bottom > t - slack && a.top < b + slack)
      .map((x) => x.join(','));
  });
  await settled(page);
  const covers = await coversNow();
  check(`${tag} clipping: its art clears the text and the window frames after the drop`, covers.length === 0, covers.join(','));
  check(`${tag} clipping: it is fully opaque after the drop`, await page.evaluate(() => getComputedStyle(document.querySelector('.stick')).opacity === '1'));
  for (const [fx, fy] of [[0.15, 0.2], [0.85, 0.2], [0.15, 0.85], [0.85, 0.85]]) {
    const piece = page.locator('.stick').first();
    await piece.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    const at = await piece.boundingBox();
    const [px, py] = [at.x + at.width / 2, at.y + at.height / 2 - 8];
    for (let k = 0; k < 2; k++) {
      await page.mouse.move(px, py);
      await page.mouse.down();
      await page.mouse.move(px + 14, py, { steps: 3 });
      await page.mouse.up();
      await frames(page, 30);
    }
    const letter = await page.locator('div.letter').boundingBox();
    await page.mouse.move(px, py);
    await page.mouse.down();
    await page.mouse.move(Math.min(w - 10, Math.max(10, letter.x + letter.width * fx)), Math.min(h - 80, Math.max(10, letter.y + letter.height * fy)), { steps: 15 });
    await page.mouse.up();
    await settled(page);
    const left = await coversNow();
    check(`${tag} clipping: dropped at ${fx} across and ${fy} down the letter, its art clears the text and the window frames`, left.length === 0, left.join(','));
  }

  const second = page.locator('.stick').nth(1);
  await second.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await scrolled(page);
  await second.focus();
  const before = await second.boundingBox();
  await page.keyboard.press('ArrowUp');
  await frames(page, 5);
  const moved = await second.boundingBox();
  check(`${tag} arrow key moves a clipping 16px`, Math.abs(moved.y - before.y + 16) < 2 && Math.abs(moved.x - before.x) < 2, `moved ${(moved.x - before.x).toFixed(1)},${(moved.y - before.y).toFixed(1)}`);

  await scrolled(page, 0);
  posts.length = 0;
  await page.locator('#email').fill('slide@example.com');
  const [bx, by] = await centre(page, '.hero button[type=submit]');
  await page.mouse.move(bx, by);
  await page.mouse.down();
  await page.mouse.move(bx, by - 150, { steps: 8 });
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} pressing the join pill and letting go somewhere else posts nothing`, posts.length === 0, `posts ${posts.length}`);
  const pillBox = await page.locator('.hero button[type=submit]').boundingBox();
  const [ex1, ey1] = [pillBox.x + pillBox.width - 3, pillBox.y + pillBox.height / 2];
  const [ex2, ey2] = [pillBox.x + pillBox.width + 6, pillBox.y + pillBox.height / 2];
  await page.mouse.move(ex1, ey1);
  await page.mouse.down();
  await page.mouse.move(ex2, ey2, { steps: 4 });
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} pressing 3px inside the pill edge and letting go 6px outside posts nothing`, posts.length === 0, `posts ${posts.length}`);
  await scrolled(page, 0);
  const middle = async (sel) => { const box = await page.locator(sel).first().boundingBox(); return [box.x + box.width / 2, box.y + box.height / 2]; };
  const [nx, ny] = await middle('.nokia');
  const [qx, qy] = await middle('.hero button[type=submit]');
  await page.mouse.move(nx, ny);
  await page.mouse.down();
  await page.mouse.move(qx, qy, { steps: 12 });
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} dragging the Nokia onto the pill and letting go posts nothing`, posts.length === 0, `posts ${posts.length}`);
  const [wx, wy] = await centre(page, '.hero button[type=submit]');
  await page.mouse.move(wx, wy);
  await page.mouse.down();
  await page.mouse.wheel(0, 300);
  await scrolled(page);
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} pressing the join pill, wheel-scrolling and letting go over its old spot posts nothing`, posts.length === 0, `posts ${posts.length}`);
  await scrolled(page, 0);
  for (const drop of ['wheel', 'key', 'menu']) {
    await scrolled(page, 0);
    posts.length = 0;
    const [hx, hy] = await centre(page, '.hero h1');
    await page.mouse.move(hx, hy);
    await page.mouse.down();
    if (drop === 'wheel') await page.mouse.wheel(0, 40);
    if (drop === 'key') await page.keyboard.down('Shift');
    if (drop === 'menu') await page.evaluate(() => document.dispatchEvent(new Event('contextmenu', { bubbles: true })));
    await scrolled(page);
    const [jx, jy] = await centre(page, '.hero button[type=submit]');
    await page.mouse.move(jx, jy, { steps: 6 });
    await page.mouse.up();
    if (drop === 'key') await page.keyboard.up('Shift');
    await frames(page, 20);
    check(`${tag} pressing the headline, a ${drop} drop, then letting go over the join pill posts nothing`, posts.length === 0, `posts ${posts.length}`);
    await scrolled(page, 0);
  }
  const [sx0, sy0] = await centre(page, '.start');
  await page.mouse.move(sx0, sy0);
  await page.mouse.down();
  await page.mouse.move(sx0, sy0 - 150, { steps: 6 });
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} pressing Start and sliding 150px away opens no menu`, await page.evaluate(() => document.querySelector('#start-menu').hidden));
  posts.length = 0;
  await page.mouse.move(1, h / 2);
  await frames(page, 10);
  if (w < 500) {
    const sig = await page.evaluate(() => { const s = document.querySelector('.signature'); s.scrollIntoView({ block: 'center', behavior: 'instant' }); const r = s.getBoundingClientRect(); const row = document.querySelector('.byline').getBoundingClientRect(); return { lines: Math.round(r.height / parseFloat(getComputedStyle(s).lineHeight)), left: Math.round(r.left - row.left), right: Math.round(innerWidth - r.right), text: s.textContent }; });
    check(`${tag} the byline keeps john in the text column, two lines at most`, sig.lines <= 2 && sig.left >= 0 && sig.right >= 0 && sig.text === 'john', JSON.stringify(sig));
  }
  const props = () => page.evaluate(() => [...document.querySelectorAll('.capsule > *, .hero .privacy, #email, .hero .glossy')].filter((e) => e.offsetWidth).map((e) => { let top = 0; for (let n = e; n; n = n.offsetParent) top += n.offsetTop; return (e.className.baseVal ?? e.className).split(' ')[0] + top; }));
  const propsBefore = await props();
  if (w < 500) {
    await scrolled(page, 0);
    await click(page, '.nokia');
    await page.waitForFunction(() => document.querySelector('#note-hero').dataset.state === 'capsule');
    await page.mouse.move(1, h / 2);
    await frames(page, 40);
    const seen = await page.evaluate(() => document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('#note-hero').getBoundingClientRect().bottom);
    check(`${tag} after the Nokia tap the slot is fully above the taskbar`, seen >= 0, `${Math.round(seen)}px`);
    check(`${tag} the Nokia note shows in the message slot and moves nothing`, JSON.stringify(await props()) === JSON.stringify(propsBefore), `${propsBefore} vs ${await props()}`);
    const gap = await page.evaluate(() => { const n = document.querySelector('#note-hero').getBoundingClientRect(); const p = document.querySelector('.hero .privacy').getBoundingClientRect(); return Math.max(n.top - p.bottom, p.top - n.bottom); });
    check(`${tag} the slot sits 24px or less from the footnote`, gap <= 24 && gap >= 0, `gap ${gap}`);
    await click(page, '.mountain');
    await page.waitForFunction(() => document.querySelector('.mountain').classList.contains('planted'));
    await page.mouse.move(1, h / 2);
    await frames(page, 10);
    check(`${tag} pressing the matterhorn plants its flag, leaves the slot to the Nokia and moves nothing`, JSON.stringify(await props()) === JSON.stringify(propsBefore) && await page.evaluate(() => document.querySelector('#note-hero').dataset.from === 'nokia'), `${propsBefore} vs ${await props()}`);
  }
  const [ex, ey] = await centre(page, '#email');
  await page.mouse.click(ex, ey, { button: 'right' });
  await page.locator('#email').fill('flow@example.com');
  await page.locator('#email').press('Enter');
  await frames(page, 30);
  await page.waitForFunction(() => document.querySelector('#note-hero').dataset.state);
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await scrolled(page, 0);
  const note = await page.evaluate(() => [document.querySelector('#note-hero').getBoundingClientRect().bottom, document.querySelector('.taskbar').getBoundingClientRect().top]);
  const propsAfter = await props();
  check(`${tag} the join result does not move the props`, JSON.stringify(propsAfter) === JSON.stringify(propsBefore), `${propsBefore} vs ${propsAfter}`);
  if (h >= 800) check(`${tag} the join result sits above the taskbar`, note[0] <= note[1], `note bottom ${Math.round(note[0])} taskbar top ${Math.round(note[1])}`);
  check(`${tag} a right-click in the email box, then Enter, posts once`, posts.length === 1, `posts ${posts.length}`);
  await page.locator('#email').fill('touch@example.com');
  const cdp = await context.newCDPSession(page);
  const [mx0, my0] = await centre(page, '.mountain');
  const finger = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  await finger('touchStart', mx0, my0);
  for (let k = 1; k <= 6; k++) await finger('touchMove', mx0 + 8 * k, my0 + 4 * k);
  await finger('touchEnd');
  await frames(page, 20);
  posts.length = 0;
  await page.evaluate(() => document.querySelector('.hero button[type=submit]').click());
  await frames(page, 30);
  check(`${tag} a screen reader click on join still posts once after a touch drag on the matterhorn`, posts.length === 1, `posts ${posts.length}`);
  for (const [email, want] of [['nope', 0], ['real@example.com', 1]]) {
    posts.length = 0;
    await page.locator('#email').fill(email);
    await click(page, '.hero button[type=submit]');
    await frames(page, 30);
    check(`${tag} one real click on join with ${want ? 'a good' : 'a bad'} email posts ${want}`, posts.length === want, `posts ${posts.length}`);
  }

  await scrolled(page, 0);
  const open = () => page.evaluate(() => !document.querySelector('#start-menu').hidden);
  await click(page, '.start');
  await page.waitForFunction(() => !document.querySelector('#start-menu').hidden);
  const openedAt = Date.now();
  await after(page, 500);
  check(`${tag} start is still open 500ms after a real mouse click on where it is drawn`, (await open()) && Date.now() - openedAt >= 500);
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => document.querySelector('#start-menu').hidden);
  check(`${tag} Escape closes the start menu`, !(await open()));
  await click(page, '.start');
  await page.waitForFunction(() => !document.querySelector('#start-menu').hidden);
  await page.mouse.click(w / 2, h / 3);
  await page.waitForFunction(() => document.querySelector('#start-menu').hidden);
  check(`${tag} a click outside closes the start menu`, !(await open()));
  await page.focus('.start');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !document.querySelector('#start-menu').hidden);
  check(`${tag} start opens by Enter`, await open());
  if (w >= 500) await noteOpen(page, tag, w);
  else {
    await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
    await scrolled(page);
    const end = await page.evaluate(() => { const last = [...document.querySelectorAll('.foot > *')].filter((e) => e.offsetWidth).pop(); return document.querySelector('.taskbar').getBoundingClientRect().top - last.getBoundingClientRect().bottom; });
    check(`${tag} at the very end of the page the last line is 16px or more above the taskbar`, end >= 16, `${Math.round(end)}px`);
  }
  check(`${tag} no page error at the end`, errors.length === 0, errors.join('|'));
  await context.close();
}

for (const [w, h] of [[360, 640], [430, 640]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}x${h}`);
  await context.close();
}

for (const [w, h] of [[768, 1024], [768, 700], [900, 700], [900, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}x${h}`);
  await slotNoteCheck(page, `${w}x${h}`);
  await context.close();
}

for (const w of [1024, 1100, 1180, 1280, 1440]) {
  const context = await browser.newContext({ viewport: { width: w, height: w === 1024 ? 768 : 800 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}`);
  const near = await page.evaluate(() => [...document.querySelectorAll('.hero .mountain, .hero .nokia, .hero .nokia-note, .hero .toy')]
    .filter((e) => e.offsetWidth)
    .map((e) => { const r = e.getBoundingClientRect(); return [e.className.baseVal ?? e.className, Math.round(r.left), Math.round(innerWidth - r.right)]; })
    .filter(([, left, right]) => left < 24 || right < 24));
  check(`${w} the hero props stay 24px inside the screen edges`, near.length === 0, JSON.stringify(near));
  const noteHidden = await page.evaluate(() => getComputedStyle(document.querySelector('.nokia-note')).display === 'none');
  if (noteHidden) await slotNoteCheck(page, `${w}x${await page.evaluate(() => innerHeight)}`);
  if (!noteHidden) {
  const label = await page.evaluate(() => { const n = document.querySelector('.nokia-note'); return [n.getClientRects().length, Math.round(n.getBoundingClientRect().height), parseFloat(getComputedStyle(n).lineHeight)]; });
  check(`${w} the time capsule label is one line`, label[1] <= label[2] + 16, JSON.stringify(label));
  const geo = await page.evaluate(() => { const r = (s) => { const b = document.querySelector(s).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }; return { nav: r('.nav'), mountain: r('.hero .mountain'), nokia: r('.hero .nokia'), belfy: r('.win-logo') }; });
  check(`${w} the tiles stand 24px below the nav and level with Belfy`, geo.mountain[1] - geo.nav[3] >= 24 && geo.nokia[1] - geo.nav[3] >= 24 && geo.mountain[1] < geo.belfy[3] && geo.mountain[3] > geo.belfy[1], JSON.stringify(geo));
  await noteOpen(page, `${w}`, w);
  const under = await page.evaluate(() => { const n = document.querySelector('.nokia-note').getBoundingClientRect(); const t = document.querySelector('.hero .nokia').getBoundingClientRect(); const line = parseFloat(getComputedStyle(document.querySelector('.nokia-note')).lineHeight); return { width: n.width, lines: Math.round((n.height - 12) / line), gap: n.top - t.bottom, right: Math.abs(n.right - t.right) }; });
  if (w < 1280) check(`${w} the opened note sits under its tile, 220px wide, three lines at most`, under.width >= 220 && under.lines <= 3 && under.gap >= 0 && under.gap <= 24 && under.right <= 2, JSON.stringify(under));
  }
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  for (const [query, state] of [['?joined=1', 'ok'], ['?error=email', 'error'], ['?error=busy', 'error']]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(`${base}${query}`);
    await frames(page, 30);
    const at = await page.evaluate(() => ({ y: scrollY, state: document.querySelector('#note-hero').dataset.state, text: document.querySelector('#note-hero').textContent.length > 0 }));
    check(`${w}x${h} a page opened with ${query} stays at the top and shows the message in the hero`, at.y === 0 && at.state === state && at.text, JSON.stringify(at));
    await context.close();
  }
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await click(page, '.nokia');
  await page.waitForFunction(() => document.querySelector('.nokia').getAttribute('aria-pressed') === 'true');
  await page.setViewportSize({ width: 375, height: 812 });
  const rested = await page.waitForFunction(() => document.querySelector('.nokia').getAttribute('aria-pressed') === 'false' && !document.querySelector('.nokia-note').hasAttribute('data-open'), null, { timeout: 3000 }).then(() => true, () => false);
  check('1440 to 375 an open time capsule note is closed and its button rests', rested);
  await click(page, '.mountain');
  await page.waitForFunction(() => document.querySelector('.mountain').classList.contains('planted'));
  const flag = await page.evaluate(() => getComputedStyle(document.querySelector('.mountain .flag')).display);
  check('375 tapping the matterhorn plants its flag, as its label says', flag === 'block', flag);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  const state = await page.evaluate(() => {
    const px = document.querySelector('.ring-scene .belfy-px');
    px.click();
    const squishing = px.getAnimations({ subtree: true }).some((a) => a.animationName === 'squish');
    document.querySelector('.ring-btn').click();
    return { squishing, ringing: document.querySelector('.ring-scene').classList.contains('ringing') };
  });
  check('1440 pressing the alarm while bedroom Belfy squishes still rings it', state.squishing && state.ringing, JSON.stringify(state));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{"message":"saved"}' }));
  await page.goto(base);
  await page.fill('.hero #email', 'kid@example.com');
  await page.click('.hero button[type=submit]');
  await page.waitForFunction(() => localStorage.getItem('heybelfy-joined'));
  await click(page, '.nokia');
  await page.waitForFunction(() => document.querySelector('.nokia-note').hasAttribute('data-open'));
  const shown = await page.evaluate(() => document.querySelector('.nokia-note').textContent);
  const now = new Date();
  const day = `${now.getDate()} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[now.getMonth()]} ${now.getFullYear()}`;
  check('1440 after a join the open time capsule shows today and a time', shown.startsWith(`You joined on ${day} at `) && /at (1[0-2]|[1-9]):[0-5]\d (AM|PM)$/.test(shown), shown);
  await click(page, '.nokia');
  await page.waitForFunction(() => !document.querySelector('.nokia-note').hasAttribute('data-open'));
  const label = await page.evaluate(() => document.querySelector('.nokia-note').textContent);
  check('1440 the closed time capsule label is back to press me: time capsule', label === 'press me: time capsule', label);
  await context.close();
}

const webgl = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const [w, h] of [[1440, 900], [375, 812]]) {
  const context = await webgl.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.clock.install();
  await page.goto(base);
  const open = await page.evaluate(() => {
    const seen = (q) => {
      const el = document.querySelector(q);
      const r = el.getBoundingClientRect();
      return getComputedStyle(el).visibility === 'visible' && getComputedStyle(el).opacity === '1' && el.getAnimations().length === 0 && el.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
    };
    const copy = ['.hero .lede', '.hero .waitlist', '.hero .privacy'].every((q) => { const el = document.querySelector(q); return getComputedStyle(el).opacity === '1' && el.getAnimations().length === 0; });
    return { h1: seen('h1') && copy, email: seen('#email'), cover: document.documentElement.classList.contains('booting') || getComputedStyle(document.body).visibility !== 'visible' || !!document.querySelector('.crt-boot') };
  });
  check(`${w}x${h} the headline, the line under it, the email box and the privacy line are fully opaque on the first frame, with no fade and no dark cover or boot canvas`, open.h1 && open.email && !open.cover, JSON.stringify(open));
  await context.close();
}
await webgl.close();

for (const [w, h] of [[768, 1024], [1100, 900], [1440, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await page.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
  await settled(page);
  const room = await page.evaluate(() => {
    const place = document.querySelector('.tile-alarm .place').getBoundingClientRect();
    const art = document.querySelector('.tile-alarm .room').getBoundingClientRect();
    const pillow = document.querySelector('.tile-alarm .spot-pillow').getBoundingClientRect();
    return { placeH: place.height, roomH: art.height, pillowTop: (pillow.top - art.top) / art.height, pillowLeft: (pillow.left - art.left) / art.width };
  });
  check(`${w} the alarm card's overlay is exactly as tall as its room picture, so Belfy and the pillow sit on the drawing`, Math.abs(room.placeH - room.roomH) <= 1, `overlay ${room.placeH.toFixed(1)}px, picture ${room.roomH.toFixed(1)}px`);
  if (w === 1100) {
    await page.evaluate(() => document.querySelector('.nokia').scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    await click(page, '.nokia');
    const open = await page.evaluate(() => document.querySelector('.nokia').getAttribute('aria-pressed') === 'true' && document.querySelector('.nokia-note').hasAttribute('data-open'));
    await click(page, '.mountain');
    const after = await page.evaluate(() => ({ pressed: document.querySelector('.nokia').getAttribute('aria-pressed'), open: document.querySelector('.nokia-note').hasAttribute('data-open'), flag: document.querySelector('.mountain').classList.contains('planted') }));
    check(`${w} pressing the matterhorn while the Nokia note is open closes the Nokia`, open && after.flag && after.pressed === 'false' && !after.open, JSON.stringify({ open, ...after }));
  }
  await context.close();
}

for (const dpr of [1, 2]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: dpr, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const bottom = await page.evaluate(() => document.querySelector('.nav').getBoundingClientRect().bottom);
  const shot = await page.screenshot({ clip: { x: 290, y: bottom - 4, width: 570, height: 10 } });
  const step = await page.evaluate(async (data) => {
    const bmp = await createImageBitmap(new Blob([new Uint8Array(data)], { type: 'image/png' }));
    const c = new OffscreenCanvas(bmp.width, bmp.height);
    const g = c.getContext('2d');
    g.drawImage(bmp, 0, 0);
    const px = g.getImageData(0, 0, bmp.width, bmp.height).data;
    const light = (x, y) => { const i = (y * bmp.width + x) * 4; return px[i] + px[i + 1] + px[i + 2]; };
    const rows = [];
    for (let x = 0; x < bmp.width; x++) {
      const col = Array.from({ length: bmp.height }, (_, y) => light(x, y));
      const half = (Math.min(...col) + Math.max(...col)) / 2;
      rows.push(col.findIndex((v) => v < half));
    }
    return Math.max(...rows) - Math.min(...rows);
  }, [...shot]);
  check(`1440 dpr ${dpr} the nav's bottom line is straight from 290 to 860, no step`, step === 0, `${step} device px`);
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 500 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  let seen = 0;
  for (const sel of ['.hero button[type=submit]', '.hero .see-alarm', '.nav-join', '.start', '.join-now', '.ring-btn', '.glossy.song']) {
    const pill = page.locator(sel).first();
    const box = await pill.boundingBox();
    if (!box) continue;
    seen++;
    await pill.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    await page.waitForFunction((el) => !el.closest('.reveal') || el.closest('.reveal').classList.contains('in'), await pill.elementHandle());
    await settled(page);
    const tall = await pill.evaluate((el) => el.getBoundingClientRect().height);
    const text = await pill.evaluate((el) => getComputedStyle(el).color);
    const shot = await pill.screenshot();
    const worst = await page.evaluate(async ([data, text]) => {
      const bmp = await createImageBitmap(new Blob([new Uint8Array(data)], { type: 'image/png' }));
      const c = new OffscreenCanvas(bmp.width, bmp.height);
      const g = c.getContext('2d');
      g.drawImage(bmp, 0, 0);
      const lum = ([r, gr, b]) => [r, gr, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
      const fg = lum(text.match(/\d+/g).slice(0, 3).map(Number));
      let low = 99;
      for (const x of [10, bmp.width - 10]) {
        const px = g.getImageData(x, Math.floor(bmp.height / 2), 1, 1).data;
        const bg = lum([px[0], px[1], px[2]]);
        low = Math.min(low, (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05));
      }
      return low;
    }, [[...shot], text]);
    const tap = await pill.evaluate((el) => { const r = el.getBoundingClientRect(); const x = r.left + r.width / 2; return [-1.5, r.height + 1.5].map((dy) => { const hit = document.elementFromPoint(x, r.top + dy); return !!hit && el.contains(hit); }); });
    check(`${w} the pill ${sel} is 40px tall to look at and taps 44px tall (1.5px above and below still hit it)`, (w < 768 && /submit|see-alarm/.test(sel) ? tall === 44 && tap[0] : tall === 40 && tap.every(Boolean)), `${tall}px, hits ${tap}`);
    const outside = await pill.evaluate((el) => { const r = el.getBoundingClientRect(); const cx = r.left + r.width / 2; const cy = r.top + r.height / 2; return [[cx, r.top - 4], [cx, r.bottom + 4], [r.right + 4, cy], [r.left - 4, cy]].map(([x, y]) => { const hit = document.elementFromPoint(x, y); return !!hit && el.contains(hit); }); });
    check(`${w} the pill ${sel} takes no tap 4px outside: above, below, right and left land elsewhere`, outside.every((v) => !v), `hits ${outside}`);
    check(`${w} the pill ${sel} text holds contrast 4.5`, worst >= 4.5, worst.toFixed(2));
  }
  check(`${w} the pill check saw the pills`, seen === (w < 768 ? 6 : 7), `${seen}`);
  await context.close();
}

for (const [w, h] of [[812, 375], [667, 375]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const fit = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    const bar = box('.taskbar').top;
    const inside = (q) => { const r = box(q); return r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= bar; };
    return { email: inside('#email'), join: inside('.hero button[type=submit]'), sideways: document.documentElement.scrollWidth > innerWidth, bar, emailBottom: box('#email').bottom, joinBottom: box('.hero button[type=submit]').bottom };
  });
  check(`${w}x${h} the email box and the join pill sit fully above the taskbar on the first screen`, fit.email && fit.join, JSON.stringify(fit));
  check(`${w}x${h} no sideways scroll`, !fit.sideways);
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 500 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await page.evaluate(() => document.fonts.ready);
  const got = await page.evaluate(() => {
    const read = (sel) => {
      const el = document.querySelector(sel);
      const cs = getComputedStyle(el);
      const before = getComputedStyle(el, '::before');
      const after = getComputedStyle(el, '::after');
      const shine = getComputedStyle(el.querySelector('.pill-shine'));
      return { height: cs.height, radius: cs.borderTopLeftRadius, padding: cs.padding, display: cs.display, justify: cs.justifyContent, size: cs.fontSize, weight: cs.fontWeight, spacing: cs.letterSpacing, color: cs.color, textShadow: cs.textShadow, shadow: cs.boxShadow, deco: cs.textDecorationLine, position: cs.position, bg: cs.backgroundImage, border: [cs.borderTopWidth, cs.borderTopStyle, cs.borderTopColor], family: cs.fontFamily, hover: null, width: el.getBoundingClientRect().width, textW: (() => { const r = document.createRange(); r.selectNodeContents(el.lastChild); return r.getBoundingClientRect().width; })(), beforeBlend: before.mixBlendMode, beforeShadow: before.boxShadow, beforeRadius: before.borderTopLeftRadius, beforePE: before.pointerEvents, afterBlend: after.mixBlendMode, afterShadow: after.boxShadow, afterRadius: after.borderTopLeftRadius, shine: [shine.top, shine.left, shine.right, shine.height, shine.backgroundImage] };
    };
    return { join: read('.hero button[type=submit]'), alarm: read('.hero .see-alarm'), nav: read('.nav-join'), task: read('.join-now'), inter: document.fonts.check('500 18px Inter'), figtree: getComputedStyle(document.querySelector('.hero .lede')).fontFamily };
  });
  const near = (a, b) => Math.abs(a - b) < 0.02;
  const nums = (v) => (v.match(/-?[\d.]+/g) || []).map(Number);
  for (const [name, p] of [['join', got.join], ['alarm', got.alarm], ['nav join', got.nav], ['taskbar join', got.task]].filter(([n, p]) => !(n === 'nav join' && p.display === 'none'))) {
    const tag = `${w} ${name} pill`;
    const high = w < 768 && (name === 'join' || name === 'alarm') ? '44px' : '40px';
    check(`${tag} is 40px tall (44px for the phone hero buttons), a 999px capsule, padding 0 20 1 16, flex centred`, p.height === high && parseFloat(p.radius) >= 20 && p.padding === '0px 20px 1px 16px' && /flex$/.test(p.display) && p.justify === 'center', JSON.stringify([p.height, p.radius, p.padding, p.display, p.justify]));
    check(`${tag} text is 18px, weight 500, tracking -0.54px, black, no underline`, p.size === '18px' && p.weight === '500' && p.spacing === '-0.54px' && p.color === 'rgb(0, 0, 0)' && p.deco === 'none', JSON.stringify([p.size, p.weight, p.spacing, p.color, p.deco]));
    check(`${tag} has the white text shadow and the 0 10 24 lift`, /rgba\(255, 255, 255, 0\.8\) 0px 2px 2px/.test(p.textShadow) && /rgba\(0, 0, 0, 0\.12\d*\) 0px 10px 24px/.test(p.shadow), `${p.textShadow} | ${p.shadow}`);
    check(`${tag} layers: screen rim and colour burn band`, p.beforeBlend === 'screen' && p.afterBlend === 'color-burn' && /0px -15px 2px -12px/.test(p.beforeShadow) && nums(p.beforeShadow).includes(0.25) && /0px -8px 0px 4px/.test(p.afterShadow) && p.afterShadow.includes('rgb(179, 179, 179)') && p.beforePE === 'none', `${p.beforeShadow} | ${p.afterShadow}`);
    check(`${tag} gloss is 12px tall, 3px down, 12px in, white .95 to .5 to .04`, p.shine[0] === '3px' && p.shine[1] === '12px' && p.shine[2] === '12px' && p.shine[3] === '12px' && ['0.95', '0.5', '0.04'].every((a) => p.shine[4].includes(`rgba(255, 255, 255, ${a})`)), JSON.stringify(p.shine));
    check(`${tag} is as wide as its words plus 36px and 2px of border, never stretched`, Math.abs(p.width - (p.textW + 38)) <= 1.5, `${p.width} vs ${p.textW}`);
    check(`${tag} is set in Inter with heyclicky's fallbacks`, /^Inter, -apple-system, BlinkMacSystemFont, sans-serif$/.test(p.family), p.family);
  }
  const blue = ['rgb(237, 244, 255) 0%', 'rgb(214, 231, 255) 18%', 'rgb(162, 199, 255) 50%', 'rgb(153, 203, 248) 80%', 'rgb(162, 210, 247) 100%'];
  const grey = ['rgb(251, 251, 251) 0%', 'rgb(237, 237, 237) 42%', 'rgb(228, 228, 228) 100%'];
  for (const [name, p] of [['join', got.join], ['nav join', got.nav], ['taskbar join', got.task]]) check(`${w} ${name} pill is the five stop blue with a 1px #221898 border`, blue.every((s) => p.bg.includes(s)) && p.border.join() === '1px,solid,rgb(34, 24, 152)', `${p.bg} ${p.border}`);
  check(`${w} alarm pill is the three stop white with a 1px #626262 border`, grey.every((s) => got.alarm.bg.includes(s)) && got.alarm.border.join() === '1px,solid,rgb(98, 98, 98)', `${got.alarm.bg} ${got.alarm.border}`);
  check(`${w} Inter really loaded for the buttons and the rest of the page stays Figtree`, got.inter && /^Figtree/.test(got.figtree), `${got.inter} ${got.figtree}`);
  const a = await page.locator('.hero button[type=submit]').boundingBox();
  const b = await page.locator('.hero .see-alarm').boundingBox();
  const side = Math.abs(a.y - b.y) < 1;
  const rowWidth = (await page.locator('.hero .join-row').boundingBox()).width;
  check(`${w} the two hero pills sit side by side when both fit the row and stack when they do not`, side === (a.width + b.width + 12 <= rowWidth), JSON.stringify([a.width, b.width, rowWidth, side]));
  const move = async (sel) => {
    const el = page.locator(sel);
    await el.scrollIntoViewIfNeeded();
    const box = await el.boundingBox();
    if (w < 500) return null;
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.waitForFunction((s) => getComputedStyle(document.querySelector(s)).opacity === '0.8', sel);
    const dim = await el.evaluate((n) => getComputedStyle(n).opacity);
    await page.mouse.down();
    await page.waitForFunction((s) => getComputedStyle(document.querySelector(s)).transform === 'matrix(0.97, 0, 0, 0.97, 0, 0)', sel);
    await page.mouse.up();
    return dim;
  };
  const dim = await move('.hero .see-alarm');
  if (dim !== null) check(`${w} hover dims the alarm pill to .8`, dim === '0.8', dim);
  await context.close();
}

const pcHero = [[1280, 720, 48, 205], [1366, 768, 49, 245], [1280, 800, 56, 262], [1280, 960, 56, 340], [1280, 1024, 56, 370], [1366, 1024, 56, 400], [1440, 900, 72, 310], [1920, 1080, 108, 400]];
for (const [w, h, minType, minBelfy] of pcHero) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    const words = (q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; };
    const belfy = box('.hero .win-logo');
    const [hill, phone] = [box('.hero .mountain'), box('.hero .nokia')];
    const email = box('#email');
    const [join, see] = ['.hero button[type=submit]', '.hero .see-alarm'].map(box);
    const parts = [['headline', [box('.hero h1')]], ['lede', [box('.hero .lede')]], ['belfy', [belfy]], ['hum', [box('.hero .belfy-hum')]], ['matterhorn', [hill]], ['nokia', [phone]], ['email', [email]], ['join', [join]], ['see the alarm', [see]], ['privacy', [box('.hero .privacy')]],
      ...[...document.querySelectorAll('.hero .nokia-note')].filter((e) => e.offsetWidth).map((e) => ['nokia note', [e.getBoundingClientRect()]])];
    const hits = [];
    for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) {
      if (parts[i][0] === 'belfy' && parts[j][0] === 'hum') continue;
      if (parts[i][1].some((a) => parts[j][1].some((b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom))) hits.push(`${parts[i][0]} + ${parts[j][0]}`);
    }
    const note = document.querySelector('.hero .nokia-note').getBoundingClientRect();
    return {
      type: parseFloat(getComputedStyle(document.querySelector('.hero h1')).fontSize), lines: words('.hero h1').length, typeMid: (words('.hero h1')[0].left + words('.hero h1')[0].right) / 2,
      belfy: belfy.width, mid: (belfy.left + belfy.right) / 2, tiles: [hill.width, hill.height, phone.width, phone.height], gapL: belfy.left - hill.right, gapR: phone.left - belfy.right,
      order: [box('.hero h1').top, box('.hero .lede').top, Math.min(hill.top, belfy.top, phone.top), email.top, box('.hero .privacy').top],
      rowLeft: hill.left, rowRight: phone.right, email: [email.left, email.right, email.top], pills: [join.height, see.height, join.top, see.top, join.width, see.width, join.right, see.left],
      row: box('.hero .join-row'), levels: [hill.top < belfy.bottom && hill.bottom > belfy.top, phone.top < belfy.bottom && phone.bottom > belfy.top],
      hits,
      hint: [Math.round(note.width), document.querySelector('.hero .nokia').title],
      above: box('.taskbar').top - Math.max(box('#note-hero').bottom, ...parts.map(([, rects]) => Math.max(...rects.map((r) => r.bottom)))),
      edges: [hill.left, innerWidth - phone.right], underNav: box('.hero h1').top - box('.nav').bottom, ledeGap: box('.hero .lede').top - box('.hero h1').bottom,
      sideways: document.documentElement.scrollWidth > innerWidth, page: document.documentElement.scrollHeight,
    };
  });
  const tag = `${w}x${h}`;
  check(`${tag} the headline is ${minType}px or bigger, two lines, centred`, g.type >= minType && g.lines === 2 && Math.abs(g.typeMid - w / 2) <= 2, `${g.type}px, ${g.lines} lines, middle ${Math.round(g.typeMid)}`);
  check(`${tag} Belfy is ${minBelfy}px or bigger and centred`, g.belfy >= minBelfy && Math.abs(g.mid - w / 2) <= 2, `${Math.round(g.belfy)}px, middle ${Math.round(g.mid)}`);
  check(`${tag} the sprite buttons are the same 80px square and level with her`, g.tiles.every((t) => Math.round(t) === 80) && g.levels.every(Boolean), JSON.stringify(g.tiles.map(Math.round)));
  check(`${tag} both sprites hug Belfy with a gap of 24px to 64px`, [g.gapL, g.gapR].every((d) => d >= 24 && d <= 64), `${Math.round(g.gapL)}px and ${Math.round(g.gapR)}px`);
  check(`${tag} the order is the phone's: headline, lede, tiles and Belfy in one row, email and pills, privacy line`, g.order.every((t, i) => i === 0 || t > g.order[i - 1]), JSON.stringify(g.order.map(Math.round)));
  check(`${tag} the pills keep their natural width, 260px at most, side by side with the email box, and the row is no wider than 576px and centred`, g.pills[4] <= 260 && g.pills[5] <= 260 && g.pills[2] === g.pills[3] && g.pills[6] < g.pills[7] && g.pills[2] === g.email[2] && g.row.width <= 577 && Math.abs((g.row.left + g.row.right) / 2 - w / 2) <= 2, JSON.stringify({ pills: g.pills.map(Math.round), email: g.email.map(Math.round), row: [g.row.left, g.row.right].map(Math.round) }));
  check(`${tag} the pills are 40px tall`, g.pills[0] === 40 && g.pills[1] === 40, JSON.stringify(g.pills.slice(0, 2)));
  check(`${tag} the time capsule hint is out of sight until it opens, and the Nokia keeps it as its title`, g.hint[0] <= 1 && /time capsule/.test(g.hint[1]), JSON.stringify(g.hint));
  check(`${tag} the headline has 16px under the nav and the lede 6px under the headline`, g.underNav >= 16 && g.ledeGap >= 6, `${Math.round(g.underNav)}px and ${Math.round(g.ledeGap)}px`);
  check(`${tag} headline, Belfy, tiles, email, pills and privacy line all end above the taskbar`, g.above >= 0, `${Math.round(g.above)}px`);
  check(`${tag} nothing in the hero overlaps anything else`, g.hits.length === 0, g.hits.join(', '));
  check(`${tag} both tiles sit fully inside the screen, 8px from its edges at least`, g.edges.every((e) => e >= 8), JSON.stringify(g.edges.map(Math.round)));
  check(`${tag} no sideways scroll, page under the height limit`, !g.sideways && (w !== 1440 || g.page <= 2740), `${g.page}px`);
  const glass = await page.evaluate(() => {
    const e = document.querySelector('.crt');
    const c = getComputedStyle(e);
    const r = e.getBoundingClientRect();
    return { position: c.position, pointer: c.pointerEvents, covers: r.left <= 0 && r.top <= 0 && r.right >= innerWidth && r.bottom >= innerHeight, above: +c.zIndex > +getComputedStyle(document.querySelector('.hero')).zIndex || getComputedStyle(document.querySelector('.hero')).zIndex === 'auto' && +c.zIndex > 0 };
  });
  check(`${tag} the CRT glass is fixed over the whole screen, above the hero, and lets every tap through`, glass.position === 'fixed' && glass.pointer === 'none' && glass.covers && glass.above, JSON.stringify(glass));
  const corner = decodePng(await page.screenshot({ clip: { x: 0, y: 0, width: 4, height: 4 } })).at(0, 0);
  const [cr, cg, cb] = [0, 2, 4].map((i) => parseInt(corner.slice(i, i + 2), 16));
  check(`${tag} the top-left corner pixel is the dark tube colour, so the rounded glass corner is there`, Math.abs(cr - 0x14) <= 12 && Math.abs(cg - 0x1c) <= 12 && Math.abs(cb - 0x33) <= 12, corner);
  if (w === 1440) {
    await page.locator('#email').fill('real@example.com');
    await click(page, '.hero button[type=submit]');
    await page.waitForFunction(() => document.querySelector('#note-hero').dataset.state === 'ok');
    const after = await page.evaluate(() => {
      const p = document.querySelector('.hero .privacy');
      const link = p.querySelector('a[href^="mailto:"]').getBoundingClientRect();
      const note = document.querySelector('#note-hero').getBoundingClientRect();
      const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
      return { visible: getComputedStyle(p).visibility === 'visible', link: link.width > 0 && link.bottom <= bar, apart: p.getBoundingClientRect().top >= note.bottom - 1 || p.getBoundingClientRect().bottom <= note.top + 1 };
    });
    check(`${tag} after a good join the privacy line and its hello@ link are still there, above the taskbar and clear of the message`, after.visible && after.link && after.apart, JSON.stringify(after));
  }
  await context.close();
}

for (const [w, h] of [[1280, 480], [1280, 600], [1280, 720], [1440, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const shut = await page.evaluate(() => { const n = document.querySelector('.nokia-note').getBoundingClientRect(); const r = document.querySelector('.hero .win-logo').getBoundingClientRect(); return n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom; });
  check(`${w}x${h} the closed time capsule label stays clear of Belfy`, !shut);
  await click(page, '.hero .nokia');
  await page.waitForFunction(() => document.querySelector('.nokia-note').hasAttribute('data-open') || document.querySelector('#note-hero').dataset.state === 'capsule');
  await settled(page);
  const open = await page.evaluate(() => {
    const note = document.querySelector('.nokia-note');
    const n = (note.offsetWidth ? note : document.querySelector('#note-hero')).getBoundingClientRect();
    const hit = ['.hero .win-logo', '.hero .belfy-hum', '.hero .mountain', '.hero .nokia', '.hero h1', '.hero .lede'].filter((q) => { const r = document.querySelector(q).getBoundingClientRect(); return n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom; });
    return { hit, inside: n.left >= 0 && n.right <= innerWidth, box: [n.left, n.top, n.right, n.bottom].map(Math.round) };
  });
  check(`${w}x${h} the opened time capsule note stays clear of Belfy, the hum bubble, both tiles, the headline and the lede, and inside the screen`, open.hit.length === 0 && open.inside, JSON.stringify(open));
  await context.close();
}

const overlaps = (page) => page.evaluate(() => {
  const lines = (q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; };
  const solid = ['#email', '.hero button[type=submit]', '.hero .see-alarm', '.hero .form-note', '.hero .privacy', '.hero .win-logo', '.hero .belfy-hum', '.hero .mountain', '.hero .nokia', '.hero .nokia-note']
    .filter((q) => document.querySelector(q).offsetWidth).map((q) => [q, document.querySelector(q).getBoundingClientRect()]);
  const parts = [...solid, ...['.hero h1', '.hero .lede'].flatMap((q) => lines(q).map((r) => [q, r]))];
  const shown = [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).map((e) => [e.dataset.video, e.getBoundingClientRect()]);
  const hit = (a, b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom;
  const hero = document.querySelector('.hero').getBoundingClientRect();
  const flow = getComputedStyle(document.querySelector('.gifs')).position === 'static';
  const bar = flow ? Infinity : document.querySelector('.taskbar').getBoundingClientRect().top;
  const found = [];
  shown.forEach(([name, r], i) => {
    for (const [other, o] of parts) if (hit(r, o)) found.push(`${name} + ${other}`);
    for (const [other, o] of shown.slice(i + 1)) if (hit(r, o)) found.push(`${name} + ${other}`);
    if (r.left < hero.left - 0.01 || r.right > hero.right + 0.01 || r.top < hero.top - 0.01 || r.bottom > Math.min(hero.bottom, bar) + 0.01) found.push(`${name} outside the hero`);
  });
  return { found, shown: shown.length, sideways: document.documentElement.scrollWidth > innerWidth, height: document.documentElement.scrollHeight };
});
const drag = async (page, from, to, touch) => {
  if (touch) {
    const cdp = await page.context().newCDPSession(page);
    const send = (type, at) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: at ? [{ x: at[0], y: at[1] }] : [] });
    await send('touchStart', from);
    await send('touchMove', [from[0] + 40, from[1]]);
    for (let i = 1; i <= 8; i++) await send('touchMove', [from[0] + ((to[0] - from[0]) * i) / 8, from[1] + ((to[1] - from[1]) * i) / 8]);
    await send('touchEnd');
    return;
  }
  await page.mouse.move(...from);
  await page.mouse.down();
  await page.mouse.move(...to, { steps: 8 });
  await page.mouse.up();
};

for (const [w, h, touch] of [[1280, 720], [1440, 900], [1920, 1080], [320, 720, true], [375, 667, true], [360, 640, true], [360, 740, true], [360, 800, true], [375, 752, true], [375, 812, true], [412, 780, true], [390, 844, true], [430, 932, true]]) {
  const cramped = touch && h <= 784 && (w >= 406 || (w >= 340 && h <= 752));
  const tag = `${w}x${h}`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: !!touch, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const first = await overlaps(page);
  check(`${tag} gif stickers: ${touch ? 'six' : 'all 8'} show in the hero`, first.shown === (touch ? 6 : 8), `${first.shown}`);
  check(`${tag} gif stickers: none overlaps another sticker, a tile, a label, the text, a control, Belfy or the capsule note, and all sit inside the hero`, first.found.length === 0, first.found.join(', '));
  check(`${tag} gif stickers: no sideways scroll, and the page stays under its height limit`, !first.sideways && first.height <= ({ 1440: 3400, 390: 4500 }[w] ?? Infinity), `${first.height}px`);
  const spread = await page.evaluate(() => {
    const boxes = [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).map((e) => [e.dataset.video.slice(4), e.getBoundingClientRect()]);
    const tops = boxes.map(([, r]) => r.top);
    return { names: boxes.map(([n]) => n), left: boxes.filter(([, r]) => r.left + r.width / 2 < innerWidth / 2).length, right: boxes.filter(([, r]) => r.left + r.width / 2 > innerWidth / 2).length, rise: Math.max(...tops) - Math.min(...tops) };
  });
  check(`${tag} gif stickers: both sides of the middle hold stickers, in two loose clusters`, !touch || (spread.left >= 2 && spread.right >= 2), `${spread.left} left, ${spread.right} right`);
  check(`${tag} gif stickers: the phone set has seals, a cat and the alarm`, !touch || (spread.names.filter((n) => ['babyseal', 'harbor', 'sandseal', 'furpup'].includes(n)).length >= 3 && spread.names.some((n) => ['nap', 'kitty', 'whiskers'].includes(n)) && spread.names.includes('alarm')), spread.names.join());
  check(`${tag} gif stickers: on every phone they sit in two bands, 30px or more apart, except where the headline leaves only one band`, !touch || cramped || spread.rise >= 30, `${Math.round(spread.rise)}px`);
  const scatter = await page.evaluate(() => {
    const boxes = [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).map((e) => ({ box: e.getBoundingClientRect(), turn: getComputedStyle(e).rotate }));
    const at = ({ box }) => box.left + box.width / 2;
    const left = boxes.filter((b) => at(b) < innerWidth / 2);
    const right = boxes.filter((b) => at(b) > innerWidth / 2);
    const twins = left.filter((a) => right.some((b) => Math.abs(innerWidth - at(b) - at(a)) <= 6 && Math.abs(b.box.top - a.box.top) <= 6));
    return { twins: twins.map((a) => Math.round(at(a))), turns: boxes.map((b) => b.turn) };
  });
  check(`${tag} gif stickers: the phone set is scattered, no left sticker has a right twin at the mirrored spot`, !touch || scatter.twins.length === 0, `twins at x ${scatter.twins}`);
  check(`${tag} gif stickers: no two phone stickers lean the same way by the same amount`, !touch || new Set(scatter.turns).size === scatter.turns.length, scatter.turns.join());
  const low = await page.evaluate(() => {
    const note = Math.max(...['.hero .form-note', '.hero .privacy'].map((q) => document.querySelector(q).getBoundingClientRect().bottom));
    return { room: Math.round(document.querySelector('.taskbar').getBoundingClientRect().top - note), under: [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth && e.getBoundingClientRect().top >= note).length };
  });
  check(`${tag} gif stickers: when 60px or more is free under the form, a sticker sits there`, !touch || low.room < 60 || low.under >= 1, JSON.stringify(low));
  const look = await page.evaluate(() => [...document.querySelectorAll('.hero .gif')].map((e) => ({ text: e.textContent.trim(), alt: e.getAttribute('aria-label'), pressed: e.hasAttribute('aria-pressed'), tall: e.offsetWidth ? Math.min(e.offsetWidth, e.offsetHeight) : 44 })));
  check(`${tag} gif stickers: only the picture, no caption or label text, a short name ending in GIF`, look.length === 8 && look.every((s) => s.text === '' && s.alt.length > 0 && s.alt.length <= 20 && s.alt.endsWith(' GIF')), JSON.stringify(look.map((s) => [s.text, s.alt])));
  check(`${tag} gif stickers: every sticker is 44px or more each way, so a finger can hit it`, look.length === 8 && look.every((s) => s.tall >= 44), JSON.stringify(look.map((s) => s.tall)));
  check(`${tag} gif stickers: no sticker is a pressed or unpressed toggle any more`, look.every((s) => !s.pressed));
  await page.evaluate(() => [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).at(-1)?.scrollIntoView({ block: 'end', behavior: 'instant' }));
  const playing = await page.waitForFunction(() => [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).every((e) => { const v = e.querySelector('video'); return v && !v.paused && v.currentTime > 0.2 && v.loop && v.muted; }), null, { timeout: 15000 }).then(() => true, () => false);
  check(`${tag} gif stickers: every shown one is playing on its own once it is on screen, looped and muted, with no tap`, playing, await page.evaluate(() => [...document.querySelectorAll('.hero .gif')].map((e) => { const v = e.querySelector('video'); return v ? `${v.paused} ${v.currentTime.toFixed(2)} ${v.error?.code ?? ''}` : 'img'; }).join()));
  const early = await page.evaluate(() => { const at = performance.getEntriesByType('navigation')[0].loadEventStart; return performance.getEntriesByType('resource').filter((r) => /\.(webm|mp4|gif)$/.test(r.name) && r.startTime < at).map((r) => r.name); });
  check(`${tag} gif stickers: no sticker video is asked for before the load event, so the first screen never waits for them`, early.length === 0, early.join());
  const hiddenStill = await page.evaluate(() => [...document.querySelectorAll('.hero .gif')].filter((e) => !e.offsetWidth).every((e) => e.querySelector('img') && !e.querySelector('video')));
  check(`${tag} gif stickers: a sticker that is not shown downloads no video`, hiddenStill);

  if (!first.shown || (touch && h < 704)) {
    await context.close();
    continue;
  }
  const sticker = (n) => page.locator('.hero .gif:visible').nth(n % first.shown);
  const mid = async (n) => { const b = await sticker(n).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const running = (n) => sticker(n).evaluate((e) => !e.querySelector('video').paused);
  if (touch) await page.touchscreen.tap(...(await mid(0)));
  else await page.mouse.click(...(await mid(0)));
  check(`${tag} gif stickers: a tap leaves it playing`, await running(0));
  await sticker(1).focus();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Space');
  check(`${tag} gif stickers: Enter and Space leave it playing`, await running(1));

  const home = await sticker(2).boundingBox();
  const skip = await sticker(2).evaluate((e) => [...document.querySelectorAll('.hero .gif')].indexOf(e));
  const spot = await page.evaluate(([own, skip]) => {
    const hit = (a, b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom;
    const lines = (q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; };
    const others = [...document.querySelectorAll('#email, .hero button[type=submit], .hero .see-alarm, .hero .form-note, .hero .privacy, .hero .win-logo, .hero .belfy-hum, .hero .mountain, .hero .nokia, .hero .nokia-note, .hero .px-seal, .hero .gif')].filter((e) => e.offsetWidth && e !== document.querySelectorAll('.hero .gif')[skip]).map((e) => e.getBoundingClientRect()).concat(lines('.hero h1'), lines('.hero .lede'));
    const hero = document.querySelector('.hero').getBoundingClientRect();
    const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
    const found = [];
    for (let y = hero.top + 8; y + own.height < Math.min(hero.bottom, bar) - 8; y += 8) for (let x = 8; x + own.width < innerWidth - 8; x += 8) {
      const r = { left: x, top: y, right: x + own.width, bottom: y + own.height };
      if (!others.some((o) => o.width > 0 && hit({ left: r.left - 2, top: r.top - 2, right: r.right + 2, bottom: r.bottom + 2 }, o)) && Math.hypot(x - own.x, y - own.y) > 12) found.push([x, y, Math.hypot(x - own.x, y - own.y)]);
    }
    return found.sort((a, b) => a[2] - b[2])[0];
  }, [home, skip]);
  check(`${tag} gif stickers: an empty spot exists to drop on`, !!spot);
  const fromMid = await mid(2);
  await drag(page, fromMid, [fromMid[0] + spot[0] - home.x, fromMid[1] + spot[1] - home.y], touch);
  const moved = await sticker(2).boundingBox();
  check(`${tag} gif stickers: a drag moves the sticker to where it was dropped, within 2px`, Math.abs(moved.x - spot[0]) <= 2 && Math.abs(moved.y - spot[1]) <= 2, `wanted ${spot.slice(0, 2)} got ${[moved.x, moved.y]}`);
  check(`${tag} gif stickers: a drag leaves it playing`, await running(2));
  check(`${tag} gif stickers: after the drop nothing overlaps`, (await overlaps(page)).found.length === 0, (await overlaps(page)).found.join(', '));
  const before = await sticker(3).boundingBox();
  const target = await page.locator('.hero .lede').boundingBox();
  await drag(page, await mid(3), [target.x + target.width / 2, target.y + target.height / 2], touch);
  const back = await sticker(3).boundingBox();
  check(`${tag} gif stickers: dropped over the lede it snaps back to where it started`, Math.abs(back.x - before.x) <= 1 && Math.abs(back.y - before.y) <= 1, `${[before.x, before.y]} then ${[back.x, back.y]}`);
  const next = await sticker(4).boundingBox();
  await drag(page, await mid(3), [next.x + next.width / 2, next.y + next.height / 2], touch);
  const again = await sticker(3).boundingBox();
  check(`${tag} gif stickers: dropped over another sticker it snaps back to where it started`, Math.abs(again.x - before.x) <= 1 && Math.abs(again.y - before.y) <= 1, `${[before.x, before.y]} then ${[again.x, again.y]}`);
  await drag(page, await mid(5), [-200, -200], touch);
  const edge = await overlaps(page);
  check(`${tag} gif stickers: dragged off the hero it stays inside it`, !edge.found.some((f) => f.includes('outside')), edge.found.join(', '));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1920, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const hero = await page.locator('.hero').boundingBox();
  const hill = await page.locator('.hero .mountain').boundingBox();
  await drag(page, [hill.x + hill.width / 2, hill.y + hill.height / 2], [hero.x + 280 + hill.width / 2, hero.y + 280 + hill.height / 2]);
  const hillOver = () => page.evaluate(() => {
    const m = document.querySelector('.hero .mountain').getBoundingClientRect();
    return [...document.querySelectorAll('.hero .gif')].filter((e) => e.offsetWidth).filter((e) => { const r = e.getBoundingClientRect(); return m.right > r.left && m.left < r.right && m.bottom > r.top && m.top < r.bottom; }).map((e) => e.dataset.video);
  });
  const dropped = await page.evaluate(() => document.querySelector('.hero .mountain').style.getPropertyValue('--dx'));
  check('1920 the matterhorn was dragged off its home spot', dropped !== '' && dropped !== '0px', dropped);
  check('1920 the dragged matterhorn covers no gif', (await hillOver()).length === 0, (await hillOver()).join());
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.waitForFunction(() => innerWidth === 1440);
  await frames(page, 4);
  const over = await hillOver();
  check('1920 to 1440 the matterhorn does not cover a gif after the resize', over.length === 0, over.join());
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const gifs = page.locator('.hero .gif:visible');
  const count = await gifs.count();
  const moves = [];
  for (let n = 0; n < count; n++) {
    const gif = gifs.nth(n);
    const was = await gif.boundingBox();
    await gif.focus();
    for (let k = 0; k < 3; k++) await page.keyboard.press('ArrowRight');
    const now = await gif.boundingBox();
    moves.push(Math.round(now.x - was.x));
    const hit = await overlaps(page);
    check(`1440 gif ${n} after three ArrowRight presses nothing overlaps`, hit.found.length === 0, hit.found.join(', '));
  }
  check('1440 arrow keys move at least one gif to the right', moves.some((m) => m > 0), moves.join());
  check('1440 arrow keys never move a gif left or up when ArrowRight is pressed', moves.every((m) => m >= 0), moves.join());
  const n = moves.findIndex((m) => m > 0);
  const gif = gifs.nth(Math.max(n, 0));
  await gif.focus();
  await page.keyboard.press('Enter');
  check('1440 a gif that arrow keys moved keeps playing after Enter', await gif.evaluate((e) => !e.querySelector('video').paused));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  const animated = [];
  page.on('request', (req) => { if (/\.(webm|mp4|gif)$/.test(req.url())) animated.push(req.url()); });
  await page.goto(base);
  await settled(page);
  await frames(page, 30);
  const look = await page.evaluate(() => [...document.querySelectorAll('.hero .gif')].map((e) => [!!e.querySelector('img[src$=".webp"]'), !!e.querySelector('video')]));
  check('1440x900 reduced motion: all eight stickers keep their still, no video exists and none is fetched', look.length === 8 && look.every(([img, video]) => img && !video) && animated.length === 0, `${JSON.stringify(look)} ${animated.join()}`);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  const woke = await page.waitForFunction(() => [...document.querySelectorAll('.hero .gif')].every((e) => { const v = e.querySelector('video'); return v && !v.paused && v.currentTime > 0.2; }), null, { timeout: 15000 }).then(() => true, () => false);
  check('1440x900 reduced motion: turning it off starts the stickers', woke);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.waitForFunction(() => [...document.querySelectorAll('.hero .gif')].every((e) => e.querySelector('img') && !e.querySelector('video')));
  check('1440x900 reduced motion: turning it back on returns every sticker to its still', true);
  await context.close();
}

const freeSpot = (page, query, top) => page.evaluate(([query, top]) => {
  const me = document.querySelector(query);
  const own = me.getBoundingClientRect();
  const hit = (a, b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom;
  const lines = (q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; };
  const others = [...document.querySelectorAll('#email, .hero button[type=submit], .hero .see-alarm, .hero .form-note, .hero .privacy, .hero .win-logo, .hero .belfy-hum, .hero .mountain, .hero .nokia, .hero .nokia-note, .hero .gif')].filter((e) => e.offsetWidth && e !== me).map((e) => e.getBoundingClientRect()).concat(lines('.hero h1'), lines('.hero .lede'));
  const hero = document.querySelector('.hero').getBoundingClientRect();
  const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
  const found = [];
  for (let y = hero.top + 2; y + own.height < Math.min(hero.bottom, bar) - 2; y += 4) for (let x = 8; x + own.width < innerWidth - 8; x += 4) {
    const r = { left: x - 4, top: y - 4, right: x + own.width + 4, bottom: y + own.height + 4 };
    if (!others.some((o) => o.width > 0 && hit(r, o)) && Math.hypot(x - own.x, y - own.y) > 12) found.push([x, y, top ? y : Math.hypot(x - own.x, y - own.y)]);
  }
  return found.sort((a, b) => a[2] - b[2])[0];
}, [query, top]);

for (const [to, keeps] of [[740, false], [780, true]]) {
  const context = await browser.newContext({ viewport: { width: 360, height: 800 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const harbor = page.locator('.hero .gif[data-video*=harbor]');
  const start = await harbor.boundingBox();
  const spot = await freeSpot(page, '.hero .gif[data-video*=harbor]', true);
  await drag(page, [start.x + start.width / 2, start.y + start.height / 2], [spot[0] + start.width / 2, spot[1] + start.height / 2], true);
  const dropped = await harbor.boundingBox();
  check(`360x800 gif stickers: harbor is dropped on a free spot in the top row`, Math.abs(dropped.x - spot[0]) <= 2 && Math.abs(dropped.y - spot[1]) <= 2, `wanted ${spot.slice(0, 2)} got ${[dropped.x, dropped.y]}`);
  await page.setViewportSize({ width: 360, height: to });
  await frames(page, 3);
  const now = await harbor.boundingBox();
  const after = await overlaps(page);
  if (keeps) check(`360x${to} gif stickers: a height-only resize that leaves the dragged spot free keeps it`, Math.abs(now.x - dropped.x) <= 1 && Math.abs(now.y - dropped.y) <= 1 && after.found.length === 0, `${[dropped.x, dropped.y]} then ${[now.x, now.y]} ${after.found.join(', ')}`);
  else check(`360x${to} gif stickers: a resize that leaves the dragged spot outside the hero or on something clears it`, after.found.length === 0, after.found.join(', '));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 360, height: 800 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const hero = await page.locator('.hero').boundingBox();
  for (const [name, left, top] of [['harbor', 165, 6], ['babyseal', 112, 3]]) {
    const sticker = page.locator(`.hero .gif[data-video*=${name}]`);
    const at = await sticker.boundingBox();
    await drag(page, [at.x + at.width / 2, at.y + at.height / 2], [hero.x + left + at.width / 2, hero.y + top + at.height / 2], true);
  }
  check('360x800 gif stickers: harbor and the baby seal dragged side by side both fit', (await overlaps(page)).found.length === 0, (await overlaps(page)).found.join(', '));
  await page.setViewportSize({ width: 360, height: 740 });
  await frames(page, 3);
  const after = await overlaps(page);
  check('360x740 gif stickers: a resize that clears one dragged sticker rechecks the rest, nothing overlaps and all sit inside the hero', after.found.length === 0, after.found.join(', '));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const hill = page.locator('.hero .mountain');
  const mid = async (l) => { const b = await l.boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const spot = await freeSpot(page, '.hero .mountain', false);
  const home = await hill.boundingBox();
  const from = await mid(hill);
  await drag(page, from, [from[0] + spot[0] - home.x, from[1] + spot[1] - home.y]);
  const moved = await hill.boundingBox();
  check('1440x900 mountain: dragged to an empty spot it lands there, within 2px', Math.abs(moved.x - spot[0]) <= 2 && Math.abs(moved.y - spot[1]) <= 2, `wanted ${spot.slice(0, 2)} got ${[moved.x, moved.y]}`);
  const seal = page.locator('.hero .gif[data-video*=babyseal]');
  await drag(page, await mid(hill), await mid(seal));
  const covered = (await overlaps(page)).found.filter((f) => f.includes('.mountain'));
  check('1440x900 mountain: dragged onto the baby seal sticker it never covers any sticker', covered.length === 0, covered.join(', '));
  await context.close();
}

for (const [from, to] of [[480, 720], [720, 480]]) {
  const context = await browser.newContext({ viewport: { width: 1280, height: from }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await click(page, '.hero .nokia');
  await page.waitForFunction(() => document.querySelector('.nokia-note').hasAttribute('data-open') || document.querySelector('#note-hero').dataset.state === 'capsule');
  await page.evaluate(() => { window.layoutChanged = new Promise((done) => matchMedia('(min-width:80rem) and (min-height:30.01rem),(min-width:64rem) and (min-height:48.01rem)').addEventListener('change', () => done(), { once: true })); });
  await page.setViewportSize({ width: 1280, height: to });
  await page.evaluate(() => window.layoutChanged);
  const after = await page.evaluate(() => {
    const n = document.querySelector('.nokia-note');
    const r = n.getBoundingClientRect();
    const hit = ['.hero .win-logo', '.hero .lede'].filter((q) => { const t = document.querySelector(q).getBoundingClientRect(); return n.offsetWidth > 0 && r.right > t.left && r.left < t.right && r.bottom > t.top && r.top < t.bottom; });
    return { text: n.textContent, open: n.hasAttribute('data-open'), pressed: document.querySelector('.hero .nokia').getAttribute('aria-pressed'), hit };
  });
  check(`1280x${from} to 1280x${to} after pressing the Nokia, the label is back to its short text, closed, unpressed and clear of Belfy and the lede`, after.text === 'press me: time capsule' && !after.open && after.pressed === 'false' && after.hit.length === 0, JSON.stringify(after));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1280, height: 480 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const clash = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    const below = ['#email', '.hero button[type=submit]', '.hero .see-alarm'].map(box);
    return ['.hero .mountain', '.hero .nokia'].flatMap((q) => below.filter((r) => { const t = box(q); return t.right > r.left && t.left < r.right && t.bottom > r.top && t.top < r.bottom; }).map(() => q));
  });
  check('1280x480 neither tile touches the email field or the pills', clash.length === 0, clash.join(', '));
  const hum = await page.evaluate(() => { const b = document.querySelector('.hero .belfy-hum').getBoundingClientRect(); return ['.hero .mountain', '.hero .nokia', '.hero .win-logo'].filter((q) => { const t = document.querySelector(q).getBoundingClientRect(); return b.width > 0 && b.right > t.left && b.left < t.right && b.bottom > t.top && b.top < t.bottom; }); });
  check('1280x480 the hum bubble touches no tile and not Belfy', hum.length === 0, hum.join(', '));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    return { type: getComputedStyle(document.querySelector('.hero h1')).fontSize, belfy: Math.round(box('.hero .win-logo').width), tiles: [box('.hero .mountain'), box('.hero .nokia')].map((t) => [Math.round(t.width), Math.round(t.height)]), email: Math.round(box('#email').width) };
  });
  check('390 the phone hero keeps its 40px headline, 116px Belfy and two sprite buttons from 44px to 64px', g.type === '40px' && g.belfy === 116 && g.tiles.every(([tw, th]) => tw >= 44 && th >= 44 && th <= 64), JSON.stringify(g));
  await context.close();
}

{
  const { decodePng } = await import('./png.mjs');
  const bright = (shot, x, y) => { const h = shot.at(x, y); return 0.299 * parseInt(h.slice(0, 2), 16) + 0.587 * parseInt(h.slice(2, 4), 16) + 0.114 * parseInt(h.slice(4), 16); };
  const solid = (shot, x, y) => bright(shot, x, y) < 80;
  const depth = (shot, along, from) => { let n = 0; while (n < 120 && solid(shot, ...from(along, n))) n++; return n; };
  const average = (shot, [x0, y0, x1, y1]) => { let sum = 0; let n = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x += 2) { sum += bright(shot, x, y); n++; } return sum / n; };
  for (const [w, h] of [[1280, 800], [1440, 900], [1920, 1080], [390, 844], [375, 812]]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce' });
    const page = await context.newPage();
    await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
    await page.goto(base);
    await page.waitForFunction(() => document.fonts.status === 'loaded');
    await settled(page);
    const tag = `${w}x${h} the glass`;
    const stops = [];
    for (let y = 0; y < await page.evaluate(() => document.documentElement.scrollHeight - innerHeight) + h / 2; y += h / 2) {
      await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y);
      await scrolled(page);
      stops.push(...await page.evaluate(() => [...document.querySelectorAll('a[href],button,input,select,textarea,[tabindex]:not([tabindex="-1"])')].filter((e) => { const r = e.getBoundingClientRect(); const free = r.top >= Math.max(24, document.querySelector('.nav').getBoundingClientRect().bottom) && r.bottom <= Math.min(innerHeight - 24, document.querySelector('.taskbar').getBoundingClientRect().top); return e.offsetWidth && (free || e.closest('.nav,.taskbar')) && e.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); }).map((e) => { const r = e.getBoundingClientRect(); return [e.className || e.id || e.tagName, r.left, r.top, r.right, r.bottom]; }).filter((r) => r[1] >= 0 && r[2] >= 0 && r[3] <= innerWidth && r[4] <= innerHeight)));
    }
    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await scrolled(page, 0);
    let middle = null;
    {
      const shot = async () => decodePng(await page.screenshot());
      const [x0, y0, x1, y1] = [w * 0.25, h * 0.25, w * 0.75, h * 0.75].map(Math.round);
      const withGlass = average(await shot(), [x0, y0, x1, y1]);
      await page.addStyleTag({ content: '.crt{display:none!important}' });
      const without = average(await shot(), [x0, y0, x1, y1]);
      middle = Math.abs(withGlass - without) / without;
      await page.evaluate(() => document.head.lastChild.remove());
    }
    const onlyGlass = (back) => page.addStyleTag({ content: `html,body{background:${back}!important}body>*:not(.crt){visibility:hidden!important}` });
    await onlyGlass('#808080');
    const glass = decodePng(await page.screenshot());
    if (middle !== null) {
      check(`${tag} leaves the middle of the screen within 2 percent of how bright it is without the glass`, middle <= 0.02, `${(middle * 100).toFixed(1)}%`);
      const sides = { top: (a, n) => [a, n], bottom: (a, n) => [a, h - 1 - n], left: (a, n) => [n, a], right: (a, n) => [w - 1 - n, a] };
      for (const [side, from] of Object.entries(sides)) {
        const long = side === 'top' || side === 'bottom' ? w : h;
        const [far, between, mid] = [0.15, 0.3, 0.5].map((at) => depth(glass, Math.round(long * at), from));
        check(`${tag} bows at the ${side} edge: the sliver outside the glass gets steadily thinner from 15 to 30 to 50 percent along it, by half a percent of the width or more (a phone by 2 percent)`, far > between && between > mid && far - mid >= w * (w < 600 ? 0.02 : 0.005), `${far}px, ${between}px, ${mid}px`);
      }
      const rows = Array.from({ length: 12 }, (_, i) => bright(glass, Math.round(w / 2), Math.round(h / 2) + i));
      for (const [side, from] of Object.entries(sides)) {
        const long = side === 'top' || side === 'bottom' ? w : h;
        const [x, y] = from(Math.round(long / 2), 1);
        check(`${tag} has no frame at the ${side} edge: the sliver in the middle is at most 1.5 percent of the width, and never lighter than the screen`, depth(glass, Math.round(long / 2), from) <= w * 0.015 && bright(glass, x, y) < 150, `${depth(glass, Math.round(long / 2), from)}px, edge pixel ${Math.round(bright(glass, x, y))}`);
      }
      check(`${tag} has a near-black sliver in the corners, like the edge of a monitor: brightness 32 or less at the very corner`, bright(glass, 2, 2) <= 32 && bright(glass, w - 3, h - 3) <= 32, `${Math.round(bright(glass, 2, 2))} and ${Math.round(bright(glass, w - 3, h - 3))}`);
      const column = (x, y0, y1) => Array.from({ length: y1 - y0 }, (_, i) => bright(glass, x, y0 + i));
      const peak = (x, y, reach) => { const near = column(x, y - reach, y + reach + 1); return y - reach + near.indexOf(Math.min(...near)); };
      let line = column(Math.round(w / 2), 60, 90);
      line = 60 + line.indexOf(Math.min(...line));
      const centre = line;
      for (let x = Math.round(w / 2); x > w * 0.1; x -= 4) line = peak(x, line, 1);
      check(`${tag} bends its scanlines: a line near the top sits at least 2px lower at 10 percent across than at the middle`, line - centre >= 2, `middle ${centre}, at 10 percent ${line}`);
      check(`${tag} shows scanlines: rows in the middle differ by 4 levels or more`, Math.max(...rows) - Math.min(...rows) >= 4, rows.map(Math.round).join());
      const edgeDark = average(glass, [Math.round(w * 0.4), Math.round(h * 0.93), Math.round(w * 0.6), Math.round(h * 0.97)]);
      const midLight = average(glass, [Math.round(w * 0.4), Math.round(h * 0.45), Math.round(w * 0.6), Math.round(h * 0.55)]);
      check(`${tag} has a soft dark vignette: just above the bottom edge the glass is at least 6 levels darker than in the middle`, midLight - edgeDark >= 6, `edge ${edgeDark.toFixed(1)}, middle ${midLight.toFixed(1)}`);
    }
    const covered = stops.filter(([, x0, y0, x1, y1]) => { for (let y = Math.floor(y0); y < y1; y += 3) for (let x = Math.floor(x0); x < x1; x += 3) if (solid(glass, x, y)) return true; return false; }).map((r) => r[0]);
    check(`${tag} frame never covers a link, button or field (${stops.length} looked at while scrolling)`, covered.length === 0, [...new Set(covered)].join());
    await context.close();
  }
}

for (const [w, h] of [[1440, 900], [1280, 720], [360, 740], [375, 812], [390, 844], [412, 780], [430, 932], [320, 720]]) {
  const tag = `${w}x${h} desk`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600, isMobile: w < 600 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const [wantSeals, wantToys] = [w < 352 ? 1 : 2, w >= 1280 ? 8 : w < 352 ? 4 : w < 768 ? 5 : 0];
  const riveSeals = await page.waitForFunction((n) => document.querySelectorAll('.hero canvas.px-seal:not([hidden])').length === n || !document.querySelector('.hero .px-seal'), wantSeals, { timeout: 30000 });
  await riveSeals.dispose();
  const desk = await page.evaluate(() => {
    const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
    const sprites = ['.hero .mountain', '.hero .nokia'].map((q) => document.querySelector(q));
    const toys = [...document.querySelectorAll('.hero svg.px-seal, .hero canvas.px-seal, .hero .toy')].filter((e) => e.getClientRects().length);
    const art = sprites.map((b) => b.querySelector('svg'));
    const style = sprites.map((b) => getComputedStyle(b));
    const lines = ['.hero h1', '.hero .lede', '.hero .privacy'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()].map((r) => [q, [r.left, r.top, r.right, r.bottom]]); });
    const others = ['.hero .join-row', '.win-logo', '.belfy-hum', '.nav', '.taskbar'].map((q) => [q, box(document.querySelector(q))]);
    const sparks = [...document.querySelectorAll('.hero .spark, .hero .gif')].filter((e) => e.getClientRects().length).map((e) => [e.className, box(e)]);
    const pieces = [...sprites.map((b, i) => [b.className, box(b)]), ...toys.map((e) => [`${e.tagName}.${e.getAttribute('class')}`, box(e)])];
    const hits = [];
    pieces.forEach(([name, a], i) => {
      for (const [other, b] of [...lines, ...others, ...sparks, ...pieces.filter((_, j) => j !== i)]) if (!(other === '.taskbar' && /toy-folder/.test(name)) && a[2] > b[0] && a[0] < b[2] && a[3] > b[1] && a[1] < b[3]) hits.push(`${name} x ${other}`);
      if (a[0] < 0 || a[2] > innerWidth) hits.push(`${name} off screen`);
    });
    return {
      framed: style.map((s) => [s.backgroundColor, s.boxShadow, s.borderTopWidth, s.borderRadius].join(' | ')),
      artSizes: art.map((a) => Math.round(Math.max(a.getBoundingClientRect().width, a.getBoundingClientRect().height))),
      taps: [...sprites, ...toys].map((b) => [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height)]),
      seals: toys.filter((e) => /px-seal/.test(e.getAttribute('class'))).length,
      folders: toys.filter((e) => e.matches('.toy-folder')).length,
      props: toys.filter((e) => /toy/.test(e.getAttribute('class'))).length,
      hits,
      sideways: document.documentElement.scrollWidth - innerWidth,
    };
  });
  check(`${tag}: the matterhorn and the Nokia have no box, shadow, border or round corners`, desk.framed.every((f) => f === 'rgba(0, 0, 0, 0) | none | 0px | 0px'), desk.framed.join(' ; '));
  check(`${tag}: both sprites are small: art at most ${w >= 1000 ? 80 : 56}px`, desk.artSizes.every((s) => s <= (w >= 1000 ? 80 : 56)), desk.artSizes.join());
  check(`${tag}: every sprite, seal and toy is at least 44px to tap`, desk.taps.every(([x, y]) => x >= 44 && y >= 44), JSON.stringify(desk.taps));
  check(`${tag}: ${wantSeals} pixel seals and ${wantToys} toys sit on the hero desk`, desk.seals === wantSeals && desk.props === wantToys, `${desk.seals} seals, ${desk.props} toys`);
  check(`${tag}: ${w >= 1280 || w < 768 ? 4 : 0} photo folders sit on the desk`, desk.folders === (w >= 1280 || w < 768 ? 4 : 0), `${desk.folders} folders`);
  check(`${tag}: nothing on the desk overlaps text, buttons, Belfy, the nav, a sparkle, a gif or each other, and nothing leaves the screen`, desk.hits.length === 0, desk.hits.join(' ; '));
  check(`${tag}: no sideways scroll`, desk.sideways <= 0, `${desk.sideways}px`);
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  for (const sel of ['.hero .px-seal:not([hidden]):not(.rive-on)', '.hero .toy']) {
    const first = await page.evaluate((q) => { const e = [...document.querySelectorAll(q)].find((x) => x.getClientRects().length); e?.setAttribute('data-probe', ''); return Boolean(e); }, sel);
    if (!first) {
      check(`${tag}: ${sel} is on the desk to tap`, wantToys === 0 && sel.includes('toy'));
      continue;
    }
    await page.evaluate(() => { window.hopped = false; addEventListener('animationstart', (e) => { if (e.target.hasAttribute('data-probe') && e.animationName === 'hop') window.hopped = true; }, { capture: true }); });
    const [x, y] = await centre(page, '[data-probe]');
    await page.mouse.click(x, y);
    const hopped = await page.waitForFunction(() => window.hopped, null, { timeout: 3000 }).then(() => true, () => false);
    check(`${tag}: tapping ${sel} makes it hop`, hopped);
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !document.querySelector('dialog[open]'));
    await page.evaluate(() => document.querySelector('[data-probe]').removeAttribute('data-probe'));
  }
  for (const [name, move] of w >= 1280 ? [['bin', 'wobble'], ['floppy', 'hop'], ['pc', 'screen-blink']] : []) {
    const q = `.hero button.toy-${name}`;
    const label = await page.evaluate((q) => { const e = document.querySelector(q); e.setAttribute('data-probe', ''); window.did = false; addEventListener('animationstart', (a) => { if (a.target.closest('[data-probe]') && a.animationName === window.move) window.did = true; }, { capture: true }); return e.getAttribute('aria-label'); }, q);
    await page.evaluate((m) => { window.move = m; }, move);
    const [x, y] = await centre(page, '[data-probe]');
    await page.mouse.click(x, y);
    const did = await page.waitForFunction(() => window.did, null, { timeout: 3000 }).then(() => true, () => false);
    check(`${tag}: tapping the ${name} toy does its ${move} and it has a label`, did && Boolean(label), `${did} ${label}`);
    await page.waitForFunction(() => !document.querySelector('[data-probe]').matches('.wobble, .hop, .flicker'), null, { timeout: 3000 });
    for (const key of ['Enter', 'Space']) {
      await page.evaluate(() => { window.did = false; document.querySelector('[data-probe]').focus(); });
      await page.keyboard.press(key);
      const keyed = await page.waitForFunction(() => window.did, null, { timeout: 3000 }).then(() => true, () => false);
      check(`${tag}: the ${name} toy is a focusable button and ${key} does its ${move}`, keyed);
      await page.waitForFunction(() => !document.querySelector('[data-probe]').matches('.wobble, .hop, .flicker'), null, { timeout: 3000 });
    }
    await page.evaluate(() => document.querySelector('[data-probe]').removeAttribute('data-probe'));
  }
  for (const [name, title, alt] of w >= 1280 || w < 768 ? [['lab', 'lab day.jpg', 'john at the lab'], ['nap', 'nap time.jpg', 'my teammate napping'], ['mirror', 'mirror check.jpg', "john's mirror selfie"], ['meetup', 'meetup.jpg', 'john talking with people at an event']] : []) {
    const q = `.hero button.toy-${name}`;
    const here = await page.evaluate((q) => Boolean(document.querySelector(q)), q);
    check(`${tag}: the ${name} folder is a button on the desk`, here);
    if (!here) continue;
    const label = await page.evaluate((q) => document.querySelector(q).getAttribute('aria-label'), q);
    check(`${tag}: the ${name} folder says what it opens`, label === `Folder: ${title}, tap to open`, label);
    const open = () => page.evaluate(() => [...document.querySelectorAll('dialog[open]')].map((d) => d.querySelector('.window-name')?.textContent));
    const closed = () => page.waitForFunction(() => !document.querySelector('dialog[open]'));
    const focused = (q) => page.evaluate((q) => document.activeElement === document.querySelector(q), q);
    const [x, y] = await centre(page, q);
    await page.mouse.click(x, y);
    await page.waitForFunction(() => document.querySelector('dialog[open]'));
    check(`${tag}: tapping the ${name} folder opens one window titled ${title}`, (await open()).join() === title, (await open()).join());
    const win = await page.evaluate((alt) => {
      const d = document.querySelector('dialog[open]');
      const img = d.querySelector('img');
      const r = d.getBoundingClientRect();
      return { alt: img.getAttribute('alt'), sized: Boolean(img.getAttribute('width') && img.getAttribute('height')), lazy: img.loading === 'lazy' && img.decoding === 'async', shown: img.complete && img.naturalWidth > 0, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, close: d.querySelector('button.bevel').getBoundingClientRect().toJSON(), sideways: document.documentElement.scrollWidth - innerWidth };
    }, alt);
    check(`${tag}: the ${name} window shows its photo, sized and lazy, with alt "${alt}"`, win.alt === alt && win.sized && win.lazy, JSON.stringify(win));
    await page.waitForFunction(() => document.querySelector('dialog[open] img').complete && document.querySelector('dialog[open] img').naturalWidth > 0);
    check(`${tag}: the ${name} window sits inside the screen with no sideways scroll`, win.inside && win.sideways <= 0, JSON.stringify(win));
    check(`${tag}: the ${name} close button is at least 44px`, win.close.width >= 44 && win.close.height >= 44, JSON.stringify(win.close));
    await page.keyboard.press('Escape');
    await closed();
    check(`${tag}: Escape closes the ${name} window and the folder has focus again`, await focused(q));
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('dialog[open]'));
    check(`${tag}: Enter on the ${name} folder opens it`, (await open()).join() === title);
    await page.locator('dialog[open] button.bevel').click();
    await closed();
    check(`${tag}: the close button shuts the ${name} window and the folder has focus again`, await focused(q));
    await page.keyboard.press('Space');
    await page.waitForFunction(() => document.querySelector('dialog[open]'));
    check(`${tag}: Space on the ${name} folder opens it`, (await open()).join() === title);
    await page.keyboard.press('Escape');
    await closed();
  }
  if (h >= 900 && w >= 768) {
    const covered = (sel) => page.evaluate((q) => {
      const n = document.querySelector(q).getBoundingClientRect();
      const lines = ['.hero h1', '.hero .lede'].flatMap((l) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(l)); return [...range.getClientRects()]; });
      const things = [...document.querySelectorAll('.hero .px-seal, .hero .toy, .hero .win-logo, .hero .belfy-hum, .hero .mountain, .hero .nokia, .hero .join-row')].filter((e) => e.getClientRects().length).map((e) => [e.getAttribute('class'), e.getBoundingClientRect()]);
      return [...things, ...lines.map((r) => ['text', r])].filter(([, r]) => n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom).map(([c]) => c);
    }, sel);
    await click(page, '.hero .nokia');
    await page.waitForFunction(() => document.querySelector('.nokia-note').hasAttribute('data-open'));
    await settled(page);
    const noteHits = (await covered('.nokia-note')).filter((c) => !/nokia/.test(c));
    check(`${tag}: the opened time capsule note covers no seal, toy, Belfy or text`, noteHits.length === 0, noteHits.join());
    await click(page, '.hero .nokia');
    const hill = await page.locator('.hero .mountain').boundingBox();
    const pieces = await page.evaluate(() => [...document.querySelectorAll('.hero .px-seal, .hero .toy')].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }));
    for (const [x, y] of pieces) {
      await page.mouse.move(hill.x + hill.width / 2, hill.y + hill.height / 2);
      await page.mouse.down();
      await page.mouse.move(x, y, { steps: 12 });
      await page.mouse.up();
      const landed = await page.evaluate(() => {
        const m = document.querySelector('.hero .mountain').getBoundingClientRect();
        return [...document.querySelectorAll('.hero .px-seal, .hero .toy')].filter((e) => e.getClientRects().length).filter((e) => { const r = e.getBoundingClientRect(); return m.right > r.left && m.left < r.right && m.bottom > r.top && m.top < r.bottom; }).map((e) => e.getAttribute('class'));
      });
      check(`${tag}: a matterhorn dragged onto (${Math.round(x)}, ${Math.round(y)}) never lands on a seal or toy`, landed.length === 0, landed.join());
      hill.x = (await page.locator('.hero .mountain').boundingBox()).x;
      hill.y = (await page.locator('.hero .mountain').boundingBox()).y;
    }
  }
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 320, height: 720 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const harbor = page.locator('.hero .gif[data-video*=harbor]');
  const at = await harbor.boundingBox();
  await drag(page, [at.x + at.width / 2, at.y + at.height / 2], [at.x + at.width / 2 + 3, at.y + at.height / 2], true);
  await frames(page, 3);
  const after = await overlaps(page);
  check('320x720 gif stickers: a 3px nudge into the next sticker does not leave them overlapping', after.found.length === 0, after.found.join(', '));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 360, height: 800 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const harbor = page.locator('.hero .gif[data-video*=harbor]');
  const start = await harbor.boundingBox();
  const spot = await freeSpot(page, '.hero .gif[data-video*=harbor]', true);
  const cdp = await context.newCDPSession(page);
  const touch = (type, points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([id, x, y]) => ({ id, x, y })) });
  const from = [start.x + start.width / 2, start.y + start.height / 2];
  const to = [spot[0] + start.width / 2, spot[1] + start.height / 2];
  const along = (t) => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
  await touch('touchStart', [[1, ...from]]);
  await touch('touchMove', [[1, from[0] + 40, from[1]]]);
  for (let i = 1; i <= 4; i++) await touch('touchMove', [[1, ...along(i / 8)]]);
  const half = along(0.5);
  await touch('touchStart', [[1, ...half], [2, half[0] + 2, half[1] + 2]]);
  await touch('touchEnd', [[2, half[0] + 2, half[1] + 2]]);
  for (let i = 5; i <= 8; i++) await touch('touchMove', [[1, ...along(i / 8)]]);
  await touch('touchEnd', [[1, ...to]]);
  await frames(page, 3);
  const dropped = await harbor.boundingBox();
  check('360x800 gif stickers: a second finger tapping the sticker mid drag does not stop the first finger', Math.abs(dropped.x - spot[0]) <= 2 && Math.abs(dropped.y - spot[1]) <= 2, `wanted ${spot.slice(0, 2)} got ${[dropped.x, dropped.y]}`);
  check('360x800 gif stickers: a second finger tapping the sticker mid drag leaves it playing', await harbor.evaluate((e) => !e.querySelector('video').paused));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await page.waitForFunction(() => document.fonts.status === 'loaded');
  await settled(page);
  const tag = `${w}x${h} the decor`;
  const flat = await page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll('.tile,.window,.tile *,.window *')) {
      const t = getComputedStyle(el).transform;
      if (t !== 'none' && /matrix3d|perspective/.test(t)) out.push(el.className);
    }
    return out;
  });
  check(`${tag} never put a 3D tilt on a window, card, button or sticker`, flat.length === 0, flat.join());
  const decor = await page.evaluate(() => { const c = document.querySelector('.crt'); return [getComputedStyle(c).pointerEvents, c.getAttribute('aria-hidden'), c.textContent.trim() === '']; });
  check(`${tag} glass stays out of taps and out of screen readers, with no text`, JSON.stringify(decor) === JSON.stringify(['none', 'true', true]), JSON.stringify(decor));
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  for (let i = 0; i < 4; i++) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    await page.addStyleTag({ content: '.js-reveal .reveal.in::after{animation-duration:600s!important}' });
    await page.locator('.belfy-px').nth(i).evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await page.waitForFunction((i) => document.querySelectorAll('.belfy-px')[i].closest('.reveal').classList.contains('in'), i);
    await frames(page, 2);
    await page.evaluate((i) => { const card = document.querySelectorAll('.belfy-px')[i].closest('.reveal'); window.wipingAtTap = null; window.squishAtTap = null; addEventListener('pointerdown', () => { window.wipingAtTap = card.getAnimations({ subtree: true }).some((a) => a.animationName === 'wipe' && a.playState === 'running'); }, { capture: true, once: true }); addEventListener('click', () => { window.squishAtTap = document.querySelectorAll('.belfy-px')[i].getAnimations({ subtree: true }).some((a) => a.animationName === 'squish'); }, { once: true }); }, i);
    const box = await page.locator('.belfy-px').nth(i).boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    const tapped = await page.evaluate(() => ({ wiping: window.wipingAtTap, squish: window.squishAtTap }));
    check(`${w} pixel Belfy ${i} squishes when tapped two frames after her window starts to wipe in`, tapped.wiping && tapped.squish, JSON.stringify(tapped));
    await context.close();
  }
}

for (const [w, h] of [[320, 640], [375, 812], [390, 844], [600, 900], [768, 1024], [1440, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  for (let i = 0; i < 4; i++) {
    await page.locator('.belfy-px').nth(i).evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await page.waitForFunction((i) => document.querySelectorAll('.belfy-px')[i].closest('.reveal').classList.contains('in'), i);
    await settled(page);
    const count = (i) => page.evaluate((i) => {
      const px = document.querySelectorAll('.belfy-px')[i];
      const pad = -parseFloat(getComputedStyle(px, '::before').top);
      const r = px.getBoundingClientRect();
      let n = 0;
      for (let x = r.left - pad; x <= r.right + pad; x += 2) for (let y = r.top - pad; y <= r.bottom + pad; y += 2) if (document.elementFromPoint(x, y)?.closest('.stick')) n++;
      return n;
    }, i);
    const rest = await count(i);
    const posed = await page.evaluate(() => {
      let n = 0;
      for (const st of document.querySelectorAll('.stick')) { st.style.animation = 'none'; st.offsetWidth; st.style.animation = ''; }
      for (const a of document.getAnimations()) if (a.animationName === 'stick-on') { a.pause(); a.currentTime = 0; n++; }
      return n;
    });
    const start = await count(i);
    await page.evaluate(() => { for (const a of document.getAnimations()) if (a.animationName === 'stick-on') a.finish(); });
    check(`${w}x${h} no photo sticker takes a tap meant for pixel Belfy ${i}, at rest or while it tapes on`, rest === 0 && start === 0 && posed >= 2, JSON.stringify({ rest, start, posed }));
  }
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await page.evaluate(() => { window.wipes = []; addEventListener('animationstart', (e) => { if (e.animationName === 'wipe') window.wipes.push(e.target.className); }, true); });
  const before = await page.evaluate(() => getComputedStyle(document.querySelector('.tile-cheer')).opacity);
  await centre(page, '.tile-cheer');
  await page.waitForFunction(() => document.querySelector('.tile-cheer').classList.contains('in'));
  await settled(page);
  await centre(page, '.hero h1');
  await centre(page, '.tile-cheer');
  await settled(page);
  const seen = await page.evaluate(() => { const el = document.querySelector('.tile-cheer'); const style = getComputedStyle(el, '::after'); return { wipes: window.wipes.filter((c) => c.includes('tile-cheer')).length, name: style.animationName, timing: style.animationTimingFunction, opacity: getComputedStyle(el).opacity }; });
  check(`${w} a section waits unseen, then wipes in once in steps, and scrolling away and back never wipes it again`, before === '0' && seen.wipes === 1 && seen.name === 'wipe' && /^steps\(6/.test(seen.timing) && seen.opacity === '1', JSON.stringify([before, seen]));
  await centre(page, '.foot');
  await click(page, '.join-now');
  await page.waitForFunction(() => document.activeElement.id === 'email');
  await scrolled(page);
  const field = await page.evaluate(() => { const r = document.querySelector('#email').getBoundingClientRect(); return [r.top >= 0, r.bottom <= innerHeight]; });
  check(`${w} the taskbar join, pressed from the bottom of the page, lands in the one email box and shows it`, field.every(Boolean), JSON.stringify(field));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  const blocked = [];
  page.on('console', (m) => { if (m.type() === 'error' && /content security policy|refused to/i.test(m.text())) blocked.push(m.text()); });
  page.on('pageerror', (e) => blocked.push(String(e)));
  await page.addInitScript(() => { window.violations = []; addEventListener('securitypolicyviolation', (e) => window.violations.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  const doc = await page.goto(base);
  const tag = `${w}x${h} the content policy`;
  check(`${tag} comes with the page as the headers file says`, doc.headers()['content-security-policy'] === safety['content-security-policy'] && doc.headers()['x-content-type-options'] === 'nosniff', JSON.stringify(doc.headers()));
  await page.waitForFunction((laptop) => document.querySelectorAll('.stick.rive-on').length >= (laptop ? 3 : 2) && document.querySelector('.win-logo.rive-on') && document.querySelector('svg.px-seal.rive-on'), w >= 1280, { timeout: 30000 });
  await page.waitForFunction(() => !document.querySelector('.speaker').hidden);
  await click(page, '.speaker');
  await click(page, '.speaker');
  await page.waitForFunction(() => { const v = document.querySelector('.gif video'); return v && !v.paused && v.currentTime > 0.2; }, null, { timeout: 15000 });
  await click(page, '.belfy-px');
  await settled(page);
  const seen = await page.evaluate(() => window.violations);
  check(`${tag} blocks nothing while Rive, the GIFs, the sound and the fonts all run`, seen.length === 0 && blocked.length === 0, JSON.stringify([seen, blocked]));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  let reply = { status: 200, body: '{"message":"saved"}' };
  await page.route('**/api/**', (route) => route.fulfill({ status: reply.status, contentType: 'application/json', body: reply.body }));
  await page.goto(base);
  await page.waitForFunction(() => document.fonts.status === 'loaded');
  await settled(page);
  const shown = () => page.evaluate(() => {
    const phone = getComputedStyle(document.querySelector('.nokia-note')).display === 'none';
    const text = (phone ? document.querySelector('#note-hero') : document.querySelector('.nokia-note')).textContent;
    const day = new Date(localStorage.getItem('heybelfy-joined'));
    const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
    return { phone, text, saved: `${day.getDate()} ${months[day.getMonth()]} ${day.getFullYear()}`, pressed: document.querySelector('.nokia').getAttribute('aria-pressed'), slot: document.querySelector('#note-hero').dataset.state };
  });
  for (const [mode, state, answer] of [['join', 'ok', { status: 200, body: '{"message":"saved"}' }], ['error', 'error', { status: 500, body: '{"error":"nope"}' }]]) {
    const tag = `${w}x${h} after a fake ${mode}`;
    reply = answer;
    await scrolled(page, 0);
    await page.locator('#email').fill('capsule@example.com');
    await page.locator('#email').press('Enter');
    await page.waitForFunction((state) => document.querySelector('#note-hero').dataset.state === state, state);
    await click(page, '.nokia');
    await page.waitForFunction(() => document.querySelector('.nokia').getAttribute('aria-pressed') === 'true');
    const open = await shown();
    check(`${tag} the Nokia tells the day and time you joined`, open.text.startsWith(`You joined on ${open.saved} at `) && /at \d{1,2}:\d\d (AM|PM)$/.test(open.text), JSON.stringify(open));
    check(`${tag} the Nokia is pressed, and on a phone its note took the slot from the ${state} message`, open.pressed === 'true' && (!open.phone || open.slot === 'capsule'), JSON.stringify(open));
    await click(page, '.nokia');
    await page.waitForFunction(() => document.querySelector('.nokia').getAttribute('aria-pressed') === 'false');
    const closed = await shown();
    check(`${tag} a second tap closes the note`, closed.pressed === 'false' && (!closed.phone || closed.slot === undefined), JSON.stringify(closed));
  }
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const fonts = await page.evaluate(() => [...document.querySelectorAll('.glossy')].filter((e) => e.offsetWidth).map((e) => `${e.className.split(' ').slice(1).join('.')}: ${getComputedStyle(e).fontFamily}`));
  const off = fonts.filter((f) => !/: "?Inter"?,/.test(f));
  check('1440x900 every visible glossy pill is set in Inter', fonts.length > 0 && off.length === 0, off.join(' | '));
  await context.close();
}

for (const w of [320, 390, 768, 1440]) {
  const context = await browser.newContext({ viewport: { width: w, height: w < 500 ? 800 : 900 }, reducedMotion: 'no-preference', hasTouch: w < 500 });
  const page = await context.newPage();
  const asked = [];
  const bad = [];
  page.on('request', (req) => { if (/spotify/i.test(req.url())) asked.push(req.url()); });
  page.on('pageerror', (e) => bad.push(String(e)));
  await page.addInitScript(() => { window.violations = []; addEventListener('securitypolicyviolation', (e) => window.violations.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.fulfill({ status: 200, contentType: 'text/javascript', body: "document.head.append(Object.assign(document.createElement('script'), { src: 'https://embed-cdn.spotifycdn.com/iframe_api.js' }));" }));
  await page.route('https://embed-cdn.spotifycdn.com/iframe_api.js', (route) => route.fulfill({ status: 200, contentType: 'text/javascript', body: `
    window.song = { calls: [], paused: true };
    const heard = {};
    const say = (name, data) => (heard[name] || []).forEach((fn) => fn({ data }));
    window.onSpotifyIframeApiReady({ createController(el, opts, done) {
      window.song.opts = opts;
      const frame = document.createElement('iframe');
      frame.style.cssText = 'display:block;width:' + opts.width + ';height:' + opts.height + 'px;border:0';
      el.replaceWith(frame);
      done({
        addListener(name, fn) { (heard[name] = heard[name] || []).push(fn); },
        play() { window.song.calls.push('play'); window.song.paused = false; say('playback_update', { isPaused: false }); },
        togglePlay() { window.song.calls.push('togglePlay'); window.song.paused = !window.song.paused; say('playback_update', { isPaused: window.song.paused }); },
      });
      say('ready');
    } });
  ` }));
  await page.goto(base);
  await settled(page);
  const tag = `${w} the profile song`;
  check(`${tag}: nothing from Spotify is asked for before the tap`, asked.length === 0 && (await page.locator('iframe').count()) === 0, JSON.stringify(asked));
  const pill = await page.locator('.song').evaluate((el) => { el.scrollIntoView({ block: 'center', behavior: 'instant' }); return { pressed: el.getAttribute('aria-pressed'), bar: document.querySelector('.song-bar')?.hidden }; });
  check(`${tag}: the pill starts unpressed with the bar hidden`, pill.pressed === 'false' && pill.bar === true, JSON.stringify(pill));
  const NOTE = 'This plays from Spotify, which may set its own cookies. Tap again to play.';
  const tall = await page.evaluate(() => document.documentElement.scrollHeight);
  check(`${tag}: before the tap the note is an empty status in the accessibility tree and no spoken note is there yet`, (await page.getByRole('status').filter({ hasText: 'plays from Spotify' }).count()) === 0 && (await page.locator('.song-note').evaluate((el) => el.textContent === '' && el.getAttribute('role') === 'status')));
  await click(page, '.song');
  const spoken = await page.getByRole('status').filter({ hasText: NOTE }).count();
  check(`${tag}: after the first tap the Spotify note is a status in the accessibility tree, so a screen reader hears it`, spoken === 1, String(spoken));
  const grew = (await page.evaluate(() => document.documentElement.scrollHeight)) - tall;
  check(`${tag}: the note fills space kept for it, so the page does not grow or shift under the finger`, grew === 0, String(grew));
  const ask = await page.evaluate(() => ({ note: document.querySelector('.song-note')?.textContent, shown: !!document.querySelector('.song-note') && !document.querySelector('.song-note').hidden && document.querySelector('.song-note').getBoundingClientRect().height > 0, busy: document.querySelector('.song').getAttribute('aria-busy'), sideways: document.documentElement.scrollWidth > innerWidth }));
  check(`${tag}: the first tap only asks, with the Spotify note showing and no Spotify request made`, ask.note === 'This plays from Spotify, which may set its own cookies. Tap again to play.' && ask.shown && ask.busy === null && !ask.sideways && asked.length === 0 && (await page.locator('iframe').count()) === 0, JSON.stringify({ ask, asked }));
  await click(page, '.song');
  const first = await page.waitForFunction(() => window.song?.calls.length === 1, null, { timeout: 5000 }).then(() => true, () => false);
  check(`${tag}: the second tap loads the player and plays`, first && (await page.evaluate(() => window.song.calls.join())) === 'play');
  const on = await page.evaluate(() => document.querySelector('.song').getAttribute('aria-pressed'));
  check(`${tag}: the pill says it is playing`, on === 'true', on);
  const fit = await page.evaluate(() => {
    const r = (s) => document.querySelector(s).getBoundingClientRect();
    const bar = r('.song-bar');
    const frame = document.querySelector('.song-bar iframe').getBoundingClientRect();
    const others = ['.song', '.founder', '.signature'].map((s) => ({ s, ...r(s).toJSON() }));
    const row = r('.byline');
    const hit = others.filter((o) => bar.left < o.right && bar.right > o.left && bar.top < o.bottom && bar.bottom > o.top).map((o) => o.s);
    return { hit, under: bar.top >= r('.song').bottom, height: Math.round(frame.height), inside: frame.left >= row.left - 1 && frame.right <= row.right + 1, wide: Math.round(frame.width), edge: frame.right <= innerWidth, sideways: document.documentElement.scrollWidth > innerWidth, shown: getComputedStyle(document.querySelector('.song-bar')).visibility === 'visible' && frame.height > 0 };
  });
  check(`${tag}: the bar sits under the pill, 80 tall, inside the byline, touching nothing, no sideways scroll`, fit.hit.length === 0 && fit.under && fit.height === 80 && fit.inside && fit.edge && !fit.sideways && fit.shown, JSON.stringify(fit));
  await click(page, '.song');
  await page.waitForFunction(() => window.song.calls.length === 2, null, { timeout: 5000 }).catch(() => {});
  const off = await page.evaluate(() => ({ calls: window.song.calls.join(), pressed: document.querySelector('.song').getAttribute('aria-pressed'), hidden: document.querySelector('.song-bar').hidden }));
  check(`${tag}: a third tap toggles, the pill lets go, the bar stays`, off.calls === 'play,togglePlay' && off.pressed === 'false' && !off.hidden, JSON.stringify(off));
  check(`${tag}: only the api script and the script it pulls from Spotify's cdn were asked for, and nothing was blocked`, asked.join() === 'https://open.spotify.com/embed/iframe-api/v1,https://embed-cdn.spotifycdn.com/iframe_api.js' && (await page.evaluate(() => window.violations.length)) === 0 && bad.length === 0, JSON.stringify([asked, bad]));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.abort());
  await page.goto(base);
  await settled(page);
  const failed = page.waitForEvent('requestfailed', (r) => r.url().includes('iframe-api'));
  await click(page, '.song');
  await click(page, '.song');
  await failed;
  check('1440 a failed song script opens nothing by itself', context.pages().length === 1);
  await page.evaluate(() => { window.opened = []; window.open = (...a) => { window.opened.push(a); return null; }; });
  await click(page, '.song');
  const openedA = await page.evaluate(() => window.opened);
  check('1440 the next tap after a failed song script opens the track page in a new tab', openedA.length === 1 && openedA[0][0].startsWith('https://open.spotify.com/track/1OfHJnrNJABoMwbsdqW3HH') && openedA[0][1] === '_blank', JSON.stringify(openedA));
  check('1440 the song bar stays hidden when the script cannot load', await page.evaluate(() => document.querySelector('.song-bar').hidden));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.fulfill({ status: 200, contentType: 'text/javascript', body: 'window.song = 1;' }));
  await page.goto(base);
  await settled(page);
  const loaded = page.waitForEvent('requestfinished', (r) => r.url().includes('iframe-api'));
  await click(page, '.song');
  await click(page, '.song');
  await loaded;
  check('1440 a song script that never says ready opens nothing by itself', context.pages().length === 1);
  await page.evaluate(() => { window.opened = []; window.open = (...a) => { window.opened.push(a); return null; }; });
  await click(page, '.song');
  const openedB = await page.evaluate(() => window.opened);
  check('1440 the next tap after a song script that never says ready opens the track page, so the pill is never dead', openedB.length === 1 && openedB[0][0].startsWith('https://open.spotify.com/track/1OfHJnrNJABoMwbsdqW3HH') && openedB[0][1] === '_blank', JSON.stringify(openedB));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600 });
  const page = await context.newPage();
  const tag = `${w}x${h} the bubble`;
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await page.waitForFunction(() => document.querySelector('.win-logo.rive-on'), null, { timeout: 30000 });
  await settled(page);
  const cap = w < 600 ? 28 : 40;
  const read = () => page.evaluate(() => { const b = document.querySelector('.win-logo'); const s = getComputedStyle(b); const r = b.getBoundingClientRect(); return { px: parseFloat(b.style.getPropertyValue('--px')), py: parseFloat(b.style.getPropertyValue('--py')), origin: parseFloat(s.transformOrigin), width: b.offsetWidth, shift: [r.left + r.width / 2, r.top + r.height / 2] }; });
  const [cx, cy] = await centre(page, '.win-logo');
  const box = await page.locator('.win-logo').boundingBox();
  const rest = (await read()).shift;
  const pokes = async (x, y) => { await page.mouse.move(x, y); await page.mouse.down(); const at = await read(); await page.mouse.up(); await settled(page); return at; };
  const left = await pokes(box.x + box.width * 0.12, cy);
  check(`${tag} a poke at the left edge aims left: x is ${left.px}, the origin sits at ${Math.round(left.origin)}px of ${left.width}px`, left.px < -0.5 && left.origin < left.width / 2);
  const right = await pokes(box.x + box.width * 0.88, cy);
  check(`${tag} a poke at the right edge aims right: x is ${right.px}, the origin sits at ${Math.round(right.origin)}px of ${right.width}px`, right.px > 0.5 && right.origin > right.width / 2);
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.up();
  check(`${tag} a quick tap still pokes her`, await page.waitForFunction(() => document.querySelector('.win-logo').classList.contains('poked'), null, { timeout: 2000 }).then(() => true, () => false));
  await settled(page);
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.move(cx + 200, cy + 20, { steps: 8 });
  const pulled = await read();
  const away = Math.hypot(pulled.shift[0] - rest[0], pulled.shift[1] - rest[1]);
  check(`${tag} a 200px drag moves the bubble ${Math.round(away)}px, never past the ${cap}px cap`, away > 10 && away <= cap + 1);
  await page.mouse.up();
  const swallowed = await page.evaluate(() => document.querySelector('.win-logo').classList.contains('poked'));
  check(`${tag} a drag does not count as a click, no poke afterwards`, !swallowed);
  await page.waitForFunction(() => { const b = document.querySelector('.win-logo'); return b.getAnimations().every((a) => a.playState === 'finished'); });
  const back = await read();
  check(`${tag} after release she is back where she started`, Math.hypot(back.shift[0] - rest[0], back.shift[1] - rest[1]) < 0.5, JSON.stringify([back.shift, rest]));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 400, contentType: 'application/json', body: '{"error":"bad"}' }));
  await page.route('https://open.spotify.com/**', (route) => route.abort());
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => {
    const row = document.querySelector('.join-row');
    const h = (s) => document.querySelector(s).getBoundingClientRect().height;
    const bar = [...document.querySelectorAll('.taskbar>.start, .taskbar>.join-now')].map((e) => e.getBoundingClientRect());
    return { next: row.nextElementSibling?.id, buttons: [h('.join-row .button-main'), h('.join-row .see-alarm')], navJoin: getComputedStyle(document.querySelector('.nav-join')).display, gap: bar.length === 2 ? bar[1].left - bar[0].right : -1 };
  });
  check('390 the form message is the next thing after the email row', g.next === 'note-hero', String(g.next));
  check('390 the join buttons are 44px tall or more', g.buttons.every((v) => v >= 44), g.buttons.join());
  check('390 the top join is hidden and the taskbar join stays', g.navJoin === 'none' && g.gap >= 10, `${g.navJoin} ${g.gap}`);
  const before = await page.evaluate(() => scrollY);
  await page.locator('.hero button[type=submit]').click();
  await page.waitForFunction(() => document.getElementById('note-hero').textContent.length > 0);
  const jump = await page.evaluate((b) => ({ moved: Math.abs(scrollY - b), gap: document.getElementById('note-hero').getBoundingClientRect().top - document.querySelector('.join-row').getBoundingClientRect().bottom }), before);
  check('390 the form message shows under the row and the page does not jump', jump.moved <= 1 && jump.gap >= 0 && jump.gap <= 24, JSON.stringify(jump));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.route('https://open.spotify.com/**', (route) => route.abort());
  await page.goto(base);
  await page.waitForLoadState('load');
  const seen = await page.evaluate(() => new Promise((done) => {
    const toy = document.querySelector('.toy-bin');
    toy.scrollIntoView({ block: 'center', behavior: 'instant' });
    const r = toy.getBoundingClientRect();
    let n = 0;
    const tick = () => { if (getComputedStyle(toy).filter !== 'none') return done(true); if (++n > 20) return done(false); requestAnimationFrame(tick); };
    toy.click();
    tick();
  }));
  check('1440 with reduced motion a tap on a toy still blinks it', seen);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.fulfill({ status: 200, contentType: 'text/javascript', body: 'window.song = 1;' }));
  await page.goto(base);
  await settled(page);
  await click(page, '.song');
  await click(page, '.song');
  const busy = await page.evaluate(() => ({ busy: document.querySelector('.song').getAttribute('aria-busy'), text: getComputedStyle(document.querySelector('.song'), '::after').content }));
  check('390 the song pill is busy and says loading after the second tap', busy.busy === 'true' && busy.text.includes('loading...'), JSON.stringify(busy));
  const [tab] = await Promise.all([context.waitForEvent('page', { timeout: 5000 }).catch(() => null), click(page, '.song')]);
  check('390 the next tap opens the track and the pill stops being busy', tab !== null && (await page.evaluate(() => document.querySelector('.song').getAttribute('aria-busy'))) === null);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.route('https://open.spotify.com/**', (route) => route.abort());
  await page.goto(base);
  await settled(page);
  await page.locator('.toy-lab').evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await page.locator('.toy-lab').click();
  await page.waitForFunction(() => document.getElementById('photo-lab').open);
  await page.mouse.click(4, 4);
  const closed = await page.waitForFunction(() => !document.getElementById('photo-lab').open, null, { timeout: 3000 }).then(() => true, () => false);
  check('1440 a tap on the dark backdrop closes the photo', closed);
  check('1440 focus returns to the folder after the backdrop tap', await page.evaluate(() => document.activeElement.classList.contains('toy-lab')));
  await page.locator('.toy-lab').click();
  await page.waitForFunction(() => document.getElementById('photo-lab').open);
  const mid = await page.locator('#photo-lab').boundingBox();
  await page.mouse.click(mid.x + mid.width / 2, mid.y + mid.height / 2);
  check('1440 a tap inside the photo window keeps it open', await page.evaluate(() => document.getElementById('photo-lab').open));
  check('1440 the photo backdrop has a soft tint', await page.evaluate(() => getComputedStyle(document.getElementById('photo-lab'), '::backdrop').backgroundColor !== 'rgba(0, 0, 0, 0)'));
  await context.close();
}

for (const [w, h, touch] of [[1440, 900, false], [1920, 1080, false], [390, 844, true], [375, 667, true]]) {
  const tag = `${w}x${h} desk pieces`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: touch, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  await page.waitForFunction(() => document.querySelector('svg.px-seal.rive-on'), null, { timeout: 30000 });
  const hero = () => page.locator('.hero').boundingBox();
  const pieces = ['.hero .toy:visible', '.hero .nokia:visible', '.hero .mountain:visible', '.hero .px-seal:visible'];
  const handles = [];
  for (const q of pieces) for (let n = 0; n < (await page.locator(q).count()); n++) handles.push(page.locator(q).nth(n));
  check(`${tag} the desk has its pieces: ${touch ? 'ball, nokia, matterhorn and seals' : 'six toys, nokia, matterhorn and two seals'}`, handles.length >= (touch ? 4 : 10), `${handles.length}`);
  const inside = async (piece) => {
    await settled(page);
    const b = await piece.boundingBox();
    const hb = await hero();
    return b.x >= hb.x - 0.5 && b.x + b.width <= hb.x + hb.width + 0.5 && b.y >= hb.y - 0.5 && b.y + b.height <= hb.y + hb.height + 0.5;
  };
  const centreOf = async (piece) => {
    await piece.evaluate((e) => e.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    const b = await piece.boundingBox();
    return [b.x + b.width / 2, b.y + b.height / 2];
  };
  const arm = (piece) => piece.evaluate((e) => {
    e.base = { cls: [...e.classList], pressed: e.getAttribute('aria-pressed') };
    e.trace = [];
    e.watch ??= new MutationObserver(() => e.trace.push({ cls: [...e.classList], pressed: e.getAttribute('aria-pressed') })).observe(e, { attributes: true, attributeFilter: ['class', 'aria-pressed'] });
  });
  const firedIn = (e) => !!document.querySelector('dialog[open]') || e.trace.some((t) => t.pressed !== e.base.pressed || t.cls.some((c) => /^(hop|wobble|flicker|planted|squish)$/.test(c) && !e.base.cls.includes(c)));
  for (const [n, piece] of handles.entries()) {
    const name = await piece.evaluate((e) => (e.getAttribute('aria-label') ?? e.className.baseVal ?? e.className).toString().slice(0, 30));
    await arm(piece);
    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await scrolled(page, 0);
    const spot = await centreOf(piece);
    if (touch) await page.touchscreen.tap(...spot);
    else await page.mouse.click(...spot);
    const acted = await page.waitForFunction(firedIn, await piece.elementHandle(), { timeout: 3000 }).then(() => true, () => false);
    check(`${tag} #${n} ${name}: a plain tap still does its action`, acted);
    if (await page.locator('dialog[open]').count()) await page.keyboard.press('Escape');
    await settled(page);
  }
  for (const [n, piece] of handles.entries()) {
    const name = await piece.evaluate((e) => (e.getAttribute('aria-label') ?? e.className.baseVal ?? e.className).toString().slice(0, 30));
    await arm(piece);
    let moved = 0;
    const from = await centreOf(piece);
    for (const [dx, dy] of [[120, 0], [-120, 0], [0, -120], [0, 120], [60, 0], [-60, 0], [0, -60], [0, 60], [60, -60], [-60, 60], [-60, -60], [60, 60]]) {
      const before = await piece.boundingBox();
      await drag(page, from, [from[0] + dx, from[1] + dy], touch);
      await frames(page, 2);
      await settled(page);
      const after = await piece.boundingBox();
      moved = Math.max(moved, Math.abs(after.x - before.x), Math.abs(after.y - before.y));
      if (moved >= 100) break;
      const back = await centreOf(piece);
      from[0] = back[0];
      from[1] = back[1];
    }
    check(`${tag} #${n} ${name}: dragged 120px it really moves`, moved >= 20, `${moved}px`);
    check(`${tag} #${n} ${name}: after the drag it is still inside the hero`, await inside(piece));
    check(`${tag} #${n} ${name}: a real drag never fires its tap action`, !(await piece.evaluate(firedIn)));
    for (const [dx, dy] of [[-3000, -3000], [3000, 3000], [-3000, 3000], [3000, -3000]]) {
      const at = await centreOf(piece);
      await drag(page, at, [Math.max(-2000, Math.min(4000, at[0] + dx)), at[1] + dy], touch);
      await frames(page, 2);
      if (!(await inside(piece))) break;
    }
    check(`${tag} #${n} ${name}: dragged far past every edge it is clamped inside the hero`, await inside(piece), JSON.stringify([await piece.boundingBox(), await hero()]));
  }

  if (touch) {
    for (const [n, piece] of handles.entries()) {
      await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
      await scrolled(page, 0);
      if (await piece.evaluate((el) => el.matches('.mountain'))) continue;
      const at = await piece.boundingBox();
      const vertical = at.y + at.height / 2 > 40 && at.y + at.height / 2 < h - 200;
      if (!vertical) continue;
      const start = [at.x + at.width / 2, at.y + at.height / 2];
      const cdp = await context.newCDPSession(page);
      const send = (type, p) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p ? [{ x: p[0], y: p[1] }] : [] });
      await send('touchStart', start);
      for (let i = 1; i <= 10; i++) await send('touchMove', [start[0], start[1] - i * 12]);
      await send('touchEnd');
      await scrolled(page);
      const now = await piece.boundingBox();
      const top = await page.evaluate(() => scrollY);
      check(`${tag} #${n}: an upward swipe that starts on it scrolls the page`, top > 40, `scrollY ${top}`);
      check(`${tag} #${n}: and that swipe does not drag it along`, Math.abs(now.x - at.x) <= 2, `${at.x} to ${now.x}`);
      await cdp.detach();
    }
  }
  await context.close();
}


for (const [w, h] of [[390, 844], [375, 667], [768, 1024], [820, 1180], [1024, 768], [1180, 820], [1279, 800]]) {
  const tag = `${w}x${h} ${w < 768 ? 'phone' : 'tablet'} folders`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: true, isMobile: w < 600 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  if (await page.locator('.hero button.toy-lab').isVisible()) await centre(page, '.hero button.toy-lab');
  const desk = await page.evaluate(() => {
    const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
    const folders = [...document.querySelectorAll('.hero .toy-folder')];
    const lines = ['.hero h1', '.hero .lede', '.hero .privacy'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()].map((r) => [q, [r.left, r.top, r.right, r.bottom]]); });
    const others = ['.hero .join-row', '.win-logo', '.belfy-hum', '.nav', '.taskbar', '.hero .mountain', '.hero .nokia'].map((q) => [q, box(document.querySelector(q))]);
    const rest = [...document.querySelectorAll('.hero .px-seal, .hero .toy:not(.toy-folder), .hero .gif')].filter((e) => e.getClientRects().length).map((e) => [e.getAttribute('class'), box(e)]);
    const hits = [];
    folders.forEach((f, i) => {
      const a = box(f);
      const peers = folders.filter((_, j) => j !== i).map((o) => [o.className, box(o)]);
      for (const [other, b] of [...lines, ...others, ...rest, ...peers]) if (a[2] > b[0] && a[0] < b[2] && a[3] > b[1] && a[1] < b[3]) hits.push(`${f.className} x ${other}`);
      if (a[0] < 0 || a[2] > innerWidth) hits.push(`${f.className} off screen`);
    });
    return { shown: folders.filter((f) => f.getClientRects().length).length, taps: folders.map((f) => [Math.round(f.getBoundingClientRect().width), Math.round(f.getBoundingClientRect().height)]), hits, sideways: document.documentElement.scrollWidth - innerWidth };
  });
  check(`${tag}: all 4 folders show`, desk.shown === 4, `${desk.shown} shown`);
  check(`${tag}: every folder is at least 44x44 to tap`, desk.taps.length === 4 && desk.taps.every(([x, y]) => x >= 44 && y >= 44), JSON.stringify(desk.taps));
  check(`${tag}: no folder overlaps Belfy, the email form, the buttons, text, the nav, the taskbar, a sprite, a seal, a toy or another folder`, desk.shown === 4 && desk.hits.length === 0, desk.hits.join(' ; '));
  check(`${tag}: no sideways scroll`, desk.sideways <= 0, `${desk.sideways}px`);
  for (const [name, title] of [['lab', 'lab day.jpg'], ['nap', 'nap time.jpg'], ['mirror', 'mirror check.jpg'], ['meetup', 'meetup.jpg']]) {
    const q = `.hero button.toy-${name}`;
    if (!(await page.evaluate((q) => Boolean(document.querySelector(q)?.getClientRects().length), q))) {
      check(`${tag}: tapping the ${name} folder opens its window`, false, 'folder is hidden');
      continue;
    }
    const [x, y] = await centre(page, q);
    await page.touchscreen.tap(x, y);
    const opened = await page.waitForFunction(() => document.querySelector('dialog[open]'), null, { timeout: 3000 }).then(() => true, () => false);
    check(`${tag}: tapping the ${name} folder opens its window`, opened);
    if (!opened) continue;
    await page.waitForFunction(() => document.querySelector('dialog[open] img').complete && document.querySelector('dialog[open] img').naturalWidth > 0, null, { timeout: 10000 });
    const win = await page.evaluate(() => { const d = document.querySelector('dialog[open]'); const r = d.getBoundingClientRect(); return { title: d.querySelector('.window-name').textContent, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, sideways: document.documentElement.scrollWidth - innerWidth }; });
    check(`${tag}: the ${name} window is titled ${title}, its photo loaded, and it sits inside the screen`, win.title === title && win.inside && win.sideways <= 0, JSON.stringify(win));
    await page.locator('dialog[open] button.bevel').tap();
    await page.waitForFunction(() => !document.querySelector('dialog[open]'));
    check(`${tag}: the close button shuts the ${name} window and the folder has focus again`, await page.evaluate((q) => document.activeElement === document.querySelector(q), q));
  }
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844], [375, 667]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  let tabs = 0;
  while (tabs < 20 && (await page.evaluate(() => document.activeElement?.id)) !== 'email') {
    await page.keyboard.press('Tab');
    tabs++;
  }
  check(`${w}x${h} keyboard: the email box is reached in 6 Tabs or fewer, the sticker row no longer sits before it`, tabs <= 6, `${tabs} Tabs`);
  await context.close();
}

{
  const targets = '.toy, .stick, .gif, .nokia, .mountain, .belfy-px, .spot, .win-logo, .glossy, .bevel, .px-seal';
  const look = (page, sel, nth) => page.locator(sel).nth(nth).evaluate((el) => {
    const s = getComputedStyle(el);
    return { ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0, shadow: s.boxShadow, fill: s.backgroundColor + s.backgroundImage, pressed: el.hasAttribute('aria-pressed') || el.matches('summary') };
  });
  for (const [mode, w, h, touch] of [['mouse click', 1440, 900, false], ['touch tap', 390, 844, true]]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: touch, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
    await page.goto(base);
    await settled(page);
    await page.evaluate(() => addEventListener('click', (e) => e.target.closest('a[href]') && e.preventDefault(), true));
    const tint = await page.evaluate((q) => [document.documentElement, ...document.querySelectorAll(`${q}, a, button, summary, input`)].filter((el) => getComputedStyle(el).webkitTapHighlightColor !== 'rgba(0, 0, 0, 0)').map((el) => el.tagName + '.' + el.className).slice(0, 4), targets);
    check(`${mode} ${w}: the tap highlight is fully transparent on html and on every link, button and toy`, tint.length === 0, JSON.stringify(tint));
    const total = await page.locator(targets).count();
    let tried = 0;
    const bad = [];
    for (let n = 0; n < total; n++) {
      const sel = targets;
      const hit = await page.locator(sel).nth(n).evaluate((el) => {
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') return false;
        el.scrollIntoView({ block: 'center', behavior: 'instant' });
        const b = el.getBoundingClientRect();
        const top = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        return el.contains(top);
      });
      if (!hit) continue;
      await scrolled(page);
      const before = await look(page, sel, n);
      const b = await page.locator(sel).nth(n).boundingBox();
      if (touch) await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
      else await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2);
      await frames(page, 3);
      const now = await look(page, sel, n);
      tried++;
      const name = await page.locator(sel).nth(n).evaluate((el) => el.tagName + '.' + String(el.className.baseVal ?? el.className).replace(/\s+/g, '.'));
      if (now.ring) bad.push(`${name} shows an outline`);
      if (!before.pressed && (now.shadow !== before.shadow || now.fill !== before.fill)) bad.push(`${name} changes its box or fill`);
      await page.evaluate(() => { document.querySelectorAll('dialog[open]').forEach((d) => d.close()); document.activeElement?.blur?.(); });
      await page.mouse.move(0, 0);
    }
    check(`${mode} ${w}: pressing at least 8 toys, stickers and buttons leaves no outline, ring or box on any of them`, tried >= 8 && bad.length === 0, `${tried} tried, ${bad.slice(0, 4).join('; ')}`);
    await context.close();
  }
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const lum = (hex) => hex.match(/../g).map((v) => parseInt(v, 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((s, c, i) => s + c * [0.2126, 0.7152, 0.0722][i], 0);
  const seen = new Set();
  const weak = [];
  for (let i = 0; i < 80 && seen.size < 3; i++) {
    await page.keyboard.press('Tab');
    const info = await page.evaluate(() => {
      const el = document.activeElement;
      const kind = ['.toy', '.stick', '.gif', '.nokia', '.mountain'].find((q) => el.matches(q));
      if (!kind) return null;
      const s = getComputedStyle(el);
      const b = el.getBoundingClientRect();
      return { kind, style: s.outlineStyle, width: parseFloat(s.outlineWidth), offset: parseFloat(s.outlineOffset), colour: s.outlineColor.match(/\d+/g).slice(0, 3).map(Number), box: [b.left, b.top, b.width, b.height] };
    });
    if (!info || seen.has(info.kind)) continue;
    seen.add(info.kind);
    const gap = Math.ceil(info.width + Math.max(info.offset, 0)) + 4;
    const x = Math.max(0, Math.round(info.box[0] - gap));
    const y = Math.round(info.box[1] + info.box[3] / 2);
    const px = decodePng(await page.screenshot({ clip: { x, y, width: 2, height: 2 } })).at(0, 0);
    const ink = info.colour.map((v) => v.toString(16).padStart(2, '0')).join('');
    const [hi, lo] = [lum(ink), lum(px)].sort((a, b) => b - a);
    if (info.style === 'none' || info.width < 2 || (hi + 0.05) / (lo + 0.05) < 3) weak.push(`${info.kind} ${info.style} ${info.width}px ${ink} on ${px}`);
  }
  check('keyboard Tab: a toy, a sticker and a button each show a clear focus ring, 2px or more and 3 to 1 against the desk', seen.size >= 3 && weak.length === 0, `${[...seen]} ${weak.join('; ')}`);
  await context.close();
}

for (const engine of [chromium, webkit]) {
  const shell = await engine.launch();
  const read = (page) => page.evaluate(() => [...document.querySelectorAll('.hero *, .taskbar')].map((el) => {
    const r = el.getBoundingClientRect();
    const fixed = getComputedStyle(el).position === 'fixed';
    return [`${el.tagName.toLowerCase()}.${el.className}`, r.left, fixed ? 0 : r.top + scrollY, r.width, r.height, parseFloat(getComputedStyle(el).fontSize)];
  }));
  const glass = (page) => page.evaluate(() => { const r = document.querySelector('.crt').getBoundingClientRect(); return [r.left, r.top, r.width, r.height, innerWidth, innerHeight]; });
  for (const [from, to] of [[844, 760], [844, 700], [664, 780]]) {
    const tag = `${engine.name()} 390 bars ${from} to ${to}`;
    const context = await shell.newContext({ viewport: { width: 390, height: from }, isMobile: true, hasTouch: true, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    await settled(page);
    await scrolled(page, 120);
    const start = await read(page);
    for (const h of [to, from]) {
      await page.setViewportSize({ width: 390, height: h });
      await frames(page, 3);
      const now = await read(page);
      const moved = now.flatMap((n, i) => (n.length === start[i].length && n.slice(1).every((v, k) => Math.abs(v - start[i][k + 1]) <= 0.5) ? [] : [n[0]]));
      const [gl, gt, gw, gh, iw, ih] = await glass(page);
      check(`${tag} ${h}: the glass is exactly the window, before and after the bars move`, gl === 0 && gt === 0 && gw === iw && gh === ih && ih === h, `${gl},${gt} ${gw}x${gh} in ${iw}x${ih}`);
      check(`${tag} ${h}: a height-only resize moves, resizes or restyles nothing in the hero, the taskbar or the glass, so Instagram's bars cannot make the page jump`, now.length === start.length && moved.length === 0, `${moved.length} changed: ${moved.slice(0, 5).join(', ')}`);
    }
    await context.close();
  }
  for (const [w, h] of [[360, 640], [375, 667], [390, 664]]) {
    for (const bars of ['shown', 'hidden', 'back']) {
      const tag = `${engine.name()} ${w}x${h} bars ${bars}`;
      const context = await shell.newContext({ viewport: { width: w, height: bars === 'back' ? h + 120 : h }, isMobile: true, hasTouch: true, reducedMotion: 'no-preference' });
      const page = await context.newPage();
      await page.goto(base);
      await settled(page);
      if (bars === 'hidden') await page.setViewportSize({ width: w, height: h + 120 });
      if (bars === 'back') await page.setViewportSize({ width: w, height: h });
      await frames(page, 3);
      const [gap, room] = await page.evaluate(() => { const t = document.querySelector('.taskbar').getBoundingClientRect().top; const r = document.querySelector('.hero .join-row').getBoundingClientRect(); return [t - r.bottom, t - r.top]; });
      if (bars === 'back') check(`${tag}: the join pills stay 44px or more above the taskbar so they can still be tapped, a small tuck here is John's call`, room >= 44, `${Math.round(room)}px`);
      else check(`${tag}: the join pills end 16px or more above the taskbar`, gap >= 16, `${Math.round(gap)}px`);
      await context.close();
    }
  }
  {
    const context = await shell.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await context.route('**/pin.js', (route) => route.abort());
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(base);
    await frames(page, 3);
    check(`${engine.name()} 390x844 pin.js blocked: the page still runs with no script error`, errors.length === 0, errors.join(' | '));
    await context.close();
  }
  await shell.close();
}

for (const engine of [chromium, webkit]) {
  const shell = await engine.launch();
  for (const [w, h, mobile] of [[1440, 900, false], [390, 844, true]]) {
    const laid = async (withScript) => {
      const context = await shell.newContext({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, reducedMotion: 'reduce' });
      if (!withScript) await context.route('**/app.js', (route) => route.abort());
      const page = await context.newPage();
      await page.goto(base);
      await frames(page, 3);
      const boxes = await page.evaluate(() => ['.hero', 'h1', '.lede', '.waitlist', '.join-row', '.form-note', '.privacy', '.win-logo', '.taskbar'].map((q) => { const r = document.querySelector(q).getBoundingClientRect(); return [q, r.left, r.top + scrollY, r.width, r.height]; }));
      await context.close();
      return boxes;
    };
    const first = await laid(false);
    const full = await laid(true);
    const moved = full.filter((b, i) => b.slice(1).some((v, k) => Math.abs(v - first[i][k + 1]) > 0.5)).map((b) => b[0]);
    check(`${engine.name()} ${w}x${h} first paint: the hero lays out the same before app.js runs as after, so the page never shifts on load`, moved.length === 0, moved.join(', '));
  }
  await shell.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600 });
  const page = await context.newPage();
  const seen = [];
  page.on('request', (req) => seen.push(req.url()));
  await page.addInitScript(() => { window.violations = []; addEventListener('securitypolicyviolation', (e) => window.violations.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  for (const [file, title, must] of [['privacy.html', 'Privacy', ['We never sell', 'heybelfy-joined', 'heybelfy-sound', 'Cloudflare', 'Spotify', 'inbox hosted by Google']], ['terms.html', 'Terms', ['13 or older', 'Georgia', 'as is']]]) {
    const tag = `${w}x${h} ${file}`;
    seen.length = 0;
    await page.goto(`${base}${file}`);
    await page.waitForFunction(() => document.fonts.status === 'loaded');
    const g = await page.evaluate(() => {
      const box = (s) => document.querySelector(s).getBoundingClientRect();
      const back = [...document.querySelectorAll('main a.glossy, .taskbar a.glossy')].map((e) => Math.round(e.getBoundingClientRect().height));
      return { h1: document.querySelector('h1').textContent, text: document.body.innerText, sideways: document.documentElement.scrollWidth > innerWidth, back, last: box('main').bottom, bar: box('.taskbar').top, ink: getComputedStyle(document.querySelector('.window-body p')).color, crt: !!document.querySelector('.crt'), violations: window.violations };
    });
    check(`${tag} shows its heading and the facts it promises`, g.h1.toLowerCase().includes(title.toLowerCase()) && must.every((m) => g.text.includes(m)), g.h1);
    check(`${tag} has no sideways scroll and every pill is 40px or taller`, !g.sideways && g.back.length >= 2 && g.back.every((x) => x >= 40), JSON.stringify(g));
    check(`${tag} asked only our own files and nothing was blocked`, seen.every((u) => u.startsWith(base) || /^(?:blob|data):/.test(u)) && g.violations.length === 0, JSON.stringify(seen.filter((u) => !u.startsWith(base) && !/^(?:blob|data):/.test(u)).concat(g.violations)));
    await page.locator('main a.glossy').click();
    await page.waitForURL(base);
    check(`${tag} back home works`, (await page.locator('h1').textContent()).includes('seal companion'));
  }
  await page.goto(base);
  await settled(page);
  const line = await page.evaluate(() => {
    const p = document.querySelector('.hero .privacy');
    const b = p.getBoundingClientRect();
    return { text: p.textContent, links: [...p.querySelectorAll('a')].map((a) => a.getAttribute('href')), above: document.querySelector('.taskbar').getBoundingClientRect().top - b.bottom, sideways: document.documentElement.scrollWidth > innerWidth, inputs: document.querySelectorAll('.hero form input:not([tabindex="-1"])').length, submits: document.querySelectorAll('.hero form button[type=submit]').length };
  });
  check(`${w}x${h} the age line sits under the join form with both links, above the taskbar`, line.text.includes("By joining you agree to our terms and privacy page and confirm you're 13 or older.") && line.links.includes('terms.html') && line.links.includes('privacy.html') && line.above >= 8 && !line.sideways && line.inputs === 1 && line.submits === 1, JSON.stringify(line));
  await page.locator('.foot a[href="privacy.html"]').evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  const tap = await page.evaluate(() => ['privacy.html', 'terms.html'].map((f) => Math.round(document.querySelector(`.foot a[href="${f}"]`).getBoundingClientRect().height)));
  check(`${w}x${h} the footer links to privacy and terms are 44px or taller`, tap.every((x) => x >= 44), tap.join());
  await page.locator('.foot a[href="terms.html"]').click();
  await page.waitForURL(/terms\.html$/);
  check(`${w}x${h} the footer terms link opens the terms page`, (await page.locator('h1').textContent()).toLowerCase().includes('terms'));
  await context.close();
}

await browser.close();
server.close();
if (failures.length) {
  console.error(`\n${failures.length} flow check(s) failed:\n- ${failures.join('\n- ')}`);
  process.exit(1);
}
console.log('\nall flows pass');
