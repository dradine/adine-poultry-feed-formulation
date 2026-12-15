import {
  deleteLocalCoaFile,
  getLocalCoaFile,
  getPendingOutbox,
  mergeWorkspaceSyncSnapshot,
  mergeLocalInventorySnapshot,
  type WorkspaceSyncSnapshot,
  localDb,
  markDraftSynced,
  markAnalysisSynced,
  markLotPriceSynced,
  markLotPricePending,
  markEntityConflict,
  markLotSynced,
  updateOutboxStatus,
  type OutboxOperation
} from "./db";
import { apiBaseUrl, supabase } from "./supabase";
import { SyncConflictError, SyncRejectedError, syncFailureStatus } from "./syncErrors";

export interface SyncSummary {
  applied: number;
  conflicts: number;
  failed: number;
  pending: number;
}

function sha256Hex(bytes: ArrayBuffer): Promise<string> {
  return crypto.subtle.digest("SHA-256", bytes).then((digest) =>
    Array.from(new Uint8Array(digest)).map((byte) => byte.toString(16).padStart(2, "0")).join("")
  );
}

function safeFileName(name: string) {
  return name.normalize("NFKD").replace(/[^a-zA-Z0-9._-]+/g, "_").slice(-120) || "coa.pdf";
}

async function sendOperation(operation: OutboxOperation, tenantId: string, accessToken: string, payload: Record<string, unknown>) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  const analysis = operation.entityType === "ingredient_analysis";
  const response = await fetch(`${apiBaseUrl}${analysis ? "/v1/sync/ingredient-analysis" : "/v1/sync/batch"}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${accessToken}`, "X-Tenant-ID": tenantId },
    body: JSON.stringify(analysis ? { operation_id: operation.opId, analysis_id: operation.entityId, base_version: operation.baseVersion, payload } : {
      operations: [{ operation_id: operation.opId, entity_id: operation.entityId, entity_type: operation.entityType, action: operation.action, base_version: operation.baseVersion, device_id: "web-pwa", payload }]
    })
  });
  if (!response.ok) throw new Error(`Sync API returned ${response.status}`);
  const body = await response.json() as { status?: string; server_record?: Record<string, unknown>; current_version?: number; results?: Array<{ status: string; server_record?: Record<string, unknown>; current_version?: number }> };
  const result = analysis ? body : body.results?.[0];
  if (!result) throw new Error("Sync API returned an empty operation result");
  return result as { status: string; server_record?: Record<string, unknown>; current_version?: number };
}

async function uploadCoa(tenantId: string, lotId: string) {
  if (!supabase) throw new Error("Supabase client is not configured");
  const file = await getLocalCoaFile(lotId);
  if (!file) return null;
  const sha256 = await sha256Hex(await file.blob.arrayBuffer());
  // Content-addressed paths make retries idempotent without overwriting a different COA.
  const objectPath = `${tenantId}/${lotId}/${sha256}_${safeFileName(file.fileName)}`;
  const { error } = await supabase.storage.from("ingredient-coa").upload(objectPath, file.blob, {
    contentType: file.mimeType,
    upsert: false
  });
  if (error) {
    const duplicate = String(error.statusCode ?? "") === "409" || /already exists|duplicate/i.test(error.message);
    if (!duplicate) throw new Error(`COA upload failed: ${error.message}`);
    const { data: existing, error: readError } = await supabase.storage.from("ingredient-coa").download(objectPath);
    if (readError || !existing) throw new Error("Existing content-addressed COA could not be verified");
    const existingSha256 = await sha256Hex(await existing.arrayBuffer());
    if (existingSha256 !== sha256) throw new SyncConflictError("Existing COA object does not match its content-addressed path");
  }
  return {
    objectPath,
    sha256,
    fileName: file.fileName,
    mimeType: file.mimeType
  };
}

async function attachCoaMetadata(
  tenantId: string,
  lotId: string,
  accessToken: string,
  metadata: { objectPath: string; sha256: string; fileName: string; mimeType: string }
) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  const response = await fetch(`${apiBaseUrl}/v1/ingredients/lots/${lotId}/coa`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
      "X-Tenant-ID": tenantId
    },
    body: JSON.stringify({
      object_path: metadata.objectPath,
      sha256: metadata.sha256,
      file_name: metadata.fileName,
      mime_type: metadata.mimeType
    })
  });
  if (!response.ok) throw new Error(`COA metadata registration failed: ${response.status}`);
}

