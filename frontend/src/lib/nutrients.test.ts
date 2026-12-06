import { describe, expect, it } from "vitest";
import { INGREDIENT_ANALYSIS_NUTRIENTS, INGREDIENT_ANALYSIS_NUTRIENT_IDS } from "./nutrients";

describe("canonical ingredient assay nutrient catalogue", () => {
  it("uses unique canonical IDs and provides a Persian label for every assay option", () => {
    const ids = INGREDIENT_ANALYSIS_NUTRIENTS.map((item) => item.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(INGREDIENT_ANALYSIS_NUTRIENTS.every((item) => item.label.trim().length > 0)).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.size).toBe(ids.length);
  });

  it("does not persist legacy display aliases as nutrient IDs", () => {
    for (const legacy of ["LYSINE", "MET_CYS", "METHIONINE", "THREONINE", "VALINE", "ISOLEUCINE", "ARGININE", "TRYPTOPHAN", "LEUCINE", "PHOSPHORUS_AVAILABLE", "CHOLINE", "LINOLEIC_ACID"]) {
      expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has(legacy)).toBe(false);
    }
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AA_LYS_TOTAL")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AVAILABLE_P_BROILER")).toBe(true);
  });

  it("keeps total amino-acid identity separate from digestibility metadata", () => {
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AA_LYS_TOTAL")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("SID_LYSINE")).toBe(false);
  });
});
