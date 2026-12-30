export const everyReader = async ({ browser, base, check }) => {
  const visit = async (w, h, scale, options = {}) => {
    const context = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce', ...options });
    const page = await context.newPage();
    await page.goto(base);
    await page.evaluate((size) => { document.documentElement.style.fontSize = size; }, `${scale}%`);
    return { page, context };
  };
  for (const [w, h, scale] of [[280, 653, 100], [390, 844, 150], [390, 844, 200], [320, 568, 200]]) {
    const { page, context } = await visit(w, h, scale);
    const out = await page.evaluate(() => {
      const words = document.createRange();
      words.selectNodeContents(document.querySelector('.hero h1'));
      const parts = [['headline', words], ...[...document.querySelectorAll('.toys .toy, #letter-john .letter, #letter-john .byline > :not([hidden])')].map((el) => [el.className, el])];
      return parts.map(([name, el]) => [name, el.getBoundingClientRect()]).filter(([, r]) => r.width && (r.left < 0 || r.right > innerWidth)).map(([name, r]) => `${name} ${Math.round(r.left)} to ${Math.round(r.right)}`);
    });
    check(`${w}x${h} at ${scale}% text: the headline, the toys and john's note stay on the screen`, out.length === 0, out.join(', '));
    await context.close();
  }
  for (const [w, h, scale, why] of [[390, 844, 200, 'big text'], [320, 568, 200, 'big text'], [280, 653, 150, 'big text'], [250, 445, 100, 'a 375 phone zoomed to 150%'], [195, 422, 100, 'a 390 phone zoomed to 200%'], [160, 284, 100, 'a 320 phone zoomed to 200%']]) {
    const { page, context } = await visit(w, h, scale);
    const out = await page.evaluate(() => {
      const lines = (node) => { const r = document.createRange(); r.selectNodeContents(node); return [...r.getClientRects()].filter((b) => b.width > 1); };
      const makers = document.querySelector('.made-by a');
      const pieces = [...[...makers.querySelectorAll('img')].map((el) => el.getBoundingClientRect()), ...lines(makers.lastChild)];
      const headline = lines(document.querySelector('.hero h1'));
      const edge = document.querySelector('.welcome').getBoundingClientRect().right;
      const onIt = pieces.filter((p) => headline.some((t) => p.left < t.right && p.right > t.left && p.top < t.bottom && p.bottom > t.top)).length;
      return { onIt, outside: pieces.filter((p) => p.right > edge).length };
    });
    check(`John 2026-12-29, "fix it", ${w}x${h} at ${scale}% text, ${why}: no photo or name sits on the headline or leaves the window`, out.onIt === 0 && out.outside === 0, JSON.stringify(out));
    await context.close();
  }
  for (const [w, h] of [[430, 932], [768, 1024], [1440, 900]]) {
    const { page, context } = await visit(w, h, 100);
    const out = await page.evaluate(() => {
      const link = document.querySelector('.made-by a');
      const words = document.createRange();
      words.selectNodeContents(link.lastChild);
      const strip = link.getBoundingClientRect();
      const blank = document.querySelector('.welcome').getBoundingClientRect().right - 20;
      const mid = strip.top + strip.height / 2;
      const facesOpenIt = link.contains(document.elementFromPoint(strip.left + 20, mid));
      const blankOpensIt = link.contains(document.elementFromPoint(blank, mid));
      return { facesOpenIt, blankOpensIt, spare: Math.round(strip.right - words.getBoundingClientRect().right) };
    });
    check(`${w}x${h} the faces and names open the notes, and the empty grey next to them does nothing`, out.facesOpenIt && !out.blankOpensIt && out.spare <= 1, JSON.stringify(out));
    await context.close();
  }
  {
    const { page, context } = await visit(1440, 900, 100);
    const photo = page.locator('.desk-icons .toy-nap');
    const from = await photo.locator('img').boundingBox();
    const face = await page.locator('.made-by img').nth(1).boundingBox();
    const bar = await page.locator('.welcome > .window-bar').boundingBox();
    await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
    await page.mouse.down();
    await page.mouse.move(face.x + face.width / 2, bar.y + from.height / 2, { steps: 12 });
    await page.mouse.up();
    const out = await photo.evaluate((el) => {
      const [box, word] = ['img', 'span'].map((part) => el.querySelector(part).getBoundingClientRect());
      const strip = document.querySelector('.made-by a').getBoundingClientRect();
      const spots = [box, word].flatMap((b) => [0.15, 0.5, 0.85].flatMap((x) => [0.15, 0.5, 0.85].map((y) => [b.left + b.width * x, b.top + b.height * y])));
      const overNames = spots.filter(([x, y]) => x > strip.left && x < strip.right && y > strip.top && y < strip.bottom).length;
      return { overNames, onTop: spots.filter(([x, y]) => el.contains(document.elementFromPoint(x, y))).length, of: spots.length };
    });
    check('1440x900 a desktop photo dropped on the faces stays on top of them', out.overNames > 6 && out.onTop === out.of, JSON.stringify(out));
    await context.close();
  }
  const { page, context } = await visit(390, 844, 100, { forcedColors: 'active' });
  const edges = await page.evaluate(() => ['#email', '.start-menu'].map((sel) => getComputedStyle(document.querySelector(sel)).borderTopStyle));
  check('high contrast mode: the email box and the start menu have a real edge', edges.every((edge) => edge === 'solid'), edges.join());
  await context.close();
};
