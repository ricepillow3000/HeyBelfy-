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
  const { page, context } = await visit(390, 844, 100, { forcedColors: 'active' });
  const edges = await page.evaluate(() => ['#email', '.start-menu'].map((sel) => getComputedStyle(document.querySelector(sel)).borderTopStyle));
  check('high contrast mode: the email box and the start menu have a real edge', edges.every((edge) => edge === 'solid'), edges.join());
  await context.close();
};
