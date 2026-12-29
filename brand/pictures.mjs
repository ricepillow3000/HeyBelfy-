import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT ? pathToFileURL(process.env.PLAYWRIGHT).href : 'playwright');
const here = (path) => new URL(path, import.meta.url);
const read = (path) => readFileSync(here(path), 'utf8');
const src = (svg) => `data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}`;

const font = readFileSync(here('../site/fonts/w95fa.woff')).toString('base64');
const share = `<style>
  @font-face{font-family:W95FA;src:url(data:font/woff;base64,${font})}
  body{margin:0;width:1200px;height:630px;background:#B4BFF5;color:#141C33;font:700 50px/1.2 W95FA}
  img,p{position:absolute;margin:0}
</style>
<img src="${src(read('../site/img/wordmark.svg'))}" style="left:64px;top:150px;width:580px">
<p style="left:72px;top:368px">a floating robot seal<br>that keeps you company</p>
<img src="${src(read('belfy-logo.svg'))}" style="left:668px;top:108px;width:470px">`;
const icon = `<style>body{margin:0}img{display:block;width:180px}</style><img src="${src(read('../site/img/favicon.svg').replace(' rx="90"', ''))}">`;

const browser = await chromium.launch();
for (const [page, width, height, name] of [[share, 1200, 630, 'share.png'], [icon, 180, 180, 'apple-touch-icon.png']]) {
  const tab = await browser.newPage({ viewport: { width, height } });
  await tab.setContent(page);
  await tab.evaluate(() => document.fonts.ready.then(() => true));
  await tab.screenshot({ path: here(`../site/img/${name}`).pathname.replace(/^\/(?=\w:)/, '') });
}
await browser.close();
