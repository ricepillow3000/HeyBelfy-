import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';

export const readPng = (file) => decodePng(readFileSync(new URL(`../${file}`, import.meta.url)));

export const decodePng = (buf) => {
  let at = 8;
  let head;
  const data = [];
  while (at < buf.length) {
    const len = buf.readUInt32BE(at);
    const type = buf.toString('ascii', at + 4, at + 8);
    const body = buf.subarray(at + 8, at + 8 + len);
    if (type === 'IHDR') head = { w: body.readUInt32BE(0), h: body.readUInt32BE(4), depth: body[8], kind: body[9] };
    if (type === 'IDAT') data.push(body);
    at += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(data));
  const stride = head.w * 3;
  const px = Buffer.alloc(head.h * stride);
  for (let y = 0; y < head.h; y++) {
    const row = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let x = 0; x < stride; x++) {
      const a = x >= 3 ? px[y * stride + x - 3] : 0;
      const b = y ? px[(y - 1) * stride + x] : 0;
      const c = x >= 3 && y ? px[(y - 1) * stride + x - 3] : 0;
      const f = raw[y * (stride + 1)];
      const p = Math.abs(a + b - c - a) <= Math.abs(a + b - c - b) && Math.abs(a + b - c - a) <= Math.abs(a + b - c - c) ? a : Math.abs(a + b - c - b) <= Math.abs(a + b - c - c) ? b : c;
      px[y * stride + x] = (row[x] + [0, a, b, (a + b) >> 1, p][f]) & 255;
    }
  }
  const at2 = (x, y) => [...px.subarray(y * stride + x * 3, y * stride + x * 3 + 3)].map((v) => v.toString(16).padStart(2, '0')).join('');
  return { ...head, at: at2 };
};
