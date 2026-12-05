import { afterEach, describe, expect, it, vi } from "vitest";
import { localDb, markEntityConflict, saveIngredientAnalysisLocal, saveIngredientLotLocal, saveIngredientLotPriceLocal } from "./db";

describe("markEntityConflict", () => {
  afterEach(() => vi.restoreAllMocks());

  it("marks an ingredient analysis as conflicted in the analysis store", async () => {
    const analysisUpdate = vi.spyOn(localDb.ingredientAnalyses, "update").mockResolvedValue(1);
    const draftUpdate = vi.spyOn(localDb.formulaDrafts, "update").mockResolvedValue(1);

    await markEntityConflict("ingredient_analysis", "analysis-1");

    expect(analysisUpdate).toHaveBeenCalledWith("analysis-1", { syncState: "conflict" });
    expect(draftUpdate).not.toHaveBeenCalled();
  });

  it("marks a ration draft as conflicted in the draft store", async () => {
    const analysisUpdate = vi.spyOn(localDb.ingredientAnalyses, "update").mockResolvedValue(1);
    const draftUpdate = vi.spyOn(localDb.formulaDrafts, "update").mockResolvedValue(1);

    await markEntityConflict("ration_draft", "draft-1");

    expect(draftUpdate).toHaveBeenCalledWith("draft-1", { syncState: "conflict" });
    expect(analysisUpdate).not.toHaveBeenCalled();
  });
});


describe("local scientific input validation", () => {
  const validAnalysis = {
    tenantId: "tenant-1",
    lotId: "lot-1",
    nutrientId: "CRUDE_PROTEIN",
    value: 21.5,
    unit: "%",
    basis: "as_fed" as const,
    digestibilitySystem: "not_applicable",
    energySystem: null,
    method: "laboratory",
    labName: "Lab",
    uncertainty: 0.2,
    sampleDate: "2026-12-05"
  };

  it("rejects non-finite or negative analysis values before queueing", async () => {
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, value: Number.NaN })).rejects.toThrow("متناهی");
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, value: -0.1 })).rejects.toThrow("غیرمنفی");
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, uncertainty: -0.01 })).rejects.toThrow("عدم‌قطعیت");
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, uncertainty: Number.POSITIVE_INFINITY })).rejects.toThrow("عدم‌قطعیت");
  });

  it("requires a real ISO calendar date for the sample", async () => {
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, sampleDate: "2026-02-31" })).rejects.toThrow("تاریخ نمونه‌گیری");
    await expect(saveIngredientAnalysisLocal({ ...validAnalysis, sampleDate: "05/12/2026" })).rejects.toThrow("تاریخ نمونه‌گیری");
  });

  it("rejects impossible dry-matter fractions and unsupported currencies", async () => {
    const lot = {
      tenantId: "tenant-1",
      ingredientId: "MAIZE_GRAIN",
      ingredientName: "Maize",
      lotCode: "LOT-1",
      currency: "IRR"
    };
    await expect(saveIngredientLotLocal({ ...lot, dryMatterFraction: 1.01 })).rejects.toThrow("کسر ماده خشک");
    await expect(saveIngredientLotLocal({ ...lot, currency: "XXX" })).rejects.toThrow("واحد پول");
  });
});


describe("local lot price validation", () => {
  it("rejects zero, negative, non-finite prices and unsupported currencies before database access", async () => {
    const base = { tenantId: "tenant-1", lotId: "lot-1", pricePerKg: 100, currency: "IRR" };
    await expect(saveIngredientLotPriceLocal({ ...base, pricePerKg: 0 })).rejects.toThrow("مثبت");
    await expect(saveIngredientLotPriceLocal({ ...base, pricePerKg: -1 })).rejects.toThrow("مثبت");
    await expect(saveIngredientLotPriceLocal({ ...base, pricePerKg: Number.POSITIVE_INFINITY })).rejects.toThrow("مثبت");
    await expect(saveIngredientLotPriceLocal({ ...base, currency: "XXX" })).rejects.toThrow("واحد پول");
  });
});
