import Dexie, { type Table } from "dexie";

export type SyncState = "local" | "queued" | "synced" | "conflict";
export type OutboxStatus = "pending" | "sent" | "conflict" | "failed";
export type OutboxEntity = "ingredient_lot" | "ingredient_lot_price" | "ingredient_analysis" | "ration_draft";

export interface LocalIngredientLot {
  id: string;
  tenantId: string;
  ingredientId: string;
  ingredientName: string;
  lotCode: string;
  supplierName: string | null;
  originCountry: string | null;
  sampleId: string | null;
  dryMatterFraction: number | null;
  pricePerKg: number | null;
  currency: string;
  coaDocumentRef: string | null;
  status: "unverified" | "provisional" | "verified" | "rejected";
  coaReviewStatus: "not_submitted" | "pending" | "approved" | "rejected";
  version: number;
  updatedAt: string;
  syncState: SyncState;
}

export interface LocalIngredientAnalysis {
  id: string; tenantId: string; lotId: string; nutrientId: string; value: number;
  unit: string; basis: "as_fed" | "dry_matter"; digestibilitySystem: string;
  energySystem: string | null; method: string; labName: string | null;
  uncertainty: number | null; sampleDate: string; version: number; createdAt: string;
  syncState: SyncState; reviewStatus: "pending" | "approved" | "rejected" | "superseded";
}
export interface LocalCoaFile {
  lotId: string;
  tenantId: string;
  blob: Blob;
  fileName: string;
  mimeType: string;
  size: number;
  createdAt: string;
}

export interface LocalFormulaDraft {
  id: string;
  tenantId: string;
  name: string;
  strainProfileId: string;
  phaseCode: string;
  ageDay: number;
  sexBasis: "male" | "female" | "as_hatched" | "mixed" | "unknown";
  targetMarketWeightG: number | null;
  marketClass: string | null;
  liveWeightG: number | null;
  earlyDeveloping: boolean;
  digestibilityPreference: "SID" | "digestible" | "total" | null;
  proxyAcknowledged: boolean;
  version: number;
  createdAt: string;
  updatedAt: string;
  syncState: SyncState;
}

export interface OutboxOperation {
  opId: string;
  tenantId: string;
  entityType: OutboxEntity;
  entityId: string;
  action: "upsert" | "delete";
  payload: Record<string, unknown>;
  baseVersion: number;
  createdAt: string;
  status: OutboxStatus;
  lastError?: string;
}

class AdinehLocalDatabase extends Dexie {
  ingredients!: Table<{ id: string; tenantId: string; name: string; category: string; updatedAt: string }, string>;
  ingredientLots!: Table<LocalIngredientLot, string>;
  coaFiles!: Table<LocalCoaFile, string>;
  ingredientAnalyses!: Table<LocalIngredientAnalysis, string>;
  formulaDrafts!: Table<LocalFormulaDraft, string>;
  outbox!: Table<OutboxOperation, string>;
  settings!: Table<{ key: string; value: unknown }, string>;

  constructor() {
    super("adineh-feed-local");
    this.version(1).stores({
      ingredients: "id, name, category, syncState, updatedAt",
      formulaDrafts: "id, name, strainProfileId, updatedAt, syncState",
      outbox: "opId, entityType, entityId, status, createdAt, [status+createdAt]",
      settings: "key"
    });
    this.version(2).stores({
      ingredients: "id, tenantId, name, category, syncState, updatedAt, [tenantId+updatedAt]",
      formulaDrafts: "id, tenantId, name, strainProfileId, updatedAt, syncState",
      outbox: "opId, tenantId, entityType, entityId, status, createdAt, [status+createdAt], [tenantId+status+createdAt]",
      settings: "key"
    }).upgrade(async (transaction) => {
      await transaction.table("ingredients").toCollection().modify((row: { tenantId?: string }) => {
        row.tenantId ??= "local-only";
      });
      await transaction.table("formulaDrafts").toCollection().modify((row: { tenantId?: string }) => {
        row.tenantId ??= "local-only";
      });
      await transaction.table("outbox").toCollection().modify((row: { tenantId?: string; payload?: unknown }) => {
        row.tenantId ??= "local-only";
        if (row.payload && typeof row.payload === "object" && "tenantId" in row.payload) {
          (row.payload as { tenantId: string }).tenantId ??= row.tenantId;
        }
      });
    });
    this.version(3).stores({
      ingredients: "id, tenantId, name, category, updatedAt, [tenantId+updatedAt]",
      ingredientLots: "id, tenantId, ingredientId, lotCode, syncState, updatedAt, [tenantId+updatedAt]",
      coaFiles: "lotId, tenantId, createdAt",
      formulaDrafts: "id, tenantId, name, strainProfileId, updatedAt, syncState, [tenantId+updatedAt]",
      outbox: "opId, tenantId, entityType, entityId, status, createdAt, [status+createdAt], [tenantId+status+createdAt]",
      settings: "key"
    });
    this.version(4).stores({
      ingredients: "id, tenantId, name, category, updatedAt, [tenantId+updatedAt]",
      ingredientLots: "id, tenantId, ingredientId, lotCode, syncState, updatedAt, [tenantId+updatedAt]",
      coaFiles: "lotId, tenantId, createdAt",
      ingredientAnalyses: "id, tenantId, lotId, nutrientId, syncState, reviewStatus, createdAt, [tenantId+lotId]",
      formulaDrafts: "id, tenantId, name, strainProfileId, updatedAt, syncState, [tenantId+updatedAt]",
      outbox: "opId, tenantId, entityType, entityId, status, createdAt, [status+createdAt], [tenantId+status+createdAt]",
      settings: "key"
    }).upgrade(async (transaction) => {
      await transaction.table("ingredientLots").toCollection().modify((row: Partial<LocalIngredientLot>) => { row.status ??= "unverified"; row.coaReviewStatus ??= row.coaDocumentRef ? "pending" : "not_submitted"; });
      await transaction.table("formulaDrafts").toCollection().modify((row: Partial<LocalFormulaDraft>) => {
        row.marketClass ??= null; row.liveWeightG ??= null; row.earlyDeveloping ??= false;
        row.digestibilityPreference ??= null; row.proxyAcknowledged ??= false;
      });
    });
  }
}

