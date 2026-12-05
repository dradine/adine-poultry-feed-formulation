import { afterEach, describe, expect, it, vi } from "vitest";
import { localDb, markEntityConflict } from "./db";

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
