import { describe, expect, it } from "vitest";
import loadHighs from "highs";
import { buildLpText, extractHighsInclusions, validateOfflineResult, type OfflineLpRequest } from "./solver";

describe("offline HiGHS formulation", () => {
  it("solves a synthetic least-cost blend and independently validates it", async () => {
    const request: OfflineLpRequest = {
      currency: "IRR",
      ingredients: [
        { id: "corn", costPerKg: 200, minInclusion: 0, maxInclusion: 1, nutrients: { CP: { value: 80, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null } } },
        { id: "soy", costPerKg: 500, minInclusion: 0, maxInclusion: 1, nutrients: { CP: { value: 460, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null } } }
      ],
      requirements: [{ nutrientId: "CP", lower: 180, upper: 190, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null }]
    };
    const highs = await loadHighs();
    const raw = highs.solve(buildLpText(request)) as Record<string, unknown>;
    expect(String(raw.Status ?? raw.status)).toMatch(/optimal/i);
    const columns = raw.Columns as Record<string, { Primal?: number }>;
    const inclusions = {
      corn: Number(columns.x0?.Primal),
      soy: Number(columns.x1?.Primal)
    };
    const validation = validateOfflineResult(request, inclusions);
    expect(validation.valid, JSON.stringify({ raw, inclusions, validation })).toBe(true);
    expect(validation.massBalance).toBeCloseTo(1, 8);
    expect(inclusions.soy).toBeGreaterThan(0.26);
    expect(inclusions.soy).toBeLessThan(0.27);
    expect(Number(raw.ObjectiveValue)).toBeCloseTo(278.947368, 4);
  });
});


describe("offline solver scientific guards", () => {
  it("rejects mismatched energy systems instead of mixing values", () => {
    const request: OfflineLpRequest = {
      currency: "IRR",
      ingredients: [
        { id: "a", costPerKg: 1, minInclusion: 0, maxInclusion: 1, nutrients: { ME: { value: 3000, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "ME" } } },
        { id: "b", costPerKg: 2, minInclusion: 0, maxInclusion: 1, nutrients: { ME: { value: 3200, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "AMEn" } } }
      ],
      requirements: [{ nutrientId: "ME", lower: 3000, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "ME" }]
    };
    expect(() => buildLpText(request)).toThrow(/عدم تطابق/);
  });

  it("does not interpret missing nutrient values as zero", () => {
    const request: OfflineLpRequest = {
      currency: "IRR",
      ingredients: [
        { id: "a", costPerKg: 1, minInclusion: 0, maxInclusion: 1, nutrients: {} }
      ],
      requirements: [{ nutrientId: "CP", lower: 100, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable" }]
    };
    expect(() => buildLpText(request)).toThrow(/صفر فرض نمی‌شود/);
  });
});
