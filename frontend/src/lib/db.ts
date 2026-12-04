import Dexie, { type Table } from "dexie";

export type SyncState = "local" | "queued" | "synced" | "conflict";
export type EvidenceClass = "COA" | "laboratory" | "literature_prior" | "user_entered";

export interface LocalIngredient {
  id: string;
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

export async function getLocalCounts() {
  const [ingredients, drafts, pendingSync] = await Promise.all([
    localDb.ingredients.count(),
    localDb.formulaDrafts.count(),
    localDb.outbox.where("status").equals("pending").count()
  ]);
  return { ingredients, drafts, pendingSync };
}