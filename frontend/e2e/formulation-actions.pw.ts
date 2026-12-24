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
  const localOnlyEntry = page.getByRole("button", { name: "ادامه فقط با حافظه محلی" });
  if (await localOnlyEntry.isVisible().catch(() => false)) {
    await localOnlyEntry.click();
  }
  await expect(page.getByRole("heading", { name: "آدینه", level: 1 })).toBeVisible();
  await expect(page.locator(".dashboard-actions .dashboard-action")).toHaveCount(2);
  const launcher = page.getByRole("region", { name: "انتخاب عملیات اصلی" });
  await expect(launcher.getByRole("button", { name: "تحلیل جیره موجود" })).toBeVisible();
  await expect(launcher.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await launcher.getByRole("button", { name: "تحلیل جیره موجود" }).click();

  await expect(page.getByRole("heading", { name: "تحلیل جیره موجود", level: 3 })).toBeVisible();
  await expect(page.getByText("ورود اطلاعات جیره")).toBeVisible();
  const profileStep = page.locator(".analysis-step-profile");
  const lotStep = page.locator(".analysis-step-lots");
  const compositionStep = page.locator(".analysis-step-composition");
  await expect(profileStep).toBeVisible();
  await expect(lotStep).toBeVisible();
  await expect(compositionStep).toBeVisible();
  await expect(profileStep).not.toHaveAttribute("open");
  await expect(lotStep).not.toHaveAttribute("open");
  await expect(compositionStep).toHaveAttribute("open");
  await profileStep.locator(":scope > summary").click();
  await expect(page.getByLabel("سویه / لاین")).toBeVisible();
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toHaveCount(0);

  await lotStep.locator(":scope > summary").click();
  await expect(lotStep.getByRole("button", { name: "افزودن محموله" })).toBeVisible();
  const lotAccordions = page.locator(".analysis-accordion-list");
  await expect(lotAccordions).toHaveCount(1);
  await expect(lotAccordions.locator(".analysis-accordion > summary > span")).toHaveText(rationGroups);

  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await expect(compositionEditor).toBeVisible();
  await expect(compositionEditor.getByRole("combobox", { name: "افزودن ماده به ترکیب جیره" })).toBeVisible();
  await expect(compositionEditor.getByRole("button", { name: "+ ثبت دستی ماده اولیه جدید" })).toBeVisible();
  await expect(compositionEditor.getByLabel("وزن کل بچ")).toBeVisible();
  await expect(compositionEditor.locator("section.overflow-hidden")).toHaveCount(7);
  for (const group of rationGroups) {
    await expect(compositionEditor.getByRole("button", { name: group })).toBeVisible();
  }
  const baseGroup = compositionEditor.getByRole("button", { name: "مواد پایه و انرژی‌زا" });
  await expect(baseGroup).toHaveAttribute("aria-expanded", "false");
  await baseGroup.click();
  await expect(baseGroup).toHaveAttribute("aria-expanded", "true");
  await expect(compositionEditor.getByRole("button", { name: "+ افزودن ماده جدید به این دسته" })).toBeVisible();
  await compositionEditor.getByRole("button", { name: "+ افزودن ماده جدید به این دسته" }).click();
  await expect(compositionEditor.getByText("نام ماده (اجباری)")).toBeVisible();
  await expect(compositionEditor.getByText("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)")).toBeVisible();

  const analyzeButton = page.getByRole("button", { name: "تحلیل جیره موجود (بدون تغییر فرمول)" });
  await expect(analyzeButton).toBeVisible();
  await expect(analyzeButton).toBeDisabled();
}

test("selecting a ration ingredient reveals its inputs and Persian weight/percent values convert both ways", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await compositionEditor.getByLabel("وزن کل بچ").fill("1000");
  await compositionEditor.getByRole("combobox", { name: "افزودن ماده به ترکیب جیره" }).selectOption("MAIZE_GRAIN");
  const baseGroup = compositionEditor.getByRole("button", { name: "مواد پایه و انرژی‌زا" });
  await expect(baseGroup).toHaveAttribute("aria-expanded", "true");
  const percent = compositionEditor.getByLabel("درصد ذرت دانه‌ای");
  const weight = compositionEditor.getByLabel("وزن ذرت دانه‌ای");
  await expect(percent).toBeVisible();
  await expect(weight).toBeVisible();
  await percent.fill("۶۰");
  await expect(weight).toHaveValue("600");
  await weight.fill("۵۸۸");
  await expect(percent).toHaveValue("58.8");
  await percent.fill("۵۸٫۸");
  await expect(weight).toHaveValue("588");
});

test("ration composition provides a visible return-to-home action", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await expect(editor.getByRole("button", { name: "بازگشت به صفحه اصلی" })).toBeVisible();
  await editor.getByRole("button", { name: "بازگشت به صفحه اصلی" }).click();
  await expect(page.getByRole("button", { name: "تحلیل جیره موجود" })).toBeVisible();
});