async function syncPrice(operation: OutboxOperation, tenantId: string, accessToken: string) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  const response = await fetch(`${apiBaseUrl}/v1/ingredients/lots/${operation.entityId}/price`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
      "X-Tenant-ID": tenantId
    },
    body: JSON.stringify({
      operation_id: operation.opId,
      price_per_kg_as_fed: operation.payload.price_per_kg_as_fed,
      currency: operation.payload.currency
    })
  });
  const body = await response.json().catch(() => ({} as Record<string, unknown>));
  if (!response.ok) {
    const detail = body && typeof body === "object" ? (body as Record<string, unknown>).detail : undefined;
    throw new Error(typeof detail === "string" ? detail : `Price sync API returned ${response.status}`);
  }
  const price = body as Record<string, unknown>;
  if (!price.price_id
    || Number(price.price_per_kg_as_fed) !== Number(operation.payload.price_per_kg_as_fed)
    || price.currency !== operation.payload.currency
    || price.lot_id !== operation.entityId
    || price.tenant_id !== tenantId) {
    throw new SyncConflictError("Price API returned a record that does not match the queued operation");
  }
}

async function sendInventoryCommand(operation: OutboxOperation, tenantId: string, accessToken: string) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  if (operation.action !== "command") throw new SyncRejectedError("Inventory outbox operation must be append-only.");
  const command = String(operation.payload.command ?? "");
  const siteId = String(operation.payload.site_id ?? "");
  const lotId = String(operation.payload.lot_id ?? "");
  if (!siteId || !lotId || operation.tenantId !== tenantId) {
    throw new SyncRejectedError("Inventory command is missing its tenant, site or lot scope.");
  }

  let path: string;
  let body: Record<string, unknown>;
  if (["receipt", "adjustment_in", "adjustment_out", "return"].includes(command)) {
    path = "/v1/inventory/movements";
    body = {
      operation_id: operation.opId, site_id: siteId, lot_id: lotId,
      movement_type: command, quantity_kg: operation.payload.quantity_kg,
      reference_type: operation.payload.reference_type,
      reference_id: operation.payload.reference_id,
      notes: operation.payload.notes,
      occurred_at: operation.payload.occurred_at
    };
  } else if (command === "reserve") {
    path = "/v1/inventory/reservations";
    body = {
      operation_id: operation.opId, site_id: siteId, lot_id: lotId,
      quantity_kg: operation.payload.quantity_kg,
      reference_type: operation.payload.reference_type ?? "offline_queue",
      reference_id: operation.payload.reference_id,
      expires_at: operation.payload.expires_at
    };
  } else if (command === "release" || command === "consume") {
    const reservationId = String(operation.payload.reservation_id ?? "");
    if (!reservationId) throw new SyncRejectedError("Reservation identifier is required for release or consumption.");
    path = `/v1/inventory/reservations/${reservationId}/${command}`;
    body = { operation_id: operation.opId, occurred_at: operation.payload.occurred_at };
  } else {
    throw new SyncRejectedError("Unsupported inventory command.");
  }

  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
      "X-Tenant-ID": tenantId
    },
    body: JSON.stringify(body)
  });
  const result = await response.json().catch(() => ({} as Record<string, unknown>));
  if (!response.ok) {
    const rawDetail = (result as Record<string, unknown>).detail;
    const detail = rawDetail && typeof rawDetail === "object"
      ? String((rawDetail as Record<string, unknown>).message ?? "Inventory command rejected")
      : typeof rawDetail === "string" ? rawDetail : `Inventory API returned ${response.status}`;
    if (response.status === 409) throw new SyncConflictError(detail);
    if ([400, 403, 404, 422].includes(response.status)) throw new SyncRejectedError(detail);
    throw new Error(detail);
  }
  return result;
}

