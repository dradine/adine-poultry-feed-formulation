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

  await page.goto("http://127.0.0.1:4173/");
  await page.waitForFunction(async () => {
    const registration = await navigator.serviceWorker.getRegistration("/");
    const keys = await caches.keys();
    const cacheName = keys.find((key) => key.startsWith("adineh-static-"));
    if (!registration?.active || !navigator.serviceWorker.controller || !cacheName) return false;
    const cache = await caches.open(cacheName);
    const paths = (await cache.keys()).map((request) => new URL(request.url).pathname);
    return paths.includes("/index.html") && paths.includes("/solver-assets/highs.wasm");
  }, { timeout: 30_000 });

  const cachedPaths = await page.evaluate(async () => {
    const keys = await caches.keys();
    const cacheName = keys.find((key) => key.startsWith("adineh-static-"));
    if (!cacheName) return [];
    const cache = await caches.open(cacheName);
    const requests = await cache.keys();
    return requests.map((request) => new URL(request.url).pathname);
  });

  expect(cachedPaths).toContain("/index.html");
  expect(cachedPaths).toContain("/solver-assets/highs.wasm");
  expect(pageErrors).toEqual([]);

  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#root")).toBeAttached();
  await expect(page.locator("body")).not.toBeEmpty();
  expect(pageErrors).toEqual([]);

  await context.setOffline(false);
  await context.close();
});
