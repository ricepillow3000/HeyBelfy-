import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { tidyDesk } from './tidy-desk.e2e.mjs';
import { modes } from './modes.e2e.mjs';
import { calmDesk } from './calm-desk.e2e.mjs';
import { sameEverywhere } from './same-everywhere.e2e.mjs';
import { story } from './story.e2e.mjs';
import { updateGallery } from './update-gallery.e2e.mjs';
import { everyReader } from './every-reader.e2e.mjs';
import { movedPhotos, notesManners, properties } from './properties.e2e.mjs';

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
const settled = (page) => page.waitForFunction(() => document.getAnimations().every((a) => a.timeline !== document.timeline || a.effect.getComputedTiming().iterations === Infinity || a.playState === 'finished' || ['near', 'nudge', 'hello', 'lookout', 'swim', 'arrive'].includes(a.animationName)));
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
    const machine = document.querySelector('.hero .time-machine');
    const t = box(machine);
    const hit = lines.some((l) => t.right > l.left && t.left < l.right && t.bottom > l.top && t.top < l.bottom);
    const reach = machine.contains(document.elementFromPoint(t.left + t.width / 2, t.top + t.height / 2));
    const ring = box(document.querySelector('.capsule'));
    return { privacy: box(document.querySelector('.taskbar')).top - box(document.querySelector('.hero .privacy')).bottom, level: [t.top - ring.top, ring.bottom - t.bottom].map(Math.round), reach, gap: box(document.querySelector('.taskbar')).top - box(document.querySelector('.hero .join-row')).bottom, hit };
  });
  check(`${tag} the join pills end 16px or more above the taskbar on the first screen`, g.gap >= 16, `${Math.round(g.gap)}px`);
  check(`${tag} the time machine never touches the headline or lede`, !g.hit);
  check(`${tag} the hero footnote ends 6px or more above the taskbar on the first screen`, g.privacy >= 6, `${Math.round(g.privacy)}px`);
  const edge = await page.evaluate(() => { const r = document.querySelector('.hero .privacy').getBoundingClientRect(); return Math.round(Math.min(r.left, innerWidth - r.right)); });
  check(`${tag} the hero footnote keeps 10px clear of the screen edges`, edge >= 10, `${edge}px`);
  if (page.viewportSize().width >= 700 && page.viewportSize().width < 1280) check(`${tag} John 2026-12-23, she floats in a real room photo: the time machine floats inside the same photo as her bubble`, g.level.every((d) => d >= 0), JSON.stringify(g.level));
  check(`${tag} the time machine can be pressed, nothing covers it`, g.reach);
};

const roomCheck = async (page, tag) => {
  const near = await page.evaluate(() => {
    const ring = parseFloat(getComputedStyle(document.documentElement).fontSize) / 2;
    const words = ['.hero h1', '.hero .lede', '.hero .privacy'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()].map((r) => [q, r]); });
    const zones = [...words, ['.hero .join-row', document.querySelector('.hero .join-row').getBoundingClientRect()]];
    return [...document.querySelectorAll('.hero .capsule > *, .win-logo')]
      .filter((e) => getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 2 && e.getBoundingClientRect().height > 2)
      .map((e) => {
        const r = e.getBoundingClientRect();
        const d = e.matches('.win-logo') ? ring : 0;
        const [zone, gap] = zones.map(([q, b]) => [q, Math.hypot(Math.max(b.left - r.right - d, r.left - d - b.right, 0), Math.max(b.top - r.bottom - d, r.top - d - b.bottom, 0))]).sort((a, b) => a[1] - b[1])[0];
        return [e.getAttribute('class'), zone, gap];
      })
      .filter(([, , gap]) => gap < 16)
      .map(([name, zone, gap]) => `${name} is ${Math.round(gap)}px from ${zone}`);
  });
  check(`${tag} no time machine or globe ring comes within 16px of the hero words or the join pills`, near.length === 0, near.join(', '));
};

const coverCheck = async (page, tag) => {
  const over = await page.evaluate(() => {
    const words = ['.hero h1', '.hero .lede', '.hero .privacy'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()].map((r) => [q, r]); });
    const zones = [...words, ['.hero .join-row', document.querySelector('.hero .join-row').getBoundingClientRect()]];
    const hit = (a, b) => a.right > b.left + 0.5 && a.left < b.right - 0.5 && a.bottom > b.top + 0.5 && a.top < b.bottom - 0.5;
    return [...document.querySelectorAll('.hero .capsule > *, .win-logo')]
      .filter((e) => getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 2 && e.getBoundingClientRect().height > 2)
      .flatMap((e) => zones.filter(([, b]) => hit(e.getBoundingClientRect(), b)).map(([q]) => `${e.getAttribute('class')} covers ${q}`));
  });
  check(`${tag} no time machine or globe ring covers the headline, the words under it, the join pills or the small print`, over.length === 0, over.join(', '));
};

const mixCheck = async (page, tag) => {
  const desk = await page.evaluate(() => {
    const box = document.querySelector('.welcome').getBoundingClientRect();
    const inside = (e) => { const r = e.getBoundingClientRect(); return r.left >= box.left && r.right <= box.right && r.top >= box.top && r.bottom <= box.bottom; };
    const m = document.querySelector('.time-machine').getBoundingClientRect();
    const b = document.querySelector('.win-logo').getBoundingClientRect();
    const words = document.querySelector('.hero-copy').getBoundingClientRect();
    const [cx, cy] = [(b.left + b.right) / 2, (b.top + b.bottom) / 2];
    return {
      machine: inside(document.querySelector('.time-machine')),
      belfy: inside(document.querySelector('.win-logo')),
      apart: Math.round(Math.hypot(Math.max(m.left - cx, cx - m.right, 0), Math.max(m.top - cy, cy - m.bottom, 0)) - b.width / 2),
      photo: Math.round(Math.min(m.left, b.left) - words.right),
      stickers: [...document.querySelectorAll('.gif, .meet .toy')].filter((e) => !e.closest('.tile-stickers')).map((e) => e.getAttribute('aria-label')),
      hero: document.querySelectorAll('.hero .gif, .hero .px-seal').length,
    };
  });
  check(`${tag} John 2026-12-23, the page is a pitch: only Belfy and the time machine float in the room photo, right of the words and clear of each other, and every seal photo and toy waits in the stickers window`, desk.machine && desk.belfy && desk.apart >= 8 && desk.photo >= 24 && !desk.stickers.length && desk.hero === 0, JSON.stringify(desk));
};

const capsuleCheck = async (page, tag) => {
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await scrolled(page, 0);
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent !== '');
  await frames(page, 30);
  const g = await page.evaluate(() => {
    const line = document.querySelector('.capsule-line');
    const n = line.getBoundingClientRect();
    const p = document.querySelector('.hero .privacy').getBoundingClientRect();
    const hit = [...document.querySelectorAll('.hero h1, .hero .lede, .win-logo, .nav, .time-machine, .hero .toy')]
      .filter((e) => e.offsetWidth)
      .filter((e) => { const range = document.createRange(); range.selectNodeContents(e); const boxes = e.matches('h1, .lede') ? [...range.getClientRects()] : [e.getBoundingClientRect()]; return boxes.some((r) => n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom); })
      .map((e) => `${e.tagName}.${e.className.baseVal ?? e.className}`);
    return { hit, text: line.textContent, tall: Math.round(n.height), below: Math.round(n.top - p.bottom), above: Math.round(document.querySelector('.taskbar').getBoundingClientRect().top - n.bottom), font: getComputedStyle(line).fontSize };
  });
  check(`${tag} HB-337: the time machine writes its line right above the privacy footnote, where the link was`, g.tall > 0 && g.below + g.tall <= 0 && g.below + g.tall >= -64 && /joined/.test(g.text), JSON.stringify(g));
  check(`${tag} HB-337: that line covers nothing and stays above the taskbar`, g.hit.length === 0 && g.above >= 0, JSON.stringify([g.hit, g.above]));
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent === '');
  const gone = await page.evaluate(() => ({ text: document.querySelector('.capsule-line').textContent, pressed: document.querySelector('.time-machine').getAttribute('aria-pressed'), tall: Math.round(document.querySelector('.capsule-line').getBoundingClientRect().height) }));
  check(`${tag} HB-337: a second tap clears the line and the time machine rests`, gone.text === '' && gone.pressed === 'false' && gone.tall === 0, JSON.stringify(gone));
};

const TASK_ORDER = ["updates", "the problem", "the fix", "so far", "what she does", "who it's for", "the ask", "notes"];
const openNotes = async (page) => {
  if (!(await page.evaluate(() => matchMedia('(min-width: 80rem) and (min-height: 35rem)').matches))) return;
  await page.locator('.start').click();
  await page.locator('.start-menu .task[href="#notes"]').click();
  await page.waitForFunction(() => document.querySelector('.win-founder.open')?.matches(':modal') && document.querySelector('#start-menu').hidden);
};

const sheetCheck = async (page, tag) => {
  const g = await page.evaluate(() => {
    const body = document.querySelector('.tile-stickers .tile-body').getBoundingClientRect();
    const boxes = (q) => [...document.querySelectorAll(q)].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return { name: e.getAttribute('aria-label') ?? e.getAttribute('class'), l: r.left, t: r.top, r: r.right, b: r.bottom }; });
    const stamps = boxes('.sheet > *');
    const toys = boxes('.toys > *');
    const all = [...stamps, ...toys];
    return {
      stamps: stamps.length,
      toys: toys.length,
      small: all.filter((e) => e.r - e.l < 44 || e.b - e.t < 44).map((e) => e.name),
      out: all.filter((e) => e.l < body.left || e.r > body.right || e.t < body.top || e.b > body.bottom).map((e) => e.name),
      over: all.flatMap((a, i) => all.slice(i + 1).filter((b) => a.r > b.l + 0.5 && a.l < b.r - 0.5 && a.b > b.t + 0.5 && a.t < b.b - 0.5).map((b) => `${a.name} + ${b.name}`)),
    };
  });
  check(`${tag} John 2026-12-23: the toys and seal photos moved out of the pitch into one stickers window: nine stamps and five toys, 44px or more each, inside the window and on top of nothing`, g.stamps === 9 && g.toys === 5 && !g.small.length && !g.out.length && !g.over.length, JSON.stringify(g));
};

const calmCheck = async (page, tag) => {
  const g = await page.evaluate(() => {
    const pieces = [...document.querySelectorAll('.hero .toy, .hero .px-seal, .hero .gif, .hero .time-machine')].filter((e) => e.getClientRects().length);
    const words = ['.hero h1', '.hero .lede', '.hero .join-row', '.hero .privacy'].flatMap((q) => { const e = document.querySelector(q); if (!e || !e.offsetWidth) return []; const range = document.createRange(); range.selectNodeContents(e); return [...range.getClientRects()].map((r) => [q, r]); });
    const near = [];
    for (const e of pieces) {
      const r = e.getBoundingClientRect();
      for (const [q, t] of words) if (r.right > t.left - 8 && r.left < t.right + 8 && r.bottom > t.top - 8 && r.top < t.bottom + 8) near.push(`${e.className.baseVal ?? e.className} + ${q}`);
    }
    return { names: pieces.map((e) => (e.className.baseVal ?? e.className).split(' ')[0]), near: [...new Set(near)] };
  });
  check(`${tag} John 2026-12-23: a phone hero keeps one small piece, the time machine`, g.names.join() === 'time-machine', g.names.join());
  check(`${tag} HB-337: and it stays 8px clear of the words, the join row and the footnote`, g.near.length === 0, g.near.join(', '));
};

const squashes = async (page, i, act) => {
  await page.waitForFunction((i) => { const art = document.querySelectorAll('.belfy-px')[i].querySelector('img'); return art.complete && art.naturalWidth > 0; }, i, { timeout: 30000 });
  await page.evaluate((i) => {
    const art = document.querySelectorAll('.belfy-px')[i].querySelector('img');
    const shape = () => { const r = art.getBoundingClientRect(); return r.width / r.height; };
    window.flattest = 0;
    window.watching = true;
    const look = () => { window.flattest = Math.max(window.flattest, shape()); if (window.watching) requestAnimationFrame(look); };
    look();
  }, i);
  await frames(page, 30);
  const rest = await page.evaluate(() => { const was = window.flattest; window.flattest = 0; return was; });
  await act();
  const flat = await page.waitForFunction((rest) => rest > 0 && window.flattest > rest * 1.15, rest, { timeout: 5000 }).then(() => true, () => false);
  await page.evaluate(() => { window.watching = false; });
  return flat;
};