export async function syncPendingOperations(
  tenantId: string,
  accessToken: string
): Promise<SyncSummary> {
  if (!navigator.onLine) throw new Error("Device is offline");
  const pending = await getPendingOutbox(tenantId);
  const ordered = pending.sort((a, b) => {
    const time = a.createdAt.localeCompare(b.createdAt);
    if (time !== 0) return time;
    const rank = (type: string) => type === "ingredient_lot" ? 0 : type === "ingredient_lot_price" ? 1 : type === "ingredient_analysis" ? 2 : type === "ration_draft" ? 3 : 4;
    return rank(a.entityType) - rank(b.entityType);
  });
  const summary: SyncSummary = { applied: 0, conflicts: 0, failed: 0, pending: 0 };
  const blockedInventoryTargets = new Set<string>();
  let inventoryDirty = false;

  for (const operation of ordered) {
    let inventoryTarget: string | null = null;
    try {
      if (operation.entityType === "inventory_command") {
        inventoryTarget = `${String(operation.payload.site_id ?? "")}:${String(operation.payload.lot_id ?? "")}`;
        if (blockedInventoryTargets.has(inventoryTarget)) {
          summary.pending += 1;
          continue;
        }
        await sendInventoryCommand(operation, tenantId, accessToken);
        await updateOutboxStatus(operation.opId, "sent");
        inventoryDirty = true;
        summary.applied += 1;
        continue;
      }
      if (operation.entityType === "ingredient_lot_price") {
        const lot = await localDb.ingredientLots.get(operation.entityId);
        if (!lot || lot.tenantId !== tenantId || lot.version < 1) {
          summary.pending += 1;
          continue;
        }
        await syncPrice(operation, tenantId, accessToken);
        await updateOutboxStatus(operation.opId, "sent");
        await markLotPriceSynced(operation.entityId);
        summary.applied += 1;
        continue;
      }

      if (operation.entityType === "ingredient_analysis") {
        const lotId = String(operation.payload.lot_id ?? "");
        const lot = await localDb.ingredientLots.get(lotId);
        if (!lot || lot.tenantId !== tenantId || lot.syncState !== "synced") { summary.pending += 1; continue; }
      }

      const payload = { ...operation.payload };
      const result = await sendOperation(operation, tenantId, accessToken, payload);
      if (result.status === "conflict") {
        await updateOutboxStatus(operation.opId, "conflict", "Server record version differs from base_version", result.server_record, result.current_version);
        await markEntityConflict(operation.entityType, operation.entityId);
        summary.conflicts += 1;
        continue;
      }
      if (result.status !== "applied") throw new Error(`Unexpected sync status: ${result.status}`);

      const recordVersion = Number(result.server_record?.record_version ?? 1);
      if (operation.entityType === "ingredient_lot") {
        // Upload only after the lot operation is accepted; a version conflict must not create an orphaned COA object.
        const coa = await uploadCoa(tenantId, operation.entityId);
        if (coa) await attachCoaMetadata(tenantId, operation.entityId, accessToken, coa);
        const serverStatus = String(result.server_record?.status ?? "unverified") as "unverified" | "provisional" | "verified" | "rejected";
        const serverCoaStatus = coa ? "pending" : String(result.server_record?.coa_review_status ?? "not_submitted") as "not_submitted" | "pending" | "approved" | "rejected";
        await markLotSynced(operation.entityId, recordVersion, coa?.objectPath ?? String(result.server_record?.coa_document_ref ?? ""), serverStatus, serverCoaStatus);
        if (coa) await deleteLocalCoaFile(operation.entityId);
      } else if (operation.entityType === "ingredient_analysis") {
        await markAnalysisSynced(operation.entityId);
      } else {
        await markDraftSynced(operation.entityId, recordVersion);
      }
      await updateOutboxStatus(operation.opId, "sent");
      summary.applied += 1;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown sync error";
      const failure = syncFailureStatus(error);
      if (operation.entityType === "inventory_command") {
        if (inventoryTarget) blockedInventoryTargets.add(inventoryTarget);
        if (failure === "conflict") {
          let serverSnapshot: Record<string, unknown> | undefined;
          try {
            serverSnapshot = await pullInventorySnapshot(tenantId, accessToken) as unknown as Record<string, unknown>;
          } catch {
            // Keep the conflict visible even if a fresh stock snapshot cannot be pulled.
          }
          await updateOutboxStatus(operation.opId, "conflict", message, serverSnapshot);
          summary.conflicts += 1;
        } else if (failure === "failed") {
          await updateOutboxStatus(operation.opId, "failed", message);
          summary.failed += 1;
        } else {
          await updateOutboxStatus(operation.opId, "pending", message);
          summary.failed += 1;
        }
        continue;
      }
      if (failure === "conflict") {
        await updateOutboxStatus(operation.opId, "conflict", message);
        if (operation.entityType === "ingredient_lot_price") await markLotPricePending(operation.entityId, true);
        summary.conflicts += 1;
      } else if (failure === "failed") {
        await updateOutboxStatus(operation.opId, "failed", message);
        summary.failed += 1;
      } else {
        await updateOutboxStatus(operation.opId, "pending", message);
        if (operation.entityType === "ingredient_lot_price") await markLotPricePending(operation.entityId);
        summary.failed += 1;
      }
    }
  }

  if (inventoryDirty) {
    try {
      await pullInventorySnapshot(tenantId, accessToken);
    } catch {
      summary.failed += 1;
    }
  }
  summary.pending = (await getPendingOutbox(tenantId)).length;
  return summary;
}


