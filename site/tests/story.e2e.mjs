const SIZES = [[1440, 900], [1280, 640], [768, 1024], [390, 844], [360, 800], [320, 568]];

const pieces = (page) => page.evaluate(() => {
  const visit = document.querySelector('.visit');
  const box = (el) => el.getBoundingClientRect();
  const inside = (a, b) => a.left >= b.left && a.right <= b.right && a.top >= b.top && a.bottom <= b.bottom;
  const steps = [...visit.children].map((li) => ({ room: box(li.querySelector('.place')), words: box(li.querySelector('p')), row: box(li) }));
  const drawn = [...visit.querySelectorAll('.belfy-px, .person, .phone, .fish')].map((el) => ({ name: el.className, box: box(el), room: box(el.closest('.place')) }));
  const touching = drawn.flatMap((a, i) => drawn.slice(i + 1).filter((b) => a.box.right > b.box.left && a.box.left < b.box.right && a.box.bottom > b.box.top && a.box.top < b.box.bottom).map((b) => `${a.name} and ${b.name}`));
  const cut = drawn.filter((d) => !inside(d.box, d.room)).map((d) => d.name);
  const reply = visit.querySelector('.reply');
  const near = box(visit.querySelector('.near'));
  const last = box(reply.parentElement);
  const note = box(reply);
  const screen = { left: near.left + near.width * 0.13, right: near.left + near.width * 0.79, top: near.top + near.height * 0.16, bottom: last.bottom };
  const text = document.createRange();
  text.selectNodeContents(reply);
  const spill = [...document.querySelectorAll('.tile-problem .tile-body *, .tile-far .say *, .visit p, .reply, .phone span')].filter((el) => el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).display !== 'inline').map((el) => el.className || el.tagName);
  return { touching, cut, spill, fits: inside(note, screen) && inside(note, last), wordsFit: inside(box(text), note), beside: steps.every((s) => s.words.left >= s.room.right && s.words.top >= s.row.top - 1 && s.words.bottom <= s.row.bottom + 1), order: steps.every((s, k) => !k || s.row.top >= steps[k - 1].row.bottom), gaps: steps.map((s) => Math.round(s.row.height - s.room.height)), middle: [Math.abs((note.left + note.right - screen.left - screen.right) / 2), Math.abs((note.top + note.bottom - screen.top - screen.bottom) / 2)].map(Math.round), plain: new Set([...visit.querySelectorAll('p')].flatMap((el) => [getComputedStyle(el), getComputedStyle(el, '::before')]).map((c) => [c.fontFamily, c.fontSize, c.fontWeight, c.color, c.textShadow, c.letterSpacing].join())).size, sideways: document.documentElement.scrollWidth - innerWidth, seen: ['.fish', '.reply', 'li:last-child'].map((sel) => getComputedStyle(visit.querySelector(sel)).opacity).join(), lines: reply.innerText.trim() };
});

