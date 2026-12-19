import { expect, test } from "@playwright/test";

const rationGroups = [
  "مواد پایه و انرژی‌زا",
  "مواد معدنی",
  "اسیدهای آمینه",
  "کنسانتره‌ها",
  "مکمل‌ها و پرمیکس‌ها",
  "افزودنی‌ها و آنزیم‌ها",
  "سایر مواد اولیه",
];

async function openExistingRationAnalysis(page: import("@playwright/test").Page) {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "آدینه", level: 1 })).toBeVisible();
  await expect(page.locator(".dashboard-actions .dashboard-action")).toHaveCount(2);
  const launcher = page.getByRole("region", { name: "انتخاب عملیات اصلی" });
  await expect(launcher.getByRole("button", { name: "تحلیل جیره موجود" })).toBeVisible();
  await expect(launcher.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await launcher.getByRole("button", { name: "تحلیل جیره موجود" }).click();

  await expect(page.getByRole("heading", { name: "تحلیل جیره موجود", level: 3 })).toBeVisible();
  await expect(page.getByText("ورود اطلاعات جیره")).toBeVisible();
  await expect(page.getByLabel("سویه / لاین")).toBeVisible();
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toBeVisible();

  const accordionLists = page.locator(".analysis-accordion-list");
  await expect(accordionLists).toHaveCount(2);
  for (let index = 0; index < 2; index += 1) {
    await expect(
      accordionLists.nth(index).locator(".analysis-accordion > summary > span")
    ).toHaveText(rationGroups);
  }

  const analyzeButton = page.getByRole("button", { name: "تحلیل جیره موجود (بدون تغییر فرمول)" });
  await expect(analyzeButton).toBeVisible();
  await expect(analyzeButton).toBeDisabled();
  await expect(page.getByText("برای شروع تحلیل، ابتدا محموله‌های مواد اولیه را در بانک مواد اولیه ثبت و از فهرست بالا انتخاب کنید.")).toBeVisible();
}

test("build action opens the correctly labeled new-ration workspace", async ({ page }) => {
  await page.goto("/");
  const launcher = page.getByRole("region", { name: "انتخاب عملیات اصلی" });
  await expect(launcher.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await launcher.getByRole("button", { name: "ساخت جیره جدید" }).click();
  await expect(page.getByRole("heading", { name: "ساخت جیره جدید", level: 3 })).toBeVisible();
  await expect(page.getByText("ورود اطلاعات جیره")).toBeVisible();
});

test("desktop starts with two actions and opens seven-group existing-ration analysis", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });

  await openExistingRationAnalysis(page);
  await expect(page.locator(".sidebar")).toBeHidden();
  await expect(page.locator(".mobile-bottom-nav")).toBeHidden();
  await expect(page.locator(".stats-grid")).toHaveCount(0);
  await expect(page.getByText("شروع سریع")).toHaveCount(0);
  expect(pageErrors).toEqual([]);
});

test("mobile starts with two actions and opens the same seven-group analysis", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await openExistingRationAnalysis(page);

  await expect(page.locator(".sidebar")).toBeHidden();
  await expect(page.locator(".mobile-bottom-nav")).toBeHidden();
  await expect(page.locator(".stats-grid")).toHaveCount(0);
});
