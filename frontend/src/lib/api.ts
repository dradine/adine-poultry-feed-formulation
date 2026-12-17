export type TenantHeaderOptions = {
  json?: boolean;
};

export function tenantAuthHeaders(
  accessToken: string,
  tenantId: string,
  options: TenantHeaderOptions = {}
): Record<string, string> {
  if (!accessToken.trim()) throw new Error("A valid access token is required.");
  if (!tenantId.trim()) throw new Error("A tenant/workspace ID is required.");
  return {
    Authorization: `Bearer ${accessToken}`,
    "X-Tenant-ID": tenantId,
    ...(options.json ? { "Content-Type": "application/json" } : {})
  };
}


export async function fetchV11LotMatrixPreview(
  apiBaseUrl: string,
  accessToken: string,
  tenantId: string,
  lotId: string,
  strainProductId: string
): Promise<Record<string, unknown>> {
  if (!apiBaseUrl.trim()) throw new Error("A secure API URL is required.");
  const query = new URLSearchParams({ lot_id: lotId, strain_product_id: strainProductId });
  let base = apiBaseUrl;
  while (base.endsWith("/")) base = base.slice(0, -1);
  const response = await fetch(`${base}/v1/research/v1-1/lot-matrix-preview?${query.toString()}`, {
    method: "GET",
    headers: tenantAuthHeaders(accessToken, tenantId)
  });
  const body = await response.json().catch(() => ({} as Record<string, unknown>));
  if (!response.ok) {
    const detail = body && typeof body === "object" ? (body as Record<string, unknown>).detail : undefined;
    const message = typeof detail === "string"
      ? detail
      : detail && typeof detail === "object"
        ? [String((detail as Record<string, unknown>).code ?? ""), String((detail as Record<string, unknown>).message ?? "")]
            .filter(Boolean).join(": ")
        : "v1.1 lot-matrix preview failed.";
    throw new Error(message);
  }
  return body as Record<string, unknown>;
}


export type NativeStrainCataloguePreviewRequest = {
  strain_profile_id: "INDIAN_RIVER" | "ARIAN_BROILER";
  age_day: number;
  target_market_weight_kg?: number;
  profile_code?: string;
  profile_kind?: "standard_corn_wheat_soy" | "all_plant_protein_based";
  source_table?: "15" | "16" | "17" | "18" | "19";
  nutrient_ids?: string[];
};

export async function fetchNativeStrainCataloguePreview(
  apiBaseUrl: string,
  accessToken: string,
  tenantId: string,
  request: NativeStrainCataloguePreviewRequest
): Promise<Record<string, unknown>> {
  if (!apiBaseUrl.trim()) throw new Error("A secure API URL is required.");
  let base = apiBaseUrl;
  while (base.endsWith("/")) base = base.slice(0, -1);
  const response = await fetch(`${base}/v1/strain-catalogue/preview`, {
    method: "POST",
    headers: tenantAuthHeaders(accessToken, tenantId, { json: true }),
    body: JSON.stringify(request)
  });
  const body = await response.json().catch(() => ({} as Record<string, unknown>));
  if (!response.ok) {
    const detail = body && typeof body === "object" ? (body as Record<string, unknown>).detail : undefined;
    const message = detail && typeof detail === "object"
      ? [String((detail as Record<string, unknown>).code ?? ""), String((detail as Record<string, unknown>).message ?? "")]
          .filter(Boolean).join(": ")
      : typeof detail === "string" ? detail : "Native strain catalogue preview failed.";
    throw new Error(message);
  }
  if (body.preview_only !== true || body.solver_eligible !== false || body.production_eligible !== false) {
    throw new Error("Native strain response violated the preview-only safety contract.");
  }
  return body as Record<string, unknown>;
}


export type FormulationEngine = "legacy" | "v163";

export function formulationEndpoint(engine: FormulationEngine = "legacy"): string {
  return engine === "v163"
    ? "/v1/rations/formulate/v1.6.3-preview"
    : "/v1/rations/formulate";
}
