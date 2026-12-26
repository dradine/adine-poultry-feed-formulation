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
  const compositionStep = page.locator(".analysis-step-composition");
  await expect(profileStep).toBeVisible();
  const rationName = page.getByLabel("نام جیره / نام گله");
  await expect(rationName).toBeVisible();
  await expect(rationName).toHaveValue("");
  await expect(rationName).toHaveAttribute("required", "");
  await expect(profileStep.getByLabel("نام جیره / نام گله")).toHaveCount(0);
  await expect(page.locator(".analysis-step-lots")).toHaveCount(0);
  await expect(page.getByText("برای روغن، نوع دقیق را انتخاب کنید: روغن سویا یا روغن پالم؛ «روغن گیاهی» عمومی به‌دلیل نامشخص بودن منبع، پروفایل مرجع خودکار ندارد.")).toBeVisible();
  await expect(compositionStep).toBeVisible();
  await expect(profileStep).not.toHaveAttribute("open");
  await expect(compositionStep).toHaveAttribute("open");
  await profileStep.locator(":scope > summary").click();
  await expect(page.getByLabel("سویه / لاین")).toBeVisible();
  await expect(page.getByRole("button", { name: "ثبت محموله و آنالیز مواد اولیه" })).toHaveCount(0);

  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await expect(compositionEditor).toBeVisible();
  await expect(compositionEditor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" })).toBeVisible();
  await expect(compositionEditor.getByLabel("نام ماده جدید")).toBeVisible();
  await expect(compositionEditor.getByLabel("وزن کل بچ")).toBeVisible();
  await expect(compositionEditor.locator("section.overflow-hidden")).toHaveCount(7);
  for (const group of rationGroups) {
    await expect(compositionEditor.getByRole("button", { name: group })).toBeVisible();
  }
  await expect(compositionEditor.getByText("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)")).toBeVisible();

  const analyzeButton = page.getByRole("button", { name: "تحلیل جیره موجود (بدون تغییر فرمول)" });
  await expect(analyzeButton).toBeVisible();
  await expect(analyzeButton).toBeDisabled();
}

test("selecting a ration ingredient reveals its inputs and Persian weight/percent values convert both ways", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await compositionEditor.getByLabel("وزن کل بچ").fill("1000");
  await compositionEditor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("MAIZE_GRAIN");
  await compositionEditor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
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
  await editor.getByLabel("نام ماده جدید").fill("کنجاله سویا");
  await editor.getByLabel("گرید ماده جدید").fill("۴۴٪");
  await editor.getByRole("button", { name: "ثبت دستی و افزودن به ترکیب" }).click();

  await expect(editor.getByText("کنجاله سویا ۴۴٪")).toBeVisible();
  await editor.getByLabel("درصد کنجاله سویا ۴۴٪").fill("12");
  await expect(editor.getByLabel("وزن کنجاله سویا ۴۴٪")).toHaveValue("120");
  await editor.getByLabel("قیمت کنجاله سویا ۴۴٪ به تومان").fill("25000");
  await expect(editor.getByText("۳٬۰۰۰٬۰۰۰", { exact: true })).toBeVisible();
});

test("existing-ration analysis has no inventory-lot selector and keeps manual ingredient entry available", async ({ page }) => {
  await openExistingRationAnalysis(page);
  await expect(page.locator(".analysis-step-lots")).toHaveCount(0);
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await expect(editor.getByLabel("نام ماده جدید")).toBeVisible();
  await expect(editor.getByLabel("وزن کل بچ")).toBeVisible();
});


test("manual nutrient data can be attached to an existing base-catalog ingredient without creating a duplicate", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await editor.getByLabel("نام ماده جدید").fill("ذرت دانه‌ای");
  await editor.getByText("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)").click();
  await editor.getByLabel("پروتئین خام (%)").fill("8.5");
  await editor.getByRole("button", { name: "ثبت دستی و افزودن به ترکیب" }).click();

  await expect(editor.getByLabel("درصد ذرت دانه‌ای")).toBeVisible();
  await expect(editor.getByText("آنالیز دستی برای این ماده ثبت شد؛ این داده هنوز تأیید آزمایشگاهی نیست.")).toBeVisible();
  await expect(editor.getByText("ذرت دانه‌ای")).toBeVisible();
});

test("existing-ration analysis enables exact-formula review from composition alone without inventory lots", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await editor.getByLabel("وزن کل بچ").fill("1000");
  await editor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("MAIZE_GRAIN");
  await editor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
  await editor.getByLabel("درصد ذرت دانه‌ای").fill("60");
  await editor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("SOYBEAN_MEAL_46");
  await editor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
  await editor.getByLabel("درصد کنجاله سویا ۴۶٪").fill("40");

  await expect(page.locator(".analysis-step-lots")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "تحلیل و دریافت گزارش جیره" })).toBeEnabled();
  await expect(page.getByRole("button", { name: "تحلیل و دریافت گزارش جیره" })).toBeVisible();
});

