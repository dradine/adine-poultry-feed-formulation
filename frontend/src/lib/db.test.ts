import { afterEach, describe, expect, it, vi } from "vitest";
import { localDb, markEntityConflict, mergeWorkspaceSyncSnapshot, saveIngredientAnalysisLocal, saveIngredientLotLocal, saveIngredientLotPriceLocal, queueDeleteFormulaDraftLocal, getLocalFormulaDrafts } from "./db";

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


describe("cloud workspace snapshot merge", () => {
  afterEach(() => vi.restoreAllMocks());

  it("hydrates verified lot, active price and assay rows into the local tenant cache", async () => {
    const emptyRows = { equals: () => ({ toArray: async () => [] }) };
    vi.spyOn(localDb.outbox, "where").mockReturnValue(emptyRows as never);
    vi.spyOn(localDb.ingredientLots, "where").mockReturnValue(emptyRows as never);
    vi.spyOn(localDb.ingredientAnalyses, "where").mockReturnValue(emptyRows as never);
    vi.spyOn(localDb.formulaDrafts, "where").mockReturnValue(emptyRows as never);
    const catalogPut = vi.spyOn(localDb.ingredients, "bulkPut").mockResolvedValue([] as never);
    const lotsPut = vi.spyOn(localDb.ingredientLots, "bulkPut").mockResolvedValue([] as never);
    const analysesPut = vi.spyOn(localDb.ingredientAnalyses, "bulkPut").mockResolvedValue([] as never);
    const draftsPut = vi.spyOn(localDb.formulaDrafts, "bulkPut").mockResolvedValue([] as never);
    vi.spyOn(localDb.ingredientLots, "bulkDelete").mockResolvedValue(undefined);
    vi.spyOn(localDb.formulaDrafts, "bulkDelete").mockResolvedValue(undefined);
    vi.spyOn(localDb, "transaction").mockImplementation((async (...args: any[]) => {
      const callback = args[args.length - 1] as () => Promise<unknown>;
      return callback();
    }) as never);

    const snapshot = {
      tenant_id: "tenant-1",
      catalog: [{ ingredient_id: "MAIZE_GRAIN", canonical_name: "ذرت", ingredient_group: "grains" }],
      lots: [{
        lot_id: "lot-1", tenant_id: "tenant-1", ingredient_id: "MAIZE_GRAIN",
        lot_code: "M-1", supplier_name: "Supplier", status: "verified",
        record_version: 3, updated_at: "2026-12-06T00:00:00Z",
        coa_review_status: "approved"
      }, {
        lot_id: "lot-2", tenant_id: "tenant-1", ingredient_id: "MAIZE_GRAIN",
        lot_code: "M-2", status: "unverified", record_version: 1,
        updated_at: "2026-12-06T00:00:00Z"
      }],
      prices: [{
        tenant_id: "tenant-1", lot_id: "lot-1", price_per_kg_as_fed: 250000, currency: "IRR",
        valid_from: "2026-12-05T00:00:00Z", valid_until: null
      }, {
        tenant_id: "tenant-1", lot_id: "lot-2", price_per_kg_as_fed: 200000, currency: "IRR",
        valid_from: "2026-12-05T00:00:00Z", valid_until: null
      }, {
        tenant_id: "tenant-1", lot_id: "lot-2", price_per_kg_as_fed: 210000, currency: "IRR",
        valid_from: "2026-12-05T01:00:00Z", valid_until: null
      }],
      drafts: [{
        draft_id: "draft-1", tenant_id: "tenant-1", draft_name: "Starter",
        strain_profile_id: "ROSS_308", age_day: 10, sex_basis: "as_hatched",
        phase_code: "STARTER", target_market_weight_g: 2500,
        payload: {
          market_class: "medium_large", live_weight_g: 800, early_developing: true,
          digestibility_preference: "SID", proxy_acknowledged: false, batch_size_kg: 1000,
          composition_rows: [{ ingredientId: "MAIZE_GRAIN", percent: "60", weightKg: "600", priceTomanPerKg: "12000", basis: "percent", ingredientNameSnapshot: "ذرت" }]
        },
        record_version: 2, created_at: "2026-12-05T00:00:00Z", updated_at: "2026-12-06T00:00:00Z"
      }],
      analyses: [{
        analysis_id: "analysis-1", tenant_id: "tenant-1", lot_id: "lot-1",
        nutrient_id: "CRUDE_PROTEIN", value: 21.5, unit: "%", basis: "as_fed",
        digestibility_system: "not_applicable", method: "laboratory",
        lab_name: "Lab", sample_date: "2026-12-05", created_at: "2026-12-05T00:00:00Z",
        record_version: 2, review_status: "approved"
      }, {
        analysis_id: "analysis-null", tenant_id: "tenant-1", lot_id: "lot-1",
        nutrient_id: "CRUDE_PROTEIN", value: null, unit: "%", basis: "as_fed",
        sample_date: "2026-12-05", created_at: "2026-12-05T00:00:00Z",
        review_status: "approved"
      }]
    };

    const result = await mergeWorkspaceSyncSnapshot(snapshot, "tenant-1");

    expect(result).toEqual({ lots: 2, analyses: 1, drafts: 1, deletedLots: 0, deletedDrafts: 0, ambiguousPrices: 1 });
    expect(catalogPut).toHaveBeenCalledWith([expect.objectContaining({ id: "MAIZE_GRAIN", name: "ذرت", category: "grains", tenantId: "tenant-1" })]);
    expect(lotsPut).toHaveBeenCalledWith(expect.arrayContaining([
      expect.objectContaining({
        id: "lot-1", ingredientName: "ذرت", pricePerKg: 250000,
        currency: "IRR", version: 3, syncState: "synced"
      }),
      expect.objectContaining({
        id: "lot-2", pricePerKg: null, currency: "IRR", syncState: "synced"
      })
    ]));
    expect(analysesPut).toHaveBeenCalledWith([expect.objectContaining({
      id: "analysis-1", nutrientId: "CRUDE_PROTEIN", value: 21.5,
      reviewStatus: "approved", syncState: "synced"
    })]);
    expect(draftsPut).toHaveBeenCalledWith([expect.objectContaining({
      id: "draft-1", name: "Starter", strainProfileId: "ROSS_308",
      digestibilityPreference: "SID", earlyDeveloping: true, version: 2,
      compositionRows: [{ ingredientId: "MAIZE_GRAIN", percent: "60", weightKg: "600", priceTomanPerKg: "12000", basis: "percent", ingredientNameSnapshot: "ذرت" }],
      batchSizeKg: 1000, syncState: "synced"
    })]);
  });



  it("does not overwrite a local lot with a pending price or lot operation", async () => {
    const localLot = {
      id: "lot-1", tenantId: "tenant-1", ingredientId: "MAIZE_GRAIN",
      ingredientName: "Local maize", lotCode: "LOCAL-1", supplierName: null,
      originCountry: null, sampleId: null, dryMatterFraction: null,
      pricePerKg: 123, currency: "IRR", coaDocumentRef: null,
      status: "unverified" as const, coaReviewStatus: "not_submitted" as const,
      version: 1, updatedAt: "2026-12-05T00:00:00Z", syncState: "queued" as const
    };
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [{
        opId: "op-1", tenantId: "tenant-1", entityType: "ingredient_lot_price",
        entityId: "lot-1", action: "upsert", payload: {}, baseVersion: 1,
        createdAt: "2026-12-06T00:00:00Z", status: "pending"
      }] })
    } as never);
    vi.spyOn(localDb.ingredientLots, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [localLot] })
    } as never);
    vi.spyOn(localDb.ingredientAnalyses, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [] })
    } as never);
    vi.spyOn(localDb.formulaDrafts, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [] })
    } as never);
    vi.spyOn(localDb.ingredients, "bulkPut").mockResolvedValue([] as never);
    const lotsPut = vi.spyOn(localDb.ingredientLots, "bulkPut");
    vi.spyOn(localDb.ingredientLots, "bulkDelete");
    vi.spyOn(localDb.ingredientAnalyses, "bulkPut");
    vi.spyOn(localDb, "transaction").mockImplementation((async (...args: any[]) => {
      const callback = args[args.length - 1] as () => Promise<unknown>;
      return callback();
    }) as never);

    const result = await mergeWorkspaceSyncSnapshot({
      tenant_id: "tenant-1",
      catalog: [{ ingredient_id: "MAIZE_GRAIN", canonical_name: "Cloud maize" }],
      lots: [{
        lot_id: "lot-1", tenant_id: "tenant-1", ingredient_id: "MAIZE_GRAIN",
        lot_code: "CLOUD-1", status: "verified", record_version: 2
      }],
      analyses: [], prices: [], drafts: []
    }, "tenant-1");

    expect(result.lots).toBe(0);
    expect(lotsPut).not.toHaveBeenCalled();
  });


  it("keeps a lot tombstone from deleting the parent of a pending assay", async () => {
    const localLot = {
      id: "lot-1", tenantId: "tenant-1", ingredientId: "MAIZE_GRAIN",
      ingredientName: "Maize", lotCode: "M-1", supplierName: null,
      originCountry: null, sampleId: null, dryMatterFraction: null,
      pricePerKg: null, currency: "IRR", coaDocumentRef: null,
      status: "unverified" as const, coaReviewStatus: "not_submitted" as const,
      version: 1, updatedAt: "2026-12-05T00:00:00Z", syncState: "synced" as const
    };
    const pendingAnalysis = {
      id: "analysis-1", tenantId: "tenant-1", lotId: "lot-1",
      nutrientId: "CRUDE_PROTEIN", value: 20, unit: "%", basis: "as_fed" as const,
      digestibilitySystem: "not_applicable", energySystem: null, method: "lab",
      labName: "Lab", uncertainty: null, sampleDate: "2026-12-05",
      version: 0, createdAt: "2026-12-05T00:00:00Z", syncState: "queued" as const,
      reviewStatus: "pending" as const
    };
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [{
        opId: "op-analysis", tenantId: "tenant-1", entityType: "ingredient_analysis",
        entityId: "analysis-1", action: "upsert", payload: {}, baseVersion: 0,
        createdAt: "2026-12-06T00:00:00Z", status: "pending"
      }] })
    } as never);
    vi.spyOn(localDb.ingredientLots, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [localLot] })
    } as never);
    vi.spyOn(localDb.ingredientAnalyses, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [pendingAnalysis] })
    } as never);
    vi.spyOn(localDb.formulaDrafts, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [] })
    } as never);
    vi.spyOn(localDb.ingredients, "bulkPut");
    const lotsDelete = vi.spyOn(localDb.ingredientLots, "bulkDelete");
    vi.spyOn(localDb.ingredientLots, "bulkPut");
    vi.spyOn(localDb.ingredientAnalyses, "bulkPut");
    vi.spyOn(localDb.formulaDrafts, "bulkDelete");
    vi.spyOn(localDb.formulaDrafts, "bulkPut");
    vi.spyOn(localDb, "transaction").mockImplementation((async (...args: any[]) => {
      const callback = args[args.length - 1] as () => Promise<unknown>;
      return callback();
    }) as never);

    const result = await mergeWorkspaceSyncSnapshot({
      tenant_id: "tenant-1", lots: [{
        lot_id: "lot-1", tenant_id: "tenant-1", ingredient_id: "MAIZE_GRAIN",
        lot_code: "M-1", status: "unverified", record_version: 3,
        deleted_at: "2026-12-06T00:00:00Z"
      }], analyses: [], prices: [], drafts: [], catalog: []
    }, "tenant-1");

    expect(result.deletedLots).toBe(0);
    expect(lotsDelete).not.toHaveBeenCalled();
  });

  it("rejects a cloud snapshot from a different tenant before any writes", async () => {
    const lotsPut = vi.spyOn(localDb.ingredientLots, "bulkPut");
    await expect(mergeWorkspaceSyncSnapshot({
      tenant_id: "tenant-2", lots: [], analyses: [], prices: [], drafts: [], catalog: []
    }, "tenant-1")).rejects.toThrow("tenant");
    expect(lotsPut).not.toHaveBeenCalled();
  });
});


