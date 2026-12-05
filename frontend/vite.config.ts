import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

function adinehOfflineShell(): Plugin {
  return {
    name: "adineh-offline-shell",
    apply: "build",
    generateBundle(_options, bundle) {
      const bundledAssets = Object.keys(bundle).filter((fileName) =>
        /\.(?:js|css|html|svg|png|ico|webmanifest|wasm|json|woff2?|ttf|otf)$/i.test(fileName)
      );
      const precacheUrls = Array.from(new Set([
        "/index.html",
        ...bundledAssets.map((fileName) => "/" + fileName.replace(/^\//, "")),
        "/manifest.webmanifest",
        "/icons/icon.svg",
        "/solver-assets/highs.wasm",
      ]));
      const cacheFingerprint = JSON.stringify(precacheUrls).split("").reduce((hash, character) => Math.imul(hash ^ character.charCodeAt(0), 16777619) >>> 0, 2166136261).toString(16).padStart(8, "0");
      const worker = `const CACHE_NAME = "adineh-static-v0.10.2-${cacheFingerprint}";
const PRECACHE_URLS = ${JSON.stringify(precacheUrls)};

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await Promise.all(PRECACHE_URLS.map(async (url) => {
      const request = new Request(new URL(url, self.location.origin), { method: "GET" });
      const response = await fetch(request, { cache: "reload" });
      if (!response.ok) throw new Error("Precache failed for " + url + ": HTTP " + response.status);
      // Keep the requested stable URL as a cache key even when the dev/proxy server redirects it.
      await cache.put(request, response.clone());
      const finalUrl = response.url;
      if (finalUrl && new URL(finalUrl).pathname !== new URL(request.url).pathname) {
        await cache.put(new Request(finalUrl, { method: "GET" }), response.clone());
      }
    }));
    const cached = await cache.keys();
    const cachedPaths = cached.map((request) => new URL(request.url).pathname);
    for (const required of ["/index.html", "/solver-assets/highs.wasm"]) {
      if (!cachedPaths.includes(required)) throw new Error("Required offline asset was not cached: " + required);
    }
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((key) => key.startsWith("adineh-static-") && key !== CACHE_NAME)
      .map((key) => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (["/v1", "/rest/v1", "/auth/v1", "/storage/v1"].some((prefix) => url.pathname === prefix || url.pathname.startsWith(prefix + "/"))) return;

  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(async () => {
      const cached = await caches.match("/index.html", { ignoreVary: true });
      return cached || Response.error();
    }));
    return;
  }

  if (PRECACHE_URLS.includes(url.pathname)) {
    event.respondWith(caches.match(request, { ignoreVary: true }).then((cached) => cached || fetch(request)));
  }
});
`;
      this.emitFile({ type: "asset", fileName: "sw.js", source: worker });
    },
  };
}

export default defineConfig({
  plugins: [react(), adinehOfflineShell()],
  server: { host: "0.0.0.0", port: 5173 },
  build: { target: "es2022", sourcemap: true }
});