test("manual ingredient entry is directly available and soybean meal 44% can be priced in the formula", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await expect(editor.getByRole("combobox", { name: "دسته ماده جدید" })).toBeVisible();
  await editor.getByRole("combobox", { name: "دسته ماده جدید" }).selectOption("مواد پایه و انرژی‌زا");
  await editor.getByRole("button", { name: "+ ثبت دستی ماده اولیه جدید" }).click();
  await editor.getByLabel("نام ماده (اجباری)").fill("کنجاله سویا");
  await editor.getByLabel("گرید سویا (اجباری)").fill("۴۴٪");
  await editor.getByRole("button", { name: "ثبت و افزودن به ترکیب" }).click();

  await expect(editor.getByText("کنجاله سویا ۴۴٪")).toBeVisible();
  await editor.getByLabel("درصد کنجاله سویا ۴۴٪").fill("12");
  await expect(editor.getByLabel("وزن کنجاله سویا ۴۴٪")).toHaveValue("120");
  await editor.getByLabel("قیمت کنجاله سویا ۴۴٪ به تومان").fill("25000");
  await expect(editor.getByText("۳٬۰۰۰٬۰۰۰", { exact: true })).toBeVisible();
});

test("a new maize lot can be registered inline in analysis and is returned selected", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const lotStep = page.locator(".analysis-step-lots");
  await expect(lotStep).toHaveAttribute("open");
  await lotStep.getByRole("button", { name: "افزودن محموله" }).click();

  await expect(lotStep.getByLabel("ماده محموله جدید")).toBeVisible();
  await lotStep.getByLabel("ماده محموله جدید").selectOption("MAIZE_GRAIN");
  await lotStep.getByLabel("کد محموله جدید").fill("TEST-MAIZE-ANALYSIS-001");
  await lotStep.getByRole("button", { name: "ثبت و انتخاب محموله" }).click();

  await expect(lotStep.getByRole("status")).toContainText("محموله ثبت و در همین بخش انتخاب شد");
  const maizeLot = lotStep.locator(".candidate-lot-row").filter({ hasText: "TEST-MAIZE-ANALYSIS-001" });
  await expect(maizeLot).toBeVisible();
  await expect(maizeLot.locator('input[type="checkbox"]')).toBeChecked();
  await expect(lotStep.getByText("محموله ثبت و در همین بخش انتخاب شد")).toBeVisible();
});


test("build action opens the correctly labeled new-ration workspace", async ({ page }) => {
  await page.goto("/");
  const launcher = page.getByRole("region", { name: "انتخاب عملیات اصلی" });
  await expect(launcher.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await launcher.getByRole("button", { name: "ساخت جیره جدید" }).click();
  await expect(page.getByRole("heading", { name: "ساخت جیره جدید", level: 3 })).toBeVisible();
  await expect(page.getByText("ورود اطلاعات جیره")).toBeVisible();
});

test("custom ingredients can be edited, archived, restored and inspected in revision history", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await compositionEditor.getByLabel("نام ماده (اجباری)").fill("کنجاله سویا آزمایشی");
  await compositionEditor.getByLabel("گرید سویا (اجباری)").fill("۴۶٪");
  await compositionEditor.getByText("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)").click();
  await expect(compositionEditor.getByText("فعالیت اوره‌آز")).toBeVisible();
  await compositionEditor.getByRole("button", { name: "ثبت و افزودن به ترکیب" }).click();

  const manager = page.getByRole("region", { name: "مدیریت مواد شخصی" });
  await manager.getByRole("button", { name: /مواد شخصی فضای کاری/ }).click();
  await expect(manager.getByText("کنجاله سویا آزمایشی ۴۶٪")).toBeVisible();

  await manager.getByRole("button", { name: "ویرایش" }).click();
  await expect(manager.locator('input[readonly]')).toHaveValue("۴۶٪");
  await manager.getByLabel("نام ماده (اجباری)").fill("کنجاله سویا آزمایشی فرآوری‌شده ۴۶٪");
  await manager.getByRole("button", { name: "ذخیره نسخه جدید" }).click();
  await expect(manager.getByText("نسخه 2")).toBeVisible();
  await expect(compositionEditor.getByText("کنجاله سویا آزمایشی ۴۶٪")).toBeVisible();

  await manager.getByRole("button", { name: "تاریخچه نسخه‌ها" }).click();
  await expect(manager.getByText(/نسخه 2 · ویرایش/)).toBeVisible();
  await manager.getByRole("button", { name: "بایگانی", exact: true }).click();
  await expect(manager.getByText("بایگانی‌شده")).toBeVisible();
  await manager.getByRole("button", { name: "بازیابی", exact: true }).click();
  await expect(manager.getByText("بایگانی‌شده")).toHaveCount(0);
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
