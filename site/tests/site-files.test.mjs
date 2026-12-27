import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { pathToFileURL } from 'node:url';
import { html, css, js } from './source.mjs';

const root = new URL('../', import.meta.url);
const walk = (dir = '', base = root) => readdirSync(new URL(dir, base)).filter((name) => name !== '.DS_Store').flatMap((name) => {
  const rel = `${dir}${name}`;
  return statSync(new URL(rel, base)).isDirectory() ? (['tests', 'node_modules'].includes(name) ? [] : walk(`${rel}/`, base)) : [rel];
});
const sound = readFileSync(new URL('sound.js', root), 'utf8');
const link = readFileSync(new URL('email-link.js', root), 'utf8') + readFileSync(new URL('confirm.html', root), 'utf8');
const sources = html + css + js + sound + link + [...html.matchAll(/data-video="([^"]+)"/g)].flatMap((m) => ['webm', 'mp4'].map((ext) => `${m[1]}.${ext}`)).join() + [...html.matchAll(/data-film="([^"]+)"(?: data-cut="(\w+)")?/g)].flatMap((m) => (m[2] ? [`${m[2]}.mp4`, `${m[2]}.webp`] : ['wide.mp4', 'wide.webp', 'tall.mp4', 'tall.webp']).map((end) => `${m[1]}-${end}`)).join();
const NOT_REQUESTED = new Set(['index.html', 'worker.js', 'email-check.js', 'email-link.js', 'google.js', 'wrangler.toml', '.assetsignore', '_headers', 'vendor/rive/LICENSE']);

test('the site folder holds only files the page really asks for', () => {
  const idle = walk().filter((f) => !NOT_REQUESTED.has(f) && !sources.includes(f));
  assert.deepEqual(idle, [], 'delete these, or use them: nothing in the page, the styles or the scripts names them');
});

test('the three seal photos are shipped and used, and the pixel seals his drawing replaced (John 2026-12-27) are not', () => {
  for (const kept of ['img/seal-swim.png', 'img/seal-rock.png', 'img/seal-harp-pup.png']) {
    assert.ok(existsSync(new URL(kept, root)), kept);
    assert.ok(html.includes(`src="${kept}"`), `${kept} is on the page`);
  }
  for (const gone of ['rive/sea.riv', 'rive/belfy.riv', 'img/belfy-pixel.svg']) {
    assert.ok(!existsSync(new URL(gone, root)), `${gone} is still shipped`);
    assert.ok(!sources.includes(gone), `${gone} is still asked for`);
  }
});

test('the Rive source folders stay in the repo, untouched', () => {
  for (const dir of ['belfy', 'clippings', 'sea']) assert.ok(existsSync(new URL(`../rive/${dir}/scene.rml`, root)), `rive/${dir}/scene.rml`);
});

test('every file the page asks for exists', () => {
  const asked = [...html.matchAll(/(?:src|href)="((?:img|fonts|licenses|rive|vendor)\/[^"]+)"/g)].map((m) => m[1]);
  assert.ok(asked.length >= 5);
  assert.deepEqual(asked.filter((f) => !existsSync(new URL(f, root))), []);
  for (const m of css.matchAll(/url\(((?:img|fonts)\/[^)]+)\)/g)) assert.ok(existsSync(new URL(m[1], root)), m[1]);
  for (const m of js.matchAll(/'((?:rive|vendor\/rive)\/[\w.-]+\.(?:riv|js|wasm))'/g)) assert.ok(existsSync(new URL(m[1], root)), m[1]);
});

test('the asset walk skips a Finder .DS_Store at any depth but still lists every other file, so an unused tracked asset is still caught', () => {
  const dir = mkdtempSync(`${tmpdir()}/site-walk-`);
  try {
    mkdirSync(`${dir}/img`);
    for (const f of ['.DS_Store', 'img/.DS_Store', 'img/stray.png', 'used.css']) writeFileSync(`${dir}/${f}`, '');
    assert.deepEqual(walk('', pathToFileURL(`${dir}/`)).sort(), ['img/stray.png', 'used.css']);
  } finally {
    rmSync(dir, { recursive: true });
  }
});