const alarmNow = (page) => page.evaluate(() => {
  const [scene, place, px, room, phone, clock] = ['.ring-scene', '.tile-alarm .place', '.tile-alarm .belfy-px', '.tile-alarm .room', '.alarm-phone', '.clock'].map((q) => document.querySelector(q));
  const p = place.getBoundingClientRect();
  const r = px.getBoundingClientRect();
  const css = getComputedStyle(px);
  const off = (x, y) => Math.round(Math.hypot((r.left + r.width / 2 - p.left) / p.width * 160 - css.getPropertyValue(x), (r.top + r.height / 2 - p.top) / p.width * 160 - css.getPropertyValue(y)));
  const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
  const seen = (el) => { const b = el.getBoundingClientRect(); return b.top >= -1 && b.bottom <= bar + 1; };
  const hits = [];
  for (let x = r.left - 30; x <= r.right + 30; x += 2) for (let y = r.top - 30; y <= r.bottom + 30; y += 2) if (px.contains(document.elementFromPoint(x, y))) hits.push([x, y]);
  const [xs, ys] = [0, 1].map((k) => hits.map((spot) => spot[k]));
  const [left, right, top, bottom] = hits.length ? [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)] : [0, 0, 0, 0];
  return {
    state: scene.dataset.alarm, spot: place.dataset.spot, line: document.querySelector('.alarm-say').textContent, name: px.getAttribute('aria-label'), mood: document.querySelector('.status .mood').textContent,
    home: off('--bx', '--by'), out: off('--px', '--py'), clip: css.clipPath, light: getComputedStyle(room).filter, face: getComputedStyle(clock).getPropertyValue('--face').trim(),
    moves: scene.getAnimations({ subtree: true }).filter((a) => a.playState === 'running' && a.animationName !== 'bob').map((a) => a.animationName ?? a.transitionProperty).sort(),
    tap: { x: (left + right) / 2, y: (top + bottom) / 2, wide: right - left + 2, tall: bottom - top + 2 }, both: seen(place) && seen(phone), sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
});

for (const [w, h] of [[1440, 900], [1024, 768], [375, 812], [360, 740]]) {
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
  await page.waitForFunction(() => document.querySelectorAll('.stick.rive-on').length >= (innerWidth < 1024 ? 0 : 3) && document.querySelector('.time-machine').matches('.rive-on'), null, { timeout: 30000 });
  await settled(page);
  const limit = { 1440: 3570, 1024: 6130, 375: 6660, 360: 6640 }[w];
  if (w < 500) {
    const fold = await page.evaluate(() => document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('.hero .privacy').getBoundingClientRect().bottom);
    check(`${tag} the hero footnote ends 6px or more above the taskbar on the first screen`, fold >= 6, `${Math.round(fold)}px`);
  }
  await firstScreen(page, tag);
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  check(`${tag} John 2026-12-23, the page tells the whole pitch now, so it is taller: page height when it opens ${height} is within ${limit}`, height <= limit);

  await centre(page, '.ring-btn');
  await settled(page);
  const rest = await alarmNow(page);
  check(`${tag} John 2026-12-30: the window is quiet when you arrive, and she peeks out from behind the door`, rest.state === 'idle' && rest.spot === 'door' && rest.home <= 1 && rest.clip !== 'none' && rest.moves.length === 0, JSON.stringify(rest));
  let last = rest.spot;
  for (let round = 1; round <= 6; round++) {
    const say = `${tag} John 2026-12-30, round ${round}:`;
    await click(page, '.ring-btn');
    await scrolled(page);
    const rung = await alarmNow(page);
    check(`${say} the phone rings, shakes and flashes, the waves beep, and she hides in a new spot, tucked behind something`, rung.state === 'ringing' && rung.spot !== last && rung.home <= 1 && rung.clip !== 'none' && ['flash', 'shake', 'beep'].every((n) => rung.moves.includes(n)) && rung.light === 'none', JSON.stringify([last, rung]));
    check(`${say} a screen reader hears where she hides and that she is awake`, rung.name === `Belfy hiding behind the ${rung.spot}: tap her head to stop the alarm` && rung.line === "it's ringing! find belfy and tap her head." && rung.mood === 'awake', JSON.stringify(rung));
    check(`${say} at least 44 by 44px of her can be tapped`, rung.tap.wide >= 44 && rung.tap.tall >= 44, JSON.stringify(rung.tap));
    if (w <= 430) check(`${say} the room and the phone are both on the screen, with no sideways scroll`, rung.both && !rung.sideways, JSON.stringify(rung));
    await click(page, '.alarm-phone');
    const nope = await alarmNow(page);
    await click(page, '.ring-btn');
    const again = await alarmNow(page);
    check(`${say} tapping the phone or pressing ring again never stops it and never moves her`, [nope, again].every((s) => s.state === 'ringing' && s.spot === rung.spot && s.home <= 1) && nope.line === 'nope, no off button here. go find belfy!' && again.line === rung.line, JSON.stringify([rung, nope, again]));
    if (round % 2) await page.mouse.click(again.tap.x, again.tap.y);
    else {
      await page.locator('.tile-alarm .belfy-px').focus();
      await page.keyboard.press('Enter');
    }
    await settled(page);
    const found = await alarmNow(page);
    check(`${say} ${round % 2 ? 'tapping' : 'Enter on'} her stops it, all of her comes out, and it says you found her`, found.state === 'found' && found.out <= 1 && found.clip === 'none' && found.moves.length === 0 && found.line.startsWith('you found her!') && found.mood !== 'awake', JSON.stringify(found));
    last = found.spot;
  }
  await click(page, '.ring-btn');
  await after(page, 5000);
  check(`${tag} John 2026-12-30: five seconds later it still rings, only she stops it`, (await alarmNow(page)).state === 'ringing');
  const squished = await page.evaluate(() => {
    const [scene, px] = ['.ring-scene', '.tile-alarm .belfy-px'].map((q) => document.querySelector(q));
    px.click();
    px.click();
    const before = scene.getAnimations({ subtree: true }).map((a) => a.animationName);
    document.querySelector('.ring-btn').click();
    return { before, after: scene.getAnimations({ subtree: true }).map((a) => a.animationName), state: scene.dataset.alarm };
  });
  check(`${tag} ring: pressing the alarm mid squish still rings`, squished.before.includes('squish') && squished.after.includes('shake') && squished.state === 'ringing', JSON.stringify(squished));
  await page.evaluate(() => document.querySelector('.tile-alarm .belfy-px').click());
  await settled(page);
  check(`${tag} ring: no page error`, errors.length === 0, errors.join('|'));

  for (let i = 0; i < 5; i++) {
    const px = page.locator('.belfy-px').nth(i);
    const label = await px.getAttribute('aria-label');
    await centre(page, '.belfy-px', i);
    await page.waitForFunction((i) => document.querySelectorAll('.belfy-px')[i].closest('.reveal').classList.contains('in'), i);
    await settled(page);
    const act = () => px.evaluate((el) => el.getAnimations().filter((a) => ['near', 'nudge', 'hello', 'lookout'].includes(a.animationName)).map((a) => [a.animationName, a.playState, a.currentTime]).flat());
    await page.waitForFunction((i) => document.querySelectorAll('.belfy-px')[i].getAnimations().every((a) => a.currentTime > 2500), i);
    await px.evaluate((el) => { for (const a of el.getAnimations()) if (['near', 'nudge', 'hello', 'lookout'].includes(a.animationName)) { a.currentTime = 3000; a.play(); } });
    const before = await act();
    const flat = await squashes(page, i, async () => page.mouse.click(...(await centre(page, '.belfy-px', i))));
    const after = await act();
    await px.evaluate((el) => { for (const a of el.getAnimations()) if (['near', 'nudge', 'hello', 'lookout'].includes(a.animationName)) a.finish(); });
    await frames(page, 2);
    await page.mouse.click(...(await centre(page, '.belfy-px', i)));
    const again = await act();
    check(`${tag} John 2026-12-23, Belfy is in all five rooms: "${label}" squashes flat when you tap her`, flat);
    if (before.length) check(`${tag} John 2026-12-24, no jumping: that tap never rewinds her ${before[0]}, and a tap once she is done ${before[0] === 'near' ? 'leaves her close' : 'starts it again'}`, after[2] >= before[2] && (before[0] === 'near' ? again[1] === 'finished' : again[1] === 'running'), JSON.stringify([before, after, again]));
    const size = await px.evaluate((el) => [el.offsetWidth, el.offsetHeight]);
    check(`${tag} "${label}" is a 44px tap or bigger`, size.every((n) => n >= 44), size.join());
  }

  if (w === 1024) {
    const [sx, sy] = await centre(page, '.stick', 0, -8);
    for (let k = 0; k < 2; k++) {
      await page.mouse.move(sx, sy);
      await page.mouse.down();
      await page.mouse.move(sx + 14, sy, { steps: 3 });
      await page.mouse.up();
      await frames(page, 30);
    }
    const lb = await page.locator('#letter-john div.letter').boundingBox();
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
      return [...document.querySelectorAll('.win-founder, div.letter, .byline, h1, h2, h3, .lede, input, main .drawn, .google, .privacy')]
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
      const letter = await page.locator('#letter-john div.letter').boundingBox();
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
  }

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
  const [nx, ny] = await middle('.time-machine');
  const [qx, qy] = await middle('.hero button[type=submit]');
  await page.mouse.move(nx, ny);
  await page.mouse.down();
  await page.mouse.move(qx, qy, { steps: 12 });
  await page.mouse.up();
  await frames(page, 20);
  check(`${tag} dragging the time machine onto the pill and letting go posts nothing`, posts.length === 0, `posts ${posts.length}`);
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
  const props = () => page.evaluate(() => [...document.querySelectorAll('.capsule > *, .hero .privacy, #email, .hero .drawn')].filter((e) => e.offsetWidth).map((e) => { let top = 0; for (let n = e; n; n = n.offsetParent) top += n.offsetTop; return (e.className.baseVal ?? e.className).split(' ')[0] + top; }));
  const propsBefore = await props();
  if (w < 500) {
    await scrolled(page, 0);
    await click(page, '.time-machine');
    await page.waitForFunction(() => document.querySelector('.capsule-line').textContent !== '');
    await page.mouse.move(1, h / 2);
    await frames(page, 40);
    const seen = await page.evaluate(() => document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('.capsule-line').getBoundingClientRect().bottom);
    check(`${tag} after the time machine tap its line is fully above the taskbar`, seen >= 0, `${Math.round(seen)}px`);
    check(`${tag} HB-337: the line shows above the footnote and moves no prop`, JSON.stringify(await props()) === JSON.stringify(propsBefore), `${propsBefore} vs ${await props()}`);
    const gap = await page.evaluate(() => { const n = document.querySelector('.capsule-line').getBoundingClientRect(); const p = document.querySelector('.hero .privacy').getBoundingClientRect(); return n.top - p.bottom; });
    check(`${tag} the line sits right above the footnote, where the link was`, gap <= -16 && gap >= -80, `gap ${gap}`);
    await click(page, '.time-machine');
    await page.waitForFunction(() => document.querySelector('.capsule-line').textContent === '');
    await click(page, '.toy-mine');
    await page.waitForFunction(() => document.querySelector('.toy-mine').classList.contains('hop'));
    await page.mouse.move(1, h / 2);
    await frames(page, 10);
    check(`${tag} pressing the mine toy hops it, writes nothing in the capsule line and moves nothing`, JSON.stringify(await props()) === JSON.stringify(propsBefore) && await page.evaluate(() => document.querySelector('.capsule-line').textContent === ''), `${propsBefore} vs ${await props()}`);
    await page.waitForFunction(() => !document.querySelector('.time-machine').matches('.hop'));
    await settled(page);
    await calmCheck(page, tag);
  }
  await sheetCheck(page, tag);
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
  const [mx0, my0] = await centre(page, '.px-seal');
  const finger = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  await finger('touchStart', mx0, my0);
  for (let k = 1; k <= 6; k++) await finger('touchMove', mx0 + 8 * k, my0 + 4 * k);
  await finger('touchEnd');
  await frames(page, 20);
  posts.length = 0;
  await page.evaluate(() => document.querySelector('.hero button[type=submit]').click());
  await frames(page, 30);
  check(`${tag} a screen reader click on join still posts once after a touch drag on the little seal`, posts.length === 1, `posts ${posts.length}`);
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
  await settled(page);
  await page.mouse.click(w / 2, h / 3);
  await after(page, 500);
  check(`${tag} John 2026-12-27, like his Win98 picture: a click somewhere else on the page leaves the start menu open`, await open());
  await click(page, '.start');
  await page.waitForFunction(() => document.querySelector('#start-menu').hidden);
  check(`${tag} a second press on start closes it`, !(await open()));
  await page.focus('.start');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !document.querySelector('#start-menu').hidden);
  check(`${tag} start opens by Enter`, await open());
  if (w >= 500) await capsuleCheck(page, tag);
  else {
    await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
    await scrolled(page);
    const end = await page.evaluate(() => { const last = [...document.querySelectorAll('.foot > *')].filter((e) => e.offsetWidth).pop(); return document.querySelector('.taskbar').getBoundingClientRect().top - last.getBoundingClientRect().bottom; });
    check(`${tag} at the very end of the page the last line is 16px or more above the taskbar`, end >= 16, `${Math.round(end)}px`);
  }
  await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
  await scrolled(page);
  const seam = await page.evaluate(() => ({ gap: Math.round(document.querySelector('.taskbar').getBoundingClientRect().top - document.querySelector('.foot').getBoundingClientRect().bottom), under: Math.round(document.documentElement.scrollHeight - document.querySelector('.foot').getBoundingClientRect().bottom - scrollY) }));
  check(`${tag} at the very end of the page the dark footer runs down to the page bottom, so no pale stripe shows above the taskbar`, seam.gap <= 0 && seam.under === 0, JSON.stringify(seam));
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

