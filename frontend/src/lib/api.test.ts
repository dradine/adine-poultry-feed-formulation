import { describe, expect, it } from "vitest";
import { tenantAuthHeaders } from "./api";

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
