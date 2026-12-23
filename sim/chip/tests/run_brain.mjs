import { readFile } from "node:fs/promises";
import { WASI } from "node:wasi";
const [wasm, dir, file] = process.argv.slice(2);
const wasi = new WASI({ version: "preview1", args: ["brain", `/data/${file}`], preopens: { "/data": dir } });
const { instance } = await WebAssembly.instantiate(await readFile(wasm), wasi.getImportObject());
process.exitCode = wasi.start(instance);
