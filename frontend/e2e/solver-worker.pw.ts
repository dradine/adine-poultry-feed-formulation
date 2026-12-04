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
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });
  context.on("serviceworker", (worker) => worker.on("console", (message) => {
    if (message.type() === "error") pageErrors.push("service worker: " + message.text());
  }));

  await page.goto("http://127.0.0.1:4173/");
  await page.waitForFunction(async () => {
    const registration = await navigator.serviceWorker.getRegistration("/");
    return Boolean(registration?.active && navigator.serviceWorker.controller);
  }, undefined, { timeout: 30_000 });

  const cacheDiagnostics = await page.evaluate(async () => {
    const keys = await caches.keys();
    const cacheName = keys.find((key) => key.startsWith("adineh-static-"));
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
    const registration = await navigator.serviceWorker.getRegistration("/");
    return {
      keys, cachedPaths, precacheUrls, statuses,
      activeScriptURL: registration?.active?.scriptURL ?? null,
      controllerScriptURL: navigator.serviceWorker.controller?.scriptURL ?? null,
      pageErrors: []
    };
  });
  console.log("PWA_CACHE_DIAGNOSTICS", JSON.stringify(cacheDiagnostics));
  const cachedPaths = cacheDiagnostics.cachedPaths;

  expect(cachedPaths, JSON.stringify({ ...cacheDiagnostics, pageErrors })).toContain("/index.html");
  expect(cachedPaths, JSON.stringify({ ...cacheDiagnostics, pageErrors })).toContain("/solver-assets/highs.wasm");
  expect(pageErrors).toEqual([]);

  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#root")).toBeAttached();
  await expect(page.locator("body")).not.toBeEmpty();
  expect(pageErrors).toEqual([]);

  await context.setOffline(false);
  await context.close();
});
