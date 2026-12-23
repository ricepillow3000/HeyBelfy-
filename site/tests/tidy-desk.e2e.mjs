const LAPTOPS = [[1280, 720], [1366, 768], [1440, 900], [1536, 864], [1920, 1080]];

const look = (page) => page.evaluate(() => {
  const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const box = (el) => { const r = el.getBoundingClientRect(); return { l: r.left + scrollX, r: r.right + scrollX, t: r.top + scrollY, b: r.bottom + scrollY }; };
  const name = (el) => (el.dataset.file || el.getAttribute('aria-label') || el.className.baseVal || el.className).toString().replace(/[:,].*/, '').slice(0, 30);
  const all = (q) => [...document.querySelectorAll(q)].filter(shown);
  const windows = all('.welcome, .tile, .win-founder').map((el) => ({ name: name(el), ...box(el) }));
  const lines = (el) => { const range = document.createRange(); range.selectNodeContents(el); return [...range.getClientRects()].map((r) => ({ name: `text ${el.className || el.tagName}`, l: r.left + scrollX, r: r.right + scrollX, t: r.top + scrollY, b: r.bottom + scrollY })); };
  const text = [...all('.meet > h2, .meet-sub, .cue').flatMap(lines), ...all('.cue .bevel, .nav .wordmark, .nav-join').map((el) => ({ name: name(el), ...box(el) }))];
  const icons = all('.desk-icon, .desk-icons .toy-folder').map((el) => ({ name: name(el), ...box(el), x: (box(el).l + box(el).r) / 2 }));
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const stickers = all('.gifs .gif, .stick, .cat, .meet .toy, .note .toy').map((el) => {
    const b = box(el);
    if (el.matches('.gif')) b.b += 1.6 * rem;
    const r = el.getBoundingClientRect();
    return { name: name(el), ...b, x: r.left + r.width / 2 + scrollX, top: r.top + (r.height - (el.offsetHeight ?? r.height)) / 2 + scrollY };
  });
  const bar = document.querySelector('.taskbar').getBoundingClientRect();
  return { windows, text, icons, stickers, mid: document.documentElement.clientWidth / 2, bar: { t: bar.top, h: bar.height } };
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
    if (w === 1440) {
      const first = await page.evaluate(() => {
        const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
        return [...document.querySelectorAll('.meet > h2, .meet-sub')].map((el) => { const r = el.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), bar: Math.round(bar) }; });
      });
      check(`${tag} John 2026-12-22: on the first screen the rooms heading and its line sit fully above the taskbar, not half under it`, first.every((r) => r.bottom <= r.bar), JSON.stringify(first));
    }
    for (const said of ['poke me, i have moods', 'yay, see you soon']) {
      const bubble = await page.evaluate((said) => {
        const hum = document.querySelector('.belfy-hum');
        if (getComputedStyle(hum).clipPath !== 'none') return null;
        const force = document.createElement('style');
        force.textContent = `.belfy-hum .hum::before{content:${JSON.stringify(said)}!important;animation:none!important}`;
        document.head.append(force);
        const b = hum.getBoundingClientRect();
        const lines = Math.round((hum.clientHeight - parseFloat(getComputedStyle(hum).paddingTop) * 2) / parseFloat(getComputedStyle(hum).lineHeight));
        const win = document.querySelector('.welcome').getBoundingClientRect();
        const under = [...document.querySelectorAll('.hero .mountain, .hero .nokia, .hero .px-seal, .hero .toy, .win-logo, .welcome h1, .welcome .lede, .welcome form')]
          .filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top; })
          .map((e) => (e.className.baseVal ?? e.className) || e.tagName);
        force.remove();
        return { lines, under, inside: b.left >= win.left && b.right <= win.right };
      }, said);
      if (bubble) check(`${tag} John 2026-12-22: Belfy's bubble fits "${said}" on one or two lines inside the welcome window and covers none of her toys or words`, bubble.lines <= 2 && !bubble.under.length && bubble.inside, JSON.stringify(bubble));
    }
    await reveal(page, scrolled, settled);
    const d = await look(page);

    const left = d.windows.filter((b) => (b.l + b.r) / 2 < d.mid);
    const right = d.windows.filter((b) => (b.l + b.r) / 2 >= d.mid);
    const ends = [Math.max(...left.map((b) => b.b)), Math.max(...right.map((b) => b.b))].map(Math.round);
    check(`${tag} both window columns end within 120px of each other`, right.length >= 2 && Math.abs(ends[0] - ends[1]) <= 120, `left ${ends[0]} right ${ends[1]} (${right.map((b) => b.name).join(', ')})`);
    const lines = [Math.min(...left.map((b) => b.l)), Math.min(...right.map((b) => b.l))];
    const loose = d.windows.filter((b) => !lines.some((x) => Math.abs(b.l - x) <= 1) && !d.windows.some((o) => Math.abs(b.l - o.r - 20) <= 1 && o.t < b.b && o.b > b.t));
    check(`${tag} every window starts on one of the two column lines, or one 20px gutter after the window beside it`, loose.length === 0, loose.map((b) => `${b.name} ${Math.round(b.l)}`).join(', '));
    const touching = d.windows.flatMap((a, i) => d.windows.slice(i + 1).filter((b) => hit(a, b)).map((b) => `${a.name} + ${b.name}`));
    check(`${tag} no window covers another window`, touching.length === 0, touching.join(', '));

    const solid = [...d.windows, ...d.text, ...d.icons];
    const crash = d.stickers.flatMap((s, i) => [...solid, ...d.stickers.slice(i + 1)].filter((o) => hit(s, o)).map((o) => `${s.name} + ${o.name}`));
    check(`${tag} no sticker, photo, cat or pixel toy covers a window, a heading, a line of text, a desk icon or another sticker`, crash.length === 0, crash.join(', '));
    const outside = d.stickers.filter((s) => s.l < 0 || s.r > w);
    check(`${tag} every sticker is fully on screen sideways`, outside.length === 0, outside.map((s) => s.name).join());

    const columns = [['left', d.stickers.filter((s) => s.x < d.mid)], ['right', d.stickers.filter((s) => s.x >= d.mid)]];
    for (const [side, list] of columns) {
      const xs = list.map((s) => s.x);
      check(`${tag} the ${side} stickers line up on one middle line, like snapped desktop icons`, list.length >= 4 && Math.max(...xs) - Math.min(...xs) <= 4, xs.map(Math.round).join());
    }
    const steps = columns.flatMap(([, list]) => { const tops = list.map((s) => s.top).sort((a, b) => a - b); return tops.slice(1).map((t, i) => t - tops[i]); });
    const row = Math.min(...steps);
    const start = Math.min(...d.stickers.map((s) => s.top));
    const off = d.stickers.filter((s) => { const n = (s.top - start) / row; return Math.abs(n - Math.round(n)) * row > 4; });
    check(`${tag} every sticker top snaps to one shared row grid on both sides, one even step apart (a hidden sticker may leave an empty cell)`, row >= 120 && off.length === 0, `step ${Math.round(row)}: ${off.map((s) => `${s.name} ${Math.round(s.top)}`).join(', ')}`);
    const sides = [d.stickers.filter((s) => s.x < d.mid), d.stickers.filter((s) => s.x >= d.mid)].map((l) => l.map((s) => s.top));
    const lowest = Math.max(...d.windows.map((b) => b.b));
    check(`${tag} the stickers spread down to the last windows, not bunched at the top`, sides.every((t) => Math.max(...t) >= lowest - 600), `${sides.map((t) => Math.round(Math.max(...t))).join()} vs ${Math.round(lowest)}`);

    check(`${tag} the taskbar is a thin Win98 bar, 28 to 30px tall`, d.bar.h >= 28 && d.bar.h <= 30.5, `${d.bar.h}`);
    const bar = await page.evaluate(() => [...document.querySelectorAll('.taskbar a, .taskbar button')].filter((el) => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden').map((el) => { const r = el.getBoundingClientRect(); return { name: el.getAttribute('aria-label') || el.textContent.trim(), h: Math.round(r.height), w: Math.round(r.width), inside: r.top >= innerHeight - 31 && r.bottom <= innerHeight }; }));
    check(`${tag} every taskbar control is at least 24px tall and wide and sits inside the bar`, bar.length >= 8 && bar.every((b) => b.h >= 24 && b.w >= 24 && b.inside), JSON.stringify(bar));
    check(`${tag} the taskbar keeps start, join, the quick launch icons and a task per window`, ['start', 'show desktop', 'my room', "john's note", 'join', 'bedroom', 'notes'].every((n) => bar.some((b) => b.name === n || b.name.startsWith(n))), bar.map((b) => b.name).join(' | '));

    const xs = d.icons.map((i) => i.x);
    const tops = d.icons.map((i) => i.t);
    const gaps = tops.slice(1).map((t, i) => t - tops[i]);
    check(`${tag} the desk icons and photo files sit in one column, about 70px apart`, d.icons.length === 7 && Math.max(...xs) - Math.min(...xs) <= 1 && gaps.every((s) => s >= 64 && s <= 76), `${xs.map(Math.round)} / ${gaps.map(Math.round)}`);
    const label = await page.evaluate(() => [...document.querySelectorAll('.desk-icon span, .desk-icons .toy-folder span')].map((el) => { const s = getComputedStyle(el); return { bg: s.backgroundColor, shadow: s.textShadow, color: s.color, text: el.textContent }; }));
    check(`${tag} the icon labels are light text with a navy edge and no box behind them`, label.length === 7 && label.every((l) => l.bg === 'rgba(0, 0, 0, 0)' && l.shadow !== 'none' && l.color === 'rgb(248, 248, 255)'), JSON.stringify(label));
    const art = await page.evaluate(() => [...document.querySelectorAll('.desk-icon svg, .desk-icons .toy-folder svg')].map((el) => Math.round(el.getBoundingClientRect().width)));
    check(`${tag} every desk icon picture is 32px`, art.length === 7 && art.every((a) => a === 32), art.join());
    await context.close();
  }

  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'no-preference' });
  const page = await context.newPage();
  await page.goto(base);
  for (const [file, dialog] of [['lab day.jpg', '#photo-lab'], ['mj.jpg', '#photo-meetup']]) {
    await page.locator('.desk-icons .toy-folder', { hasText: file }).click();
    const open = await page.locator(dialog).evaluate((el) => el.open);
    check(`1440 tidy desk: the ${file} desk file still opens its photo window`, open);
    await page.keyboard.press('Escape');
  }
  await context.close();
};
