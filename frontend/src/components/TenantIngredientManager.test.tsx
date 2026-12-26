import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { TenantIngredientManager, type ManagedTenantIngredient } from "./TenantIngredientManager";

const records: ManagedTenantIngredient[] = [
  {
    id: "CUSTOM_SOY_46", code: "CUSTOM_SOY_46", name: "کنجاله سویا ۴۶٪", category: "base_ingredients",
    grade: "46", manufacturer: "آزمایشی", sku: "SBM-46", aliases: ["soybean meal 46"],
    nutrient_profile: { crude_protein_pct: { value: 46, unit: "%", basis: "as_fed", evidence_status: "user_reported_unverified" } },
    scientific_status: "awaiting_review", record_version: 2, cloud: true
  },
  {
    id: "CUSTOM_MINERAL", code: "CUSTOM_MINERAL", name: "فسفات آزمایشی", category: "minerals",
    aliases: [], nutrient_profile: {}, scientific_status: "nutrient_profile_missing",
    archived_at: "2026-12-22T00:00:00.000Z", record_version: 3, cloud: false
  }
];

describe("TenantIngredientManager", () => {
  it("shows active and archived custom ingredients with non-destructive lifecycle actions", () => {
    const html = renderToStaticMarkup(createElement(TenantIngredientManager, {
      records, canManage: true, online: true, canSyncLocal: true, onSync: async () => undefined,
      onSave: async () => undefined, onArchive: async () => undefined,
      onRestore: async () => undefined, onLoadHistory: async () => []
    }));
    expect(html).toContain("پروفایل تغذیه‌ای مواد منتخب و شخصی");
    expect(html).toContain("مواد انتخاب‌شده از کاتالوگ نیز در اینجا قابل تکمیل‌اند.");
    expect(html).toContain("کنجاله سویا ۴۶٪");
    expect(html).toContain("بایگانی‌شده");
    expect(html).toContain("ویرایش");
    expect(html).toContain("بایگانی");
    expect(html).toContain("تاریخچه نسخه‌ها");
    expect(html).toContain("بازیابی");
    expect(html).toContain("ذخیره در فضای کاری");
  });

  it("does not show edit or archive actions to read-only workspace members", () => {
    const html = renderToStaticMarkup(createElement(TenantIngredientManager, {
      records: [records[0]], canManage: false, online: true,
      onSave: async () => undefined, onArchive: async () => undefined,
      onRestore: async () => undefined, onLoadHistory: async () => []
    }));
    expect(html).not.toContain(">ویرایش</button>");
    expect(html).not.toContain(">بایگانی</button>");
    expect(html).toContain("تاریخچه نسخه‌ها");
  });
});