export const localDb = new AdinehLocalDatabase();

export async function saveIngredientLotLocal(input: {
  tenantId: string;
  ingredientId: string;
  ingredientName: string;
  lotCode: string;
  supplierName?: string;
  originCountry?: string;
  sampleId?: string;
  dryMatterFraction?: number | null;
  pricePerKg?: number | null;
  currency: string;
  coaFile?: File | null;
}) {
  const now = new Date().toISOString();
  const id = crypto.randomUUID();
  const record: LocalIngredientLot = {
    id,
    tenantId: input.tenantId,
    ingredientId: input.ingredientId,
    ingredientName: input.ingredientName,
    lotCode: input.lotCode.trim(),
    supplierName: input.supplierName?.trim() || null,
    originCountry: input.originCountry?.trim() || null,
    sampleId: input.sampleId?.trim() || null,
    dryMatterFraction: input.dryMatterFraction ?? null,
    pricePerKg: input.pricePerKg ?? null,
    currency: input.currency,
    coaDocumentRef: null,
    status: "unverified",
    coaReviewStatus: input.coaFile ? "pending" : "not_submitted",
    version: 0,
    updatedAt: now,
    syncState: "queued"
  };
  const operations: OutboxOperation[] = [{
    opId: crypto.randomUUID(),
    tenantId: input.tenantId,
    entityType: "ingredient_lot",
    entityId: id,
    action: "upsert",
    payload: {
      ingredient_id: input.ingredientId,
      lot_code: input.lotCode.trim(),
      supplier_name: input.supplierName?.trim() || null,
      origin_country: input.originCountry?.trim() || null,
      sample_id: input.sampleId?.trim() || null,
      dry_matter_fraction: input.dryMatterFraction ?? null
    },
    baseVersion: 0,
    createdAt: now,
    status: "pending"
  }];
  if (input.pricePerKg !== null && input.pricePerKg !== undefined) {
    operations.push({
      opId: crypto.randomUUID(),
      tenantId: input.tenantId,
      entityType: "ingredient_lot_price",
      entityId: id,
      action: "upsert",
      payload: {
        price_per_kg_as_fed: input.pricePerKg,
        currency: input.currency,
        valid_from: now,
        price_source: "user_entered"
      },
      baseVersion: 0,
      createdAt: now,
      status: "pending"
    });
  }
  await localDb.transaction("rw", localDb.ingredientLots, localDb.coaFiles, localDb.outbox, async () => {
    await localDb.ingredientLots.add(record);
    if (input.coaFile) {
      await localDb.coaFiles.add({
        lotId: id,
        tenantId: input.tenantId,
        blob: input.coaFile,
        fileName: input.coaFile.name,
        mimeType: input.coaFile.type || "application/octet-stream",
        size: input.coaFile.size,
        createdAt: now
      });
    }
    await localDb.outbox.bulkAdd(operations);
  });
  return record;
}

export async function saveFormulaDraftLocal(input: Omit<LocalFormulaDraft, "id" | "version" | "createdAt" | "updatedAt" | "syncState">) {
  const now = new Date().toISOString();
  const record: LocalFormulaDraft = {
    ...input,
    id: crypto.randomUUID(),
    version: 0,
    createdAt: now,
    updatedAt: now,
    syncState: "queued"
  };
  const operation: OutboxOperation = {
    opId: crypto.randomUUID(),
    tenantId: input.tenantId,
    entityType: "ration_draft",
    entityId: record.id,
    action: "upsert",
    payload: {
      draft_name: record.name,
      strain_profile_id: record.strainProfileId,
      age_day: record.ageDay,
      sex_basis: record.sexBasis,
      phase_code: record.phaseCode,
      target_market_weight_g: record.targetMarketWeightG,
      payload: {
        created_at_local: now,
        market_class: record.marketClass,
        live_weight_g: record.liveWeightG,
        early_developing: record.earlyDeveloping,
        digestibility_preference: record.digestibilityPreference,
        proxy_acknowledged: record.proxyAcknowledged
      }
    },
    baseVersion: 0,
    createdAt: now,
    status: "pending"
  };
  await localDb.transaction("rw", localDb.formulaDrafts, localDb.outbox, async () => {
    await localDb.formulaDrafts.add(record);
    await localDb.outbox.add(operation);
  });
  return record;
}

