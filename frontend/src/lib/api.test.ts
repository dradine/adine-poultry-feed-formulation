import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchV11LotMatrixPreview, formulationEndpoint, tenantAuthHeaders } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("tenantAuthHeaders", () => {
  it("always binds an authenticated request to an explicit tenant", () => {
    expect(tenantAuthHeaders("access-token", "tenant-123")).toEqual({
      Authorization: "Bearer access-token",
      "X-Tenant-ID": "tenant-123"
    });
  });

  it("adds JSON content type only when requested", () => {
    expect(tenantAuthHeaders("access-token", "tenant-123", { json: true })).toEqual({
      Authorization: "Bearer access-token",
      "X-Tenant-ID": "tenant-123",
      "Content-Type": "application/json"
    });
  });

  it("fails closed when the token or tenant is missing", () => {
    expect(() => tenantAuthHeaders("", "tenant-123")).toThrow("access token");
    expect(() => tenantAuthHeaders("access-token", "")).toThrow("tenant/workspace ID");
  });
});


describe("fetchV11LotMatrixPreview", () => {
  it("calls the authenticated tenant-scoped read-only preview endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "APPROVED_LOT_MATRIX", preview_only: true, production_eligible: false })
    });
    vi.stubGlobal("fetch", fetchMock);
    const result = await fetchV11LotMatrixPreview(
      "https://api.example/", "access-token", "tenant-123", "lot-123", "ARIAN_BROILER"
    );
    expect(result.status).toBe("APPROVED_LOT_MATRIX");
    expect(fetchMock).toHaveBeenCalledWith(
      "https://api.example/v1/research/v1-1/lot-matrix-preview?lot_id=lot-123&strain_product_id=ARIAN_BROILER",
      { method: "GET", headers: { Authorization: "Bearer access-token", "X-Tenant-ID": "tenant-123" } }
    );
  });

  it("surfaces structured API gate failures without hiding their code", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({ detail: { code: "BLOCKED_NO_VALID_PRICE", message: "No current price." } })
    }));
    await expect(fetchV11LotMatrixPreview(
      "https://api.example", "access-token", "tenant-123", "lot-123", "ARIAN_BROILER"
    )).rejects.toThrow("BLOCKED_NO_VALID_PRICE: No current price.");
  });
});


describe("formulationEndpoint", () => {
  it("uses the v1.6.3 engine as the default and keeps legacy explicit", () => {
    expect(formulationEndpoint()).toBe("/v1/rations/formulate/v1.6.3-preview");
    expect(formulationEndpoint("legacy")).toBe("/v1/rations/formulate");
  });

  it("routes the explicit v1.6.3 choice to the isolated preview endpoint", () => {
    expect(formulationEndpoint("v163")).toBe("/v1/rations/formulate/v1.6.3-preview");
  });
});
