const look = (page) => page.evaluate(() => {
  const win = document.querySelector('#updates');
  const film = win?.querySelector('[role="tabpanel"]:not([hidden]) video');
  const box = win?.getBoundingClientRect();
  return {
    open: Boolean(win?.open),
    fits: Boolean(win?.open) && box.left >= 0 && box.top >= 0 && box.right <= innerWidth && box.bottom <= innerHeight && win.scrollWidth <= win.clientWidth,
    playing: Boolean(film && !film.paused),
    muted: film?.muted,
    wide: film ? film.videoWidth > film.videoHeight : null,
    hash: location.hash,
    y: Math.round(scrollY),
    on: document.activeElement?.id || document.activeElement?.textContent.trim(),
  };
});
const plays = (page) => page.waitForFunction(() => document.querySelector('#updates video').currentTime > 0.3, null, { timeout: 15000 }).then(() => true, () => false);

export const updateGallery = async ({ browser, base, check, settled }) => {
  for (const [w, h, link, cut, motion] of [[1440, 900, '.desk-icon[href="#updates"]', 'wide', 'no-preference'], [1280, 720, '.desk-icon[href="#updates"]', 'wide', 'reduce'], [820, 1180, '.start-menu a[href="#updates"]', 'wide', 'no-preference'], [390, 844, '.start-menu a[href="#updates"]', 'tall', 'no-preference'], [320, 568, '.start-menu a[href="#updates"]', 'tall', 'reduce']]) {
    const tag = `${w}x${h} updates:`;
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: motion });
    const page = await context.newPage();
    const asked = [];
    const blocked = [];
    page.on('request', (r) => { const f = r.url().split('/updates/')[1]; if (f) asked.push(f); });
    page.on('console', (m) => { if (/Content Security Policy/.test(m.text())) blocked.push(m.text()); });
    await page.goto(base);
    await settled(page);
    check(`${tag} the page asks for no update file before the window opens, the so far window shows its own photo of the first parts`, asked.length === 0 && await page.locator('.snap img').first().getAttribute('src') === 'img/first-parts.webp', asked.join());
    const way = page.locator(link);
    const inMenu = link.startsWith('.start-menu');
    const home = inMenu ? 'Start' : 'updates';
    const reach = async () => { if (inMenu && await page.locator('.start').getAttribute('aria-expanded') !== 'true') { await page.locator('.start').click(); await settled(page); } };
    const door = page.locator(inMenu ? '.start' : link);
    const seen = await door.count() === 1 && await door.isVisible() && await door.evaluate((el) => el.getBoundingClientRect().bottom <= innerHeight);
    check(`${tag} the way in shows on the first screen`, seen);
    if (!seen) { await context.close(); continue; }

    await reach();
    await way.focus();
    await page.keyboard.press('Enter');
    await page.waitForLoadState('networkidle');
    const opened = await look(page);
    check(`${tag} Enter opens the window, it fits the screen, the page behind stays put and nothing plays`, opened.open && opened.fits && !opened.playing && opened.y === 0, JSON.stringify(opened));
    check(`${tag} only the ${cut} still loads, no video yet`, asked.length > 0 && asked.every((f) => f === '2026-12-26-tall.webp' || f.endsWith(`-${cut}.webp`)), asked.join());

    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');
    if (await page.evaluate(() => document.createElement('video').canPlayType('video/mp4; codecs="avc1.640020"'))) {
      const ran = await plays(page);
      const running = await look(page);
      check(`${tag} Tab then Enter plays the robot video with its sound`, ran && running.playing && running.muted === false && running.wide === false, JSON.stringify(running));
    } else {
      await page.waitForLoadState('networkidle');
      check(`${tag} Tab then Enter asks for the robot video, this browser cannot play mp4`, asked.at(-1) === '2026-12-26-tall.mp4', asked.join());
    }
    await page.locator('#tab-robot').focus();
    await page.keyboard.press('ArrowRight');
    const swapped = await page.evaluate(() => ({ on: document.activeElement.id, robot: document.querySelector('#update-robot video').paused, seen: ['#update-robot', '#update-sim'].map((q) => getComputedStyle(document.querySelector(q)).visibility).join(), notes: document.querySelector('#tab-john').ariaSelected }));
    check(`${tag} the arrow key swaps to the simulator, stops the robot video and leaves the founder notes alone`, swapped.on === 'tab-sim' && swapped.robot && swapped.seen === 'hidden,visible' && swapped.notes === 'true', JSON.stringify(swapped));
    check(`${tag} the simulator line and the credits are on the page as words`, await page.locator('#update-sim', { hasText: "The real Belfy hasn't flown yet." }).isVisible());
    await page.locator('#update-sim .play').click();
    await page.waitForFunction(() => document.querySelector('#update-sim video').src);
    check(`${tag} the simulator plays its ${cut} cut`, asked.at(-1) === `2026-12-24-${cut}.mp4`, asked.join());
    await page.locator('#tab-robot').click();
    check(`${tag} the site rules block nothing`, blocked.length === 0, blocked.join());

    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !location.hash);
    const shut = await look(page);
    check(`${tag} Escape closes it, stops the video and goes back to ${home}`, !shut.open && !shut.playing && shut.on === home, JSON.stringify(shut));

    await reach();
    await way.click();
    await page.locator('#updates a[href="#email"]').click();
    const join = await look(page);
    check(`${tag} its join button closes it and lands on the email box`, !join.open && join.on === 'email' && join.hash === '#email', JSON.stringify(join));
    await page.goBack();
    const back = await look(page);
    await page.goBack();
    const gone = await look(page);
    check(`${tag} the back button opens it again, then closes it`, back.open && !gone.open, JSON.stringify({ back, gone }));
    await page.goForward();
    await page.waitForFunction(() => document.querySelector('#updates').open, null, { timeout: 5000 });
    const again = await look(page);
    await page.goBack();
    check(`${tag} the back button closes it and the forward button opens it again`, !gone.open && again.open && !(await look(page)).open, JSON.stringify({ gone, again }));

    await page.locator('.start').click();
    await page.locator('.start-menu a[href="#updates"]').click();
    const menu = await look(page);
    await page.locator('#updates .window-bar .bevel').click();
    const start = await look(page);
    check(`${tag} the start menu opens it too, and its x goes back to start`, menu.open && !start.open && start.on === 'Start', JSON.stringify({ menu, start }));

    await page.goto(base);
    await reach();
    await way.focus();
    await page.keyboard.press('Enter');
    let send;
    const held = new Promise((done) => { send = done; });
    await page.route('**/*.mp4', async (route) => { await held; await route.continue(); });
    const here = page.waitForEvent('requestfinished', (r) => r.url().endsWith('.mp4'));
    await page.locator('#updates .play').first().click();
    await page.keyboard.press('Escape');
    send();
    await here;
    await page.waitForFunction(() => document.querySelector('#updates video').src);
    const late = await look(page);
    check(`${tag} a slow video that arrives after the window closed stays still and leaves the focus alone`, !late.open && !late.playing && late.on === home, JSON.stringify(late));
    await page.unroute('**/*.mp4');

    await page.goto('about:blank');
    await page.goto(`${base}#updates`);
    let release;
    const kept = new Promise((done) => { release = done; });
    await page.route('**/*.mp4', async (route) => { await kept; await route.continue(); });
    const came = page.waitForEvent('requestfinished', (r) => r.url().endsWith('.mp4'));
    await page.locator('#update-robot .play').click();
    await page.locator('#tab-sim').click();
    release();
    await came;
    await page.waitForFunction(() => document.querySelector('#update-robot video').src);
    const hid = await page.evaluate(() => ({ still: document.querySelector('#update-robot video').paused, on: document.activeElement.id }));
    check(`${tag} a video that arrives after you swapped tabs stays still and leaves the focus on the tab`, hid.still && hid.on === 'tab-sim', JSON.stringify(hid));
    await page.unroute('**/*.mp4');
    await page.goto('about:blank');
    await page.goto(`${base}#updates`);
    await page.evaluate(() => { HTMLMediaElement.prototype.play = async () => { throw new DOMException('tap first', 'NotAllowedError'); }; });
    await page.locator('#update-robot .play').click();
    await page.waitForFunction(() => document.querySelector('#update-robot .play').ariaBusy !== 'true' || document.querySelector('#update-robot video').src);
    const tap = await page.evaluate(() => ({ button: document.querySelector('#update-robot .play').hidden, player: document.querySelector('#update-robot video').controls }));
    check(`${tag} a browser that wants a tap before sound shows the normal player, not try again`, tap.button && tap.player, JSON.stringify(tap));
    await page.goto('about:blank');
    await page.goto(`${base}#updates`);
    let deliver;
    const heldBack = new Promise((done) => { deliver = done; });
    await page.route('**/*.mp4', async (route) => { await heldBack; await route.continue(); });
    await page.locator('#update-robot .play').click();
    await page.locator('#tab-robot').focus();
    deliver();
    await page.waitForFunction(() => document.querySelector('#update-robot video').src);
    const stayedOn = await page.evaluate(() => document.activeElement.id);
    check(`${tag} a video that arrives after you moved to a tab leaves you there`, stayedOn === 'tab-robot', stayedOn);
    await page.unroute('**/*.mp4');
    await page.evaluate(() => { document.querySelector('#updates .note-pages').scrollTop = 9999; });
    await page.locator('#tab-robot').click();
    const top = await page.evaluate(() => document.querySelector('#updates .note-pages').scrollTop);
    check(`${tag} a swapped tab starts at its top`, top === 0, `scrolled ${top}px`);
    await page.goto('about:blank');
    await page.goto(`${base}#updates`);
    await page.waitForLoadState('networkidle');
    const direct = await look(page);
    check(`${tag} a shared link to #updates opens right on it`, direct.open && direct.fits, JSON.stringify(direct));
    await page.route('**/*.mp4', (route) => route.abort());
    await page.locator('#updates .play').first().click();
    check(`${tag} a video that will not load says so and can be tried again`, await page.locator('#updates .play', { hasText: 'try again' }).first().waitFor({ timeout: 5000 }).then(() => true, () => false));
    await context.close();
  }
};