export async function pullInventorySnapshot(tenantId: string, accessToken: string, siteId?: string) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  if (!tenantId.trim() || !accessToken.trim()) throw new Error("A verified workspace session is required for inventory pull.");
  const query = siteId ? `?site_id=${encodeURIComponent(siteId)}` : "";
  const response = await fetch(`${apiBaseUrl}/v1/inventory/snapshot${query}`, {
    method: "GET",
    headers: { Authorization: `Bearer ${accessToken}`, "X-Tenant-ID": tenantId }
  });
  const body = await response.json().catch(() => ({} as Record<string, unknown>));
  if (!response.ok) throw new Error(`Inventory snapshot API returned ${response.status}`);
  const snapshot = body as {
    tenant_id: string; site_id: string | null; sites: Array<Record<string, unknown>>;
    balances: Array<Record<string, unknown>>; movements: Array<Record<string, unknown>>;
    reservations: Array<Record<string, unknown>>; units: "kg";
  };
  return mergeLocalInventorySnapshot(snapshot, tenantId);
}

export async function pullWorkspaceSnapshot(tenantId: string, accessToken: string) {
  if (!apiBaseUrl) throw new Error("VITE_API_BASE_URL is not configured");
  if (!tenantId.trim() || !accessToken.trim()) throw new Error("A verified workspace session is required for cloud pull.");
  const response = await fetch(`${apiBaseUrl}/v1/sync/snapshot`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "X-Tenant-ID": tenantId
    }
  });
  if (!response.ok) throw new Error(`Cloud snapshot API returned ${response.status}`);
  const snapshot = await response.json() as WorkspaceSyncSnapshot;
  if (snapshot.tenant_id !== tenantId) throw new Error("Cloud snapshot tenant mismatch; local data was not changed.");
  return mergeWorkspaceSyncSnapshot(snapshot, tenantId);
}


export async function downloadIngredientCoa(objectPath: string, tenantId: string, lotId: string) {
  if (!objectPath.trim()) throw new Error("COA document reference is missing.");
  if (!tenantId.trim() || !lotId.trim() || !objectPath.startsWith(`${tenantId}/${lotId}/`)) {
    throw new Error("COA document reference does not belong to this tenant lot.");
  }
  if (!supabase) throw new Error("Supabase client is not configured");
  const { data, error } = await supabase.storage.from("ingredient-coa").download(objectPath);
  if (error || !data) throw new Error("COA could not be downloaded. Check workspace access and connectivity.");
  const leafName = objectPath.split("/").filter(Boolean).pop() || "ingredient-coa";
  const fileName = leafName.replace(/^[a-f0-9]{64}_/i, "") || "ingredient-coa";
  return { blob: data, fileName, contentType: data.type || "application/octet-stream" };
}