for (const [w, h] of [[1440, 900], [1280, 720], [1024, 768]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}x${h}`);
  await roomCheck(page, `${w}x${h}`);
  if (w >= 1280) await mixCheck(page, `${w}x${h}`);
  await context.close();
}

for (const [w, h] of [[375, 812], [360, 740]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await coverCheck(page, `${w}x${h}`);
  await context.close();
}

for (const [w, h] of [[768, 1024], [768, 700], [900, 700], [900, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}x${h}`);
  await capsuleCheck(page, `${w}x${h}`);
  await sheetCheck(page, `${w}x${h}`);
  await context.close();
}

for (const w of [1024, 1100, 1180, 1280, 1440]) {
  const context = await browser.newContext({ viewport: { width: w, height: w === 1024 ? 768 : 800 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await firstScreen(page, `${w}`);
  const geo = await page.evaluate(() => { const m = document.querySelector('.time-machine').getBoundingClientRect(); return { left: Math.round(m.left), right: Math.round(innerWidth - m.right), nav: Math.round(m.top - document.querySelector('.nav').getBoundingClientRect().bottom) }; });
  check(`${w} the time machine stays 24px inside the screen edges and 24px below the nav`, geo.left >= 24 && geo.right >= 24 && geo.nav >= 24, JSON.stringify(geo));
  await sheetCheck(page, `${w}`);
  await capsuleCheck(page, `${w}`);
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  for (const [query, state] of [['?sent=1', 'ok'], ['?joined=1', 'ok'], ['?error=email', 'error'], ['?error=domain', 'error'], ['?error=busy', 'error']]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(`${base}${query}`);
    await frames(page, 30);
    const at = await page.evaluate(() => ({ y: scrollY, state: document.querySelector('#note-hero').dataset.state, text: document.querySelector('#note-hero').textContent.length > 0, google: document.querySelector('.google').checkVisibility({ visibilityProperty: true }) }));
    check(`${w}x${h} a page opened with ${query} stays at the top and shows the message in the hero`, at.y === 0 && at.state === state && at.text, JSON.stringify(at));
    check(`${w}x${h} ${query} ${state === 'error' ? 'keeps the Google button for another try' : 'puts the Google button away, the email is done'}`, at.google === (state === 'error'), JSON.stringify(at));
    await context.close();
  }
}

for (const [w, h] of [[1440, 900], [1280, 720], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto(base);
  const free = await page.locator('.google').click({ trial: true, timeout: 5000 }).then(() => true, () => false);
  check(`${w}x${h} with JavaScript off nothing covers the Google button`, free);
  await context.close();
}

for (const [w, h] of [[320, 640], [360, 640], [375, 667], [390, 664]]) {
  for (const query of ['?joined=1', '?sent=1', '?error=google']) {
    const context = await browser.newContext({ viewport: { width: w, height: h } });
    const page = await context.newPage();
    await page.goto(`${base}${query}`);
    await frames(page, 30);
    const at = await page.evaluate(() => { const note = document.querySelector('#note-hero').getBoundingClientRect(); return { top: Math.round(note.top), under: Math.round(document.querySelector('.taskbar').getBoundingClientRect().top - note.bottom) }; });
    check(`${w}x${h} coming back with ${query} shows the whole message above the taskbar`, at.top >= 0 && at.under >= 0, JSON.stringify(at));
    await context.close();
  }
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.time-machine').getAttribute('aria-pressed') === 'true');
  await page.setViewportSize({ width: 375, height: 812 });
  const kept = await page.evaluate(() => ({ text: document.querySelector('.capsule-line').textContent, pressed: document.querySelector('.time-machine').getAttribute('aria-pressed') }));
  check('1440 to 375 HB-337: the capsule line rides the resize, still open and still pressed', /joined/.test(kept.text) && kept.pressed === 'true', JSON.stringify(kept));
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent === '');
  await click(page, '.toy-mine');
  const hop = await page.waitForFunction(() => document.querySelector('.toy-mine').classList.contains('hop'), null, { timeout: 3000 }).then(() => true, () => false);
  check('375 tapping the mine toy hops it, as its label says', hop);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.addInitScript(() => {
    window.loops = new Set();
    const { start, stop } = AudioBufferSourceNode.prototype;
    AudioBufferSourceNode.prototype.start = function (...a) { if (this.loop) window.loops.add(this); return start.apply(this, a); };
    AudioBufferSourceNode.prototype.stop = function (...a) { window.loops.delete(this); return stop.apply(this, a); };
  });
  await page.goto(base);
  const loops = async (want) => { await page.waitForFunction((want) => window.loops.size === want, want, { timeout: 3000 }).catch(() => {}); return page.evaluate(() => window.loops.size); };
  const hide = (on) => page.evaluate((on) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => on }); document.dispatchEvent(new Event('visibilitychange')); }, on);
  const heard = [await loops(0)];
  await click(page, '.ring-btn');
  heard.push(await loops(1));
  await click(page, '.ring-btn');
  await click(page, '.alarm-phone');
  heard.push(await loops(1));
  await hide(true);
  heard.push(await loops(0));
  await hide(false);
  heard.push(await loops(1));
  const { tap } = await alarmNow(page);
  await page.mouse.click(tap.x, tap.y);
  heard.push(await loops(0));
  check('1440 John 2026-12-30: one ring is heard while the phone rings, none in a hidden tab, and none once she is found', heard.join() === '0,1,1,0,1,0', heard.join());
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
    return { squishing, ringing: document.querySelector('.ring-scene').dataset.alarm === 'ringing' };
  });
  check('1440 pressing the alarm while bedroom Belfy squishes still rings it', state.squishing && state.ringing, JSON.stringify(state));
  await context.close();
}

for (const [w, h] of [[1440, 900], [1024, 768], [390, 844], [320, 568]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  await page.goto(base);
  const rooms = await page.evaluate(() => [...document.querySelectorAll('.belfy-px')].map((px) => { const r = px.getBoundingClientRect(); const p = px.parentElement.getBoundingClientRect(); return { name: px.getAttribute('aria-label'), inside: r.left >= p.left - 1 && r.right <= p.right + 1 && r.top >= p.top - 1 && r.bottom <= p.bottom + 1, still: px.getAnimations({ subtree: true }).length === 0 }; }));
  check(`${w}x${h} John 2026-12-23, reduced motion: five little Belfys, each with her own label, sit still inside their photos`, rooms.length === 5 && new Set(rooms.map((r) => r.name)).size === 5 && rooms.every((r) => r.inside && r.still), JSON.stringify(rooms));
  await centre(page, '.ring-btn');
  const before = await alarmNow(page);
  await click(page, '.ring-btn');
  const on = await alarmNow(page);
  check(`${w}x${h} John 2026-12-30, reduced motion: pressing the alarm rings, she hides in a new spot, the 7:00 stays pink, and nothing moves`, before.state === 'idle' && on.state === 'ringing' && on.spot !== before.spot && on.home <= 1 && on.clip !== 'none' && on.face !== before.face && on.moves.length === 0 && on.mood === 'awake', JSON.stringify([before, on]));
  if (w <= 430) check(`${w}x${h} John 2026-12-30, reduced motion: the room and the phone are both on the screen while it rings, with no sideways scroll`, on.both && !on.sideways, JSON.stringify(on));
  await click(page, '.alarm-phone');
  await centre(page, '.tile-alarm .place');
  const still = await alarmNow(page);
  await page.mouse.click(still.tap.x, still.tap.y);
  const found = await alarmNow(page);
  check(`${w}x${h} John 2026-12-30, reduced motion: the phone does not stop it, tapping her does, and all of her is at her spot at once`, still.state === 'ringing' && found.state === 'found' && found.out <= 1 && found.clip === 'none' && found.moves.every((m) => m === 'tap-blink') && found.face === before.face && found.mood !== 'awake', JSON.stringify([still, found]));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{"message":"saved"}' }));
  await page.goto(`${base}?joined=1`);
  await page.waitForFunction(() => localStorage.getItem('heybelfy-joined'));
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent !== '');
  const shown = await page.evaluate(() => document.querySelector('.capsule-line').textContent);
  const now = new Date();
  const day = `${now.getDate()} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[now.getMonth()]} ${now.getFullYear()}`;
  check('1440 after a join the capsule line shows today and a time', shown.startsWith(`You joined on ${day} at `) && /at (1[0-2]|[1-9]):[0-5]\d (AM|PM)$/.test(shown), shown);
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent === '');
  const label = await page.evaluate(() => document.querySelector('.capsule-line').textContent);
  check('1440 HB-337: a second tap leaves the capsule line empty', label === '', label);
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
    return { placeH: place.height, roomH: art.height };
  });
  check(`${w} the bedroom frame is exactly as tall as its photo, so no bare strip shows`, Math.abs(room.placeH - room.roomH) <= 1, `frame ${room.placeH.toFixed(1)}px, photo ${room.roomH.toFixed(1)}px`);
  if (w === 1100) {
    await page.evaluate(() => document.querySelector('.time-machine').scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    await click(page, '.time-machine');
    const open = await page.evaluate(() => document.querySelector('.time-machine').getAttribute('aria-pressed') === 'true' && document.querySelector('.capsule-line').textContent !== '');
    await click(page, '.toy-mine');
    const hop = await page.waitForFunction(() => document.querySelector('.toy-mine').classList.contains('hop'), null, { timeout: 3000 }).then(() => true, () => false);
    const after = await page.evaluate(() => ({ pressed: document.querySelector('.time-machine').getAttribute('aria-pressed'), text: document.querySelector('.capsule-line').textContent }));
    check(`${w} HB-337: the mine toy hops and leaves the capsule line alone`, open && hop && after.pressed === 'true' && /joined/.test(after.text), JSON.stringify({ open, hop, ...after }));
  }
  await context.close();
}

