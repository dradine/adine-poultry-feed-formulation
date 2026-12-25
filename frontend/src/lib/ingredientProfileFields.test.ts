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

  it("switches the base category to soybean meal and oil quality panels by identity", () => {
    const soyKeys = getIngredientProfileFields("مواد پایه و انرژی‌زا", "کنجاله سویا ۴۶٪").map((field) => field.key);
    const oilKeys = getIngredientProfileFields("مواد پایه و انرژی‌زا", "روغن سویا").map((field) => field.key);
    expect(soyKeys).toContain("urease_activity_delta_ph");
    expect(soyKeys).toContain("koh_protein_solubility_pct");
    expect(soyKeys).toContain("trypsin_inhibitor_tiu_mg");
    expect(oilKeys).toContain("peroxide_value_meq_kg");
    expect(oilKeys).toContain("anisidine_value");
    expect(oilKeys).toContain("free_fatty_acids_pct");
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

  it("keeps total, digestible and SID amino-acid inputs distinct and non-duplicated", () => {
    const fields = getIngredientProfileFields("مواد پایه و انرژی‌زا", "کنجاله سویا ۴۶٪");
    const keys = fields.map((field) => field.key);
    expect(new Set(keys).size).toBe(keys.length);
    expect(fields.find((field) => field.key === "total_lysine_pct")?.digestibilitySystem).toBe("total");
    expect(fields.find((field) => field.key === "digestible_lysine_pct")?.digestibilitySystem).toBe("digestible");
    expect(fields.find((field) => field.key === "sid_lysine_pct")?.digestibilitySystem).toBe("SID");
    expect(keys).toContain("sid_met_cys_pct");
  });

  it("allows carrier nutrient assays for premixes and additives without duplicate fields", () => {
    for (const group of ["مکمل‌ها و پرمیکس‌ها", "افزودنی‌ها و آنزیم‌ها"]) {
      const fields = getIngredientProfileFields(group);
      const keys = fields.map((field) => field.key);
      expect(new Set(keys).size).toBe(keys.length);
      expect(keys).toContain("crude_protein_pct");
      expect(keys).toContain("amen_kcal_kg");
    }
  });

  it("recognizes custom enzyme, acidifier and vitamin premix names even when category is other", () => {
    const enzyme = getIngredientProfileFields("other", "انزیمیت").map((field) => field.key);
    const acidifier = getIngredientProfileFields("other", "فرماسید").map((field) => field.key);
    const premix = getIngredientProfileFields("other", "مکمل ویتامین").map((field) => field.key);
    expect(enzyme).toContain("phytase_activity_ftu_kg");
    expect(acidifier).toContain("active_substance_pct");
    expect(acidifier).toContain("amen_kcal_kg");
    expect(premix).toContain("vitamin_a_iu_kg");
    expect(premix).toContain("crude_protein_pct");
  });
});