export const story = async ({ browser, base, check }) => {
  for (const [w, h] of SIZES) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce' });
    const page = await context.newPage();
    await page.goto(base);
    await page.locator('.visit').scrollIntoViewIfNeeded();
    await page.waitForFunction(() => [...document.querySelectorAll('.tile-problem img, .visit img')].every((i) => i.complete && i.naturalWidth > 0));
    const g = await pieces(page);
    check(`${w}x${h} the fix: three steps run down in order, each with its words beside its own picture, and no drawing is cut or touches another`, g.order && g.beside && !g.touching.length && !g.cut.length && g.gaps.every((gap) => gap <= 1), JSON.stringify(g));
    check(`${w}x${h} John 2026-12-27, "one same letter font": the numbers and words of the steps share one font, size, weight and color`, g.plain === 1, JSON.stringify(g));
    check(`${w}x${h} John 2026-12-27, "not even fitting the phone": the whole notification sits in the middle of the phone screen, and its words inside the notification`, g.fits && g.wordsFit && Math.max(...g.middle) <= 3, JSON.stringify(g));
    check(`${w}x${h} the problem and the fix: no word spills out of its box and the page never scrolls sideways`, !g.spill.length && g.sideways <= 0, JSON.stringify(g));
    check(`${w}x${h} the fix, reduced motion: the whole story shows at once, still, with the notification from belfy`, g.seen === '1,1,1' && g.lines === 'duncan is playing drums!', JSON.stringify(g));
    await context.close();
  }
  for (const [w, h] of [[1440, 900], [390, 844], [844, 390]]) {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'no-preference' });
    const page = await context.newPage();
    await page.goto(base);
    const early = await page.evaluate(() => getComputedStyle(document.querySelector('.string')).opacity);
    await page.locator('.visit li').nth(1).evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await page.waitForFunction(() => document.querySelector('.visit').classList.contains('in'), null, { timeout: 5000 });
    const trip = await page.evaluate(() => {
      const visit = document.querySelector('.visit');
      const moves = visit.getAnimations({ subtree: true }).filter((a) => ['swim', 'arrive', 'buzz'].includes(a.animationName));
      moves.forEach((a) => a.pause());
      const show = ['.fish', 'li:nth-child(2)', 'li:nth-child(3)', '.reply'];
      const starts = show.map((sel) => Array.from({ length: 61 }, (_, i) => i * 100).find((ms) => { moves.forEach((a) => { a.currentTime = ms; }); return Number(getComputedStyle(visit.querySelector(sel)).opacity) > 0; }));
      return { names: moves.map((a) => a.animationName).sort(), starts, ends: Math.max(...moves.map((a) => a.effect.getComputedTiming().endTime)), once: moves.every((a) => a.effect.getComputedTiming().iterations === 1) };
    });
    const bumps = await page.evaluate(() => {
      const visit = document.querySelector('.visit');
      const moves = visit.getAnimations({ subtree: true }).filter((a) => ['swim', 'arrive', 'buzz', 'near'].includes(a.animationName));
      moves.forEach((a) => a.pause());
      const box = (el) => el.getBoundingClientRect();
      const hit = (a, b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom;
      return Array.from({ length: 61 }, (_, i) => i * 100).flatMap((ms) => {
        moves.forEach((a) => { a.currentTime = ms; });
        const seals = [...visit.querySelectorAll('.belfy-px')].map(box);
        return [...visit.querySelectorAll('.fish, .person, .reply')].filter((el) => getComputedStyle(el).opacity > 0 && seals.some((seal) => hit(seal, box(el)))).map((el) => `${el.className} at ${ms}ms`);
      });
    });
    check(`${w}x${h} no seal is touched by the fish, a card, the notification or duncan at any moment of the trip`, !bumps.length, bumps.join());
    check(`${w}x${h} the steps play once and in order: the fish, duncan's home, her phone, then the notification last, in 5 seconds at most`, trip.names.join() === 'arrive,arrive,buzz,swim' && trip.once && trip.starts[1] < trip.starts[2] && trip.starts[0] < trip.starts[2] && trip.starts[2] < trip.starts[3] && trip.ends <= 5000, JSON.stringify(trip));
    const lines = await page.evaluate(() => {
      const far = document.querySelector('.tile-far');
      const moves = far.getAnimations({ subtree: true }).filter((a) => ['swim', 'arrive', 'buzz', 'trail'].includes(a.animationName));
      moves.forEach((a) => a.pause());
      const [string, fish, home] = ['.string', '.fish', '.visit li:last-child'].map((sel) => far.querySelector(sel));
      return Array.from({ length: 101 }, (_, i) => i * 50).map((ms) => {
        moves.forEach((a) => { a.currentTime = ms; });
        const cut = getComputedStyle(string).clipPath.match(/inset\(\S+ \S+ ([\d.]+)%/);
        const down = 1 - (cut ? Number(cut[1]) : 0) / 100;
        const box = string.getBoundingClientRect();
        const swim = fish.getBoundingClientRect();
        const room = fish.closest('.place');
        const wall = room.getBoundingClientRect();
        const cropped = getComputedStyle(room).overflowY !== 'visible' && Number(getComputedStyle(fish).opacity) > 0 && swim.top < wall.top;
        return { ms, down, hidden: cropped, ahead: down > 0.307 && down < 0.4 && box.top + box.height * down > swim.bottom, home: Number(getComputedStyle(home).opacity), fish: swim.top };
      });
    });
    const landed = lines.find((l) => Math.abs(l.fish - lines.at(-1).fish) < 0.5);
    check(`${w}x${h} John 2026-12-27, "it's like the first thing I see": no dotted line shows before the comic starts`, early === '0' && lines[0].down <= 0.307, JSON.stringify([early, lines[0]]));
    check(`${w}x${h} John 2026-12-27, "the lines will follow that transition at the same time": the first line stays behind the fish and is whole when the fish lands`, lines.every((l) => !l.ahead) && landed.down >= 0.352 && landed.down <= 0.616, JSON.stringify([lines.filter((l) => l.ahead), landed]));
    check(`${w}x${h} you can see the fish swim all the way from her phone to duncan's home`, lines.every((l) => !l.hidden), JSON.stringify(lines.filter((l) => l.hidden).slice(0, 1)));
    check(`${w}x${h} the second line draws itself while her phone fades in, and is whole at the end`, lines.every((l) => l.down <= 0.616 || l.home > 0) && lines.at(-1).down >= 0.672, JSON.stringify(lines.filter((l) => l.down > 0.616 && !l.home).slice(0, 2)));
    const again = await page.evaluate(() => {
      const moves = document.querySelector('.tile-far').getAnimations({ subtree: true }).filter((a) => ['swim', 'arrive', 'buzz', 'trail'].includes(a.animationName));
      moves.forEach((a) => a.finish());
      return moves.length;
    });
    await page.locator('.phone').click();
    const sent = await page.evaluate(() => document.querySelector('.tile-far').getAnimations({ subtree: true }).filter((a) => ['swim', 'arrive', 'buzz', 'trail'].includes(a.animationName)).map((a) => a.playState));
    check(`${w}x${h} a tap on send plays the trip again`, again === 5 && sent.length === 5 && sent.every((state) => state === 'running'), JSON.stringify({ again, sent }));
    await context.close();
  }
};