for (const dpr of [1, 2]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 540 }, deviceScaleFactor: dpr, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const bottom = await page.evaluate(() => document.querySelector('.nav').getBoundingClientRect().bottom);
  const from = Math.ceil(await page.evaluate(() => document.querySelector('.wordmark').getBoundingClientRect().right)) + 8;
  const shot = await page.screenshot({ clip: { x: from, y: bottom - 4, width: 860 - from, height: 10 } });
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
  check(`1440x540 dpr ${dpr} the nav's bottom line is straight from the logo to 860, no step (John 2026-12-22, replicate nostalgiasoup: a 1440x900 laptop is the desk and has no bar)`, step === 0, `${step} device px`);
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 500 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  for (const sel of ['.hero button[type=submit]', ...(w >= 1280 ? [] : ['.start']), '.ring-btn', '.drawn-notes', '.tile-ask .drawn', '.foot a[href="privacy.html"]', '.foot a[href="terms.html"]', '.foot summary', '#letter-john .song']) {
    if (sel === '#letter-john .song') await openNotes(page);
    const button = page.locator(sel).first();
    await button.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    await page.waitForFunction((el) => !el.closest('.reveal') || el.closest('.reveal').classList.contains('in'), await button.elementHandle());
    await page.mouse.move(1, h / 2);
    await settled(page);
    const text = await button.evaluate((el) => (el.matches('.drawn') ? null : getComputedStyle(el).color));
    const shot = await button.screenshot();
    const contrast = await page.evaluate(async ([data, text]) => {
      const bmp = await createImageBitmap(new Blob([new Uint8Array(data)], { type: 'image/png' }));
      const c = new OffscreenCanvas(bmp.width, bmp.height);
      const g = c.getContext('2d');
      g.drawImage(bmp, 0, 0);
      const lum = ([r, gr, b]) => [r, gr, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
      const [left, top] = [Math.round(bmp.width * 0.15), Math.round(bmp.height * 0.25)];
      const px = g.getImageData(left, top, bmp.width - 2 * left, bmp.height - 2 * top).data;
      const count = new Map();
      for (let i = 0; i < px.length; i += 4) { const k = [px[i], px[i + 1], px[i + 2]].join(); count.set(k, (count.get(k) ?? 0) + 1); }
      const [fill, ink] = [...count].sort((a, b) => b[1] - a[1]).map(([k]) => lum(k.split(',').map(Number)));
      const words = text ? lum(text.match(/\d+/g).slice(0, 3).map(Number)) : ink;
      return (Math.max(fill, words) + 0.05) / (Math.min(fill, words) + 0.05);
    }, [[...shot], text]);
    const tap = await button.evaluate((el) => {
      const r = el.getBoundingClientRect();
      const [cx, cy] = [r.left + r.width / 2, r.top + r.height / 2];
      const on = ([x, y]) => { const hit = document.elementFromPoint(x, y); return !!hit && el.contains(hit); };
      return { size: [r.width, r.height], inside: [[cx, r.top + 1], [cx, r.bottom - 1], [r.left + 1, cy], [r.right - 1, cy]].map(on), outside: [[cx, r.top - 4], [cx, r.bottom + 4], [r.right + 4, cy], [r.left - 4, cy]].map(on) };
    });
    check(`${w} John 2026-12-27, his drawings are the buttons: ${sel} is 44px or more each way and taps from edge to edge`, tap.size.every((n) => n >= 44) && tap.inside.every(Boolean), JSON.stringify(tap));
    check(`${w} the button ${sel} takes no tap 4px outside: above, below, right and left land elsewhere`, tap.outside.every((v) => !v), `hits ${tap.outside}`);
    check(`${w} the words on ${sel} hold contrast 4.5 against the colour behind them`, contrast >= 4.5, contrast.toFixed(2));
  }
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
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await page.waitForFunction(() => !document.querySelector('.speaker').hidden);
  const desk = w >= 1280;
  const got = await page.evaluate(() => {
    const box = (el) => { const r = el.getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height }; };
    const look = (sel) => { const cs = getComputedStyle(document.querySelector(sel)); return { bg: cs.backgroundColor, image: cs.backgroundImage, border: cs.borderTopWidth, shadow: cs.boxShadow, radius: cs.borderTopLeftRadius, color: cs.color, weight: cs.fontWeight, size: cs.fontSize, face: cs.fontFamily, double: cs.textShadow }; };
    const art = [...document.querySelectorAll('.drawn')].filter((e) => e.getClientRects().length && e.checkVisibility({ visibilityProperty: true })).map((e) => { const img = e.querySelector('img'); const r = img.getBoundingClientRect(); return { src: img.getAttribute('src'), name: img.alt || e.textContent.trim(), loaded: img.complete && img.naturalWidth > 0, bend: Math.abs((r.width / r.height) / (img.getAttribute('width') / img.getAttribute('height')) - 1) }; });
    const link = document.querySelector('.hero .see-how');
    return {
      join: look('.hero button[type=submit]'), start: look('.start'), bar: look('.taskbar'), art,
      pieces: [...document.querySelectorAll('.start, .taskbar .quick, .tray')].map(box), taskbar: box(document.querySelector('.taskbar')), clock: document.querySelector('.tray-clock').textContent,
      link: { ...look('.hero .see-how'), line: getComputedStyle(link).textDecorationLine, name: link.innerText.trim(), height: box(link).h },
    };
  });
  check(`${w} John 2026-12-27, the join button is his drawing and nothing else: no pill colour, border, shadow or round box left behind it`, got.join.bg === 'rgba(0, 0, 0, 0)' && got.join.image === 'none' && got.join.border === '0px' && got.join.shadow === 'none' && got.join.radius === '0px', JSON.stringify(got.join));
  check(`${w} every drawn button you can see shows its picture, never stretched, and has a name to read out`, got.art.length === (desk ? 7 : 8) && got.art.every((a) => a.loaded && a.name && a.bend < 0.02), JSON.stringify(got.art));
  check(`${w} John 2026-12-27, "make the bottom bar exactly like this": the bar is plain white, and start is a black Win98 word on it, made bold by printing it twice, 1px apart`, got.bar.bg === 'rgb(255, 255, 255)' && got.bar.image === 'none' && got.start.bg === 'rgba(0, 0, 0, 0)' && got.start.image === 'none' && got.start.border === '0px' && got.start.radius === '0px' && got.start.color === 'rgb(0, 0, 0)' && got.start.weight === '400' && got.start.double === 'rgb(0, 0, 0) 1px 0px 0px' && got.start.face === 'W95FA, "W95FA stand-in", "MS Sans Serif", "Microsoft Sans Serif", Arial, Helvetica, sans-serif' && got.start.size === '14px', JSON.stringify([got.bar, got.start]));
  check(`${w} start, the four icons and the clock stand in one row inside the bar, none on top of another`, got.pieces.length === 6 && got.pieces.every((p, i) => p.l >= 0 && p.r <= w && p.t >= got.taskbar.t && p.b <= got.taskbar.b && (i === 0 || p.l >= got.pieces[i - 1].r)) && /^\d\d:\d\d [AP]M$/.test(got.clock), JSON.stringify([got.pieces, got.clock]));
  check(`${w} start and the four icons are ${desk ? '24px or more for a mouse' : '44px or more for a thumb'}`, got.pieces.slice(0, 5).every((p) => Math.min(p.w, p.h) >= (desk ? 24 : 44)), JSON.stringify(got.pieces));
  check(`${w} see how it works is a quiet link in the colour of the words around it, next to the one loud join button, no button look, still a 44px tap and still read out`, got.link.image === 'none' && got.link.bg === 'rgba(0, 0, 0, 0)' && got.link.shadow === 'none' && got.link.color === 'rgb(31, 35, 71)' && got.link.line === 'underline' && got.link.height >= 44 && got.link.name === 'see how it works', JSON.stringify(got.link));
  const a = await page.locator('.hero button[type=submit]').boundingBox();
  const b = await page.locator('.hero .see-how').boundingBox();
  const side = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) >= 40;
  const rowWidth = (await page.locator('.hero .join-row').boundingBox()).width;
  const [made, field, title] = await Promise.all(['.hero .made-by', '#email', '.hero h1'].map((q) => page.locator(q).boundingBox()));
  if (desk) check(`${w} John 2026-12-23, the welcome window is a pitch: the email box fills the row, join then see how it works sit under its left edge, and made by john, mj and ritojit sits on the window's own strip above the headline`, Math.abs(field.width - rowWidth) <= 1 && a.y >= field.y + field.height && Math.abs(a.x - field.x) <= 1 && b.y >= a.y + a.height && Math.abs(b.x - field.x) <= 1 && made.y + made.height <= title.y, JSON.stringify([a, b, field, made, title]));
  else check(`${w} the join button and the see how it works link sit side by side when both fit the row and stack when they do not`, side === (a.width + b.width + 12 <= rowWidth), JSON.stringify([a, b, rowWidth, side]));
  if (desk) {
    const [x, y] = await centre(page, '.ring-btn');
    const feels = (prop, want) => page.waitForFunction(([prop, want]) => getComputedStyle(document.querySelector('.ring-btn'))[prop] === want, [prop, want], { timeout: 3000 }).then(() => true, () => false);
    await page.mouse.move(x, y);
    const tilts = await feels('rotate', '-1.5deg');
    await page.mouse.down();
    const sinks = await feels('scale', '0.97');
    await page.mouse.up();
    check(`${w} a drawn button tilts a little under the mouse and sinks when you press it`, tilts && sinks, JSON.stringify({ tilts, sinks }));
  }
  await context.close();
}

for (const [w, h] of [[1440, 900], [1280, 600], [1024, 768], [768, 1024], [390, 844], [320, 568], [812, 375], [667, 375]]) {
  const tag = `${w}x${h} the start menu`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 900 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await page.locator('.start').click();
  const slide = await page.evaluate(() => { const s = getComputedStyle(document.querySelector('#start-menu')); return `${s.transitionProperty} ${s.transitionDuration}`; });
  check(`${tag} slides up in 400ms like Win98`, slide === 'translate, clip-path, visibility 0.4s', slide);
  await settled(page);
  const least = w >= 1280 && h >= 560 ? 36 : 44;
  const scrolls = await page.evaluate(() => { const list = document.querySelector('.start-menu ul'); return list.scrollHeight > list.clientHeight; });
  check(`${tag} shows the whole list at once, and only a phone held sideways has to scroll it`, scrolls === (h < 400), String(scrolls));
  const menu = await page.evaluate(() => {
    const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
    return [...document.querySelectorAll('.start-menu a')].map((e) => { e.scrollIntoView({ block: 'nearest', behavior: 'instant' }); const r = e.getBoundingClientRect(); const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { name: e.textContent.trim(), tall: Math.round(r.height), shown: r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= bar, hit: e.contains(hit), cut: [...e.querySelectorAll('span')].some((t) => t.scrollWidth > t.clientWidth) }; });
  });
  check(`${tag} John 2026-12-27, the window buttons moved in here: all eight links, in his order, can be brought on the screen whole, ${least}px or taller and free to press`, menu.map((m) => m.name).join() === TASK_ORDER.join() && menu.every((m) => m.tall >= least && m.shown && m.hit && !m.cut), JSON.stringify(menu.filter((m) => m.tall < least || !m.shown || !m.hit || m.cut)));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 500 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  for (const id of ['problem', 'fix', 'who', 'so-far', 'ask', 'notes']) {
    await page.locator('.start').click();
    await page.locator(`.start-menu .task[href="#${id}"]`).click();
    await scrolled(page);
    await settled(page);
    const at = await page.evaluate((id) => { const r = document.getElementById(id).getBoundingClientRect(); return { top: Math.round(r.top), seen: r.height > 0 && r.top >= 0 && r.bottom <= document.querySelector('.taskbar').getBoundingClientRect().top, menu: document.querySelector('#start-menu').hidden }; }, id);
    check(`${w}x${h} the start menu takes you to the ${id} window, its title bar in view, and closes behind you`, at.seen && at.menu, JSON.stringify(at));
  }
  await context.close();
}

for (const [w, h] of [[1280, 720], [1366, 768], [1280, 800], [1280, 960], [1280, 1024], [1366, 1024], [1440, 900], [1920, 1080]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    const words = (q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()]; };
    const [title, belfy, machine, email, join, see, row] = ['.hero h1', '.win-logo', '.time-machine', '#email', '.hero button[type=submit]', '.hero .see-how', '.hero .join-row'].map(box);
    const parts = [['headline', words('.hero h1')], ['lede', words('.hero .lede')], ['belfy', [belfy]], ['time machine', [machine]], ['email', [email]], ['join', [join]], ['see how it works', [see]], ['google', [box('.google')]], ['made by', words('.hero .made-by')], ['privacy', [box('.hero .privacy')]],
      ...[...document.querySelectorAll('.hero .toy, .hero .desk-icon')].map((e) => [e.textContent, [e.getBoundingClientRect()]])];
    const hits = [];
    for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) {
      if (parts[i][0] === 'headline' && parts[j][0] === 'lede') continue;
      if (parts[i][1].some((a) => parts[j][1].some((b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom))) hits.push(`${parts[i][0]} + ${parts[j][0]}`);
    }
    const middle = (r) => (r.top + r.bottom) / 2;
    return {
      type: parseFloat(getComputedStyle(document.querySelector('.hero h1')).fontSize), lines: words('.hero h1').length,
      belfy: belfy.width, machine: [machine.width, machine.height],
      order: [title.top, box('.hero .lede').top, email.top, see.top, box('.hero .privacy').top],
      left: [title.left, box('.hero .lede').left, email.left, see.left, box('.hero .privacy').left],
      under: [join.top - email.bottom, join.left - email.left], pills: [join.width, see.width, join.height, see.height], google: [middle(box('.google')) - middle(join), box('.google').left - join.right, row.right - box('.google').right], row: row.width,
      fill: Math.max(...words('.hero h1').map((r) => r.width)) / title.width,
      hits,
      above: box('.taskbar').top - box('.welcome').bottom,
      peek: box('.taskbar').top - box('#problem').bottom,
      ledeGap: box('.hero .lede').top - title.bottom,
      sideways: document.documentElement.scrollWidth > innerWidth,
    };
  });
  const tag = `${w}x${h}`;
  check(`${tag} John 2026-12-23, "know what Belfy is in the first 10 seconds": the whole welcome window fits above the taskbar, and the title of the problem window peeks out under it`, g.above >= 0 && g.peek >= 0, JSON.stringify([g.above, g.peek].map(Math.round)));
  check(`${tag} John 2026-12-27, the Win98 font with no squeeze: the headline fills 86% or more of its side of the welcome window in two lines, 42px or bigger`, g.type >= 42 && g.lines === 2 && g.fill >= 0.86, `${g.type}px, ${g.lines} lines, ${Math.round(g.fill * 100)}% of its side`);
  check(`${tag} John 2026-12-23: Belfy's bubble is the same 240px in her room photo on every laptop, and the time machine is 80px square`, Math.round(g.belfy) === 240 && g.machine.every((t) => Math.round(t) === 80), JSON.stringify([g.belfy, g.machine]));
  await mixCheck(page, tag);
  check(`${tag} the words read down one left edge: headline, lede, email box, see how it works, privacy line`, g.order.every((t, i) => i === 0 || t > g.order[i - 1]) && g.left.every((x) => Math.abs(x - g.left[0]) <= 1), JSON.stringify([g.order.map(Math.round), g.left.map(Math.round)]));
  check(`${tag} the join button is big, 240 to 260px wide, right under the email box at its left edge, with the Google button on the line under it, and the row is no wider than 576px`, g.pills[0] >= 240 && g.pills[0] <= 260 && g.under[0] >= 8 && g.under[0] <= 24 && Math.abs(g.under[1]) <= 1 && g.google[0] >= 40 && g.google[2] >= -1 && g.row <= 577, JSON.stringify([g.pills, g.under, g.google, g.row]));
  check(`${tag} the join button and the see how it works link are both a 44px tap or taller`, g.pills[2] >= 44 && g.pills[3] >= 44, JSON.stringify(g.pills));
  check(`${tag} the lede sits 6px or more under the headline`, g.ledeGap >= 6, `${Math.round(g.ledeGap)}px`);
  check(`${tag} nothing in the hero overlaps anything else`, g.hits.length === 0, g.hits.join(', '));
  check(`${tag} no sideways scroll`, !g.sideways);
  if (w === 1440) {
    await page.locator('#email').fill('real@example.com');
    await click(page, '.hero button[type=submit]');
    await page.waitForFunction(() => document.querySelector('#note-hero').dataset.state === 'ok');
    const after = await page.evaluate(() => {
      const p = document.querySelector('.hero .privacy');
      const links = [...p.querySelectorAll('a'), ...document.querySelectorAll('.taskbar a[href="mailto:hello@heybelfy.com"]')].map((e) => { const r = e.getBoundingClientRect(); return { to: e.getAttribute('href'), seen: r.width > 0 && r.top >= 0 && r.bottom <= (e.closest('.taskbar') ? innerHeight : document.querySelector('.taskbar').getBoundingClientRect().top) }; });
      const note = document.querySelector('#note-hero').getBoundingClientRect();
      return { visible: getComputedStyle(p).visibility === 'visible', links, apart: p.getBoundingClientRect().top >= note.bottom - 1 || p.getBoundingClientRect().bottom <= note.top + 1 };
    });
    check(`${tag} after a good join the privacy line with its terms and privacy links is still there, above the taskbar and clear of the message, and the hello@ link waits on the bar`, after.visible && after.links.map((l) => l.to).join() === 'terms.html,privacy.html,mailto:hello@heybelfy.com' && after.links.every((l) => l.seen) && after.apart, JSON.stringify(after));
  }
  await context.close();
}

