import { describe, expect, it } from "vitest";
import { buildResearchCandidateInputs } from "./researchCandidate";

describe("catalog-based research candidate inputs", () => {
  it("uses only shared as-fed values and converts Toman prices to IRR", () => {
    const result = buildResearchCandidateInputs({
      rows: [
        { ingredientId: "MAIZE_GRAIN", priceTomanPerKg: "۱۲,۰۰۰" },
        { ingredientId: "SOYBEAN_MEAL_46", priceTomanPerKg: "25,000" },
      ],
      catalog: [
        { ingredient_id: "MAIZE_GRAIN", canonical_name: "ذرت" },
        { ingredient_id: "SOYBEAN_MEAL_46", canonical_name: "کنجاله سویا ۴۶٪" },
      ],
      tenantRecords: [
        { code: "MAIZE_GRAIN", record_version: 2, nutrient_profile: {
          crude_protein_pct: { value: 8, unit: "%", basis: "as_fed" },
          amen_kcal_kg: { value: 3300, unit: "kcal/kg", basis: "as_fed" },
        } },
        { code: "SOYBEAN_MEAL_46", record_version: 1, nutrient_profile: {
          crude_protein_pct: { value: 46, unit: "%", basis: "as_fed" },
          amen_kcal_kg: { value: 2200, unit: "kcal/kg", basis: "as_fed" },
        } },
      ],
      decisions: [
        { nutrient_id: "CRUDE_PROTEIN", unit: "g/kg", basis: "as_fed", lower_value: 180 },
        { nutrient_id: "AMEn", unit: "kcal/kg", basis: "as_fed", lower_value: 3000 },
        { nutrient_id: "CALCIUM_TOTAL", unit: "g/kg", basis: "as_fed", lower_value: 8 },
      ],
    });
    expect(result.supportedDecisions.map((item) => item.nutrient_id)).toEqual(["CRUDE_PROTEIN", "AMEn"]);
    expect(result.omittedRequirementIds).toEqual(["CALCIUM_TOTAL"]);
    expect(result.ingredients[0].nutrients.CRUDE_PROTEIN.value).toBe(80);
    expect(result.ingredients[1].nutrients.CRUDE_PROTEIN.value).toBe(460);
    expect(result.ingredients[0].cost_per_kg).toBe(120000);
    expect(result.ingredients[1].cost_per_kg).toBe(250000);
    expect(result.ingredients[0].cost_currency).toBe("IRR");
    expect(result.missingByIngredient[0].missingNutrientIds).toEqual(["CALCIUM_TOTAL"]);
  });

  it("never treats missing or dry-matter values as zero or as-fed values", () => {
    const result = buildResearchCandidateInputs({
      rows: [
        { ingredientId: "A", priceTomanPerKg: "1000" },
        { ingredientId: "B", priceTomanPerKg: "1000" },
      ],
      catalog: [],
      tenantRecords: [
        { code: "A", nutrient_profile: { crude_protein_pct: { value: 20, unit: "%", basis: "dry_matter" } } },
        { code: "B", nutrient_profile: {} },
      ],
      decisions: [{ nutrient_id: "CRUDE_PROTEIN", unit: "g/kg", basis: "as_fed", lower_value: 180 }],
    });
    expect(result.supportedDecisions).toHaveLength(0);
    expect(result.omittedRequirementIds).toEqual(["CRUDE_PROTEIN"]);
    expect(result.ingredients[0].nutrients).toEqual({});
    expect(result.ingredients[1].nutrients).toEqual({});
  });

  it("reports missing prices and duplicate ingredient identities without inventing values", () => {
    const result = buildResearchCandidateInputs({
      rows: [
        { ingredientId: "A", priceTomanPerKg: "" },
        { ingredientId: "A", priceTomanPerKg: "0" },
      ],
      catalog: [{ ingredient_id: "A", canonical_name: "A" }],
      tenantRecords: [],
      decisions: [],
    });
    expect(result.missingPrices).toEqual(["A"]);
    expect(result.duplicateIds).toEqual(["A"]);
    expect(result.ingredients[0].cost_per_kg).toBeNull();
  });

  it("does not coerce null or blank nutrient entries to zero", () => {
    const result = buildResearchCandidateInputs({
      rows: [
        { ingredientId: "A", priceTomanPerKg: "1000" },
        { ingredientId: "B", priceTomanPerKg: "1000" },
      ],
      catalog: [],
      tenantRecords: [
        { code: "A", nutrient_profile: { crude_protein_pct: { value: null, unit: "%", basis: "as_fed" } } },
        { code: "B", nutrient_profile: { crude_protein_pct: { value: "", unit: "%", basis: "as_fed" } } },
      ],
      decisions: [{ nutrient_id: "CRUDE_PROTEIN", unit: "g/kg", basis: "as_fed", lower_value: 180 }],
    });
    expect(result.supportedDecisions).toHaveLength(0);
    expect(result.ingredients.every((item) => Object.keys(item.nutrients).length === 0)).toBe(true);
  });


  it("rejects stale ingredient IDs not present in the catalog or tenant ingredient records", () => {
    const result = buildResearchCandidateInputs({
      rows: [{ ingredientId: "STALE", priceTomanPerKg: "1000" }],
      catalog: [],
      tenantRecords: [],
      decisions: [],
    });
    expect(result.unknownIngredientIds).toEqual(["STALE"]);
  });


  it("does not turn informational nutrient values into optimization constraints", () => {
    const result = buildResearchCandidateInputs({
      rows: [
        { ingredientId: "A", priceTomanPerKg: "1000" },
        { ingredientId: "B", priceTomanPerKg: "1000" },
      ],
      catalog: [],
      tenantRecords: [
        { code: "A", nutrient_profile: { crude_protein_pct: { value: 20, unit: "%", basis: "as_fed" } } },
        { code: "B", nutrient_profile: { crude_protein_pct: { value: 22, unit: "%", basis: "as_fed" } } },
      ],
      decisions: [
        { nutrient_id: "CRUDE_PROTEIN", unit: "g/kg", basis: "as_fed", lower_value: 180, constraint_role: "minimum" },
        { nutrient_id: "ASH", unit: "g/kg", basis: "as_fed", target_value: 60, constraint_role: "informational" },
      ],
    });
    expect(result.supportedDecisions.map((item) => item.nutrient_id)).toEqual(["CRUDE_PROTEIN"]);
    expect(result.omittedRequirementIds).toEqual([]);
  });

});
