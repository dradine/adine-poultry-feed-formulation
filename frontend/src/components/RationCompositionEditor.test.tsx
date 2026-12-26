import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { RationCompositionEditor, type RationCatalogIngredient } from "./RationCompositionEditor";

const catalog: RationCatalogIngredient[] = [
  { ingredient_id: "MAIZE_GRAIN", canonical_name: "ذرت دانه‌ای", ingredient_group: "grains", data_status: "مرجع علمی موجود" },
  { ingredient_id: "SOYBEAN_MEAL_44", canonical_name: "کنجاله سویا ۴۴٪", ingredient_group: "protein_meals", data_status: "نیازمند بررسی منبع" },
  { ingredient_id: "SOYBEAN_MEAL_46", canonical_name: "کنجاله سویا ۴۶٪", ingredient_group: "protein_meals", data_status: "نیازمند بررسی منبع" },
  { ingredient_id: "SOYBEAN_MEAL_48", canonical_name: "کنجاله سویا ۴۸٪", ingredient_group: "protein_meals", data_status: "نیازمند بررسی منبع" },
];

describe("RationCompositionEditor", () => {
  it("renders all seven catalog groups without requiring physical lots", () => {
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog, batchSizeKg: 1000, rows: [], onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
    }));
    for (const group of ["مواد پایه و انرژی‌زا", "مواد معدنی", "اسیدهای آمینه", "کنسانتره‌ها", "مکمل‌ها و پرمیکس‌ها", "افزودنی‌ها و آنزیم‌ها", "سایر مواد اولیه"]) {
      expect(html).toContain(group);
    }
    expect(html).toContain('aria-expanded="false"');
    expect(html).not.toContain('aria-label="درصد ذرت دانه‌ای"');
    expect(html).not.toContain('aria-label="درصد کنجاله سویا ۴۶٪"');
    expect(html).not.toContain("محموله ثبت نشده");
    expect(html).toContain("وزن کل بچ");
  });

  it("shows a real selectable catalog dropdown and visible manual entry without lot registration", () => {
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog, batchSizeKg: 1000, rows: [], onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
    }));
    expect(html).toContain('aria-label="انتخاب ماده اولیه از فهرست"');
    expect(html).toContain('<optgroup label="مواد پایه و انرژی‌زا">');
    expect(html).toContain('value="MAIZE_GRAIN"');
    expect(html).toContain('value="SOYBEAN_MEAL_46"');
    expect(html).toContain("ثبت دستی ماده اولیه جدید");
    expect(html).toContain('aria-label="نام ماده جدید"');
    expect(html).toContain("ثبت دستی و افزودن به ترکیب");
    expect(html).toContain("انتخاب از کاتالوگ مستقل از ثبت محموله است");
  });

  it("provides independent editable percent, weight and Toman price inputs", () => {
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog, batchSizeKg: 1000,
      rows: [{ ingredientId: "MAIZE_GRAIN", percent: "60", weightKg: "600", priceTomanPerKg: "12500", basis: "percent" }],
      onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
      initialExpandedGroups: ["مواد پایه و انرژی‌زا"],
    }));
    expect(html).toContain('aria-label="درصد ذرت دانه‌ای"');
    expect(html).toContain('aria-label="وزن ذرت دانه‌ای"');
    expect(html).toContain('aria-label="قیمت ذرت دانه‌ای به تومان"');
    expect(html).toContain("هزینه ردیف (تومان)");
    expect(html).toContain("جمع هزینه بچ");
    expect(html).toContain("قیمت تمام‌شده هر کیلو");
  });

  it("keeps manual ingredient registration visible independently of collapsed ingredient groups", () => {
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog, batchSizeKg: 1000,
      rows: [{ ingredientId: "MAIZE_GRAIN", percent: "60", weightKg: "600", priceTomanPerKg: "", basis: "percent" }],
      onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
      initialExpandedGroups: ["مواد پایه و انرژی‌زا"],
    }));
    expect(html).toContain("آنالیز و مشخصات تغذیه‌ای (همه اختیاری)");
    expect(html).toContain("ثبت دستی ماده اولیه جدید");
    expect(html).toContain("نام ماده (اجباری)");
    expect(html).toContain("ثبت دستی و افزودن به ترکیب");
    expect(html).toContain('aria-expanded="false"');
  });

  it("keeps archived ingredients visible in an existing formula but out of new ingredient choices", () => {
    const archived: RationCatalogIngredient = {
      ingredient_id: "CUSTOM_ARCHIVED_OIL", canonical_name: "روغن آزمایشی بایگانی‌شده",
      ingredient_group: "oils", archived: true, custom: true
    };
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog: [...catalog, archived], batchSizeKg: 1000,
      rows: [{ ingredientId: archived.ingredient_id, percent: "2", weightKg: "20", priceTomanPerKg: "", basis: "percent" }],
      onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
      initialExpandedGroups: ["مواد پایه و انرژی‌زا"],
    }));
    expect(html).toContain("روغن آزمایشی بایگانی‌شده");
    const optionMarkup = (html.match(/<option[^>]*>[\s\S]*?<\/option>/g) ?? []).join("");
    expect(optionMarkup).not.toContain("روغن آزمایشی بایگانی‌شده");
  });

  it("preserves the ingredient name snapshot on an existing ration after the catalog name changes", () => {
    const currentCatalog: RationCatalogIngredient[] = [
      { ingredient_id: "CUSTOM_SOY", canonical_name: "کنجاله سویا ۴۸٪", ingredient_group: "protein_meals", grade: "۴۸٪", custom: true }
    ];
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog: currentCatalog, batchSizeKg: 1000,
      rows: [{
        ingredientId: "CUSTOM_SOY", percent: "40", weightKg: "400", priceTomanPerKg: "", basis: "percent",
        ingredientNameSnapshot: "کنجاله سویا ۴۶٪", ingredientGroupSnapshot: "protein_meals", ingredientGradeSnapshot: "۴۶٪"
      }],
      onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
      initialExpandedGroups: ["مواد پایه و انرژی‌زا"],
    }));
    expect(html).toContain("کنجاله سویا ۴۶٪");
    expect(html).not.toContain("کنجاله سویا ۴۸٪");
  });

  it("keeps a catalog ingredient visible when nutrient data is not yet confirmed", () => {
    const html = renderToStaticMarkup(createElement(RationCompositionEditor, {
      catalog, batchSizeKg: 1000,
      rows: [{ ingredientId: "SOYBEAN_MEAL_46", percent: "40", weightKg: "400", priceTomanPerKg: "", basis: "percent" }],
      onRowsChange: () => undefined, onBatchSizeChange: () => undefined,
      initialExpandedGroups: ["مواد پایه و انرژی‌زا"],
    }));
    expect(html).toContain("کنجاله سویا ۴۶٪");
    expect(html).toContain("نیازمند بررسی منبع");
    expect(html).toContain("قیمت برخی مواد وارد نشده");
  });
});