for (const [w, h] of [[1280, 480], [1280, 600], [1280, 720], [1440, 900]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent !== '');
  await settled(page);
  const open = await page.evaluate(() => {
    const n = document.querySelector('.capsule-line').getBoundingClientRect();
    const hit = ['.hero .win-logo', '.hero .time-machine', '.hero h1', '.hero .lede'].filter((q) => { const r = document.querySelector(q).getBoundingClientRect(); return n.right > r.left && n.left < r.right && n.bottom > r.top && n.top < r.bottom; });
    return { hit, inside: n.left >= 0 && n.right <= innerWidth, box: [n.left, n.top, n.right, n.bottom].map(Math.round) };
  });
  check(`${w}x${h} the capsule line stays clear of Belfy, the time machine, the headline and the lede, and inside the screen`, open.hit.length === 0 && open.inside, JSON.stringify(open));
  await context.close();
}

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

for (const [w, h, touch] of [[1280, 720], [1440, 900], [1920, 1080], [1366, 1024, true], [390, 844, true], [360, 640, true]]) {
  const tag = `${w}x${h}`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: !!touch, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const early = await page.evaluate(() => { const at = performance.getEntriesByType('navigation')[0].loadEventStart; return performance.getEntriesByType('resource').filter((r) => /\.(webm|mp4|gif)$/.test(r.name) && r.startTime < at).map((r) => r.name); });
  check(`${tag} gif stickers: no sticker video is asked for before the load event, so the first screen never waits for them`, early.length === 0, early.join());
  await centre(page, '.tile-stickers');
  await page.waitForFunction(() => document.querySelector('.tile-stickers').classList.contains('in'));
  await settled(page);
  await sheetCheck(page, tag);
  check(`${tag} gif stickers: no sideways scroll`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const look = await page.evaluate(() => [...document.querySelectorAll('.gif')].map((e) => ({ text: e.textContent.trim(), alt: e.getAttribute('aria-label'), pressed: e.hasAttribute('aria-pressed'), frame: [getComputedStyle(e).borderTopWidth, getComputedStyle(e).backgroundColor, getComputedStyle(e).paddingTop].join() })));
  check(`${tag} gif stickers: nine pictures with no caption or label text, a short name ending in GIF`, look.length === 9 && look.every((s) => s.text === '' && s.alt.length > 4 && s.alt.length <= 20 && s.alt.endsWith(' GIF')), JSON.stringify(look.map((s) => [s.text, s.alt])));
  check(`${tag} gif stickers: no dotted frame, no mat and no gap around any picture`, look.every((s) => s.frame === '0px,rgba(0, 0, 0, 0),0px'), JSON.stringify(look.map((s) => s.frame)));
  check(`${tag} gif stickers: no sticker is a pressed or unpressed toggle`, look.every((s) => !s.pressed));
  for (let n = 0; n < 9; n++) {
    const gif = page.locator('.gif').nth(n);
    const name = await gif.getAttribute('aria-label');
    const spot = await centre(page, '.gif', n);
    const playing = await page.waitForFunction((n) => { const g = document.querySelectorAll('.gif')[n]; const v = g.querySelector('video'); if (g.dataset.moves) return !v && g.querySelector('img').src.endsWith(g.dataset.moves) && g.querySelector('img').naturalWidth > 0; return v && !v.paused && v.currentTime > 0.2 && v.loop && v.muted; }, n, { timeout: 15000 }).then(() => true, () => false);
    check(`${tag} gif stickers: the ${name} plays on its own once it is on screen, looped and muted, with no tap`, playing);
    const hops = async (act) => {
      await gif.evaluate((e) => { window.hopped = false; e.addEventListener('animationstart', (a) => { if (a.animationName === 'hop') window.hopped = true; }, { once: true }); });
      await act();
      const did = await page.waitForFunction(() => window.hopped, null, { timeout: 3000 }).then(() => true, () => false);
      await page.waitForFunction((n) => !document.querySelectorAll('.gif')[n].classList.contains('hop'), n);
      return did && await gif.evaluate((e) => (e.dataset.moves ? e.querySelector('img').src.endsWith(e.dataset.moves) : !e.querySelector('video').paused));
    };
    check(`${tag} John 2026-12-23, "tap one, it hops": the ${name} hops at a tap and keeps playing`, await hops(() => (touch ? page.touchscreen.tap(...spot) : page.mouse.click(...spot))));
    if (n) continue;
    await gif.focus();
    for (const key of ['Enter', 'Space']) check(`${tag} gif stickers: ${key} makes it hop too and keeps it playing`, await hops(() => page.keyboard.press(key)));
  }
  await context.close();
}

for (const [w, h] of [[1920, 1080], [1366, 1024], [390, 844]]) {
  const tag = `${w}x${h} the little seal in the stickers window`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: w !== 1920, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const seal = page.locator('.px-seal');
  const inside = () => page.evaluate(() => { const m = document.querySelector('.px-seal').getBoundingClientRect(); const b = document.querySelector('.tile-stickers .tile-body').getBoundingClientRect(); return m.left >= b.left - 0.5 && m.right <= b.right + 0.5 && m.top >= b.top - 0.5 && m.bottom <= b.bottom + 0.5; });
  const at = await centre(page, '.px-seal');
  await page.waitForFunction(() => document.querySelector('.tile-stickers').classList.contains('in'));
  if (w === 1920) await page.mouse.move(...at);
  await settled(page);
  await seal.evaluate((e) => { window.hopped = false; e.addEventListener('animationstart', (a) => { if (a.animationName === 'hop') window.hopped = true; }); });
  const home = await seal.boundingBox();
  await drag(page, at, [at[0] + 60, at[1] - 40], w !== 1920);
  await settled(page);
  const moved = await seal.boundingBox();
  check(`${tag}: a drag moves it to where you drop it, within 2px`, Math.abs(moved.x - home.x - 60) <= 2 && Math.abs(moved.y - home.y + 40) <= 2, JSON.stringify([home, moved]));
  check(`${tag}: a drag makes no hop`, !(await page.evaluate(() => window.hopped)));
  await page.setViewportSize({ width: w - 60, height: h - 120 });
  await frames(page, 4);
  await settled(page);
  check(`${tag}: after a resize it is still inside its window`, await inside());
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  const animated = [];
  page.on('request', (req) => { if (/\.(webm|mp4|gif)$|-moves\.webp$/.test(req.url())) animated.push(req.url()); });
  await page.goto(base);
  await settled(page);
  await centre(page, '.sheet');
  await frames(page, 30);
  const look = await page.evaluate(() => [...document.querySelectorAll('.gif')].map((e) => { const img = e.querySelector('img[src$=".webp"]'); return [!!img && img.naturalWidth > 0, !!e.querySelector('video')]; }));
  check('1440x900 reduced motion: all nine stickers keep their still, no video exists and none is fetched', look.length === 9 && look.every(([img, video]) => img && !video) && animated.length === 0, `${JSON.stringify(look)} ${animated.join()}`);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  const woke = await page.waitForFunction(() => [...document.querySelectorAll('.gif')].every((e) => { const v = e.querySelector('video'); return e.dataset.moves ? e.querySelector('img').src.endsWith(e.dataset.moves) : v && !v.paused && v.currentTime > 0.2; }), null, { timeout: 15000 }).then(() => true, () => false);
  check('1440x900 reduced motion: turning it off starts the stickers', woke);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const slept = await page.waitForFunction(() => [...document.querySelectorAll('.gif')].every((e) => e.querySelector('img:not([src*="-moves"])') && !e.querySelector('video')), null, { timeout: 5000 }).then(() => true, () => false);
  check('1440x900 reduced motion: turning it back on returns every sticker to its still', slept);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 844, height: 390 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await page.waitForFunction(() => document.querySelector('.time-machine').matches('.rive-on'), null, { timeout: 30000 });
  await after(page, 4000);
  await page.setViewportSize({ width: 390, height: 844 });
  await frames(page, 60);
  const inked = await page.evaluate(() => {
    const art = document.querySelector('.time-machine canvas');
    const copy = new OffscreenCanvas(art.width, art.height).getContext('2d');
    copy.drawImage(art, 0, 0);
    const [seal, button] = ['.win-logo svg', '.win-logo'].map((q) => document.querySelector(q).getBoundingClientRect());
    return { machine: copy.getImageData(0, 0, art.width, art.height).data.filter((v, i) => i % 4 === 3 && v > 40).length / (art.width * art.height), seal: [seal.width / button.width, seal.height / button.height], wide: button.width };
  });
  check('after a phone held sideways is turned upright the time machine is still drawn and Belfy still fills her button', inked.machine > 0.2 && inked.wide > 44 && inked.seal.every((n) => Math.abs(n - 1) < 0.03), JSON.stringify(inked));
  await context.close();
}

for (const [w, h] of [[320, 720], [375, 667], [360, 640], [360, 740], [360, 800], [375, 752], [375, 812], [412, 780], [390, 844], [430, 932]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => ({ stickers: [...document.querySelectorAll('.gif, .stick')].filter((e) => e.offsetWidth && !e.closest('.tile-stickers')).length, sideways: document.documentElement.scrollWidth > innerWidth }));
  const strip = await page.evaluate(() => { const box = (q) => document.querySelector(q).getBoundingClientRect(); const [line, win, title] = ['.hero .made-by', '.welcome', '.hero h1'].map(box); const words = document.createRange(); words.selectNodeContents(document.querySelector('.made-by a').lastChild); const said = words.getBoundingClientRect(); return { right: Math.max(line.right, said.right) - win.right, low: Math.max(line.bottom, said.bottom) - title.top, tall: line.height }; });
  check(`${w}x${h} John 2026-12-28, the three names stay inside the strip at the top`, strip.right <= 0 && strip.low <= 0 && strip.tall <= 45, JSON.stringify(strip));
  check(`${w}x${h} a phone shows no photo stickers by the join button or over the notes, and never scrolls sideways`, g.stickers === 0 && !g.sideways, JSON.stringify(g));
  await context.close();
}

for (const engine of [chromium, webkit]) {
  const shell = await engine.launch();
  for (const [from, to] of [[844, 760], [844, 700], [664, 780]]) {
    const context = await shell.newContext({ viewport: { width: 390, height: from }, isMobile: true, hasTouch: true, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    await settled(page);
    await page.evaluate(() => document.getAnimations().forEach((a) => a.pause()));
    await scrolled(page, 120);
    const read = () => page.evaluate(() => [...document.querySelectorAll('.hero *')].filter((e) => !e.ownerSVGElement && e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [`${e.tagName.toLowerCase()}.${e.className}`, r.left, r.top + scrollY, r.width, r.height]; }));
    const start = await read();
    for (const h of [to, from]) {
      await page.setViewportSize({ width: 390, height: h });
      await frames(page, 3);
      const now = await read();
      const moved = now.filter((n, i) => n.slice(1).some((v, k) => Math.abs(v - start[i][k + 1]) > 0.5)).map((n) => n[0]);
      check(`${engine.name()} 390x${from} to ${h} HB-302: a phone app's bars sliding in or out move nothing in the hero`, moved.length === 0, `${moved.length} moved: ${moved.slice(0, 5)}`);
    }
    await context.close();
  }
  await shell.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const dark = await page.evaluate(() => [...document.querySelectorAll('html, a, button, summary, input, .toy, .stick')].filter((e) => getComputedStyle(e).webkitTapHighlightColor !== 'rgba(0, 0, 0, 0)').length);
  check('390x844 HB-303: a tap draws no dark box on any link, button or toy', dark === 0, `${dark} still do`);
  await context.close();
}

for (const [w, h, touch] of [[1440, 900, false], [1366, 1024, true], [390, 844, true]]) {
  const tag = `${w}x${h} the time machine`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: touch, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const machine = page.locator('.time-machine');
  const mid = (b) => [b.x + b.width / 2, b.y + b.height / 2];
  const home = await machine.boundingBox();
  const by = w < 500 ? [12, 0] : [-40, -16];
  await drag(page, mid(home), [mid(home)[0] + by[0], mid(home)[1] + by[1]], touch);
  await settled(page);
  const moved = await machine.boundingBox();
  check(`${tag}: a drag over the empty room moves it to where it was dropped, within 2px`, Math.abs(moved.x - home.x - by[0]) <= 2 && Math.abs(moved.y - home.y - by[1]) <= 2, JSON.stringify([home, moved]));
  for (const target of ['.hero .lede', '#email']) {
    await drag(page, mid(moved), mid(await page.locator(target).boundingBox()), touch);
    await settled(page);
    const back = await machine.boundingBox();
    check(`${tag}: dropped over ${target} it snaps back to where it started, so it never hides the words or the join box`, Math.abs(back.x - moved.x) <= 1 && Math.abs(back.y - moved.y) <= 1, JSON.stringify([moved, back]));
  }
  check(`${tag}: none of those drags pressed it`, (await machine.getAttribute('aria-pressed')) === 'false');
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1366, height: 1024 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const from = await centre(page, '.px-seal');
  await page.waitForFunction(() => document.querySelector('.tile-stickers').classList.contains('in'));
  await settled(page);
  const start = await page.locator('.px-seal').boundingBox();
  const cdp = await context.newCDPSession(page);
  const touch = (type, points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([id, x, y]) => ({ id, x, y })) });
  const along = (t) => [from[0] + 80 * t, from[1] - 48 * t];
  await touch('touchStart', [[1, ...from]]);
  for (let i = 1; i <= 4; i++) await touch('touchMove', [[1, ...along(i / 8)]]);
  const half = along(0.5);
  await touch('touchStart', [[1, ...half], [2, half[0] + 2, half[1] + 2]]);
  await touch('touchEnd', [[2, half[0] + 2, half[1] + 2]]);
  for (let i = 5; i <= 8; i++) await touch('touchMove', [[1, ...along(i / 8)]]);
  await touch('touchEnd', [[1, ...along(1)]]);
  await settled(page);
  const dropped = await page.locator('.px-seal').boundingBox();
  check('1366x1024 a second finger tapping the little seal mid drag does not stop the first finger', Math.abs(dropped.x - start.x - 80) <= 2 && Math.abs(dropped.y - start.y + 48) <= 2, JSON.stringify([start, dropped]));
  await context.close();
}

