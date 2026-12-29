const LAPTOPS = [[1280, 720], [1366, 768], [1440, 900], [1536, 864], [1920, 1080]];

const look = (page) => page.evaluate(() => {
  const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const box = (el) => { const r = el.getBoundingClientRect(); return { l: r.left + scrollX, r: r.right + scrollX, t: r.top + scrollY, b: r.bottom + scrollY }; };
  const name = (el) => (el.getAttribute('aria-label') || el.className.baseVal || el.className).toString().replace(/:.*/, '').slice(0, 40);
  const list = (q) => [...document.querySelectorAll(q)].filter(shown).map((el) => ({ name: name(el), ...box(el), x: (box(el).l + box(el).r) / 2 }));
  const bar = document.querySelector('.taskbar').getBoundingClientRect();
  return { windows: list('.welcome, .tile, .win-founder'), nav: list('.nav .wordmark, .mode-switch'), icons: list('.desk-icon, .desk-icons .toy-folder'), photos: list('.stick, .cat'), stamps: list('.sheet > *'), mid: document.documentElement.clientWidth / 2, bar: { t: bar.top, h: bar.height } };
});

const reveal = async (page, scrolled, settled) => {
  for (const tile of await page.locator('.reveal:visible').all()) {
    await tile.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await scrolled(page);
    await page.waitForFunction((el) => el.classList.contains('in'), await tile.elementHandle());
  }
  await scrolled(page, 0);
  await settled(page);
};

const hit = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;

