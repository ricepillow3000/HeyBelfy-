const look = () => {
  const paint = (sel) => { const s = getComputedStyle(document.querySelector(sel)); return s.backgroundImage === 'none' ? s.backgroundColor : s.backgroundImage; };
  const places = [...document.querySelectorAll('header *, main *, footer *, .taskbar *')].filter((e) => !e.closest('svg, .mode-switch, .win-logo, .stage, .place') && e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height].map(Math.round).join(); });
  const flip = document.querySelector('.mode-switch').getBoundingClientRect();
  return {
    mode: document.documentElement.dataset.mode, named: document.querySelector('.mode-switch').getAttribute('aria-label'), says: document.querySelector('.mode-switch').innerText.trim(),
    faces: ['body', '.meet', '.tile-body', '.window-bar', '.taskbar', '.window'].map(paint), theme: document.querySelector('meta[name=theme-color]').content, desk: getComputedStyle(document.querySelector('.meet')).backgroundColor, scheme: getComputedStyle(document.documentElement).colorScheme,
    places: places.join('|'), flip: [flip.left, flip.top, flip.right, flip.bottom].map(Math.round), wide: innerWidth, sideways: document.documentElement.scrollWidth > innerWidth,
  };
};

const watchPaint = () => {
  window.seenModes = [];
  window.shifts = 0;
  new PerformanceObserver((list) => { for (const e of list.getEntries()) if (!e.hadRecentInput) window.shifts += e.value; }).observe({ type: 'layout-shift', buffered: true });
  const tick = () => { if (document.querySelector('main')) window.seenModes.push(getComputedStyle(document.body).backgroundColor); if (window.seenModes.length < 20) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
};

export const modes = async ({ browser, base, check, settled }) => {
  for (const [w, h] of [[1440, 900], [1280, 720], [768, 1024], [390, 844], [320, 568]]) {
    const tag = `${w}x${h}`;
    const context = await browser.newContext({ viewport: { width: w, height: h }, colorScheme: 'dark', reducedMotion: 'reduce' });
    await context.addInitScript(watchPaint);
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(base);
    await settled(page);
    const light = await page.evaluate(look);
    check(`${tag} the page opens in light mode, even on a device set to dark`, light.mode === 'light' && light.named === 'dark mode' && light.scheme === 'light', JSON.stringify([light.mode, light.named, light.scheme]));
    check(`${tag} the switch is whole, in the top right corner, 44px tall to tap or more, and nothing scrolls sideways`, light.flip[0] > light.wide / 2 && light.flip[2] <= light.wide && light.flip[1] >= 0 && light.flip[3] <= 120 && !light.sideways && await page.evaluate(() => { const r = document.querySelector('.mode-switch').getBoundingClientRect(); return [r.top + r.height / 2 - 21.5, r.top + r.height / 2 + 21.5].every((y) => document.elementFromPoint(r.left + r.width / 2, y)?.closest('.mode-switch')); }), JSON.stringify(light.flip));
    const clear = await page.evaluate(() => { const box = (q) => document.querySelector(q).getBoundingClientRect(); const s = box('.mode-switch'); return ['.wordmark', '.welcome', '.hero h1', ...(innerWidth < 768 ? [] : ['.nav-links'])].filter((q) => { const r = box(q); return r.width && r.left < s.right && r.right > s.left && r.top < s.bottom && r.bottom > s.top; }); });
    check(`${tag} the switch touches no logo, link, window or headline`, clear.length === 0, clear.join());
    await page.locator('.mode-switch').click();
    const dark = await page.evaluate(look);
    check(`${tag} one tap turns the desk the original dark blue, and the windows, title bars and bottom bar go back to their original colours`, dark.mode === 'dark' && dark.named === 'light mode' && dark.scheme === 'light' && dark.desk === 'rgb(61, 70, 119)' && dark.theme !== light.theme && dark.faces.every((f, i) => f !== light.faces[i]), JSON.stringify([dark.mode, dark.faces]));
    check(`${tag} the word says what the next tap gives`, w < 700 ? light.says === '' && dark.says === '' : light.says === 'dark mode' && dark.says === 'light mode', JSON.stringify([light.says, dark.says]));
    check(`${tag} the switch moves nothing on the page`, dark.places === light.places && dark.flip.join() === light.flip.join());
    await page.reload();
    await settled(page);
    await page.waitForFunction(() => window.seenModes.length === 20);
    const again = await page.evaluate(() => ({ mode: document.documentElement.dataset.mode, named: document.querySelector('.mode-switch').getAttribute('aria-label'), seen: [...new Set(window.seenModes)], shifts: window.shifts }));
    check(`${tag} a reload keeps the pick, and no frame is painted light first`, again.mode === 'dark' && again.named === 'light mode' && again.seen.join() === 'rgb(236, 230, 230)', JSON.stringify(again));
    check(`${tag} the saved pick shifts nothing while the page loads`, again.shifts < 0.01, String(again.shifts));
    for (const file of ['privacy.html', 'terms.html']) {
      await page.goto(base + file);
      await page.waitForFunction(() => window.seenModes.length === 20);
      const legal = await page.evaluate(() => ({ mode: document.documentElement.dataset.mode, theme: document.querySelector('meta[name=theme-color]').content, page: getComputedStyle(document.querySelector('.window-body')).backgroundColor, ink: getComputedStyle(document.querySelector('.window-body p')).color, seen: new Set(window.seenModes).size }));
      check(`${tag} ${file} follows the saved pick`, legal.mode === 'dark' && legal.theme === dark.theme && legal.page === 'rgb(255, 250, 241)' && legal.ink === 'rgb(31, 35, 71)' && legal.seen === 1, JSON.stringify(legal));
    }
    await page.goto(base);
    await page.locator('.mode-switch').focus();
    await page.keyboard.press('Space');
    const back = await page.evaluate(() => [document.documentElement.dataset.mode, localStorage.getItem('heybelfy-mode')]);
    check(`${tag} the space bar turns it back to light`, back.join() === 'light,light', back.join());
    check(`${tag} no script errors on the way`, errors.length === 0, errors.join());
    await context.close();
  }

  const slow = await browser.newPage({ viewport: { width: 320, height: 568 }, reducedMotion: 'reduce' });
  await slow.route('**/Figtree.ttf', (route) => route.abort());
  await slow.goto(base);
  await settled(slow);
  const tops = await slow.evaluate(() => ['.button-main', '.see-alarm'].map((q) => document.querySelector(`.hero ${q}`).getBoundingClientRect()).map((r) => Math.round(r.top + r.height / 2)));
  check("320x568 the alarm link sits beside the join button even in the phone's own font, so it can't jump when ours arrives", tops[0] === tops[1], tops.join());
  await slow.close();

  const blocked = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await blocked.addInitScript(() => { for (const name of ['getItem', 'setItem']) Storage.prototype[name] = () => { throw new DOMException('blocked', 'SecurityError'); }; });
  const shut = await blocked.newPage();
  const loud = [];
  shut.on('pageerror', (e) => loud.push(e.message));
  await shut.goto(base);
  const before = await shut.evaluate(() => document.documentElement.dataset.mode);
  await shut.locator('.mode-switch').click();
  const then = await shut.evaluate(() => document.documentElement.dataset.mode);
  check('1440x900 with storage blocked the page is light, and the switch still works', before === 'light' && then === 'dark' && !loud.length, JSON.stringify([before, then, loud]));
  await blocked.close();

  const turned = await browser.newPage({ viewport: { width: 844, height: 390 }, reducedMotion: 'no-preference' });
  await turned.goto(base);
  await turned.locator('.mode-switch').click();
  await settled(turned);
  await turned.setViewportSize({ width: 360, height: 640 });
  const spill = await turned.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  check('turning a phone in dark mode never makes the page wider than the screen while the knob slides over', spill[0] <= spill[1], spill.join(' over '));
  await turned.close();

  const still = await browser.newContext({ viewport: { width: 1440, height: 900 }, javaScriptEnabled: false });
  const plain = await still.newPage();
  await plain.goto(base);
  check('1440x900 without JavaScript there is no switch that does nothing', !(await plain.locator('.mode-switch').isVisible()));
  await still.close();

  const pair = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const one = await pair.newPage();
  await one.goto(base + 'privacy.html');
  const two = await pair.newPage();
  await two.goto(base);
  await two.locator('.mode-switch').click();
  check('1440x900 a mode picked in one tab shows in the other tab too', await one.waitForFunction(() => document.documentElement.dataset.mode === 'dark', null, { timeout: 5000 }).then(() => true, () => false));
  await one.emulateMedia({ media: 'print' });
  const paper = await one.evaluate(() => [getComputedStyle(document.querySelector('.window-body')).color, getComputedStyle(document.querySelector('.window-body'), '::after').display]);
  check('1440x900 a page printed from dark mode has dark words and nothing on top of them', paper.join() === 'rgb(31, 35, 71),none', paper.join());
  await pair.close();
};