for (const [from, to] of [[480, 720], [720, 480]]) {
  const context = await browser.newContext({ viewport: { width: 1280, height: from }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await click(page, '.time-machine');
  await page.waitForFunction(() => document.querySelector('.capsule-line').textContent !== '');
  await page.evaluate(() => { window.layoutChanged = new Promise((done) => matchMedia('(min-width:80rem) and (min-height:30.01rem),(min-width:64rem) and (min-height:48.01rem)').addEventListener('change', () => done(), { once: true })); });
  await page.setViewportSize({ width: 1280, height: to });
  await page.evaluate(() => window.layoutChanged);
  const after = await page.evaluate(() => {
    const n = document.querySelector('.capsule-line');
    const r = n.getBoundingClientRect();
    const hit = ['.hero .win-logo', '.hero .lede'].filter((q) => { const t = document.querySelector(q).getBoundingClientRect(); return r.right > t.left && r.left < t.right && r.bottom > t.top && r.top < t.bottom; });
    return { text: n.textContent, pressed: document.querySelector('.time-machine').getAttribute('aria-pressed'), hit };
  });
  check(`1280x${from} to 1280x${to} HB-337: the capsule line keeps its words through the resize and stays clear of Belfy and the lede`, /joined/.test(after.text) && after.pressed === 'true' && after.hit.length === 0, JSON.stringify(after));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1280, height: 480 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const clash = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    const below = ['#email', '.hero button[type=submit]', '.hero .see-how'].map(box);
    const t = box('.time-machine');
    return below.filter((r) => t.right > r.left && t.left < r.right && t.bottom > r.top && t.top < r.bottom).length;
  });
  check('1280x480 the time machine never touches the email field or the pills', clash === 0, `${clash}`);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const g = await page.evaluate(() => {
    const box = (q) => document.querySelector(q).getBoundingClientRect();
    return { type: getComputedStyle(document.querySelector('.hero h1')).fontSize, belfy: Math.round(box('.hero .win-logo').width), machine: [box('.time-machine').width, box('.time-machine').height].map(Math.round), email: Math.round(box('#email').width) };
  });
  check('390 John 2026-12-23: the phone hero has a headline of 32px or more and a big Belfy, and the time machine is 52px square', parseFloat(g.type) >= 32 && g.belfy >= 116 && g.machine.join() === '52,52', JSON.stringify(g));
  await context.close();
}

for (const [w, h] of [[1440, 900], [1280, 720], [360, 740], [375, 812], [390, 844], [412, 780], [430, 932], [320, 720]]) {
  const tag = `${w}x${h} desk`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600, isMobile: w < 600 });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  await page.waitForFunction(() => document.querySelector('.time-machine').matches('.rive-on') && document.querySelector('img.px-seal').naturalWidth > 0, null, { timeout: 30000 });
  const desk = await page.evaluate(() => {
    const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
    const machine = document.querySelector('.time-machine');
    const art = machine.querySelector('canvas').getBoundingClientRect();
    const style = getComputedStyle(machine);
    const folders = [...document.querySelectorAll('.hero .toy')].filter((e) => e.getClientRects().length);
    const lines = ['.hero h1', '.hero .lede', '.hero .privacy'].flatMap((q) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(q)); return [...range.getClientRects()].map((r) => [q, [r.left, r.top, r.right, r.bottom]]); });
    const others = ['.hero .join-row', '.win-logo', '.nav .wordmark', '.mode-switch', '.taskbar'].map((q) => [q, box(document.querySelector(q))]);
    const pieces = [['time machine', box(machine)], ...folders.map((e) => [e.textContent, box(e)])];
    const hits = [];
    pieces.forEach(([name, a], i) => {
      for (const [other, b] of [...lines, ...others, ...pieces.filter((_, j) => j !== i)]) if (a[2] > b[0] && a[0] < b[2] && a[3] > b[1] && a[1] < b[3]) hits.push(`${name} x ${other}`);
      if (a[0] < 0 || a[2] > innerWidth) hits.push(`${name} off screen`);
    });
    return {
      framed: [style.backgroundColor, style.boxShadow, style.borderTopWidth, style.borderRadius].join(' | '),
      art: Math.round(Math.max(art.width, art.height)),
      taps: [machine, ...folders].map((b) => [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height)]),
      folders: folders.filter((e) => e.matches('.toy-folder')).length,
      hits,
      sideways: document.documentElement.scrollWidth - innerWidth,
    };
  });
  check(`${tag}: the time machine has no box, shadow, border or round corners`, desk.framed === 'rgba(0, 0, 0, 0) | none | 0px | 0px', desk.framed);
  check(`${tag}: John 2026-12-23, it replaced two small toys, so its art is one bigger piece, ${w >= 1000 ? 88 : 56}px`, desk.art === (w >= 1000 ? 88 : 56), `${desk.art}`);
  check(`${tag}: the time machine and every folder is at least 44px to tap`, desk.taps.every(([x, y]) => x >= 44 && y >= 44), JSON.stringify(desk.taps));
  check(`${tag}: the five photo files sit together on the hero desk`, desk.folders === (w >= 1280 ? 5 : 0), `${desk.folders} folders`);
  check(`${tag}: nothing on the desk overlaps text, buttons, Belfy, the nav or each other, and nothing leaves the screen`, desk.hits.length === 0, desk.hits.join(' ; '));
  check(`${tag}: no sideways scroll`, desk.sideways <= 0, `${desk.sideways}px`);
  await sheetCheck(page, tag);
  {
    const [x, y] = await centre(page, '.px-seal');
    await page.evaluate(() => { window.hopped = false; document.querySelector('.px-seal').addEventListener('animationstart', (e) => { if (e.animationName === 'hop') window.hopped = true; }); });
    await page.mouse.click(x, y);
    check(`${tag}: tapping the little seal makes it hop`, await page.waitForFunction(() => window.hopped, null, { timeout: 3000 }).then(() => true, () => false));
  }
  for (const [name, move] of [['floppy', 'hop'], ['mine', 'hop'], ['bin', 'wobble'], ['pc', 'hop']]) {
    const q = `.tile-stickers .toy-${name}`;
    const label = await page.evaluate((q) => { const e = document.querySelector(q); e.setAttribute('data-probe', ''); window.did = false; addEventListener('animationstart', (a) => { if (a.target.closest('[data-probe]') && a.animationName === window.move) window.did = true; }, { capture: true }); return e.getAttribute('aria-label'); }, q);
    await page.evaluate((m) => { window.move = m; }, move);
    const [x, y] = await centre(page, '[data-probe]');
    await page.mouse.click(x, y);
    const did = await page.waitForFunction(() => window.did, null, { timeout: 3000 }).then(() => true, () => false);
    check(`${tag}: tapping the ${name} toy does its ${move} and it has a label`, did && Boolean(label), `${did} ${label}`);
    await page.waitForFunction(() => !document.querySelector('[data-probe]').matches('.wobble, .hop'), null, { timeout: 3000 });
    for (const key of ['Enter', 'Space']) {
      await page.evaluate(() => { window.did = false; document.querySelector('[data-probe]').focus(); });
      await page.keyboard.press(key);
      const keyed = await page.waitForFunction(() => window.did, null, { timeout: 3000 }).then(() => true, () => false);
      check(`${tag}: the ${name} toy is a focusable button and ${key} does its ${move}`, keyed);
      await page.waitForFunction(() => !document.querySelector('[data-probe]').matches('.wobble, .hop'), null, { timeout: 3000 });
    }
    await page.evaluate(() => document.querySelector('[data-probe]').removeAttribute('data-probe'));
  }
  for (const [name, title, alt, home] of w >= 1280 ? [['sandworm', 'sandworm.jpg', 'a selfie with a big plush sandworm', '.hero'], ['nap', 'nap time.jpg', 'my teammate napping', '.hero'], ['mirror', 'mirror check.jpg', "john's mirror selfie with two seal stickers", '.hero'], ['meetup', 'mj.jpg', 'mj taking a mirror selfie', '.hero'], ['build', 'where we build.jpg', 'our desk at night, with a white computer, a keyboard and a mic', '.hero']] : []) {
    const q = `${home} button.toy-${name}`;
    const here = await page.evaluate((q) => Boolean(document.querySelector(q)), q);
    check(`${tag}: the ${name} folder is a button in ${home}`, here);
    if (!here) continue;
    const label = await page.evaluate((q) => document.querySelector(q).getAttribute('aria-label'), q);
    check(`${tag}: the ${name} folder says what it opens`, label === `${title}, tap to open`, label);
    const open = () => page.evaluate(() => [...document.querySelectorAll('dialog:modal')].map((d) => d.querySelector('.window-name')?.textContent));
    const closed = () => page.waitForFunction(() => !document.querySelector('dialog:modal'));
    const focused = (q) => page.evaluate((q) => document.activeElement === document.querySelector(q), q);
    const [x, y] = await centre(page, q);
    await page.mouse.click(x, y);
    await page.waitForFunction(() => document.querySelector('dialog:modal'));
    check(`${tag}: tapping the ${name} folder opens one window titled ${title}`, (await open()).join() === title, (await open()).join());
    const win = await page.evaluate((alt) => {
      const d = document.querySelector('dialog:modal');
      const img = d.querySelector('img');
      const r = d.getBoundingClientRect();
      return { alt: img.getAttribute('alt'), sized: Boolean(img.getAttribute('width') && img.getAttribute('height')), lazy: img.loading === 'lazy' && img.decoding === 'async', shown: img.complete && img.naturalWidth > 0, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, close: (() => { const b = d.querySelector('button.bevel'); const r = b.getBoundingClientRect(); const [cx, cy] = [r.left + r.width / 2, r.top + r.height / 2]; const reach = (dx, dy) => { let n = 0; while (n < 60 && document.elementFromPoint(cx + dx * (n + 0.5), cy + dy * (n + 0.5)) === b) n++; return n; }; return { width: reach(-1, 0) + reach(1, 0), height: reach(0, -1) + reach(0, 1) }; })(), sideways: document.documentElement.scrollWidth - innerWidth };
    }, alt);
    check(`${tag}: the ${name} window shows its photo, sized and lazy, with alt "${alt}"`, win.alt === alt && win.sized && win.lazy, JSON.stringify(win));
    await page.waitForFunction(() => document.querySelector('dialog:modal img').complete && document.querySelector('dialog:modal img').naturalWidth > 0);
    check(`${tag}: the ${name} window sits inside the screen with no sideways scroll`, win.inside && win.sideways <= 0, JSON.stringify(win));
    check(`${tag}: John 2026-12-27, the close button is as small as the others on the bar, but a tap up to 44px across still shuts the ${name} window`, win.close.width >= 44 && win.close.height >= 44, JSON.stringify(win.close));
    await page.keyboard.press('Escape');
    await closed();
    check(`${tag}: Escape closes the ${name} window and the folder has focus again`, await focused(q));
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('dialog:modal'));
    check(`${tag}: Enter on the ${name} folder opens it`, (await open()).join() === title);
    await page.locator('dialog:modal button.bevel').click();
    await closed();
    check(`${tag}: the close button shuts the ${name} window and the folder has focus again`, await focused(q));
    await page.keyboard.press('Space');
    await page.waitForFunction(() => document.querySelector('dialog:modal'));
    check(`${tag}: Space on the ${name} folder opens it`, (await open()).join() === title);
    await page.keyboard.press('Escape');
    await closed();
  }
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
  await context.close();
}

