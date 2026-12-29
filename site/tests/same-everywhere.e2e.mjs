const SCREENS = [[320, 568], [360, 640], [375, 667], [390, 664], [390, 844], [412, 780], [430, 932], [667, 375], [844, 390], [932, 430], [768, 700], [900, 700], [768, 1024], [820, 1180], [1024, 768], [1024, 1366], [1280, 720], [1366, 768], [1440, 900], [1920, 1080]];

const look = (page) => page.evaluate(() => {
  const box = (q) => document.querySelector(q).getBoundingClientRect();
  const parts = {
    'title bar': '.welcome>.window-bar', 'made by': '.hero .made-by', headline: '.hero h1', 'the why': '.hero .why', words: '.hero .lede', email: '#email',
    join: '.hero button[type=submit]', google: '.hero .google', 'how it works': '.hero .see-how', 'small print': '.hero .privacy', belfy: '.win-logo', clock: '.time-machine',
  };
  const at = Object.fromEntries(Object.entries(parts).map(([name, q]) => [name, box(q)]));
  const bar = box('.taskbar').top;
  const frame = box('.welcome');
  const names = Object.keys(at);
  const cut = names.filter((n) => !at[n].height || at[n].bottom > bar || at[n].top < 0 || at[n].left < frame.left || at[n].right > frame.right);
  const hits = [];
  for (const [i, a] of names.entries()) for (const b of names.slice(i + 1).filter((n) => a !== 'the why' || n !== 'words')) {
    if (at[a].right > at[b].left + 1 && at[a].left < at[b].right - 1 && at[a].bottom > at[b].top + 1 && at[a].top < at[b].bottom - 1) hits.push(`${a} + ${b}`);
  }
  const middle = (r) => (r.top + r.bottom) / 2;
  const reading = ['title bar', 'made by', 'headline', 'words', 'email', 'small print'];
  return {
    cut, hits, spare: Math.round(bar - frame.bottom),
    order: reading.every((n, i) => !i || at[n].top >= at[reading[i - 1]].top) && at.join.top >= at.email.top - 1 && at['how it works'].top >= at.join.top - 1,
    row: Math.round(Math.abs(middle(at['how it works']) - middle(at.google))),
    main: [Math.round(at.join.width), Math.round(at.google.width)],
    why: Math.abs(at['the why'].top - at.words.top) <= 4 && getComputedStyle(document.querySelector('.hero .why')).textShadow !== 'none',
    belfy: Math.round(at.belfy.width),
    small: ['join', 'google', 'how it works'].filter((n) => at[n].height < 44),
    sideways: document.documentElement.scrollWidth > innerWidth,
  };
});

const footnoteRoom = (page) => page.evaluate(() => {
  const line = document.querySelector('.hero .privacy');
  const room = line.clientWidth;
  line.style.cssText = 'width:max-content;white-space:nowrap';
  const need = line.getBoundingClientRect().width;
  line.style.cssText = '';
  return Math.round((room - need) * 10) / 10;
});

const notes = async (page, base) => {
  await page.goto(`${base}#founder`);
  const seen = [];
  for (const who of ['john', 'mj', 'ritojit']) {
    await page.locator(`#tab-${who}`).click();
    await page.locator(`#letter-${who} .song`).click();
    seen.push(await page.evaluate(async (id) => {
      const note = document.querySelector(`#letter-${id}`);
      const photo = note.querySelector('.founder-photo');
      await photo.decode();
      return [id, getComputedStyle(note).visibility, photo.naturalWidth, /Tap again to play/.test(note.querySelector('.song-note').textContent), document.documentElement.scrollWidth <= innerWidth].join();
    }, who));
  }
  return seen;
};

export const sameEverywhere = async ({ browser, base, check, settled, engine = '' }) => {
  for (const [w, h] of SCREENS) {
    const touch = w < 1200;
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce', hasTouch: touch });
    const page = await context.newPage();
    const broken = [];
    page.on('pageerror', (e) => broken.push(e.message));
    await page.goto(base);
    await settled(page);
    const g = await look(page);
    const tag = `${engine}${w}x${h} John 2026-12-27, "all devices have the same formula and everything fits":`;
    check(`${tag} the whole welcome window sits above the bottom bar with nothing cut off`, g.cut.length === 0 && g.spare >= 0 && !g.sideways, JSON.stringify([g.cut, g.spare, g.sideways]));
    check(`${tag} the pieces come in the same order, with Google on the small line beside "see how it works"`, g.order && g.row <= 3, JSON.stringify([g.order, g.row]));
    check(`${tag} nothing overlaps and every button is an easy tap`, g.hits.length === 0 && g.small.length === 0, JSON.stringify([g.hits, g.small]));
    check(`${tag} "the why is extremely important": the reason is the first thing under the headline, in bold`, g.why, String(g.why));
    check(`${tag} "one main thing you want people to tap": join is the widest button`, g.main[0] >= g.main[1] + 8, g.main.join(" vs "));
    check(`${tag} Belfy is easy to see, 64px or wider, 48px on the tiniest phone`, g.belfy >= (w < 360 ? 48 : 64), `${g.belfy}px`);
    if (w < 500) {
      const room = await footnoteRoom(page);
      check(`${tag} the small print keeps 6px to spare, so letters a hair wider never push it to a second line`, room >= 6, `${room}px`);
    }
    const seen = await notes(page, base);
    check(`${tag} John 2026-12-29, "make sure it works for all devices": all three notes open, with the photo and the song button working`, seen.join(' ') === 'john,visible,160,true,true mj,visible,160,true,true ritojit,visible,160,true,true' && broken.length === 0, JSON.stringify([seen, broken]));
    await context.close();
  }
};
