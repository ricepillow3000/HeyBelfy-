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
    active: !notes.classList.contains('inactive'),
    on: front?.getAttribute('aria-label') || front?.textContent.trim().slice(0, 20),
  };
});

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
    check(`${tag} John 2026-12-23, "bombarded with a lot of words": the notes window starts closed, so only its notes button in the taskbar shows`, !load.open, JSON.stringify(load));
    check(`${tag} the notes task button is still in the taskbar`, await page.locator('.taskbar .task[href="#notes"]').isVisible());
    const gifs = await firstScreen(page);
    check(`${tag} John 2026-12-25: the first screen has only the four seal photos beside Belfy, the other four wait in the stickers window lower down`, gifs.length === 4, gifs.join());

    await page.locator('.taskbar .task[href="#notes"]').click();
    const opened = await state(page);
    check(`${tag} the notes button opens the notes window on screen, in front, with focus inside it like Win98`, opened.open && opened.onScreen && opened.focused && opened.active, JSON.stringify(opened));
    await page.locator('.win-founder .bar-btn[aria-label="minimize notes"]').click();
    const small = await state(page);
    check(`${tag} the _ button minimizes it back to its taskbar button, and focus goes to that button`, !small.open && small.on === 'notes', JSON.stringify(small));

    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await page.locator('.desk-icons a[href="#founder"]').click();
    const icon = await state(page);
    check(`${tag} the john's note desk icon opens it too`, icon.open && icon.onScreen && icon.focused, JSON.stringify(icon));
    const john = await page.locator('#letter-john').isVisible();
    check(`${tag} it opens on john's note`, john);
    await page.locator('.win-founder .bar-btn[aria-label="close notes"]').click();
    check(`${tag} the x button closes it`, !(await state(page)).open);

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