for (const [w, h] of [[1440, 900], [375, 812]]) {
  for (let i = 0; i < 5; i++) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.addInitScript(() => { const slow = new CSSStyleSheet(); slow.replaceSync('.js-reveal .reveal.in::after{animation-duration:600s!important}'); document.adoptedStyleSheets = [slow]; });
    await page.goto(base);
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

for (const [w, h] of [[1024, 768], [1200, 800], [1279, 800]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  for (let i = 0; i < 5; i++) {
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
    check(`${w}x${h} no photo sticker takes a tap meant for pixel Belfy ${i}, at rest or while it tapes on`, rest === 0 && start === 0 && posed >= 3, JSON.stringify({ rest, start, posed }));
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
  await click(page, '.tile-cheer .belfy-px');
  await page.evaluate(() => document.activeElement.blur());
  await settled(page);
  const seen = await page.evaluate(() => { const el = document.querySelector('.tile-cheer'); const style = getComputedStyle(el, '::after'); return { wipes: window.wipes.filter((c) => c.includes('tile-cheer')).length, name: style.animationName, timing: style.animationTimingFunction, opacity: getComputedStyle(el).opacity }; });
  check(`${w} a section waits unseen, then zooms open once in steps, and scrolling away and back or clicking in it and then away never wipes it again`, before === '0' && seen.wipes === 1 && seen.name === 'wipe' && /^steps\(1/.test(seen.timing) && seen.opacity === '1', JSON.stringify([before, seen]));
  await centre(page, '.foot');
  await click(page, '.tile-ask [href="#email"]');
  await page.waitForFunction(() => document.activeElement.id === 'email');
  await scrolled(page);
  const field = await page.evaluate(() => { const r = document.querySelector('#email').getBoundingClientRect(); return [r.top >= 0, r.bottom <= innerHeight]; });
  check(`${w} the join in the ask window, at the bottom of the page, lands in the one email box and shows it`, field.every(Boolean), JSON.stringify(field));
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
  await page.waitForFunction(() => document.querySelectorAll('.stick.rive-on').length >= (innerWidth < 1024 ? 0 : 3) && document.querySelector('.time-machine').matches('.rive-on') && [...document.images].filter((i) => i.loading !== 'lazy').every((i) => i.complete && i.naturalWidth > 0), null, { timeout: 30000 });
  await page.waitForFunction(() => !document.querySelector('.speaker').hidden);
  await click(page, '.speaker');
  await click(page, '.speaker');
  await centre(page, '.gif');
  await page.waitForFunction(() => { const v = document.querySelector('.gif video'); return v && !v.paused && v.currentTime > 0.2; }, null, { timeout: 15000 });
  await click(page, '.belfy-px');
  await settled(page);
  const seen = await page.evaluate(() => window.violations);
  check(`${tag} blocks nothing while the drawings, Rive, the GIFs and the sound all run`, seen.length === 0 && blocked.length === 0, JSON.stringify([seen, blocked]));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  let reply = { status: 200, body: '{"message":"saved"}' };
  await page.route('**/api/**', (route) => route.fulfill({ status: reply.status, contentType: 'application/json', body: reply.body }));
  await page.goto(`${base}?joined=1`);
  await page.waitForFunction(() => document.fonts.status === 'loaded');
  await settled(page);
  const shown = () => page.evaluate(() => {
    const text = document.querySelector('.capsule-line').textContent;
    const day = new Date(localStorage.getItem('heybelfy-joined'));
    const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
    return { text, saved: `${day.getDate()} ${months[day.getMonth()]} ${day.getFullYear()}`, pressed: document.querySelector('.time-machine').getAttribute('aria-pressed'), slot: document.querySelector('#note-hero').dataset.state };
  });
  for (const [mode, state, answer] of [['join', 'ok', { status: 200, body: '{"message":"saved"}' }], ['error', 'error', { status: 500, body: '{"error":"nope"}' }]]) {
    const tag = `${w}x${h} after a fake ${mode}`;
    reply = answer;
    await scrolled(page, 0);
    await page.locator('#email').fill('capsule@example.com');
    await page.locator('#email').press('Enter');
    await page.waitForFunction((state) => document.querySelector('#note-hero').dataset.state === state, state);
    await click(page, '.time-machine');
    await page.waitForFunction(() => document.querySelector('.time-machine').getAttribute('aria-pressed') === 'true');
    const open = await shown();
    check(`${tag} the time machine tells the day and time you joined`, open.text.startsWith(`You joined on ${open.saved} at `) && /at \d{1,2}:\d\d (AM|PM)$/.test(open.text), JSON.stringify(open));
    check(`${tag} HB-337: the time machine is pressed and the ${state} message keeps its own slot`, open.pressed === 'true' && open.slot === state, JSON.stringify(open));
    await click(page, '.time-machine');
    await page.waitForFunction(() => document.querySelector('.time-machine').getAttribute('aria-pressed') === 'false');
    const closed = await shown();
    check(`${tag} a second tap clears the line`, closed.pressed === 'false' && closed.text === '' && closed.slot === state, JSON.stringify(closed));
  }
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const fonts = await page.evaluate(() => {
    const own = [...document.querySelectorAll('body *')].filter((e) => e.getClientRects().length && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()));
    return { count: own.length, off: own.filter((e) => getComputedStyle(e).fontFamily !== 'W95FA, "W95FA stand-in", "MS Sans Serif", "Microsoft Sans Serif", Arial, Helvetica, sans-serif').map((e) => `${e.tagName}.${e.className}: ${getComputedStyle(e).fontFamily}`), loaded: [...document.fonts].some((f) => f.family === 'W95FA' && f.status === 'loaded'), files: [...new Set(performance.getEntriesByType('resource').map((r) => r.name.split('/').pop()).filter((n) => /\.(woff2?|ttf|otf)$/.test(n)))] };
  });
  check('1440x900 John 2026-12-27, "make sure the font is exactly the Windows 98 version": every word on the page asks for W95FA first and that is the one font file loaded', fonts.count > 60 && fonts.off.length === 0 && fonts.loaded && fonts.files.join() === 'w95fa.woff', JSON.stringify(fonts));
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
        pause() { window.song.calls.push('pause'); window.song.paused = true; say('playback_update', { isPaused: true }); },
        togglePlay() { window.song.calls.push('togglePlay'); window.song.paused = !window.song.paused; say('playback_update', { isPaused: window.song.paused }); },
      });
      say('ready');
    } });
  ` }));
  await page.goto(base);
  await openNotes(page);
  await settled(page);
  const tag = `${w} the profile song`;
  check(`${tag}: nothing from Spotify is asked for before the tap`, asked.length === 0 && (await page.locator('iframe').count()) === 0, JSON.stringify(asked));
  const pill = await page.locator('#letter-john .song').evaluate((el) => { el.scrollIntoView({ block: 'center', behavior: 'instant' }); return { pressed: el.getAttribute('aria-pressed'), bar: document.querySelector('#letter-john .song-bar')?.hidden }; });
  check(`${tag}: the pill starts unpressed with the bar hidden`, pill.pressed === 'false' && pill.bar === true, JSON.stringify(pill));
  const NOTE = 'This plays from Spotify, which may set its own cookies. Tap again to play.';
  const tall = await page.evaluate(() => document.documentElement.scrollHeight);
  check(`${tag}: before the tap the note is an empty status in the accessibility tree and no spoken note is there yet`, (await page.getByRole('status').filter({ hasText: 'plays from Spotify' }).count()) === 0 && (await page.locator('#letter-john .song-note').evaluate((el) => el.textContent === '' && el.getAttribute('role') === 'status')));
  await click(page, '#letter-john .song');
  const spoken = await page.getByRole('status').filter({ hasText: NOTE }).count();
  check(`${tag}: after the first tap the Spotify note is a status in the accessibility tree, so a screen reader hears it`, spoken === 1, String(spoken));
  const grew = (await page.evaluate(() => document.documentElement.scrollHeight)) - tall;
  check(`${tag}: the note fills space kept for it, so the page does not grow or shift under the finger`, grew === 0, String(grew));
  const ask = await page.evaluate(() => ({ note: document.querySelector('#letter-john .song-note')?.textContent, shown: !!document.querySelector('#letter-john .song-note') && !document.querySelector('#letter-john .song-note').hidden && document.querySelector('#letter-john .song-note').getBoundingClientRect().height > 0, busy: document.querySelector('#letter-john .song').getAttribute('aria-busy'), sideways: document.documentElement.scrollWidth > innerWidth }));
  check(`${tag}: the first tap only asks, with the Spotify note showing and no Spotify request made`, ask.note === 'This plays from Spotify, which may set its own cookies. Tap again to play.' && ask.shown && ask.busy === null && !ask.sideways && asked.length === 0 && (await page.locator('iframe').count()) === 0, JSON.stringify({ ask, asked }));
  await click(page, '#tab-mj');
  await click(page, '#letter-mj .song');
  const mj = await page.evaluate(() => ({ note: document.querySelector('#letter-mj .song-note').textContent, busy: document.querySelector('#letter-mj .song').getAttribute('aria-busy') }));
  check(`${tag}: mj's song asks on its own first tap too, still with no Spotify request`, mj.note === NOTE && mj.busy === null && asked.length === 0, JSON.stringify({ mj, asked }));
  await click(page, '#tab-john');
  await click(page, '#letter-john .song');
  const first = await page.waitForFunction(() => window.song?.calls.length === 1, null, { timeout: 5000 }).then(() => true, () => false);
  check(`${tag}: the second tap loads the player and plays`, first && (await page.evaluate(() => window.song.calls.join())) === 'play');
  const on = await page.evaluate(() => document.querySelector('#letter-john .song').getAttribute('aria-pressed'));
  check(`${tag}: the pill says it is playing`, on === 'true', on);
  const fit = await page.evaluate(() => {
    const r = (s) => document.querySelector(s).getBoundingClientRect();
    const bar = r('#letter-john .song-bar');
    const frame = document.querySelector('#letter-john .song-bar iframe').getBoundingClientRect();
    const others = ['#letter-john .song', '.founder'].map((s) => ({ s, ...r(s).toJSON() }));
    const row = r('.byline');
    const hit = others.filter((o) => bar.left < o.right && bar.right > o.left && bar.top < o.bottom && bar.bottom > o.top).map((o) => o.s);
    return { hit, under: bar.top >= r('#letter-john .song').bottom, height: Math.round(frame.height), inside: frame.left >= row.left - 1 && frame.right <= row.right + 1, wide: Math.round(frame.width), edge: frame.right <= innerWidth, sideways: document.documentElement.scrollWidth > innerWidth, shown: getComputedStyle(document.querySelector('#letter-john .song-bar')).visibility === 'visible' && frame.height > 0 };
  });
  check(`${tag}: the bar sits under the pill, 80 tall, inside the byline, touching nothing, no sideways scroll`, fit.hit.length === 0 && fit.under && fit.height === 80 && fit.inside && fit.edge && !fit.sideways && fit.shown, JSON.stringify(fit));
  await click(page, '#letter-john .song');
  await page.waitForFunction(() => window.song.calls.length === 2, null, { timeout: 5000 }).catch(() => {});
  const off = await page.evaluate(() => ({ calls: window.song.calls.join(), pressed: document.querySelector('#letter-john .song').getAttribute('aria-pressed'), hidden: document.querySelector('#letter-john .song-bar').hidden }));
  check(`${tag}: a third tap toggles, the pill lets go, the bar stays`, off.calls === 'play,togglePlay' && off.pressed === 'false' && !off.hidden, JSON.stringify(off));
  if (w >= 1280) {
    await click(page, '#letter-john .song');
    await page.click('[aria-label="close notes"]');
    await page.waitForFunction(() => window.song.paused, null, { timeout: 3000 }).catch(() => {});
    const shut = await page.evaluate(() => ({ paused: window.song.paused, pressed: document.querySelector('#letter-john .song').getAttribute('aria-pressed') }));
    check(`${tag}: closing the notes stops the song, since its buttons are gone too`, shut.paused && shut.pressed === 'false', JSON.stringify(shut));
  }
  check(`${tag}: only the api script and the script it pulls from Spotify's cdn were asked for, and nothing was blocked`, asked.join() === 'https://open.spotify.com/embed/iframe-api/v1,https://embed-cdn.spotifycdn.com/iframe_api.js' && (await page.evaluate(() => window.violations.length)) === 0 && bad.length === 0, JSON.stringify([asked, bad]));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.abort());
  await page.goto(base);
  await openNotes(page);
  await settled(page);
  const failed = page.waitForEvent('requestfailed', (r) => r.url().includes('iframe-api'));
  await click(page, '#letter-john .song');
  await click(page, '#letter-john .song');
  await failed;
  await page.waitForFunction(() => !document.querySelector('#letter-john .song').hasAttribute('aria-busy'));
  check('1440 a failed song script opens nothing by itself', context.pages().length === 1);
  check('1440 a failed song script says so and asks for another tap', (await page.locator('#letter-john .song-note').first().textContent()) === "Spotify didn't load. Tap to try again.");
  const retried = page.waitForEvent('request', (r) => r.url().includes('iframe-api'));
  await click(page, '#letter-john .song');
  await retried;
  check('1440 the next tap tries Spotify again on the page and never opens a tab', context.pages().length === 1);
  check('1440 the song bar stays hidden when the script cannot load', await page.evaluate(() => document.querySelector('#letter-john .song-bar').hidden));
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await page.route('https://open.spotify.com/embed/iframe-api/v1', (route) => route.fulfill({ status: 200, contentType: 'text/javascript', body: 'window.song = 1;' }));
  await page.goto(base);
  await openNotes(page);
  await settled(page);
  const loaded = page.waitForEvent('requestfinished', (r) => r.url().includes('iframe-api'));
  await click(page, '#letter-john .song');
  await click(page, '#letter-john .song');
  await loaded;
  check('1440 a song script that never says ready opens nothing by itself', context.pages().length === 1);
  await click(page, '#letter-john .song');
  check('1440 a tap while the song is still loading never opens a tab and keeps the pill busy', context.pages().length === 1 && (await page.locator('#letter-john .song').first().getAttribute('aria-busy')) === 'true');
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600 });
  const page = await context.newPage();
  const tag = `${w}x${h} the bubble`;
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  const cap = w < 600 ? 28 : 40;
  const read = () => page.evaluate(() => { const b = document.querySelector('.win-logo'); for (const a of b.getAnimations()) if (a.animationName === 'bob') a.currentTime = 0; const s = getComputedStyle(b); const r = b.getBoundingClientRect(); return { px: parseFloat(b.style.getPropertyValue('--px')), py: parseFloat(b.style.getPropertyValue('--py')), origin: parseFloat(s.transformOrigin), width: b.offsetWidth, shift: [r.left + r.width / 2, r.top + r.height / 2] }; });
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
  await page.waitForFunction(() => { const b = document.querySelector('.win-logo'); return b.getAnimations().every((a) => a.playState === 'finished' || a.animationName === 'bob'); });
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
    return { next: row.nextElementSibling?.id, buttons: [h('.join-row .drawn'), h('.join-row .see-how')] };
  });
  check('390 the form message is the next thing after the email row', g.next === 'note-hero', String(g.next));
  check('390 the join buttons are 44px tall or more', g.buttons.every((v) => v >= 44), g.buttons.join());
  const before = await page.evaluate(() => scrollY);
  await page.locator('.hero button[type=submit]').click();
  await page.waitForFunction(() => document.getElementById('note-hero').textContent.length > 0);
  const jump = await page.evaluate((b) => ({ moved: Math.abs(scrollY - b), gap: document.getElementById('note-hero').getBoundingClientRect().top - document.querySelector('.join-row').getBoundingClientRect().bottom + document.getElementById('note-hero').getBoundingClientRect().height, under: document.getElementById('note-hero').getBoundingClientRect().top - document.querySelector('.join-row .drawn').getBoundingClientRect().bottom }), before);
  const empty = await page.locator('#note-hero').textContent();
  check('390 join with an empty email box gives a kind hint, not a typo warning', empty === 'pop your email in the box, then tap join.', empty);
  check('390 the form message shows under the join button, where the link was, and the page does not jump', jump.moved <= 1 && Math.abs(jump.gap) <= 8 && jump.under >= 0, JSON.stringify(jump));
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
  await click(page, '#letter-john .song');
  await click(page, '#letter-john .song');
  const busy = await page.evaluate(() => ({ busy: document.querySelector('#letter-john .song').getAttribute('aria-busy'), text: getComputedStyle(document.querySelector('#letter-john .song'), '::after').content }));
  check('390 after the second tap the pill is busy for a screen reader with no words painted over it', busy.busy === 'true' && ['none', 'normal', '""'].includes(busy.text), JSON.stringify(busy));
  await click(page, '#letter-john .song');
  check('390 a tap while the song still loads never opens a tab', context.pages().length === 1);
  await context.close();
}

