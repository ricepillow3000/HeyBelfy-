import { closeSync, openSync, readdirSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { WASI } from "node:wasi";

const [, , program, folder] = process.argv;
const bench = await WebAssembly.compile(await readFile(program));
for (const script of readdirSync(folder)) {
  const stdin = openSync(`${folder}/${script}`), stdout = openSync(`${folder}/${script}.out`, "w");
  const wasi = new WASI({ version: "preview1", stdin, stdout });
  if (wasi.start(await WebAssembly.instantiate(bench, wasi.getImportObject()))) throw new Error(`${script} has a word the bench doesn't know`);
  closeSync(stdin);
  closeSync(stdout);
}
