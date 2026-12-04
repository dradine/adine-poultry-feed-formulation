import Dexie, { type Table } from "dexie";

export type SyncState = "local" | "queued" | "synced" | "conflict";
export type EvidenceClass = "COA" | "laboratory" | "literature_prior" | "user_entered";

export interface LocalIngredient {
  id: string;
  tenantId: string;
  name: string;
  category: string;
  pricePerKg: number | null;
  currency: string;
  nutrients: Record<string, { value: number | null; unit: string; basis: string; digestibilitySystem: string; energySystem?: string | null }>;
  evidenceClass: EvidenceClass;
  sourceRef: string | null;
  version: number;
  updatedAt: string;
  syncState: SyncState;
}

export interface LocalFormulaDraft {
  id: string;
  tenantId: string;
  name: string;
  strainProfileId: string;
  phaseCode: string;
  ageDay: number;
  sexBasis: "male" | "female" | "as_hatched" | "mixed" | "unknown";
  createdAt: string;
  updatedAt: string;
  syncState: SyncState;
}

export interface OutboxOperation {
  opId: string;
  tenantId: string;
  entityType: "ingredient" | "formula";
  entityId: string;
  action: "upsert" | "delete";
  payload: unknown;
  baseVersion: number;
  createdAt: string;
  status: "pending" | "sent" | "conflict" | "failed";
}

class AdinehLocalDatabase extends Dexie {
  ingredients!: Table<LocalIngredient, string>;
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
      await transaction.table("ingredients").toCollection().modify((row: LocalIngredient) => {
        row.tenantId ??= "local-only";
      });
      await transaction.table("formulaDrafts").toCollection().modify((row: LocalFormulaDraft) => {
        row.tenantId ??= "local-only";
      });
      await transaction.table("outbox").toCollection().modify((row: OutboxOperation) => {
        row.tenantId ??= "local-only";
        if (row.payload && typeof row.payload === "object" && "tenantId" in row.payload) {
          (row.payload as { tenantId: string }).tenantId ??= row.tenantId;
        }
      });
    });
  }
}

export const localDb = new AdinehLocalDatabase();

export async function saveIngredientLocal(input: Omit<LocalIngredient, "id" | "version" | "updatedAt" | "syncState">) {
  const now = new Date().toISOString();
  const id = crypto.randomUUID();
  const record: LocalIngredient = {
    ...input,
    id,
    version: 0,
    updatedAt: now,
    syncState: "queued"
  };
  const operation: OutboxOperation = {
    opId: crypto.randomUUID(),
    tenantId: input.tenantId,
    entityType: "ingredient",
    entityId: id,
    action: "upsert",
    payload: record,
    baseVersion: 0,
    createdAt: now,
    status: "pending"
  };
  await localDb.transaction("rw", localDb.ingredients, localDb.outbox, async () => {
    await localDb.ingredients.add(record);
    await localDb.outbox.add(operation);
  });
  return record;
}


export async function saveFormulaDraftLocal(input: Omit<LocalFormulaDraft, "id" | "createdAt" | "updatedAt" | "syncState">) {
  const now = new Date().toISOString();
  const record: LocalFormulaDraft = {
    ...input,
    id: crypto.randomUUID(),
    createdAt: now,
    updatedAt: now,
    syncState: "queued"
  };
  const operation: OutboxOperation = {
    opId: crypto.randomUUID(),
    tenantId: input.tenantId,
    entityType: "formula",
    entityId: record.id,
    action: "upsert",
    payload: record,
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

export async function getLocalFormulaDrafts(tenantId: string) {
  const rows = await localDb.formulaDrafts.where("tenantId").equals(tenantId).toArray();
  return rows.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export async function getLocalIngredients(tenantId: string) {
  const rows = await localDb.ingredients.where("tenantId").equals(tenantId).toArray();
  return rows.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export async function getLocalCounts(tenantId: string) {
  const [ingredients, drafts, pendingSync] = await Promise.all([
    localDb.ingredients.where("tenantId").equals(tenantId).count(),
    localDb.formulaDrafts.where("tenantId").equals(tenantId).count(),
    localDb.outbox.where("[tenantId+status+createdAt]").between(
      [tenantId, "pending", Dexie.minKey],
      [tenantId, "pending", Dexie.maxKey]
    ).count()
  ]);
  return { ingredients, drafts, pendingSync };
}