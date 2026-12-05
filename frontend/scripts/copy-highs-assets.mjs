import { copyFile, mkdir } from "node:fs/promises";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const entry = require.resolve("highs");
const packageDir = dirname(entry);
const candidates = [
  join(packageDir, "highs.wasm"),
  join(packageDir, "dist", "highs.wasm"),
  join(dirname(packageDir), "highs.wasm")
];
const source = candidates.find((candidate) => existsSync(candidate));

if (!source) {
  throw new Error("Could not locate highs.wasm in the installed highs package");
}

const destination = join(process.cwd(), "public", "solver-assets", "highs.wasm");
await mkdir(dirname(destination), { recursive: true });
await copyFile(source, destination);
console.log("Prepared local HiGHS WebAssembly asset:", destination);