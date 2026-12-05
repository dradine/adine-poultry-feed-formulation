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

function openOfflineAssetDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("adineh-offline-assets-v1", 1);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains("assets")) request.result.createObjectStore("assets");
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("Could not open offline asset database"));
  });
}

async function storeWasm(key, buffer) {
  const db = await openOfflineAssetDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("assets", "readwrite");
    transaction.objectStore("assets").put(buffer, key);
    transaction.oncomplete = () => { db.close(); resolve(); };
    transaction.onerror = () => { db.close(); reject(transaction.error || new Error("Could not store WASM asset")); };
    transaction.onabort = () => { db.close(); reject(transaction.error || new Error("WASM asset transaction aborted")); };
  });
}

async function readWasm(key) {
  const db = await openOfflineAssetDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("assets", "readonly");
    const request = transaction.objectStore("assets").get(key);
    request.onsuccess = () => resolve(request.result instanceof ArrayBuffer ? request.result : null);
    request.onerror = () => reject(request.error || new Error("Could not read offline WASM asset"));
    transaction.oncomplete = () => db.close();
    transaction.onerror = () => { db.close(); reject(transaction.error || new Error("Could not read offline WASM asset")); };
  });
}

function wasmResponse(buffer) {
  return new Response(buffer, { headers: { "Content-Type": "application/wasm", "Cache-Control": "no-store" } });
}

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    try {
      const cache = await caches.open(CACHE_NAME);
      const shellUrls = PRECACHE_URLS.filter((url) => !url.endsWith(".wasm"));
      const wasmUrls = PRECACHE_URLS.filter((url) => url.endsWith(".wasm"));
      await Promise.all(shellUrls.map(async (url) => {
        const request = new Request(new URL(url, self.location.origin), { method: "GET" });
        const response = await fetch(request, { cache: "reload" });
        if (!response.ok) throw new Error("Precache failed for " + url + ": HTTP " + response.status);
        await cache.put(request, response.clone());
        const finalUrl = response.url;
        if (finalUrl && new URL(finalUrl).pathname !== new URL(request.url).pathname) {
          await cache.put(new Request(finalUrl, { method: "GET" }), response.clone());
        }
      }));
      for (const url of wasmUrls) {
        const request = new Request(new URL(url, self.location.origin), { method: "GET" });
        const response = await fetch(request, { cache: "reload" });
        if (!response.ok) throw new Error("WASM precache fetch failed for " + url + ": HTTP " + response.status);
        const buffer = await response.arrayBuffer();
        if (buffer.byteLength < 100000) throw new Error("WASM precache payload is unexpectedly small for " + url);
        await storeWasm(url, buffer);
        const finalUrl = response.url;
        if (finalUrl && new URL(finalUrl).pathname !== new URL(request.url).pathname) {
          await storeWasm(new URL(finalUrl).pathname, buffer);
        }
      }
      const cached = await cache.keys();
      const cachedPaths = cached.map((request) => new URL(request.url).pathname);
      if (!cachedPaths.includes("/index.html")) throw new Error("Required offline shell was not cached");
      await self.skipWaiting();
    } catch (error) {
      console.error("Adineh PWA install/precache failed", error);
      throw error;
    }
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

  if (url.pathname.endsWith(".wasm")) {
    event.respondWith((async () => {
      const cached = await caches.match(request, { ignoreVary: true });
      if (cached) return cached;
      const stored = await readWasm(url.pathname);
      if (stored) return wasmResponse(stored);
      try {
        const response = await fetch(request);
        if (response.ok) {
          const buffer = await response.clone().arrayBuffer();
          await storeWasm(url.pathname, buffer);
        }
        return response;
      } catch {
        const fallback = await readWasm(url.pathname);
        return fallback ? wasmResponse(fallback) : Response.error();
      }
    })());
    return;
  }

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
