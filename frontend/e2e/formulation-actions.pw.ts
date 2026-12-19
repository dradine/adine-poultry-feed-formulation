import { expect, test } from "@playwright/test";

test("ration actions stay visible, distinguish production from research, and explain blocked gates", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") pageErrors.push(message.text());
  });

  await page.goto("/");
  await expect(page.locator(".dashboard-action")).toHaveCount(2);
  await expect(page.locator(".sidebar")).toHaveCount(0);
  await page.getByRole("button", { name: "ساخت جیره جدید", exact: true }).click();

  await expect(page.locator(".panel-heading h3")).toHaveText("ساخت جیره جدید");
  await expect(page.getByRole("button", { name: "تحلیل جیره موجود", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ساخت جیره جدید", exact: true })).toHaveCount(0);
  const operationalAction = page.getByRole("button", { name: "ساخت جیره عملیاتی و مقایسه سناریوها" });
  const researchAction = page.getByRole("button", { name: "پیش‌نمایش پژوهشی غیرقابل استفاده برای تولید" });
  await expect(operationalAction).toBeVisible();
  await expect(researchAction).toBeVisible();

  await page.getByLabel("سویه / لاین").selectOption("ARBOR_ACRES_PLUS_S");
  await expect(page.getByText(/این لاین در رجیستری شناخته شده است/)).toBeVisible();
  await page.getByLabel("سویه / لاین").selectOption("INDIAN_RIVER");
  await expect(page.getByText(/کاتالوگ مستقل ۲۰۲۲/)).toBeVisible();
  await expect(page.locator("p.field-error").filter({ hasText: "پیش‌نیازهای باقی‌مانده برای جیره عملیاتی" })).toBeVisible();

  await operationalAction.scrollIntoViewIfNeeded();
  await expect(operationalAction).toBeEnabled();
  await operationalAction.click({ timeout: 10000 });
  await expect(page.locator(".inline-message").last()).toBeVisible();
  const lotSetupAction = page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" });
  await expect(lotSetupAction).toBeVisible();
  await lotSetupAction.click();
  await expect(page.getByRole("heading", { name: "بانک مواد اولیه" }).first()).toBeVisible();
  await page.locator("summary").filter({ hasText: "بانک پژوهشی ایران" }).click();
  await expect(page.getByText("فقط پژوهشی · غیرعملیاتی")).toBeVisible();
  await expect(page.getByText(/بانک پژوهشی ایران فقط در حالت متصل به API در دسترس است/)).toBeVisible();
  await page.goto("/");
  await page.getByRole("button", { name: "تحلیل جیره موجود", exact: true }).click();

  await expect(page.locator(".panel-heading h3")).toHaveText("تحلیل جیره موجود");
  await expect(page.locator(".analysis-context-accordion > summary")).toContainText("مشخصات گله و مبنای تحلیل");
  await expect(page.locator(".analysis-context-accordion")).toHaveJSProperty("open", false);
  await expect(page.getByRole("button", { name: "تحلیل جیره موجود", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ساخت جیره جدید", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "اجرای تحلیل جیره موجود", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toBeVisible();

  await page.locator(".nav-item").filter({ hasText: "استانداردهای تغذیه‌ای" }).click();
  await expect(page.getByText("سیاست‌های مصرف مواد اولیه")).toBeVisible();
  await expect(page.getByText("دسترسی بازبینی سیاست فعال نیست")).toBeVisible();
  expect(pageErrors).toEqual([]);
});


test("mobile entry screen shows only the two primary actions", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator(".dashboard-action")).toHaveCount(2);
  await expect(page.getByRole("button", { name: "تحلیل جیره موجود" })).toBeVisible();
  await expect(page.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await expect(page.locator(".sidebar")).toHaveCount(0);
  await page.getByRole("button", { name: "تحلیل جیره موجود", exact: true }).click();
  await expect(page.locator(".panel-heading h3")).toHaveText("تحلیل جیره موجود");
  await expect(page.getByRole("button", { name: "اجرای تحلیل جیره موجود", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toBeVisible();
});