{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.route('https://open.spotify.com/**', (route) => route.abort());
  await page.goto(base);
  await settled(page);
  await page.locator('.toy-sandworm').evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await page.locator('.toy-sandworm').click();
  await page.waitForFunction(() => document.getElementById('photo-sandworm').open);
  await page.mouse.click(4, 4);
  const closed = await page.waitForFunction(() => !document.getElementById('photo-sandworm').open, null, { timeout: 3000 }).then(() => true, () => false);
  check('1440 a tap on the dark backdrop closes the photo', closed);
  check('1440 focus returns to the folder after the backdrop tap', await page.evaluate(() => document.activeElement.classList.contains('toy-sandworm')));
  await page.locator('.toy-sandworm').click();
  await page.waitForFunction(() => document.getElementById('photo-sandworm').open);
  const mid = await page.locator('#photo-sandworm').boundingBox();
  await page.mouse.click(mid.x + mid.width / 2, mid.y + mid.height / 2);
  check('1440 a tap inside the photo window keeps it open', await page.evaluate(() => document.getElementById('photo-sandworm').open));
  check('1440 the photo backdrop has a soft tint', await page.evaluate(() => getComputedStyle(document.getElementById('photo-sandworm'), '::backdrop').backgroundColor !== 'rgba(0, 0, 0, 0)'));
  await context.close();
}

for (const [w, h, touch] of [[1440, 900, false], [1920, 1080, false], [390, 844, true], [375, 667, true]]) {
  const tag = `${w}x${h} desk pieces`;
  const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: touch, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.route('**/api/**', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await page.goto(base);
  await settled(page);
  await page.waitForFunction(() => document.querySelector('img.px-seal').naturalWidth > 0, null, { timeout: 30000 });
  const pieces = ['.hero .toy:visible', '.time-machine:visible', '.px-seal:visible'];
  const handles = [];
  for (const q of pieces) for (let n = 0; n < (await page.locator(q).count()); n++) handles.push(page.locator(q).nth(n));
  check(`${tag} the page has its pieces to move: ${touch ? '' : 'five photo files, '}the time machine and one seal`, handles.length === (touch ? 2 : 7), `${handles.length}`);
  const home = async (piece) => { const [x, y, width, height] = await piece.evaluate((e) => { const r = e.closest('.hero, .tile-body').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }); return { x, y, width, height }; };
  const inside = async (piece) => {
    await settled(page);
    const b = await piece.boundingBox();
    const hb = await home(piece);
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
  const firedIn = (e) => !!document.querySelector('dialog:modal') || e.trace.some((t) => t.pressed !== e.base.pressed || t.cls.some((c) => /^(hop|wobble)$/.test(c) && !e.base.cls.includes(c)));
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
    if (await page.locator('dialog:modal').count()) await page.keyboard.press('Escape');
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
    check(`${tag} #${n} ${name}: after the drag it is still inside its window`, await inside(piece));
    check(`${tag} #${n} ${name}: a real drag never fires its tap action`, !(await piece.evaluate(firedIn)));
    for (const [dx, dy] of [[-3000, -3000], [3000, 3000], [-3000, 3000], [3000, -3000]]) {
      const at = await centreOf(piece);
      await drag(page, at, [Math.max(-2000, Math.min(4000, at[0] + dx)), at[1] + dy], touch);
      await frames(page, 2);
      if (!(await inside(piece))) break;
    }
    check(`${tag} #${n} ${name}: dragged far past every edge it is clamped inside its window`, await inside(piece), JSON.stringify([await piece.boundingBox(), await home(piece)]));
  }

  if (touch) {
    await page.reload();
    await settled(page);
    for (const [n, piece] of handles.entries()) {
      const start = await centreOf(piece);
      const at = await piece.boundingBox();
      const from = await page.evaluate(() => scrollY);
      const cdp = await context.newCDPSession(page);
      const send = (type, p) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p ? [{ x: p[0], y: p[1] }] : [] });
      await send('touchStart', start);
      for (let i = 1; i <= 10; i++) await send('touchMove', [start[0], start[1] - i * 12]);
      await send('touchEnd');
      await scrolled(page);
      const now = await piece.boundingBox();
      const top = await page.evaluate(() => scrollY);
      check(`${tag} #${n}: an upward swipe that starts on it scrolls the page`, top - from > 40, `scrollY ${from} to ${top}`);
      check(`${tag} #${n}: and that swipe does not drag it along`, Math.abs(now.x - at.x) <= 2, `${at.x} to ${now.x}`);
      await cdp.detach();
    }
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

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference', hasTouch: w < 600 });
  const page = await context.newPage();
  const seen = [];
  page.on('request', (req) => seen.push(req.url()));
  await page.addInitScript(() => { window.violations = []; addEventListener('securitypolicyviolation', (e) => window.violations.push(`${e.violatedDirective} ${e.blockedURI}`)); });
  for (const [file, title, must] of [['privacy.html', 'Privacy', ['We never sell', 'heybelfy-joined', 'heybelfy-sound', 'heybelfy-mode', 'Cloudflare', 'Spotify', 'inbox hosted by Google']], ['terms.html', 'Terms', ['13 or older', 'Georgia', 'as is']]]) {
    const tag = `${w}x${h} ${file}`;
    seen.length = 0;
    await page.goto(`${base}${file}`);
    await page.waitForFunction(() => document.fonts.status === 'loaded');
    const g = await page.evaluate(() => {
      const box = (s) => document.querySelector(s).getBoundingClientRect();
      const back = [...document.querySelectorAll('main a.bevel, .taskbar a.start')].map((e) => [Math.round(e.getBoundingClientRect().height), !e.closest('.taskbar') ? 40 : innerWidth >= 1280 ? 24 : 44]);
      return { h1: document.querySelector('h1').textContent, text: document.body.innerText, sideways: document.documentElement.scrollWidth > innerWidth, back, last: box('main').bottom, bar: box('.taskbar').top, ink: getComputedStyle(document.querySelector('.window-body p')).color, crt: !!document.querySelector('.crt'), violations: window.violations };
    });
    check(`${tag} shows its heading and the facts it promises`, g.h1.toLowerCase().includes(title.toLowerCase()) && must.every((m) => g.text.includes(m)), g.h1);
    check(`${tag} has no sideways scroll, the way home is 40px or taller, and on the laptop bar at least 24px`, !g.sideways && g.back.length >= 2 && g.back.every(([tall, least]) => tall >= least), JSON.stringify(g));
    check(`${tag} asked only our own files and nothing was blocked`, seen.every((u) => u.startsWith(base) || /^(?:blob|data):/.test(u)) && g.violations.length === 0, JSON.stringify(seen.filter((u) => !u.startsWith(base) && !/^(?:blob|data):/.test(u)).concat(g.violations)));
    await page.locator('main a.bevel').click();
    await page.waitForURL(base);
    check(`${tag} back home works`, (await page.locator('h1').textContent()).includes('floating robot seal'));
  }
  await page.goto(base);
  await settled(page);
  const line = await page.evaluate(() => {
    const p = document.querySelector('.hero .privacy');
    const b = p.getBoundingClientRect();
    return { text: p.textContent, links: [...p.querySelectorAll('a')].map((a) => a.getAttribute('href')), above: document.querySelector('.taskbar').getBoundingClientRect().top - b.bottom, sideways: document.documentElement.scrollWidth > innerWidth, inputs: document.querySelectorAll('.hero form input:not([tabindex="-1"])').length, submits: document.querySelectorAll('.hero form button[type=submit]').length };
  });
  check(`${w}x${h} the age line sits under the join form with both links, above the taskbar`, line.text.includes("by joining, you're 13+ and agree to our terms and privacy.") && line.links.includes('terms.html') && line.links.includes('privacy.html') && line.above >= 8 && !line.sideways && line.inputs === 1 && line.submits === 1, JSON.stringify(line));
  await page.locator('.foot a[href="privacy.html"]').evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  const tap = await page.evaluate(() => ['privacy.html', 'terms.html'].map((f) => Math.round(document.querySelector(`.foot a[href="${f}"]`).getBoundingClientRect().height)));
  check(`${w}x${h} the footer links to privacy and terms are 44px or taller`, tap.every((x) => x >= 44), tap.join());
  await page.locator('.foot a[href="terms.html"]').click();
  await page.waitForURL(/terms\.html$/);
  check(`${w}x${h} the footer terms link opens the terms page`, (await page.locator('h1').textContent()).toLowerCase().includes('terms'));
  await context.close();
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const context = await browser.newContext({ viewport: { width: w, height: h } });
  const page = await context.newPage();
  await page.goto(base);
  await openNotes(page);
  await settled(page);
  const tall = () => page.evaluate(() => [document.documentElement.scrollHeight, Math.round(document.querySelector('.win-founder').getBoundingClientRect().height)]);
  const before = await tall();
  await click(page, '#tab-mj');
  const mj = await tall();
  await click(page, '#tab-ritojit');
  const ritojit = await tall();
  await click(page, '#tab-john');
  const back = await tall();
  check(`${w} HB-356 switching notes keeps the page and the notes window the same height`, [mj, ritojit, back].every((size) => size.join() === before.join()), JSON.stringify({ before, mj, ritojit, back }));
  await context.close();
}

await modes({ browser, base, check, settled });
await tidyDesk({ browser, base, check, scrolled, settled });
await calmDesk({ browser, base, check, settled });
await sameEverywhere({ browser, base, check, settled });
const safari = await webkit.launch();
await sameEverywhere({ browser: safari, base, check, settled, engine: 'Safari engine ' });
await safari.close();
await story({ browser, base, check });
await updateGallery({ browser, base, check, settled });
await everyReader({ browser, base, check });
await movedPhotos({ browser, base, check });
await notesManners({ browser, base, check });
await properties({ browser, base, check });

await browser.close();
server.close();
if (failures.length) {
  console.error(`\n${failures.length} flow check(s) failed:\n- ${failures.join('\n- ')}`);
  process.exit(1);
}
console.log('\nall flows pass');