test("build action opens a flock-first auto-formulation workflow without manual ingredient or lot selection", async ({ page }) => {
  await page.goto("/");
  const localOnlyEntry = page.getByRole("button", { name: "ادامه فقط با حافظه محلی" });
  if (await localOnlyEntry.isVisible().catch(() => false)) await localOnlyEntry.click();
  const launcher = page.getByRole("region", { name: "انتخاب عملیات اصلی" });
  await expect(launcher.getByRole("button", { name: "ساخت جیره جدید" })).toBeVisible();
  await launcher.getByRole("button", { name: "ساخت جیره جدید" }).click();
  await expect(page.getByRole("heading", { name: "ساخت جیره جدید", level: 3 })).toBeVisible();

  const profileStep = page.locator(".analysis-step-profile");
  await expect(profileStep).toBeVisible();
  await expect(profileStep).toHaveAttribute("open", "");
  await expect(profileStep.getByLabel("سویه / لاین")).toBeVisible();
  await expect(profileStep.getByLabel("سن گله (روز)")).toBeVisible();
  await expect(profileStep.getByLabel("جنسیت")).toBeVisible();
  await expect(profileStep.getByLabel("میانگین وزن زنده فعلی (گرم)")).toHaveAttribute("required", "");
  await expect(profileStep.getByLabel("وزن هدف بازار (گرم، اختیاری)")).toHaveValue("");
  await expect(page.getByLabel("تعداد قطعه")).toBeVisible();
  await expect(page.getByLabel("تعداد قطعه")).toHaveValue("");
  await expect(page.getByLabel("قیمت هدف هر تن")).toBeVisible();
  await expect(page.getByLabel("قیمت هدف هر تن")).toHaveValue("");
  await expect(page.getByLabel("نام گله / یادداشت (اختیاری برای ساخت)")).not.toHaveAttribute("required");

  await expect(page.locator(".analysis-step-composition")).toHaveCount(0);
  await expect(page.locator(".analysis-step-lots")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "ساخت جیره خودکار" })).toBeVisible();
  await expect(page.getByRole("button", { name: "ساخت جیره پیشنهادی (پیش‌نمایش پژوهشی)" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Candidate عملیاتی (نیازمند محموله و تأیید کامل)" })).toHaveCount(0);
});

test("custom ingredients can be edited, archived, restored and inspected in revision history", async ({ page }) => {
  await openExistingRationAnalysis(page);
  const compositionEditor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await compositionEditor.getByLabel("نام ماده جدید").fill("کنجاله سویا آزمایشی");
  await compositionEditor.getByLabel("گرید ماده جدید").fill("۴۶٪");
  await compositionEditor.getByText("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)").click();
  await expect(compositionEditor.getByText("فعالیت اوره‌آز")).toBeVisible();
  await compositionEditor.getByRole("button", { name: "ثبت دستی و افزودن به ترکیب" }).click();

  const manager = page.getByRole("region", { name: "مدیریت مواد شخصی" });
  await manager.getByRole("button", { name: /پروفایل تغذیه‌ای مواد منتخب و شخصی/ }).click();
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


test("saving a draft requires and preserves the ration or flock name and exact composition", async ({ page }) => {
  await openExistingRationAnalysis(page);
  await page.getByLabel("نام جیره / نام گله").fill("گله آزمایشی سالن ۲");
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await editor.getByLabel("وزن کل بچ").fill("1000");
  await editor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("MAIZE_GRAIN");
  await editor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
  await editor.getByLabel("درصد ذرت دانه‌ای").fill("100");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();

  const drafts = page.locator(".draft-section");
  await expect(drafts.getByText("گله آزمایشی سالن ۲")).toBeVisible();
  await expect(drafts.getByText(/1 ماده/)).toBeVisible();
  await expect(page.getByText("پیش‌نویس جدید همراه با ترکیب دقیق مواد ذخیره شد")).toBeVisible();
  await expect(page.getByText(/فعلاً فقط روی این دستگاه ذخیره شد/)).toBeVisible();
});


test("selecting a legacy empty draft and saving a composition updates that same draft", async ({ page }) => {
  await openExistingRationAnalysis(page);
  await page.getByLabel("نام جیره / نام گله").fill("گله قدیمی سالن ۳");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();

  const drafts = page.locator(".draft-section");
  await expect(drafts.locator(".draft-row")).toHaveCount(1);
  const oldDraft = drafts.locator(".draft-row").filter({ hasText: "گله قدیمی سالن ۳" });
  await expect(oldDraft.getByText(/0 ماده/)).toBeVisible();
  await oldDraft.getByRole("button", { name: "بارگذاری در تحلیل" }).click();
  await expect(page.getByText(/این پیش‌نویس قدیمی ترکیب مواد ذخیره‌شده ندارد/)).toBeVisible();

  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await editor.getByLabel("وزن کل بچ").fill("1000");
  await editor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("MAIZE_GRAIN");
  await editor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
  await editor.getByLabel("درصد ذرت دانه‌ای").fill("100");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();

  await expect(drafts.locator(".draft-row")).toHaveCount(1);
  const updatedDraft = drafts.locator(".draft-row").filter({ hasText: "گله قدیمی سالن ۳" });
  await expect(updatedDraft.getByText(/1 ماده/)).toBeVisible();
  await expect(page.getByText("ترکیب و مشخصات همین پیش‌نویس ذخیره شد")).toBeVisible();
});


test("starting a fresh analysis from the home screen does not overwrite the previously selected draft", async ({ page }) => {
  await openExistingRationAnalysis(page);
  await page.getByLabel("نام جیره / نام گله").fill("گله قبلی سالن ۱");
  const editor = page.getByRole("region", { name: "ورود ترکیب جیره" });
  await editor.getByLabel("وزن کل بچ").fill("1000");
  await editor.getByRole("combobox", { name: "انتخاب ماده اولیه از فهرست" }).selectOption("MAIZE_GRAIN");
  await editor.getByRole("button", { name: "افزودن به ترکیب", exact: true }).click();
  await editor.getByLabel("درصد ذرت دانه‌ای").fill("100");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();

  const drafts = page.locator(".draft-section");
  await expect(drafts.locator(".draft-row")).toHaveCount(1);
  await page.locator(".workspace-heading").getByRole("button", { name: "بازگشت به صفحه اصلی" }).click();
  await page.getByRole("button", { name: "تحلیل جیره موجود" }).click();

  const freshName = page.getByLabel("نام جیره / نام گله");
  await expect(freshName).toHaveValue("");
  await freshName.fill("گله جدید سالن ۴");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();

  await expect(drafts.locator(".draft-row")).toHaveCount(2);
  await expect(drafts.getByText("گله قبلی سالن ۱", { exact: true })).toBeVisible();
  await expect(drafts.getByText("گله جدید سالن ۴", { exact: true })).toBeVisible();
});


test("build and analysis drafts stay in their own workspace and never appear in the other list", async ({ page }) => {
  await page.goto("/");
  const localOnlyEntry = page.getByRole("button", { name: "ادامه فقط با حافظه محلی" });
  if (await localOnlyEntry.isVisible().catch(() => false)) await localOnlyEntry.click();
  await expect(page.getByRole("heading", { name: "آدینه", level: 1 })).toBeVisible();

  await page.getByRole("button", { name: "ساخت جیره جدید" }).click();
  await expect(page.getByRole("heading", { name: "ساخت جیره جدید", level: 3 })).toBeVisible();
  await page.getByLabel("نام گله / یادداشت (اختیاری برای ساخت)").fill("پیش‌نویس ساخت مستقل");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();
  const buildDrafts = page.locator(".draft-section");
  await expect(buildDrafts.getByText("پیش‌نویس‌های ساخت جیره")).toBeVisible();
  await expect(buildDrafts.getByText("پیش‌نویس ساخت مستقل", { exact: true })).toBeVisible();
  await expect(buildDrafts.locator(".draft-row")).toHaveCount(1);

  await page.locator(".workspace-heading").getByRole("button", { name: "بازگشت به صفحه اصلی" }).click();
  await page.getByRole("button", { name: "تحلیل جیره موجود" }).click();
  await expect(page.getByRole("heading", { name: "تحلیل جیره موجود", level: 3 })).toBeVisible();
  await expect(page.getByText("پیش‌نویس‌های تحلیل جیره", { exact: true })).toHaveCount(0);
  await expect(page.getByText("پیش‌نویس ساخت مستقل", { exact: true })).toHaveCount(0);
  await page.getByLabel("نام جیره / نام گله").fill("پیش‌نویس تحلیل مستقل");
  await page.getByRole("button", { name: "ذخیره پیش‌نویس" }).click();
  const analysisDrafts = page.locator(".draft-section");
  await expect(analysisDrafts.getByText("پیش‌نویس‌های تحلیل جیره")).toBeVisible();
  await expect(analysisDrafts.getByText("پیش‌نویس تحلیل مستقل", { exact: true })).toBeVisible();
  await expect(analysisDrafts.getByText("پیش‌نویس ساخت مستقل", { exact: true })).toHaveCount(0);
  await expect(analysisDrafts.locator(".draft-row")).toHaveCount(1);

  await page.locator(".workspace-heading").getByRole("button", { name: "بازگشت به صفحه اصلی" }).click();
  await page.getByRole("button", { name: "ساخت جیره جدید" }).click();
  const reopenedBuildDrafts = page.locator(".draft-section");
  await expect(reopenedBuildDrafts.getByText("پیش‌نویس ساخت مستقل", { exact: true })).toBeVisible();
  await expect(reopenedBuildDrafts.getByText("پیش‌نویس تحلیل مستقل", { exact: true })).toHaveCount(0);
  await expect(reopenedBuildDrafts.locator(".draft-row")).toHaveCount(1);
});
