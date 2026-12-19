import { expect, test } from "@playwright/test";

test("desktop opens directly into the existing-ration analysis workspace", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "تحلیل جیره موجود", level: 3 })).toBeVisible();
  await expect(page.getByLabel("سویه / لاین")).toBeVisible();
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toBeVisible();
  await expect(page.getByRole("button", { name: "اجرای تحلیل جیره موجود" })).toHaveCount(0);

  await expect(page.getByRole("button", { name: "ساخت جیره جدید" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ساخت جیره عملیاتی و مقایسه سناریوها" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "پیش‌نمایش پژوهشی غیرقابل استفاده برای تولید" })).toHaveCount(0);
  await expect(page.locator(".sidebar")).toBeHidden();
  await expect(page.locator(".mobile-bottom-nav")).toBeHidden();
  await expect(page.locator(".stats-grid")).toHaveCount(0);
  await expect(page.getByText("شروع سریع")).toHaveCount(0);
  expect(pageErrors).toEqual([]);
});

test("mobile opens directly into the same uncluttered analysis workspace", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "تحلیل جیره موجود", level: 3 })).toBeVisible();
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toBeVisible();
  await expect(page.getByRole("button", { name: "اجرای تحلیل جیره موجود" })).toHaveCount(0);
  await expect(page.getByLabel("سویه / لاین")).toBeVisible();
  await expect(page.getByRole("button", { name: "ساخت جیره جدید" })).toHaveCount(0);
  await expect(page.locator(".sidebar")).toBeHidden();
  await expect(page.locator(".mobile-bottom-nav")).toBeHidden();
  await expect(page.locator(".stats-grid")).toHaveCount(0);
});
