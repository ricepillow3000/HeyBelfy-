const look = () => {
  const mix = (value) => { const probe = document.body.appendChild(document.createElement('i')); probe.style.cssText = `position:fixed;background:${value}`; const s = getComputedStyle(probe); const got = s.backgroundImage === 'none' ? s.backgroundColor : s.backgroundImage; probe.remove(); return got; };
  const paint = (sel) => { const s = getComputedStyle(document.querySelector(sel)); return s.backgroundImage === 'none' ? s.backgroundColor : s.backgroundImage; };
  const places = [...document.querySelectorAll('header *, main *, footer *, .taskbar *')].filter((e) => !e.closest('svg, .mode-switch, .win-logo, .stage, .place') && e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height].map(Math.round).join(); });
  const flip = document.querySelector('.mode-switch').getBoundingClientRect();
  const words = [...document.querySelectorAll('.to-dark, .to-light')].filter((img) => {
    const r = img.getBoundingClientRect();
    return r.width && getComputedStyle(img).visibility === 'visible' && img.complete && img.naturalWidth && r.left >= flip.left && r.right <= flip.right && r.top >= flip.top && r.bottom <= flip.bottom;
  });
  return {
    mode: document.documentElement.dataset.mode, named: document.querySelector('.mode-switch').getAttribute('aria-label'), says: words.map((img) => img.getAttribute('src')).join(),
    faces: ['body', '.meet', '.tile-body', '.window-bar', '.taskbar', '.window'].map(paint), want: ['var(--under)', 'var(--desk)', 'var(--page)', 'linear-gradient(90deg,var(--glow),var(--glow-to))', 'var(--bar-face)', 'var(--icy)'].map(mix), words: mix('var(--words)'), theme: document.querySelector('meta[name=theme-color]').content, scheme: getComputedStyle(document.documentElement).colorScheme,
    places: places.join('|'), flip: [flip.left, flip.top, flip.right, flip.bottom].map(Math.round), wide: innerWidth, sideways: document.documentElement.scrollWidth > innerWidth,
  };
};

const watchPaint = () => {
  window.seenModes = [];
  window.shifts = 0;
  new PerformanceObserver((list) => { for (const e of list.getEntries()) if (!e.hadRecentInput) window.shifts += e.value; }).observe({ type: 'layout-shift', buffered: true });
  const tick = () => { const paint = ['.hero', 'main', '.window-body'].map((q) => document.querySelector(q)).filter(Boolean).map((el) => getComputedStyle(el).backgroundColor).find((c) => c !== 'rgba(0, 0, 0, 0)'); if (paint) window.seenModes.push(paint); if (window.seenModes.length < 20) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
};

export const modes = async ({ browser, base, check, settled }) => {
  for (const [w, h] of [[1440, 900], [1280, 720], [1024, 768], [768, 1024], [844, 390], [430, 932], [393, 760], [390, 665], [360, 640], [320, 568]]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce' });
    const page = await context.newPage();
    await page.goto(base);
    const g = await page.evaluate(() => {
      const box = (sel) => document.querySelector(sel).getBoundingClientRect();
      const [sun, moon, pill, stage] = ['.mode-switch .sun', '.mode-switch .moon', '.mode-switch', '.stage'].map(box);
      const shade = getComputedStyle(document.querySelector('.stage'), '::before');
      const strip = getComputedStyle(document.querySelector('.welcome-page'), '::before');
      const floor = innerWidth < 1280 ? parseFloat(getComputedStyle(document.querySelector('.stage')).marginBottom) - parseFloat(strip.marginBottom) : box('.welcome-page').bottom - stage.bottom;
      return { apart: Math.abs((sun.top + sun.bottom - moon.top - moon.bottom) / 2), ends: Math.abs((sun.left + sun.right) / 2 - pill.left - (pill.right - (moon.left + moon.right) / 2)), moon: [moon.width, moon.height], low: parseFloat(shade.top) + parseFloat(shade.height) - stage.height, floor };
    });
    check(`${w}x${h} John 2026-12-27, "it just looks lopsided": the moon sits level with the sun, as far from its end, and is drawn full size`, g.apart <= 1 && g.ends <= 1 && g.moon.join() === '25,23', JSON.stringify(g));
    check(`${w}x${h} John 2026-12-27, "fix the shadow": her shadow stays on the floor of the room photo`, g.low <= g.floor + 0.5, JSON.stringify(g));
    await context.close();
  }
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
    check(`${tag} John 2026-12-27: one tap turns the desk, the windows, the paper and the bottom bar the dark blue John picked, while the title bars stay navy to blue`, dark.mode === 'dark' && dark.named === 'light mode' && dark.scheme === 'dark' && dark.theme !== light.theme && light.faces.join() === light.want.join() && light.faces[4] === 'rgb(255, 255, 255)' && dark.faces.join() === dark.want.join() && dark.faces.map((c, i) => c === light.faces[i]).join() === 'false,false,false,true,false,false', JSON.stringify([dark.mode, light.faces, dark.faces]));
    check(`${tag} his drawn word says what the next tap gives, where the bar has room for it`, w < 700 || (w >= 1280 && w <= 1344) ? light.says === '' && dark.says === '' : light.says === 'img/switch-dark.webp' && dark.says === 'img/switch-light.webp', JSON.stringify([light.says, dark.says]));
    check(`${tag} the switch moves nothing on the page`, dark.places === light.places && dark.flip.join() === light.flip.join());
    await page.reload();
    await settled(page);
    await page.waitForFunction(() => window.seenModes.length === 20);
    const again = await page.evaluate(() => ({ mode: document.documentElement.dataset.mode, named: document.querySelector('.mode-switch').getAttribute('aria-label'), seen: [...new Set(window.seenModes)], shifts: window.shifts }));
    check(`${tag} a reload keeps the pick, and no frame is painted light first`, again.mode === 'dark' && again.named === 'light mode' && again.seen.join() === dark.faces[1], JSON.stringify(again));
    check(`${tag} the saved pick shifts nothing while the page loads`, again.shifts < 0.01, String(again.shifts));
    for (const file of ['privacy.html', 'terms.html']) {
      await page.goto(base + file);
      await page.waitForFunction(() => window.seenModes.length === 20);
      const legal = await page.evaluate(() => ({ mode: document.documentElement.dataset.mode, theme: document.querySelector('meta[name=theme-color]').content, page: getComputedStyle(document.querySelector('.window-body')).backgroundColor, ink: getComputedStyle(document.querySelector('.window-body p')).color, seen: [...new Set(window.seenModes)].join() }));
      check(`${tag} ${file} follows the saved pick`, legal.mode === 'dark' && legal.theme === dark.theme && legal.page === dark.faces[2] && legal.ink === dark.words && legal.seen === dark.faces[2], JSON.stringify(legal));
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
  let release;
  const held = new Promise((done) => { release = done; });
  await slow.route('**/img/**', async (route) => { await held; await route.continue(); });
  await slow.goto(base, { waitUntil: 'domcontentloaded' });
  await settled(slow);
  const seats = () => slow.evaluate(() => ['.wordmark', '#email', 'button[type=submit]', '.see-alarm', '.google'].map((q) => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round).join(' '); }).join());
  const early = await seats();
  release();
  await slow.waitForLoadState('load');
  const late = await seats();
  check("320x568 the logo, the email box and his drawn buttons keep their place while the pictures load, so nothing jumps when they arrive", early === late, `${early} then ${late}`);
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
  await turned.evaluate(() => { const slow = new CSSStyleSheet(); slow.replaceSync('.mode-switch::before{transition-duration:5s !important}'); document.adoptedStyleSheets = [slow]; });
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
