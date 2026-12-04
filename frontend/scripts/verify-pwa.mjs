import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";

const dist = resolve("dist");
const worker = readFileSync(join(dist, "sw.js"), "utf8");
const match = worker.match(/const PRECACHE_URLS = (\[[\s\S]*?\]);/);
if (!match) throw new Error("Generated service worker does not declare PRECACHE_URLS.");
const urls = JSON.parse(match[1]);
if (!Array.isArray(urls) || urls.length < 5) {
  throw new Error(\`Unexpected precache URL count: \${urls?.length ?? "invalid"}\`);
}
const missing = urls.filter((url) => !existsSync(join(dist, url.replace(/^\\//, ""))));
if (missing.length) {
  throw new Error(\`Precache entries are missing from dist: \${missing.join(", ")}\`);
}
for (const required of ["/index.html", "/manifest.webmanifest", "/icons/icon.svg", "/solver-assets/highs.wasm"]) {
  if (!urls.includes(required)) throw new Error(\`Required PWA asset is not precached: \${required}\`);
}
console.log(\`PWA precache manifest verified: \${urls.length} files; all files exist in dist.\`);
