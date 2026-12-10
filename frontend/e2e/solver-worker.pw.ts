import { expect, test } from "@playwright/test";

test("browser worker loads the cached HiGHS WASM and solves a validated LP", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });

  await page.goto("/tests/worker-smoke.html");
  await expect(page.locator("body")).toHaveAttribute("data-result", "pass", { timeout: 30_000 });
  expect(pageErrors).toEqual([]);
  await expect(page.locator("#result")).toContainText('"status":"CANDIDATE_NOT_APPROVED"');
});


test("production PWA precaches its shell and HiGHS asset and reloads offline", async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();
  const pageErrors: string[] = [];
  const workerLogs: string[] = [];
  const failedRequests: string[] = [];
  page.on("requestfailed", (request) => failedRequests.push(request.url() + " :: " + (request.failure()?.errorText ?? "unknown")));
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });
  context.on("serviceworker", (worker) => worker.on("console", (message) => {
    workerLogs.push(message.type() + ": " + message.text());
    if (message.type() === "error") pageErrors.push("service worker: " + message.text());
  }));

  await page.goto("http://127.0.0.1:4173/");
  await page.waitForFunction(async () => {
    const registration = await navigator.serviceWorker.getRegistration("/");
    return Boolean(registration?.active && navigator.serviceWorker.controller
      && document.readyState === "complete");
  }, undefined, { timeout: 30_000 });
  const cacheReady = await page.waitForFunction(async () => {
    const registration = await navigator.serviceWorker.getRegistration("/");
    const activeScriptURL = registration?.active?.scriptURL;
    if (!activeScriptURL || navigator.serviceWorker.controller?.scriptURL !== activeScriptURL) return false;
    const cacheNames = (await caches.keys()).filter((key) => key.startsWith("adineh-static-v0.10.3-"));
    if (cacheNames.length !== 1) return false;
    const cache = await caches.open(cacheNames[0]);
    const paths = (await cache.keys()).map((request) => new URL(request.url).pathname);
    return paths.includes("/index.html");
  }, undefined, { timeout: 30_000 }).then(() => true).catch(() => false);

  const cacheDiagnostics = await page.evaluate(async () => {
    const keys = await caches.keys();
    const cacheName = keys.find((key) => key.startsWith("adineh-static-v0.10.3-"));
    const cache = cacheName ? await caches.open(cacheName) : null;
    const cachedPaths = cache
      ? (await cache.keys()).map((request) => new URL(request.url).pathname)
      : [];
    const workerText = await (await fetch("/sw.js", { cache: "no-store" })).text();
    const match = workerText.match(/const PRECACHE_URLS = (\[[\s\S]*?\]);/);
    const precacheUrls = match ? JSON.parse(match[1]) as string[] : [];
    const statuses = await Promise.all(precacheUrls.map(async (url) => {
      try { return [url, (await fetch(url, { cache: "no-store" })).status] as const; }
      catch { return [url, "network_error"] as const; }
    }));
    const wasmIdbByteLength = await new Promise<number>((resolve) => {
      const request = indexedDB.open("adineh-offline-assets-v1", 1);
      request.onsuccess = () => {
        const db = request.result;
        const transaction = db.transaction("assets", "readonly");
        const get = transaction.objectStore("assets").get("/solver-assets/highs.wasm");
        get.onsuccess = () => resolve(get.result instanceof ArrayBuffer ? get.result.byteLength : 0);
        get.onerror = () => resolve(0);
        transaction.oncomplete = () => db.close();
      };
      request.onerror = () => resolve(0);
    });
    const registration = await navigator.serviceWorker.getRegistration("/");
    return {
      keys, cachedPaths, precacheUrls, statuses, wasmIdbByteLength,
      activeScriptURL: registration?.active?.scriptURL ?? null,
      activeState: registration?.active?.state ?? null,
      controllerScriptURL: navigator.serviceWorker.controller?.scriptURL ?? null,
      hasInstallHandler: workerText.includes('addEventListener("install"'),
      hasCacheOpen: workerText.includes("caches.open")
    };
  });
  console.log("PWA_CACHE_DIAGNOSTICS", JSON.stringify({ cacheReady, ...cacheDiagnostics, workerLogs }));
  const cachedPaths = cacheDiagnostics.cachedPaths;

  expect(cacheReady, JSON.stringify(cacheDiagnostics)).toBe(true);
  expect(cachedPaths, JSON.stringify({ ...cacheDiagnostics, pageErrors })).toContain("/index.html");
  await page.waitForFunction(async () => {
    const db = await new Promise<IDBDatabase | null>((resolve) => {
      const request = indexedDB.open("adineh-offline-assets-v1", 1);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => resolve(null);
    });
    if (!db) return false;
    return await new Promise<boolean>((resolve) => {
      const transaction = db.transaction("assets", "readonly");
      const get = transaction.objectStore("assets").get("/solver-assets/highs.wasm");
      get.onsuccess = () => resolve(get.result instanceof ArrayBuffer && get.result.byteLength > 100_000);
      get.onerror = () => resolve(false);
      transaction.oncomplete = () => db.close();
    });
  }, undefined, { timeout: 30_000 });
  expect(pageErrors).toEqual([]);

  const onlineWasm = await page.evaluate(async () => {
    const response = await fetch("/solver-assets/highs.wasm");
    const bytes = await response.arrayBuffer();
    return { ok: response.ok, byteLength: bytes.byteLength };
  });
  expect(onlineWasm.ok && onlineWasm.byteLength > 100_000, JSON.stringify(onlineWasm)).toBe(true);

  await context.setOffline(true);
  const offlineWasm = await page.evaluate(async () => {
    const response = await fetch("/solver-assets/highs.wasm");
    const bytes = await response.arrayBuffer();
    return { ok: response.ok, byteLength: bytes.byteLength };
  });
  expect(offlineWasm.ok && offlineWasm.byteLength > 100_000, JSON.stringify(offlineWasm)).toBe(true);
  await page.reload();
  await expect(page.locator("#root")).toBeAttached();
  await expect(page.locator("body"), JSON.stringify({ pageErrors, failedRequests, workerLogs })).not.toBeEmpty({ timeout: 10_000 });
  expect(pageErrors, JSON.stringify({ failedRequests, workerLogs })).toEqual([]);

  await context.setOffline(false);
  await context.close();
});
