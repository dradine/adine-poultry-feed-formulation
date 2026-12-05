import { describe, expect, it } from "vitest";
import loadHighs from "highs";
import { buildLpText, extractHighsInclusions, getApprovedIngredientUsePolicy, hasApprovedIngredientUsePolicies, roundInclusions, roundInclusionsForRequest, validateOfflineResult, type OfflineLpRequest } from "./solver";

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
    const inclusions = extractHighsInclusions(raw, request.ingredients);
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


describe("offline solver energy-normalized requirements", () => {
  it("solves and independently validates a digestible amino-acid to AMEn ratio", async () => {
    const request: OfflineLpRequest = {
      currency: "IRR",
      decimals: 5,
      ingredients: [
        { id: "corn", costPerKg: 100, minInclusion: 0, maxInclusion: 1, nutrients: {
          SID_LYS: { value: 2, unit: "g/kg", basis: "as_fed", digestibilitySystem: "SID", energySystem: null },
          AMEn: { value: 3000, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "AMEn" }
        } },
        { id: "soy", costPerKg: 200, minInclusion: 0, maxInclusion: 1, nutrients: {
          SID_LYS: { value: 20, unit: "g/kg", basis: "as_fed", digestibilitySystem: "SID", energySystem: null },
          AMEn: { value: 2800, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "AMEn" }
        } }
      ],
      requirements: [{
        nutrientId: "SID_LYS", lower: 5, upper: 6.5, unit: "g/1000kcal", basis: "as_fed",
        digestibilitySystem: "SID", energySystem: "AMEn",
        ratioEnergyNutrientId: "AMEn", ratioNumeratorUnit: "g/kg", ratioDenominatorUnit: "kcal/kg"
      }]
    };
    const lp = buildLpText(request);
    expect(lp).toContain("n0_SID_LYS_min");
    expect(lp).toContain("n0_SID_LYS_max");
    expect(lp).toContain("<= 0");
    const highs = await loadHighs();
    const raw = highs.solve(lp) as Record<string, unknown>;
    expect(String(raw.Status ?? raw.status)).toMatch(/optimal/i);
    const inclusions = extractHighsInclusions(raw, request.ingredients);
    const validation = validateOfflineResult(request, inclusions);
    expect(validation.valid, JSON.stringify({ raw, inclusions, validation })).toBe(true);
    expect(inclusions.soy).toBeGreaterThan(0.68);
    expect(inclusions.soy).toBeLessThan(0.69);
    expect(100 * inclusions.corn + 200 * inclusions.soy).toBeCloseTo(168.4210526, 5);
    const rounded5 = roundInclusions(inclusions, 5);
    expect(validateOfflineResult(request, rounded5).valid).toBe(false);
    const rounded8 = roundInclusions(inclusions, 8);
    expect(validateOfflineResult(request, rounded8).valid).toBe(true);
  });

  it("rejects ratio denominator metadata that does not match the selected energy system", () => {
    const request: OfflineLpRequest = {
      currency: "IRR",
      ingredients: [{
        id: "corn", costPerKg: 1, minInclusion: 0, maxInclusion: 1, nutrients: {
          SID_LYS: { value: 2, unit: "g/kg", basis: "as_fed", digestibilitySystem: "SID", energySystem: null },
          AMEn: { value: 3000, unit: "kcal/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: "ME" }
        }
      }],
      requirements: [{
        nutrientId: "SID_LYS", lower: 5, unit: "g/1000kcal", basis: "as_fed",
        digestibilitySystem: "SID", energySystem: "AMEn",
        ratioEnergyNutrientId: "AMEn", ratioNumeratorUnit: "g/kg", ratioDenominatorUnit: "kcal/kg"
      }]
    };
    expect(() => buildLpText(request)).toThrow(/عدم تطابق/);
  });
});


describe("offline inclusion precision", () => {
  it("rejects precision outside the supported 0–8 decimal range", () => {
    expect(() => roundInclusions({ corn: 0.5, soy: 0.5 }, 9)).toThrow(/بین صفر تا هشت/);
  });
});


describe("offline solver input integrity", () => {
  const validRequest = (): OfflineLpRequest => ({
    currency: "IRR",
    ingredients: [
      { id: "corn", costPerKg: 200, minInclusion: 0, maxInclusion: 1, nutrients: {
        CP: { value: 80, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null }
      } },
      { id: "soy", costPerKg: 500, minInclusion: 0, maxInclusion: 1, nutrients: {
        CP: { value: 460, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null }
      } }
    ],
    requirements: [{ nutrientId: "CP", lower: 180, upper: 190, unit: "g/kg", basis: "as_fed", digestibilitySystem: "not_applicable", energySystem: null }]
  });

  it("rejects negative costs and negative nutrient concentrations", () => {
    const negativeCost = validRequest();
    negativeCost.ingredients[0].costPerKg = -1;
    expect(() => buildLpText(negativeCost)).toThrow(/قیمت ماده اولیه/);

    const zeroCost = validRequest();
    zeroCost.ingredients[0].costPerKg = 0;
    expect(() => buildLpText(zeroCost)).toThrow(/قیمت ماده اولیه/);

    const negativeNutrient = validRequest();
    negativeNutrient.ingredients[0].nutrients.CP.value = -1;
    expect(() => buildLpText(negativeNutrient)).toThrow(/منفی/);
  });

  it("rejects duplicate ingredient identifiers and impossible mass-balance bounds", () => {
    const duplicate = validRequest();
    duplicate.ingredients[1].id = duplicate.ingredients[0].id;
    expect(() => buildLpText(duplicate)).toThrow(/غیرخالی و یکتا/);

    const impossible = validRequest();
    impossible.ingredients[0].minInclusion = 0.7;
    impossible.ingredients[1].minInclusion = 0.7;
    expect(() => buildLpText(impossible)).toThrow(/تراز جرمی/);
  });

  it("rejects unexpected ingredient keys during independent offline validation", () => {
    const request = validRequest();
    const validation = validateOfflineResult(request, { corn: 0.5, soy: 0.5, hidden: 0 });
    expect(validation.valid).toBe(false);
    expect(validation.violations).toContain("unexpected_inclusion");
  });
});


describe("offline inclusion rounding mass balance", () => {
  const request = (): OfflineLpRequest => ({
    currency: "IRR",
    ingredients: [
      { id: "a", costPerKg: 100, minInclusion: 0, maxInclusion: 1, nutrients: {} },
      { id: "b", costPerKg: 200, minInclusion: 0, maxInclusion: 1, nutrients: {} },
      { id: "c", costPerKg: 300, minInclusion: 0, maxInclusion: 1, nutrients: {} }
    ],
    requirements: []
  });

  it("adds a positive rounding residual to the cheapest feasible ingredient", () => {
    const input = request();
    const rounded = roundInclusionsForRequest(
      input,
      { a: 0.333333, b: 0.333333, c: 0.333334 },
      2
    );
    expect(rounded).toEqual({ a: 0.34, b: 0.33, c: 0.33 });
    expect(Object.values(rounded).reduce((sum, value) => sum + value, 0)).toBeCloseTo(1, 10);
  });

  it("removes a negative rounding residual from the most expensive feasible ingredient", () => {
    const input = request();
    const rounded = roundInclusionsForRequest(
      input,
      { a: 0.335, b: 0.335, c: 0.33 },
      2
    );
    expect(rounded).toEqual({ a: 0.34, b: 0.34, c: 0.32 });
    expect(Object.values(rounded).reduce((sum, value) => sum + value, 0)).toBeCloseTo(1, 10);
  });

  it("clamps only tiny negative solver noise before rounding", () => {
    const input = request();
    const rounded = roundInclusionsForRequest(
      input,
      { a: -1e-10, b: 0.5, c: 0.5000000001 },
      2
    );
    expect(rounded).toEqual({ a: 0, b: 0.5, c: 0.5 });
    expect(Object.values(rounded).reduce((sum, value) => sum + value, 0)).toBeCloseTo(1, 10);
  });

  it("does not break ingredient bounds when no rounded mass-balanced vector is feasible", () => {
    const input = request();
    input.ingredients[0].maxInclusion = 0.333333;
    input.ingredients[1].maxInclusion = 0.333333;
    input.ingredients[2].maxInclusion = 0.333334;
    const rounded = roundInclusionsForRequest(
      input,
      { a: 0.333333, b: 0.333333, c: 0.333334 },
      2
    );
    expect(rounded).toEqual({ a: 0.33, b: 0.33, c: 0.33 });
    expect(Object.values(rounded).reduce((sum, value) => sum + value, 0)).toBeCloseTo(0.99, 10);
  });
});


describe("approved ingredient-use policy gate", () => {
  const validPolicy = {
    ingredient_id: "MAIZE_GRAIN",
    policy_id: "BROILER_MAIZE_V1",
    policy_version: "1.0.0",
    approval_status: "approved",
    license_status: "commercial_permitted",
    scope_match: true,
    min_inclusion: 0.05,
    max_inclusion: 0.65,
    source_version_id: "source-version-1",
    evidence_locator: "Table 4, page 18",
    scope_fingerprint: "sha256:scope"
  };

  it("accepts exactly one approved, scope-matched policy with evidence", () => {
    expect(getApprovedIngredientUsePolicy([validPolicy], "MAIZE_GRAIN")).toEqual({
      policyId: "BROILER_MAIZE_V1",
      policyVersion: "1.0.0",
      minInclusion: 0.05,
      maxInclusion: 0.65,
      sourceVersionId: "source-version-1",
      evidenceLocator: "Table 4, page 18",
      scopeFingerprint: "sha256:scope",
      licenseStatus: "commercial_permitted"
    });
    expect(hasApprovedIngredientUsePolicies(["MAIZE_GRAIN"], [validPolicy])).toBe(true);
  });

  it.each(["unknown", "research_only", "non_commercial", "commercial_permitted", "public_domain"])(
    "preserves %s license metadata without treating it as an inclusion-policy gate",
    (licenseStatus) => {
      const policy = getApprovedIngredientUsePolicy(
        [{ ...validPolicy, license_status: licenseStatus }],
        "MAIZE_GRAIN"
      );
      expect(policy?.licenseStatus).toBe(licenseStatus);
      expect(hasApprovedIngredientUsePolicies(
        ["MAIZE_GRAIN"],
        [{ ...validPolicy, license_status: licenseStatus }]
      )).toBe(true);
    }
  );

  it.each([
    ["missing policy", []],
    ["draft policy", [{ ...validPolicy, approval_status: "draft" }]],
    ["non-matching scope", [{ ...validPolicy, scope_match: false }]],
    ["missing source version", [{ ...validPolicy, source_version_id: "" }]],
    ["missing evidence locator", [{ ...validPolicy, evidence_locator: "" }]],
    ["invalid minimum", [{ ...validPolicy, min_inclusion: -0.01 }]],
    ["invalid maximum", [{ ...validPolicy, max_inclusion: 1.01 }]],
    ["inverted bounds", [{ ...validPolicy, min_inclusion: 0.7, max_inclusion: 0.6 }]],
    ["ambiguous duplicate policies", [validPolicy, validPolicy]]
  ])("blocks %s", (_label, rows) => {
    expect(getApprovedIngredientUsePolicy(rows, "MAIZE_GRAIN")).toBeNull();
    expect(hasApprovedIngredientUsePolicies(["MAIZE_GRAIN"], rows)).toBe(false);
  });

  it("requires a policy for every selected ingredient", () => {
    expect(hasApprovedIngredientUsePolicies(["MAIZE_GRAIN", "SOYBEAN_MEAL"], [validPolicy])).toBe(false);
  });
});