describe("strict ration draft deletion", () => {
  afterEach(() => vi.restoreAllMocks());

  const draft = (version: number) => ({
    id: "draft-1", tenantId: "tenant-1", name: "Starter",
    strainProfileId: "COBB500", phaseCode: "STARTER", ageDay: 10,
    sexBasis: "as_hatched" as const, targetMarketWeightG: 2500, marketClass: null,
    liveWeightG: null, earlyDeveloping: false, digestibilityPreference: null,
    proxyAcknowledged: false, version, createdAt: "2026-12-01T00:00:00Z",
    updatedAt: "2026-12-01T00:00:00Z", syncState: version ? "synced" as const : "queued" as const
  });

  it("permanently removes an unsynced local draft and its pending create operation", async () => {
    vi.spyOn(localDb.formulaDrafts, "get").mockResolvedValue(draft(0));
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ and: () => ({ toArray: async () => [{
        opId: "create-1", tenantId: "tenant-1", entityType: "ration_draft",
        entityId: "draft-1", action: "upsert", payload: {}, baseVersion: 0,
        createdAt: "2026-12-01T00:00:00Z", status: "pending"
      }] }) })
    } as never);
    const remove = vi.spyOn(localDb.formulaDrafts, "delete").mockResolvedValue(undefined);
    const removeOutbox = vi.spyOn(localDb.outbox, "bulkDelete").mockResolvedValue(undefined);
    vi.spyOn(localDb, "transaction").mockImplementation((async (...args: any[]) => {
      const callback = args[args.length - 1] as () => Promise<unknown>;
      return callback();
    }) as never);

    const result = await queueDeleteFormulaDraftLocal("tenant-1", "draft-1");

    expect(result).toEqual({ queued: false });
    expect(remove).toHaveBeenCalledWith("draft-1");
    expect(removeOutbox).toHaveBeenCalledWith(["create-1"]);
  });

  it("queues a version-guarded server delete and hides the draft until server acceptance", async () => {
    vi.spyOn(localDb.formulaDrafts, "get").mockResolvedValue(draft(4));
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ and: () => ({ toArray: async () => [] }) })
    } as never);
    const updateDraft = vi.spyOn(localDb.formulaDrafts, "update").mockResolvedValue(1);
    const addDelete = vi.spyOn(localDb.outbox, "add").mockResolvedValue("delete-1");
    vi.spyOn(localDb, "transaction").mockImplementation((async (...args: any[]) => {
      const callback = args[args.length - 1] as () => Promise<unknown>;
      return callback();
    }) as never);

    const result = await queueDeleteFormulaDraftLocal("tenant-1", "draft-1");

    expect(result).toEqual({ queued: true });
    expect(updateDraft).toHaveBeenCalledWith("draft-1", expect.objectContaining({ deletedAt: expect.any(String), syncState: "queued" }));
    expect(addDelete).toHaveBeenCalledWith(expect.objectContaining({
      tenantId: "tenant-1", entityType: "ration_draft", entityId: "draft-1",
      action: "delete", payload: {}, baseVersion: 4, status: "pending"
    }));
  });

  it("requires pending edits to sync before deleting a cloud draft", async () => {
    vi.spyOn(localDb.formulaDrafts, "get").mockResolvedValue(draft(2));
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ and: () => ({ toArray: async () => [{
        opId: "update-1", tenantId: "tenant-1", entityType: "ration_draft",
        entityId: "draft-1", action: "upsert", payload: {}, baseVersion: 1,
        createdAt: "2026-12-01T00:00:00Z", status: "pending"
      }] }) })
    } as never);

    await expect(queueDeleteFormulaDraftLocal("tenant-1", "draft-1")).rejects.toThrow("تغییرات همگام‌نشده");
  });

  it("does not allow deletion while a sync conflict is unresolved", async () => {
    vi.spyOn(localDb.formulaDrafts, "get").mockResolvedValue(draft(2));
    vi.spyOn(localDb.outbox, "where").mockReturnValue({
      equals: () => ({ and: () => ({ toArray: async () => [{
        opId: "conflict-1", tenantId: "tenant-1", entityType: "ration_draft",
        entityId: "draft-1", action: "upsert", payload: {}, baseVersion: 1,
        createdAt: "2026-12-01T00:00:00Z", status: "conflict"
      }] }) })
    } as never);

    await expect(queueDeleteFormulaDraftLocal("tenant-1", "draft-1")).rejects.toThrow("تعارض همگام‌سازی");
  });

  it("does not show a locally tombstoned draft as active", async () => {
    vi.spyOn(localDb.formulaDrafts, "where").mockReturnValue({
      equals: () => ({ toArray: async () => [draft(2), { ...draft(3), id: "draft-2", deletedAt: "2026-12-24T00:00:00Z" }] })
    } as never);

    const rows = await getLocalFormulaDrafts("tenant-1");
    expect(rows.map((row) => row.id)).toEqual(["draft-1"]);
  });
});