export async function saveIngredientAnalysisLocal(input: Omit<LocalIngredientAnalysis, "id" | "version" | "createdAt" | "syncState" | "reviewStatus">) {
  const now = new Date().toISOString();
  const record: LocalIngredientAnalysis = { ...input, id: crypto.randomUUID(), version: 0, createdAt: now, syncState: "queued", reviewStatus: "pending" };
  const operation: OutboxOperation = {
    opId: crypto.randomUUID(), tenantId: input.tenantId, entityType: "ingredient_analysis", entityId: record.id, action: "upsert",
    payload: { lot_id: input.lotId, nutrient_id: input.nutrientId, value: input.value, unit: input.unit, basis: input.basis,
      digestibility_system: input.digestibilitySystem, energy_system: input.energySystem, method: input.method,
      lab_name: input.labName, uncertainty: input.uncertainty, sample_date: input.sampleDate },
    baseVersion: 0, createdAt: now, status: "pending"
  };
  await localDb.transaction("rw", localDb.ingredientAnalyses, localDb.outbox, async () => {
    await localDb.ingredientAnalyses.add(record);
    await localDb.outbox.add(operation);
  });
  return record;
}

export async function getLocalIngredientAnalyses(tenantId: string) {
  const rows = await localDb.ingredientAnalyses.where("tenantId").equals(tenantId).toArray();
  return rows.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

export async function getLocalAnalysesForLot(tenantId: string, lotId: string) {
  const rows = await localDb.ingredientAnalyses.where("[tenantId+lotId]").equals([tenantId, lotId]).toArray();
  return rows.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

export async function markAnalysisSynced(analysisId: string) {
  await localDb.ingredientAnalyses.update(analysisId, { syncState: "synced", reviewStatus: "pending" });
}

export async function markAnalysisReviewed(analysisId: string, reviewStatus: LocalIngredientAnalysis["reviewStatus"]) {
  await localDb.ingredientAnalyses.update(analysisId, { reviewStatus });
}
export async function getLocalFormulaDrafts(tenantId: string) {
  const rows = await localDb.formulaDrafts.where("tenantId").equals(tenantId).toArray();
  return rows.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export async function getLocalIngredientLots(tenantId: string) {
  const rows = await localDb.ingredientLots.where("tenantId").equals(tenantId).toArray();
  return rows.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export async function getPendingOutbox(tenantId: string) {
  const rows = await localDb.outbox.where("[tenantId+status+createdAt]").between(
    [tenantId, "pending", Dexie.minKey],
    [tenantId, "pending", Dexie.maxKey]
  ).toArray();
  return rows.sort((a, b) => a.createdAt.localeCompare(b.createdAt));
}

export async function getLocalCounts(tenantId: string) {
  const [ingredients, drafts, pendingSync] = await Promise.all([
    localDb.ingredientLots.where("tenantId").equals(tenantId).count(),
    localDb.formulaDrafts.where("tenantId").equals(tenantId).count(),
    localDb.outbox.where("[tenantId+status+createdAt]").between(
      [tenantId, "pending", Dexie.minKey],
      [tenantId, "pending", Dexie.maxKey]
    ).count()
  ]);
  return { ingredients, drafts, pendingSync };
}

export async function updateOutboxStatus(opId: string, status: OutboxStatus, lastError?: string) {
  await localDb.outbox.update(opId, { status, lastError });
}

export async function markLotSynced(lotId: string, recordVersion: number, coaDocumentRef?: string, status?: LocalIngredientLot["status"], coaReviewStatus?: LocalIngredientLot["coaReviewStatus"]) {
  await localDb.ingredientLots.update(lotId, {
    version: recordVersion,
    syncState: "synced",
    updatedAt: new Date().toISOString(),
    ...(coaDocumentRef ? { coaDocumentRef } : {}),
    ...(status ? { status } : {}),
    ...(coaReviewStatus ? { coaReviewStatus } : {})
  });
}

export async function markDraftSynced(draftId: string, recordVersion: number) {
  await localDb.formulaDrafts.update(draftId, {
    version: recordVersion,
    syncState: "synced",
    updatedAt: new Date().toISOString()
  });
}

export async function markEntityConflict(entityType: "ingredient_lot" | "ingredient_analysis" | "ration_draft", entityId: string) {
  if (entityType === "ingredient_lot") await localDb.ingredientLots.update(entityId, { syncState: "conflict" });
  else await localDb.formulaDrafts.update(entityId, { syncState: "conflict" });
}

export async function getLocalCoaFile(lotId: string) {
  return localDb.coaFiles.get(lotId);
}

export async function deleteLocalCoaFile(lotId: string) {
  await localDb.coaFiles.delete(lotId);
}
