import { describe, expect, it } from "vitest";
import { getIngredientProfileFields } from "./ingredientProfileFields";

describe("category-specific ingredient profile fields", () => {
  it("uses cereal and protein meal quality markers for base ingredients", () => {
    const keys = getIngredientProfileFields("مواد پایه و انرژی‌زا").map((field) => field.key);
    expect(keys).toContain("crude_protein_pct");
    expect(keys).toContain("ame_kcal_kg");
    expect(keys).toContain("NDF_pct");
    expect(keys).toContain("mycotoxin_aflatoxin_ug_kg");
    expect(keys).toContain("crop_variety");
  });

  it("keeps total and available phosphorus separate for minerals", () => {
    const keys = getIngredientProfileFields("مواد معدنی").map((field) => field.key);
    expect(keys).toContain("phosphorus_total_pct");
    expect(keys).toContain("available_phosphorus_pct");
    expect(keys).toContain("chemical_identity");
    expect(keys).toContain("fluorine_mg_kg");
  });

  it("uses product potency and form for amino acids", () => {
    const fields = getIngredientProfileFields("اسیدهای آمینه");
    expect(fields.some((field) => field.key === "active_amino_acid_pct")).toBe(true);
    expect(fields.some((field) => field.key === "product_form" && field.type === "text")).toBe(true);
  });

  it("uses vitamin/mineral potency and explicit inclusion basis for premixes", () => {
    const keys = getIngredientProfileFields("مکمل‌ها و پرمیکس‌ها").map((field) => field.key);
    expect(keys).toContain("vitamin_a_iu_kg");
    expect(keys).toContain("selenium_mg_kg");
    expect(keys).toContain("recommended_inclusion_g_ton");
    expect(keys).toContain("inclusion_basis");
  });

  it("uses enzyme activity and probiotic count rather than generic nutrient fields for additives", () => {
    const keys = getIngredientProfileFields("افزودنی‌ها و آنزیم‌ها").map((field) => field.key);
    expect(keys).toContain("phytase_activity_ftu_kg");
    expect(keys).toContain("xylanase_activity_xu_kg");
    expect(keys).toContain("probiotic_cfu_g");
    expect(keys).toContain("processing_limitations");
  });
});
