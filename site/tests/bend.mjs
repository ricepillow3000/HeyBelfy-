import { readFileSync } from 'node:fs';

const source = readFileSync(new URL('../app.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const text = source.match(/const drawnAt = \(x, y\) => \{[\s\S]*?\n\};/)[0];

export const makeDrawnAt = (bend) => new Function('bend', `${text}\nreturn drawnAt;`)(bend);

export const drawnFor = (bend) => {
  const layoutOf = makeDrawnAt(bend);
  return (x, y) => {
    let px = x;
    let py = y;
    for (let k = 0; k < 60; k++) {
      const [lx, ly] = layoutOf(px, py);
      px += x - lx;
      py += y - ly;
    }
    return [px, py];
  };
};
