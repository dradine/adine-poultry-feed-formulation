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
