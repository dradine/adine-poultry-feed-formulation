import Dexie, { type Table } from "dexie";

export type SyncState = "local" | "queued" | "synced" | "conflict";
export type OutboxStatus = "pending" | "sent" | "conflict" | "failed" | "resolved_server" | "resolved_local";
export type OutboxEntity = "ingredient_lot" | "ingredient_lot_price" | "ingredient_analysis" | "ration_draft" | "inventory_command";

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
  status: "unverified" | "provisional" | "verified" | "rejected" | "expired";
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
  /** Exact user-entered fractions keyed by canonical ingredient ID; never auto-normalized. */
  manualInclusions?: Record<string, number>;
  /** Exact tenant-scoped lot IDs used by the manual formula, keyed by ingredient ID. */
  manualLotIds?: Record<string, string>;
  parentDraftId?: string | null;
  formulaRevision?: number;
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
  action: "upsert" | "delete" | "command";
  payload: Record<string, unknown>;
  baseVersion: number;
  createdAt: string;
  status: OutboxStatus;
  lastError?: string;
  serverSnapshot?: Record<string, unknown>;
  serverVersion?: number;
}

export type InventoryCommandKind = "receipt" | "adjustment_in" | "adjustment_out" | "return" | "reserve" | "release" | "consume";

export interface LocalInventorySnapshot {
  tenant_id: string;
  site_id: string | null;
  sites: Array<Record<string, unknown>>;
  balances: Array<Record<string, unknown>>;
  movements: Array<Record<string, unknown>>;
  reservations: Array<Record<string, unknown>>;
  units: "kg";
  cached_at: string;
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
  if (!input.tenantId.trim() || !input.ingredientId.trim() || !input.ingredientName.trim() || !input.lotCode.trim()) {
    throw new Error("شناسه فضای کاری، ماده اولیه و کد محموله الزامی است.");
  }
  if (!["IRR", "USD", "EUR"].includes(input.currency)) {
    throw new Error("واحد پول محموله پشتیبانی نمی‌شود.");
  }
  if (input.dryMatterFraction !== null && input.dryMatterFraction !== undefined
    && (!Number.isFinite(input.dryMatterFraction) || input.dryMatterFraction <= 0 || input.dryMatterFraction > 1)) {
    throw new Error("کسر ماده خشک باید بزرگ‌تر از صفر و حداکثر یک باشد.");
  }
  if (input.pricePerKg !== null && input.pricePerKg !== undefined
    && (!Number.isFinite(input.pricePerKg) || input.pricePerKg <= 0)) {
    throw new Error("قیمت محموله باید عددی متناهی و مثبت باشد؛ قیمت صفر مجاز نیست.");
  }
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

export async function saveIngredientLotPriceLocal(input: {
  tenantId: string;
  lotId: string;
  pricePerKg: number;
  currency: string;
}) {
  if (!input.tenantId.trim() || !input.lotId.trim()) throw new Error("فضای کاری و محموله الزامی است.");
  if (!Number.isFinite(input.pricePerKg) || input.pricePerKg <= 0) throw new Error("قیمت باید عددی متناهی و مثبت باشد.");
  if (!["IRR", "USD", "EUR"].includes(input.currency)) throw new Error("واحد پول پشتیبانی نمی‌شود.");
  const lot = await localDb.ingredientLots.get(input.lotId);
  if (!lot || lot.tenantId !== input.tenantId) throw new Error("محموله در فضای کاری جاری یافت نشد.");
  if (lot.pricePerKg === input.pricePerKg && lot.currency === input.currency) {
    throw new Error("قیمت واردشده با قیمت فعلی محموله یکسان است.");
  }
  const priorPriceOperations = await localDb.outbox.where("entityId").equals(input.lotId)
    .and((operation) => operation.entityType === "ingredient_lot_price").toArray();
  const latestQueuedAt = priorPriceOperations.reduce((latest, operation) => {
    const value = Date.parse(operation.createdAt);
    return Number.isFinite(value) ? Math.max(latest, value) : latest;
  }, 0);
  const now = new Date(Math.max(Date.now(), latestQueuedAt + 1)).toISOString();
  const operation: OutboxOperation = {
    opId: crypto.randomUUID(),
    tenantId: input.tenantId,
    entityType: "ingredient_lot_price",
    entityId: input.lotId,
    action: "upsert",
    payload: {
      price_per_kg_as_fed: input.pricePerKg,
      currency: input.currency,
      price_source: "user_entered"
    },
    baseVersion: 0,
    createdAt: now,
    status: "pending"
  };
  const updated: LocalIngredientLot = {
    ...lot,
    pricePerKg: input.pricePerKg,
    currency: input.currency,
    syncState: "queued",
    updatedAt: now
  };
  await localDb.transaction("rw", localDb.ingredientLots, localDb.outbox, async () => {
    await localDb.ingredientLots.put(updated);
    await localDb.outbox.add(operation);
  });
  return updated;
}

export async function markLotPriceSynced(lotId: string) {
  const lot = await localDb.ingredientLots.get(lotId);
  if (!lot) return;
  const outstanding = await localDb.outbox.where("entityId").equals(lotId)
    .and((operation) => operation.entityType === "ingredient_lot_price"
      && ["pending", "conflict", "failed"].includes(operation.status)).toArray();
  const nextState: SyncState = outstanding.some((operation) => operation.status === "conflict")
    ? "conflict" : outstanding.length ? "queued" : "synced";
  await localDb.ingredientLots.update(lotId, { syncState: nextState });
}

export async function markLotPricePending(lotId: string, conflict = false) {
  await localDb.ingredientLots.update(lotId, { syncState: conflict ? "conflict" : "queued" });
}

export async function saveFormulaDraftLocal(input: Omit<LocalFormulaDraft, "id" | "version" | "createdAt" | "updatedAt" | "syncState">) {
  const now = new Date().toISOString();
  const record: LocalFormulaDraft = {
    ...input,
    manualInclusions: input.manualInclusions ?? {},
    manualLotIds: input.manualLotIds ?? {},
    parentDraftId: input.parentDraftId ?? null,
    formulaRevision: input.formulaRevision ?? 1,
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
        proxy_acknowledged: record.proxyAcknowledged,
        manual_inclusions: record.manualInclusions ?? {},
        manual_lot_ids: record.manualLotIds ?? {},
        parent_draft_id: record.parentDraftId ?? null,
        formula_revision: record.formulaRevision ?? 1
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
  if (!input.tenantId.trim() || !input.lotId.trim() || !input.nutrientId.trim() || !input.unit.trim() || !input.method.trim() || !input.labName?.trim()) {
    throw new Error("فضای کاری، محموله، ماده مغذی، واحد، روش و نام آزمایشگاه الزامی است.");
  }
  if (!Number.isFinite(input.value) || input.value < 0) {
    throw new Error("مقدار آنالیز باید عددی متناهی و غیرمنفی باشد.");
  }
  if (input.uncertainty !== null && (!Number.isFinite(input.uncertainty) || input.uncertainty < 0)) {
    throw new Error("عدم‌قطعیت باید عددی متناهی و غیرمنفی باشد.");
  }
  const sampleDateParts = /^(\d{4})-(\d{2})-(\d{2})$/.exec(input.sampleDate);
  const sampleDate = sampleDateParts
    ? new Date(Date.UTC(Number(sampleDateParts[1]), Number(sampleDateParts[2]) - 1, Number(sampleDateParts[3])))
    : null;
  if (!sampleDate || sampleDate.toISOString().slice(0, 10) !== input.sampleDate) {
    throw new Error("تاریخ نمونه‌گیری باید یک تاریخ واقعی در قالب سال-ماه-روز باشد.");
  }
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

export async function markLotCoaReviewed(lotId: string, reviewStatus: LocalIngredientLot["coaReviewStatus"]) {
  await localDb.ingredientLots.update(lotId, { coaReviewStatus: reviewStatus });
}

export async function markLotReviewed(lotId: string, status: LocalIngredientLot["status"]) {
  await localDb.ingredientLots.update(lotId, { status });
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

export interface WorkspaceSyncSnapshot {
  tenant_id: string;
  lots: Array<Record<string, unknown>>;
  analyses: Array<Record<string, unknown>>;
  prices: Array<Record<string, unknown>>;
  drafts: Array<Record<string, unknown>>;
  catalog: Array<Record<string, unknown>>;
}

/**
 * Merge a tenant-scoped cloud snapshot into IndexedDB without overwriting
 * local edits that are pending, failed, or in conflict.
 */
export async function mergeWorkspaceSyncSnapshot(snapshot: WorkspaceSyncSnapshot, tenantId: string) {
  if (!tenantId.trim() || snapshot.tenant_id !== tenantId) {
    throw new Error("Cloud snapshot tenant does not match the active workspace.");
  }
  if (![snapshot.lots, snapshot.analyses, snapshot.prices, snapshot.drafts, snapshot.catalog].every(Array.isArray)) {
    throw new Error("Cloud snapshot payload is incomplete; local data was not changed.");
  }
  return localDb.transaction(
    "rw",
    localDb.outbox,
    localDb.ingredientLots,
    localDb.ingredientAnalyses,
    localDb.formulaDrafts,
    async () => {
    const [outbox, existingLots, existingAnalyses, existingDrafts] = await Promise.all([
      localDb.outbox.where("tenantId").equals(tenantId).toArray(),
      localDb.ingredientLots.where("tenantId").equals(tenantId).toArray(),
      localDb.ingredientAnalyses.where("tenantId").equals(tenantId).toArray(),
      localDb.formulaDrafts.where("tenantId").equals(tenantId).toArray()
    ]);
    const activeOutbox = outbox.filter((op) => ["pending", "conflict", "failed"].includes(op.status));
    const protectedLotIds = new Set(activeOutbox
      .filter((op) => op.entityType === "ingredient_lot" || op.entityType === "ingredient_lot_price")
      .map((op) => op.entityId));
    const protectedAnalysisIds = new Set(activeOutbox
      .filter((op) => op.entityType === "ingredient_analysis")
      .map((op) => op.entityId));
    for (const analysis of existingAnalyses) {
      if (protectedAnalysisIds.has(analysis.id)) protectedLotIds.add(analysis.lotId);
    }
    const protectedDraftIds = new Set(activeOutbox
      .filter((op) => op.entityType === "ration_draft")
      .map((op) => op.entityId));
    const localLotById = new Map(existingLots.map((row) => [row.id, row]));
    const localAnalysisById = new Map(existingAnalyses.map((row) => [row.id, row]));
    const localDraftById = new Map(existingDrafts.map((row) => [row.id, row]));
    const catalogNames = new Map(snapshot.catalog.map((row) => [
      String(row.ingredient_id ?? ""),
      String(row.canonical_name ?? row.ingredient_id ?? "")
    ]));
    const pricesByLot = new Map<string, Record<string, unknown>>();
    const ambiguousPriceLotIds = new Set<string>();
    const now = Date.now();
    for (const price of [...snapshot.prices].sort((a, b) =>
      String(b.valid_from ?? "").localeCompare(String(a.valid_from ?? ""))
    )) {
      const lotId = String(price.lot_id ?? "");
      const validFrom = Date.parse(String(price.valid_from ?? ""));
      if (!lotId || String(price.tenant_id ?? "") !== tenantId || price.valid_until != null || !Number.isFinite(validFrom) || validFrom > now || ambiguousPriceLotIds.has(lotId)) continue;
      if (pricesByLot.has(lotId)) {
        pricesByLot.delete(lotId);
        ambiguousPriceLotIds.add(lotId);
        continue;
      }
      pricesByLot.set(lotId, price);
    }
  
    const lotsToPut: LocalIngredientLot[] = [];
    const deletedLotIds: string[] = [];
    for (const row of snapshot.lots) {
      const id = String(row.lot_id ?? "");
      if (!id || String(row.tenant_id ?? "") !== tenantId || protectedLotIds.has(id)) continue;
      const local = localLotById.get(id);
      const versionValue = Number(row.record_version ?? 1);
      const remoteVersion = Number.isSafeInteger(versionValue) && versionValue > 0 ? versionValue : 1;
      if (local && (local.syncState !== "synced" || local.version > remoteVersion)) continue;
      if (row.deleted_at != null) {
        deletedLotIds.push(id);
        continue;
      }
      const price = pricesByLot.get(id);
      const priceValue = price ? Number(price.price_per_kg_as_fed) : null;
      const currencyValue = String(price?.currency ?? local?.currency ?? "IRR");
      const priceCurrencySupported = ["IRR", "USD", "EUR"].includes(currencyValue);
      const currency = priceCurrencySupported ? currencyValue : "IRR";
      const statusValue = String(row.status ?? "unverified");
      const dryMatterValue = row.dry_matter_fraction == null ? null : Number(row.dry_matter_fraction);
      const status: LocalIngredientLot["status"] =
        ["unverified", "provisional", "verified", "rejected", "expired"].includes(statusValue)
          ? statusValue as LocalIngredientLot["status"] : "unverified";
      const coaStatusValue = String(row.coa_review_status ?? (row.coa_document_ref ? "pending" : "not_submitted"));
      const coaReviewStatus: LocalIngredientLot["coaReviewStatus"] =
        ["not_submitted", "pending", "approved", "rejected"].includes(coaStatusValue)
          ? coaStatusValue as LocalIngredientLot["coaReviewStatus"] : "not_submitted";
      lotsToPut.push({
        id,
        tenantId,
        ingredientId: String(row.ingredient_id ?? ""),
        ingredientName: catalogNames.get(String(row.ingredient_id ?? "")) ?? String(row.ingredient_id ?? ""),
        lotCode: String(row.lot_code ?? ""),
        supplierName: row.supplier_name == null ? null : String(row.supplier_name),
        originCountry: row.origin_country == null ? null : String(row.origin_country),
        sampleId: row.sample_id == null ? null : String(row.sample_id),
        dryMatterFraction: dryMatterValue !== null && Number.isFinite(dryMatterValue) && dryMatterValue > 0 && dryMatterValue <= 1 ? dryMatterValue : null,
        pricePerKg: !ambiguousPriceLotIds.has(id) && priceCurrencySupported && priceValue !== null && Number.isFinite(priceValue) && priceValue > 0 ? priceValue : null,
        currency,
        coaDocumentRef: row.coa_document_ref == null ? null : String(row.coa_document_ref),
        status,
        coaReviewStatus,
        version: remoteVersion,
        updatedAt: String(row.updated_at ?? row.created_at ?? new Date().toISOString()),
        syncState: "synced"
      });
    }
  
    const draftsToPut: LocalFormulaDraft[] = [];
    const deletedDraftIds: string[] = [];
    for (const row of snapshot.drafts) {
      const id = String(row.draft_id ?? "");
      if (!id || String(row.tenant_id ?? "") !== tenantId || protectedDraftIds.has(id)) continue;
      const local = localDraftById.get(id);
      const versionValue = Number(row.record_version ?? 1);
      const remoteVersion = Number.isSafeInteger(versionValue) && versionValue > 0 ? versionValue : 1;
      if (local && (local.syncState !== "synced" || local.version > remoteVersion)) continue;
      if (row.deleted_at != null) {
        deletedDraftIds.push(id);
        continue;
      }
      const payload = row.payload && typeof row.payload === "object"
        ? row.payload as Record<string, unknown> : {};
      const sexValue = String(row.sex_basis ?? "unknown");
      const sexBasis: LocalFormulaDraft["sexBasis"] =
        ["male", "female", "as_hatched", "mixed", "unknown"].includes(sexValue)
          ? sexValue as LocalFormulaDraft["sexBasis"] : "unknown";
      const preferenceValue = payload.digestibility_preference;
      const digestibilityPreference: LocalFormulaDraft["digestibilityPreference"] =
        preferenceValue === "SID" || preferenceValue === "digestible" || preferenceValue === "total"
          ? preferenceValue : null;
      const targetWeight = row.target_market_weight_g == null ? null : Number(row.target_market_weight_g);
      const liveWeight = payload.live_weight_g == null ? null : Number(payload.live_weight_g);
      const rawManualInclusions = payload.manual_inclusions;
      const manualInclusions: Record<string, number> = {};
      if (rawManualInclusions && typeof rawManualInclusions === "object" && !Array.isArray(rawManualInclusions)) {
        for (const [ingredientId, rawFraction] of Object.entries(rawManualInclusions as Record<string, unknown>)) {
          const fraction = Number(rawFraction);
          if (ingredientId.trim() && Number.isFinite(fraction) && fraction >= 0 && fraction <= 1) {
            manualInclusions[ingredientId] = fraction;
          }
        }
      }
      const rawManualLotIds = payload.manual_lot_ids;
      const manualLotIds: Record<string, string> = {};
      if (rawManualLotIds && typeof rawManualLotIds === "object" && !Array.isArray(rawManualLotIds)) {
        for (const [ingredientId, rawLotId] of Object.entries(rawManualLotIds as Record<string, unknown>)) {
          if (ingredientId.trim() && typeof rawLotId === "string" && rawLotId.trim()) {
            manualLotIds[ingredientId] = rawLotId;
          }
        }
      }
      const formulaRevisionValue = Number(payload.formula_revision ?? 1);
      const formulaRevision = Number.isSafeInteger(formulaRevisionValue) && formulaRevisionValue > 0
        ? formulaRevisionValue : 1;
      draftsToPut.push({
        id,
        tenantId,
        name: String(row.draft_name ?? ""),
        strainProfileId: String(row.strain_profile_id ?? ""),
        phaseCode: String(row.phase_code ?? ""),
        ageDay: Number(row.age_day ?? 0),
        sexBasis,
        targetMarketWeightG: targetWeight !== null && Number.isFinite(targetWeight) && targetWeight > 0 ? targetWeight : null,
        marketClass: payload.market_class == null ? null : String(payload.market_class),
        liveWeightG: liveWeight !== null && Number.isFinite(liveWeight) && liveWeight > 0 ? liveWeight : null,
        earlyDeveloping: payload.early_developing === true,
        digestibilityPreference,
        proxyAcknowledged: payload.proxy_acknowledged === true,
        manualInclusions,
        manualLotIds,
        parentDraftId: payload.parent_draft_id == null ? null : String(payload.parent_draft_id),
        formulaRevision,
        version: remoteVersion,
        createdAt: String(row.created_at ?? new Date().toISOString()),
        updatedAt: String(row.updated_at ?? row.created_at ?? new Date().toISOString()),
        syncState: "synced"
      });
    }
  
    const analysesToPut: LocalIngredientAnalysis[] = [];
    for (const row of snapshot.analyses) {
      const id = String(row.analysis_id ?? "");
      const lotId = String(row.lot_id ?? "");
      const value = Number(row.value);
      const sampleDate = row.sample_date == null ? "" : String(row.sample_date).slice(0, 10);
      const nutrientId = String(row.nutrient_id ?? "");
      const unit = String(row.unit ?? "");
      const method = String(row.method ?? "");
      const basisValue = String(row.basis ?? "");
      const validSampleDate = /^\d{4}-\d{2}-\d{2}$/.test(sampleDate)
        && Number.isFinite(Date.parse(sampleDate + "T00:00:00Z"))
        && new Date(sampleDate + "T00:00:00Z").toISOString().slice(0, 10) === sampleDate;
      if (!id || !lotId || String(row.tenant_id ?? "") !== tenantId || protectedAnalysisIds.has(id)) continue;
      if (row.value == null || !Number.isFinite(value) || value < 0 || !validSampleDate
        || !nutrientId || !unit || !method || !["as_fed", "dry_matter"].includes(basisValue)) continue;
      const local = localAnalysisById.get(id);
      if (local && local.syncState !== "synced") continue;
      const reviewValue = String(row.review_status ?? "pending");
      const analysisVersion = Number(row.record_version ?? 1);
      const uncertaintyValue = row.uncertainty == null ? null : Number(row.uncertainty);
      const reviewStatus: LocalIngredientAnalysis["reviewStatus"] =
        ["pending", "approved", "rejected", "superseded"].includes(reviewValue)
          ? reviewValue as LocalIngredientAnalysis["reviewStatus"] : "pending";
      analysesToPut.push({
        id,
        tenantId,
        lotId,
        nutrientId,
        value,
        unit,
        basis: basisValue as LocalIngredientAnalysis["basis"],
        digestibilitySystem: String(row.digestibility_system ?? "not_applicable"),
        energySystem: row.energy_system == null ? null : String(row.energy_system),
        method,
        labName: row.lab_name == null ? null : String(row.lab_name),
        uncertainty: uncertaintyValue !== null && Number.isFinite(uncertaintyValue) && uncertaintyValue >= 0 ? uncertaintyValue : null,
        sampleDate,
        version: Number.isSafeInteger(analysisVersion) && analysisVersion > 0 ? analysisVersion : 1,
        createdAt: String(row.created_at ?? (sampleDate + "T00:00:00.000Z")),
        syncState: "synced",
        reviewStatus
      });
    }
  
    if (deletedLotIds.length) await localDb.ingredientLots.bulkDelete(deletedLotIds);
    if (lotsToPut.length) await localDb.ingredientLots.bulkPut(lotsToPut);
    if (analysesToPut.length) await localDb.ingredientAnalyses.bulkPut(analysesToPut);
    if (deletedDraftIds.length) await localDb.formulaDrafts.bulkDelete(deletedDraftIds);
    if (draftsToPut.length) await localDb.formulaDrafts.bulkPut(draftsToPut);
    return {
      lots: lotsToPut.length,
      analyses: analysesToPut.length,
      drafts: draftsToPut.length,
      deletedLots: deletedLotIds.length,
      deletedDrafts: deletedDraftIds.length,
      ambiguousPrices: ambiguousPriceLotIds.size
    };
    }
  );
}

/**
 * Queue append-only inventory commands while offline. No local balance is
 * decremented and no reservation is treated as real until the server confirms it.
 */
export async function queueInventoryCommandLocal(input: {
  tenantId: string;
  siteId: string;
  lotId: string;
  command: InventoryCommandKind;
  quantityKg?: string;
  reservationId?: string;
  referenceType?: string;
  referenceId?: string;
  notes?: string;
  expiresAt?: string;
  occurredAt?: string;
}) {
  if (!input.tenantId.trim() || !input.siteId.trim() || !input.lotId.trim()) {
    throw new Error("فضای کاری، انبار و محموله برای ثبت فرمان موجودی الزامی است.");
  }
  const movementCommands: InventoryCommandKind[] = ["receipt", "adjustment_in", "adjustment_out", "return", "reserve"];
  let quantityKg: string | undefined;
  if (movementCommands.includes(input.command)) {
    const raw = input.quantityKg ?? "";
    if (!/^(?:0|[1-9]\d{0,11})(?:\.\d{1,6})?$/.test(raw)) {
      throw new Error("مقدار موجودی باید مثبت و حداکثر با شش رقم اعشار بر حسب کیلوگرم باشد.");
    }
    const [whole, fraction = ""] = raw.split(".");
    const micros = BigInt(whole) * 1_000_000n + BigInt((fraction + "000000").slice(0, 6));
    if (micros <= 0n) throw new Error("مقدار موجودی باید بزرگ‌تر از صفر باشد.");
    quantityKg = raw;
  }
  if ((input.command === "release" || input.command === "consume") && !input.reservationId?.trim()) {
    throw new Error("شناسه رزرو برای آزادسازی یا مصرف الزامی است.");
  }
  if (input.expiresAt && !Number.isFinite(Date.parse(input.expiresAt))) {
    throw new Error("زمان انقضای رزرو معتبر نیست.");
  }
  if (input.occurredAt && !Number.isFinite(Date.parse(input.occurredAt))) {
    throw new Error("زمان ثبت گردش معتبر نیست.");
  }

  const prior = await localDb.outbox.where("entityType").equals("inventory_command")
    .and((operation) => operation.tenantId === input.tenantId
      && String(operation.payload.site_id ?? "") === input.siteId
      && String(operation.payload.lot_id ?? "") === input.lotId).toArray();
  const latestQueuedAt = prior.reduce((latest, operation) => {
    const value = Date.parse(operation.createdAt);
    return Number.isFinite(value) ? Math.max(latest, value) : latest;
  }, 0);
  const createdAt = new Date(Math.max(Date.now(), latestQueuedAt + 1)).toISOString();
  const opId = crypto.randomUUID();
  const payload: Record<string, unknown> = {
    command: input.command,
    site_id: input.siteId,
    lot_id: input.lotId,
    ...(quantityKg ? { quantity_kg: quantityKg } : {}),
    ...(input.reservationId ? { reservation_id: input.reservationId } : {}),
    ...(input.referenceType ? { reference_type: input.referenceType } : {}),
    ...(input.referenceId ? { reference_id: input.referenceId } : {}),
    ...(input.notes ? { notes: input.notes } : {}),
    ...(input.expiresAt ? { expires_at: input.expiresAt } : {}),
    ...(input.occurredAt ? { occurred_at: input.occurredAt } : {})
  };
  const operation: OutboxOperation = {
    opId,
    tenantId: input.tenantId,
    entityType: "inventory_command",
    entityId: input.lotId,
    action: "command",
    payload,
    baseVersion: 0,
    createdAt,
    status: "pending"
  };
  await localDb.outbox.add(operation);
  return operation;
}

export async function mergeLocalInventorySnapshot(snapshot: Omit<LocalInventorySnapshot, "cached_at">, tenantId: string) {
  if (!tenantId.trim() || snapshot.tenant_id !== tenantId) {
    throw new Error("Inventory snapshot tenant does not match the active workspace.");
  }
  if (![snapshot.sites, snapshot.balances, snapshot.movements, snapshot.reservations].every(Array.isArray)) {
    throw new Error("Inventory snapshot is incomplete; cached balances were not changed.");
  }
  for (const collection of [snapshot.sites, snapshot.balances, snapshot.movements, snapshot.reservations]) {
    if (collection.some((row) => String(row.tenant_id ?? "") !== tenantId)) {
      throw new Error("Inventory snapshot contains a row from another tenant.");
    }
  }
  const value: LocalInventorySnapshot = { ...snapshot, cached_at: new Date().toISOString() };
  await localDb.settings.put({ key: `inventory-snapshot:${tenantId}`, value });
  return value;
}

export async function getLocalInventorySnapshot(tenantId: string): Promise<LocalInventorySnapshot | null> {
  if (!tenantId.trim()) return null;
  const stored = await localDb.settings.get(`inventory-snapshot:${tenantId}`);
  if (!stored?.value || typeof stored.value !== "object") return null;
  const snapshot = stored.value as LocalInventorySnapshot;
  return snapshot.tenant_id === tenantId ? snapshot : null;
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

export async function updateOutboxStatus(opId: string, status: OutboxStatus, lastError?: string, serverSnapshot?: Record<string, unknown>, serverVersion?: number) {
  await localDb.outbox.update(opId, { status, lastError, ...(serverSnapshot ? { serverSnapshot } : {}), ...(serverVersion !== undefined ? { serverVersion } : {}) });
}

export async function getConflictOutbox(tenantId: string) {
  const rows = await localDb.outbox.where("[tenantId+status+createdAt]").between(
    [tenantId, "conflict", Dexie.minKey], [tenantId, "conflict", Dexie.maxKey]
  ).toArray();
  return rows.sort((a,b) => b.createdAt.localeCompare(a.createdAt));
}

export async function resolveConflictUseServer(opId: string) {
  const operation = await localDb.outbox.get(opId);
  if (!operation || operation.status !== "conflict" || !operation.serverSnapshot) throw new Error("Conflict snapshot is unavailable.");
  if (operation.entityType === "inventory_command") {
    if (String(operation.serverSnapshot.tenant_id ?? "") !== operation.tenantId) throw new Error("Inventory conflict snapshot belongs to another tenant.");
    await mergeLocalInventorySnapshot(operation.serverSnapshot as unknown as Omit<LocalInventorySnapshot, "cached_at">, operation.tenantId);
    await localDb.outbox.update(opId, { status: "resolved_server", lastError: undefined });
    return;
  }
  const row = operation.serverSnapshot;
  const version = operation.serverVersion ?? Number(row.record_version ?? 1);
  await localDb.transaction("rw", localDb.ingredientLots, localDb.ingredientAnalyses, localDb.formulaDrafts, localDb.outbox, async () => {
    if (operation.entityType === "ingredient_lot") {
      const current = await localDb.ingredientLots.get(operation.entityId);
      if (current) await localDb.ingredientLots.put({ ...current, lotCode: String(row.lot_code ?? current.lotCode), supplierName: (row.supplier_name as string | null) ?? current.supplierName, dryMatterFraction: (row.dry_matter_fraction as number | null) ?? current.dryMatterFraction, coaDocumentRef: (row.coa_document_ref as string | null) ?? current.coaDocumentRef, status: (row.status as LocalIngredientLot["status"]) ?? current.status, coaReviewStatus: (row.coa_review_status as LocalIngredientLot["coaReviewStatus"]) ?? current.coaReviewStatus, version, updatedAt: String(row.updated_at ?? new Date().toISOString()), syncState: "synced" });
    } else if (operation.entityType === "ration_draft") {
      const current = await localDb.formulaDrafts.get(operation.entityId);
      if (current) await localDb.formulaDrafts.put({ ...current, name: String(row.draft_name ?? current.name), strainProfileId: String(row.strain_profile_id ?? current.strainProfileId), ageDay: Number(row.age_day ?? current.ageDay), sexBasis: (row.sex_basis as LocalFormulaDraft["sexBasis"]) ?? current.sexBasis, phaseCode: String(row.phase_code ?? current.phaseCode), targetMarketWeightG: (row.target_market_weight_g as number | null) ?? current.targetMarketWeightG, marketClass: ((row.payload as Record<string, unknown> | undefined)?.market_class as string | null) ?? current.marketClass, liveWeightG: ((row.payload as Record<string, unknown> | undefined)?.live_weight_g as number | null) ?? current.liveWeightG, earlyDeveloping: Boolean((row.payload as Record<string, unknown> | undefined)?.early_developing ?? current.earlyDeveloping), digestibilityPreference: ((row.payload as Record<string, unknown> | undefined)?.digestibility_preference as LocalFormulaDraft["digestibilityPreference"]) ?? current.digestibilityPreference, proxyAcknowledged: Boolean((row.payload as Record<string, unknown> | undefined)?.proxy_acknowledged ?? current.proxyAcknowledged), version, updatedAt: String(row.updated_at ?? new Date().toISOString()), syncState: "synced" });
    } else if (operation.entityType === "ingredient_analysis") {
      const current = await localDb.ingredientAnalyses.get(operation.entityId);
      if (current) await localDb.ingredientAnalyses.put({ ...current, reviewStatus: (row.review_status as LocalIngredientAnalysis["reviewStatus"]) ?? current.reviewStatus, syncState: "synced" });
    } else if (operation.entityType === "ingredient_lot_price") {
      const current = await localDb.ingredientLots.get(operation.entityId);
      if (current) await localDb.ingredientLots.put({
        ...current,
        pricePerKg: Number(row.price_per_kg_as_fed ?? current.pricePerKg),
        currency: String(row.currency ?? current.currency),
        syncState: "synced"
      });
    }
    await localDb.outbox.update(opId, { status: "resolved_server", lastError: undefined });
  });
}

export async function resolveConflictKeepLocal(opId: string) {
  const operation = await localDb.outbox.get(opId);
  if (!operation || operation.status !== "conflict") throw new Error("Conflict operation not found.");
  if (operation.entityType === "inventory_command") throw new Error("Inventory commands cannot be blindly replayed. Refresh the server stock snapshot and create a new command after review.");
  const version = operation.serverVersion ?? Number(operation.serverSnapshot?.record_version ?? 0);
  await localDb.transaction("rw", localDb.ingredientLots, localDb.ingredientAnalyses, localDb.formulaDrafts, localDb.outbox, async () => {
    let nextOperation: OutboxOperation = { ...operation, opId: crypto.randomUUID(), baseVersion: operation.entityType === "ingredient_analysis" ? 0 : version, createdAt: new Date().toISOString(), status: "pending", lastError: undefined, serverSnapshot: undefined, serverVersion: undefined };
    if (operation.entityType === "ingredient_lot") {
      const current = await localDb.ingredientLots.get(operation.entityId);
      if (current) await localDb.ingredientLots.update(operation.entityId, { version, syncState: "queued" });
    } else if (operation.entityType === "ration_draft") {
      const current = await localDb.formulaDrafts.get(operation.entityId);
      if (current) await localDb.formulaDrafts.update(operation.entityId, { version, syncState: "queued" });
    } else if (operation.entityType === "ingredient_analysis") {
      const current = await localDb.ingredientAnalyses.get(operation.entityId);
      if (current) {
        const newId = crypto.randomUUID();
        await localDb.ingredientAnalyses.delete(operation.entityId);
        await localDb.ingredientAnalyses.add({ ...current, id: newId, version: 0, createdAt: new Date().toISOString(), syncState: "queued", reviewStatus: "pending" });
        nextOperation = { ...nextOperation, entityId: newId };
      }
    } else if (operation.entityType === "ingredient_lot_price") {
      const current = await localDb.ingredientLots.get(operation.entityId);
      if (current) await localDb.ingredientLots.update(operation.entityId, { syncState: "queued" });
    }
    await localDb.outbox.add(nextOperation);
    await localDb.outbox.update(opId, { status: "resolved_local", lastError: "Local version explicitly re-submitted after conflict." });
  });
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
  else if (entityType === "ingredient_analysis") await localDb.ingredientAnalyses.update(entityId, { syncState: "conflict" });
  else await localDb.formulaDrafts.update(entityId, { syncState: "conflict" });
}

export async function getLocalCoaFile(lotId: string) {
  return localDb.coaFiles.get(lotId);
}

export async function deleteLocalCoaFile(lotId: string) {
  await localDb.coaFiles.delete(lotId);
}
