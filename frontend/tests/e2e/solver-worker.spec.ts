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
