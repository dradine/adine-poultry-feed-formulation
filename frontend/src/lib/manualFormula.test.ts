import { describe, expect, it } from "vitest";
import { validateManualInclusions } from "./manualFormula";

describe("validateManualInclusions", () => {
  it("accepts an exact 100 percent formula without changing values", () => {
    const result = validateManualInclusions([
      { ingredientId: "MAIZE", lotId: "lot-1", percent: 62.5 },
      { ingredientId: "SOY", lotId: "lot-2", percent: 30 },
      { ingredientId: "OIL", lotId: "lot-3", percent: 7.5 }
    ]);
    expect(result.valid).toBe(true);
    expect(result.fractions).toEqual({ MAIZE: 0.625, SOY: 0.3, OIL: 0.075 });
    expect(result.totalPercent).toBe(100);
  });

  it("rejects a mass-balance error and never normalizes it", () => {
    const result = validateManualInclusions([
      { ingredientId: "MAIZE", lotId: "lot-1", percent: 60 },
      { ingredientId: "SOY", lotId: "lot-2", percent: 30 }
    ]);
    expect(result.valid).toBe(false);
    expect(result.totalPercent).toBe(90);
    expect(result.fractions).toEqual({ MAIZE: 0.6, SOY: 0.3 });
  });

  it("rejects duplicate ingredients, missing lots, negative and non-finite values", () => {
    expect(validateManualInclusions([
      { ingredientId: "MAIZE", lotId: "lot-1", percent: 50 },
      { ingredientId: "MAIZE", lotId: "lot-2", percent: 50 }
    ]).valid).toBe(false);
    expect(validateManualInclusions([
      { ingredientId: "SOY", lotId: "", percent: 100 }
    ]).valid).toBe(false);
    expect(validateManualInclusions([
      { ingredientId: "OIL", lotId: "lot-3", percent: -1 }
    ]).valid).toBe(false);
    expect(validateManualInclusions([
      { ingredientId: "OIL", lotId: "lot-3", percent: Number.NaN }
    ]).valid).toBe(false);
  });

  it("requires at least one row", () => {
    expect(validateManualInclusions([]).valid).toBe(false);
  });
});