export const tidyDesk = async ({ browser, base, check, scrolled, settled }) => {
  for (const [w, h] of LAPTOPS) {
    const tag = `${w}x${h} tidy desk:`;
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    await settled(page);
    const first = await page.evaluate(() => {
      const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
      return ['.welcome', '#problem', '#fix'].map((q) => Math.round(bar - document.querySelector(q).getBoundingClientRect().bottom));
    });
    check(`${tag} John 2026-12-23, "know what Belfy is in the first 10 seconds": on the first screen the welcome window and the titles of the problem and the fix sit fully above the taskbar`, first.every((gap) => gap >= 0), first.join());
    await reveal(page, scrolled, settled);
    const d = await look(page);

    const left = d.windows.filter((b) => b.r <= d.mid);
    const right = d.windows.filter((b) => b.l >= d.mid);
    const wide = d.windows.filter((b) => b.l < d.mid && b.r > d.mid && !left.includes(b) && !right.includes(b));
    const edges = [Math.min(...d.windows.map((b) => b.l)), Math.max(...d.windows.map((b) => b.r))];
    const full = wide.filter((b) => Math.abs(b.l - edges[0]) <= 1 && Math.abs(b.r - edges[1]) <= 1);
    check(`${tag} welcome, so far, mornings and the ask, in that order, stretch across both columns`, full.length === 4 && ['welcome', 'tile-sofar', 'tile-alarm', 'tile-ask'].every((name, i) => full[i].name.includes(name)), full.map((b) => b.name).join(', '));
    const ends = [Math.max(...left.map((b) => b.b)), Math.max(...right.map((b) => b.b))].map(Math.round);
    check(`${tag} both window columns end within 120px of each other`, right.length >= 2 && Math.abs(ends[0] - ends[1]) <= 120, `left ${ends[0]} right ${ends[1]} (${right.map((b) => b.name).join(', ')})`);
    const lines = [edges[0], d.mid + 10];
    const loose = d.windows.filter((b) => !lines.some((x) => Math.abs(b.l - x) <= 1) && !d.windows.some((o) => Math.abs(b.l - o.r - 20) <= 1 && o.t < b.b && o.b > b.t));
    check(`${tag} every window starts on one of the two column lines, or one 20px gutter after the window beside it`, loose.length === 0, loose.map((b) => `${b.name} ${Math.round(b.l)}`).join(', '));
    const touching = d.windows.flatMap((a, i) => d.windows.slice(i + 1).filter((b) => hit(a, b)).map((b) => `${a.name} + ${b.name}`));
    check(`${tag} no window covers another window`, touching.length === 0, touching.join(', '));

    const box = d.windows.find((b) => /tile-stickers/.test(b.name));
    const rows = [0, 3, 6].map((n) => d.stamps.slice(n, n + 3));
    const even = rows.every((row, r) => row.length === 3 && row.every((s, c) => Math.abs(s.t - row[0].t) <= 1 && Math.abs(s.x - rows[0][c].x) <= 1 && s.l >= box.l && s.r <= box.r && (r === 0 || s.t >= rows[r - 1][c].b)));
    check(`${tag} John 2026-12-23, the stickers got their own window: they stand in three even rows of three inside it, like a sheet of stamps`, d.stamps.length === 9 && even, JSON.stringify(d.stamps.map((s) => [s.name, Math.round(s.x), Math.round(s.t)])));

    await page.locator('.taskbar .quick[href="#notes"]').click();
    await page.waitForFunction(() => document.querySelector('.win-founder').classList.contains('open'));
    await scrolled(page);
    await settled(page);
    const n = await look(page);
    check(`${tag} John 2026-12-27, no clutter: with the notes open there is no taped photo and no cat on the page`, n.photos.length === 0, n.photos.map((s) => s.name).join());
    await page.locator('.win-founder .bar-btn[aria-label="close notes"]').click();

    check(`${tag} the taskbar is a thin Win98 bar, 28 to 30px tall`, d.bar.h >= 28 && d.bar.h <= 30.5, `${d.bar.h}`);
    const bar = await page.evaluate(() => [...document.querySelectorAll('.taskbar a, .taskbar button')].filter((el) => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden').map((el) => { const r = el.getBoundingClientRect(); return { name: el.getAttribute('aria-label') || el.textContent.trim(), h: Math.round(r.height), w: Math.round(r.width), inside: r.top >= innerHeight - 31 && r.bottom <= innerHeight }; }));
    check(`${tag} every taskbar control is at least 24px tall and wide and sits inside the bar`, bar.length === 5 && bar.every((b) => b.h >= 24 && b.w >= 24 && b.inside), JSON.stringify(bar));
    check(`${tag} John 2026-12-27, "make the bottom bar exactly like this": start, then the globe, mail, notes and sound icons`, bar.map((b) => b.name).join(' | ') === 'Start | back to the top | email us | our notes | Sound effects', bar.map((b) => b.name).join(' | '));
    await page.locator('.start').click();
    await settled(page);
    const jobs = await page.evaluate(() => [...document.querySelectorAll('.start-menu .task')].filter((el) => el.getClientRects().length).map((el) => { const r = el.getBoundingClientRect(); const words = el.firstElementChild; return { name: el.textContent.trim(), h: Math.round(r.height), whole: words.scrollWidth <= words.clientWidth, inside: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= document.querySelector('.taskbar').getBoundingClientRect().top }; }));
    check(`${tag} John 2026-12-23, the pitch in order: the start menu has a task for each part of the pitch and the notes, whole and on screen`, jobs.map((j) => j.name).join(' | ') === "the problem | the fix | so far | who it's for | the ask | notes" && jobs.every((j) => j.h >= 24 && j.whole && j.inside), JSON.stringify(jobs));
    await page.keyboard.press('Escape');

    const xs = d.icons.map((i) => i.x);
    const tops = d.icons.map((i) => i.t);
    const gaps = tops.slice(1).map((t, i) => t - tops[i]);
    check(`${tag} the desk icons and photo files sit in one column, about 70px apart`, d.icons.length === 8 && Math.max(...xs) - Math.min(...xs) <= 1 && gaps.every((s) => s >= 64 && s <= 76), `${xs.map(Math.round)} / ${gaps.map(Math.round)}`);
    const label = await page.evaluate(() => [...document.querySelectorAll('.desk-icon span, .desk-icons .toy-folder span')].map((el) => { const s = getComputedStyle(el); return { bg: s.backgroundColor, shadow: s.textShadow, color: s.color, text: el.textContent }; }));
    check(`${tag} the icon labels are ink text on the light desk with no box behind them`, label.length === 8 && label.every((l) => l.bg === 'rgba(0, 0, 0, 0)' && l.shadow === 'none' && l.color === 'rgb(31, 35, 71)'), JSON.stringify(label));
    const art = await page.evaluate(() => [...document.querySelectorAll('.desk-icon img, .desk-icons .toy-folder img')].map((el) => Math.round(el.getBoundingClientRect().width)));
    check(`${tag} every desk icon picture is 32px`, art.length === 8 && art.every((a) => a === 32), art.join());
    await context.close();
  }

  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  for (const [file, dialog] of [['sandworm.jpg', '#photo-sandworm'], ['mj.jpg', '#photo-meetup']]) {
    await page.locator('.desk-icons .toy-folder', { hasText: file }).click();
    const open = await page.locator(dialog).evaluate((el) => el.open);
    check(`1440 tidy desk: the ${file} desk file still opens its photo window`, open);
    await page.keyboard.press('Escape');
  }
  await context.close();
};
