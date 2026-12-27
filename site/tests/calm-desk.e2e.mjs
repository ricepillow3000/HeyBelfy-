const LAPTOPS = [[1280, 720], [1366, 768], [1440, 900], [1536, 864], [1920, 1080]];

const state = (page) => page.evaluate(() => {
  const notes = document.querySelector('.win-founder');
  const r = notes.getBoundingClientRect();
  const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
  const front = document.activeElement;
  return {
    open: notes.getClientRects().length > 0 && getComputedStyle(notes).visibility !== 'hidden' && r.height > 100,
    onScreen: r.top < bar && r.bottom > 0,
    focused: notes.contains(front),
    active: document.querySelector('.task[href="#notes"]').getAttribute('aria-current') === 'true',
    popped: notes.matches('.open:modal'),
    middle: Math.abs(r.left + r.right - document.documentElement.clientWidth) <= 2 && Math.abs(r.top + r.bottom - innerHeight) <= 2 && r.top >= 0,
    extras: [...document.querySelectorAll('.stick, .scrap, .cat')].filter((e) => e.getClientRects().length).length,
    on: front?.getAttribute('aria-label') || front?.textContent.trim().slice(0, 20),
  };
});

const putAway = (page) => page.waitForFunction(() => !document.querySelector('.win-founder').classList.contains('open') && !location.hash, null, { timeout: 3000 }).then(() => true, () => false);

const firstScreen = (page) => page.evaluate(() => {
  const bar = document.querySelector('.taskbar').getBoundingClientRect().top;
  return [...document.querySelectorAll('.gif')].filter((g) => {
    const r = g.getBoundingClientRect();
    return g.getClientRects().length && Math.min(r.bottom, bar) > Math.max(r.top, 0);
  }).map((g) => g.getAttribute('aria-label'));
});

export const calmDesk = async ({ browser, base, check, settled }) => {
  for (const [w, h] of LAPTOPS) {
    const tag = `${w}x${h} calm desk:`;
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    await settled(page);
    const load = await state(page);
    check(`${tag} John 2026-12-23, "bombarded with a lot of words": the notes window starts closed, so only its notes icon in the bottom bar shows`, !load.open, JSON.stringify(load));
    check(`${tag} the notes icon is on the bottom bar`, await page.locator('.taskbar .quick[href="#notes"]').isVisible());
    const gifs = await firstScreen(page);
    check(`${tag} John 2026-12-23, the page is a pitch now: no GIF sticker moves on the first screen, they all wait in the stickers window lower down`, gifs.length === 0, gifs.join());

    await page.locator('.taskbar .quick[href="#notes"]').click();
    const opened = await state(page);
    check(`${tag} John 2026-12-27, "I want cleanliness": the notes icon pops the notes up in the middle over the dimmed page, with focus on john's tab and no taped photos, scraps or cat around them`, opened.open && opened.popped && opened.middle && opened.extras === 0 && opened.on === "john's note" && opened.active, JSON.stringify(opened));
    await page.locator('.win-founder .bar-btn[aria-label="minimize notes"]').click();
    await putAway(page);
    const small = await state(page);
    check(`${tag} the _ button puts it away, and focus goes back to the icon that opened it`, !small.open && small.on === 'our notes', JSON.stringify(small));
    await page.locator('.start').click();
    await page.locator('.start-menu .task[href="#notes"]').click();
    const listed = await state(page);
    const tucked = await page.locator('.start-menu').waitFor({ state: 'hidden', timeout: 3000 }).then(() => true, () => false);
    check(`${tag} notes in the start menu opens it too, in front, and the menu goes away`, listed.open && listed.popped && listed.middle && listed.focused && listed.active && tucked, JSON.stringify(listed));
    await page.locator('.win-founder .bar-btn[aria-label="minimize notes"]').click();
    await putAway(page);

    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await page.locator('.desk-icons a[href="#founder"]').click();
    const icon = await state(page);
    check(`${tag} the our notes desk icon opens it too`, icon.open && icon.popped && icon.focused, JSON.stringify(icon));
    const john = await page.locator('#letter-john').isVisible();
    check(`${tag} it opens on john's note`, john);
    await page.locator('.win-founder .bar-btn[aria-label="close notes"]').click();
    await putAway(page);
    const shut = await state(page);
    check(`${tag} the x button closes it, and focus goes back to the desk icon`, !shut.open && shut.on === 'our notes', JSON.stringify(shut));
    for (const [how, leave] of [['Escape', () => page.keyboard.press('Escape')], ['a click on the dimmed page', () => page.mouse.click(w / 2, 6)], ['the back button', () => page.goBack()]]) {
      await page.locator('.desk-icons a[href="#founder"]').click();
      const before = await state(page);
      await leave();
      const gone = await putAway(page);
      check(`${tag} ${how} closes it and clears the link`, before.popped && gone && !(await state(page)).open, JSON.stringify(before));
    }

    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await page.locator('.hero .see-alarm').click();
    await page.waitForFunction(() => { const top = document.querySelector('#alarm').getBoundingClientRect().top; return document.activeElement?.id === 'alarm-title' && top >= 0 && top < document.querySelector('.taskbar').getBoundingClientRect().top; }, null, { timeout: 10000 });
    const alarm = await page.evaluate(() => { const r = document.querySelector('#alarm').getBoundingClientRect(); return { top: Math.round(r.top), bar: Math.round(document.querySelector('.taskbar').getBoundingClientRect().top), focus: document.activeElement?.id }; });
    check(`${tag} "see the alarm" still takes you to the bedroom window`, alarm.top >= 0 && alarm.top < alarm.bar && alarm.focus === 'alarm-title', JSON.stringify(alarm));
    await context.close();
  }

  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto(base);
  await settled(page);
  const phone = await page.evaluate(() => {
    const notes = document.querySelector('.win-founder');
    const buttons = [...notes.querySelectorAll('.bar-btn')].filter((b) => b.getClientRects().length);
    const glyphs = [...notes.querySelectorAll('.window-bar > i')].filter((i) => i.getClientRects().length).length;
    return { shown: notes.getClientRects().length > 0, position: getComputedStyle(notes).position, buttons: buttons.length, glyphs };
  });
  check('390x844 calm desk: a phone keeps the notes in the page like today, with its three title bar glyphs and no extra buttons', phone.shown && phone.position === 'relative' && phone.buttons === 0 && phone.glyphs === 3, JSON.stringify(phone));
  await context.close();
};
