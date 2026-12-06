import { describe, expect, it } from "vitest";
import { INGREDIENT_ANALYSIS_NUTRIENTS, INGREDIENT_ANALYSIS_NUTRIENT_IDS } from "./nutrients";

describe("canonical ingredient assay nutrient catalogue", () => {
  it("uses unique canonical IDs and provides a Persian label for every assay option", () => {
    const ids = INGREDIENT_ANALYSIS_NUTRIENTS.map((item) => item.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(INGREDIENT_ANALYSIS_NUTRIENTS.every((item) => item.label.trim().length > 0)).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.size).toBe(ids.length);
  });

  it("keeps total nutrient IDs distinct from the active optimizer's explicit SID aliases", () => {
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AA_LYS_TOTAL")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("LYSINE")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AVAILABLE_P_BROILER")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("PHOSPHORUS_AVAILABLE")).toBe(false);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("CHOLINE")).toBe(false);
    expect(INGREDIENT_ANALYSIS_NUTRIENTS.find((item) => item.id === "AA_LYS_TOTAL")?.label).toContain("کل");
    expect(INGREDIENT_ANALYSIS_NUTRIENTS.find((item) => item.id === "LYSINE")?.label).toContain("SID");
  });

  it("keeps total amino-acid identity separate from digestibility metadata", () => {
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("AA_LYS_TOTAL")).toBe(true);
    expect(INGREDIENT_ANALYSIS_NUTRIENT_IDS.has("SID_LYSINE")).toBe(false);
  });
});
