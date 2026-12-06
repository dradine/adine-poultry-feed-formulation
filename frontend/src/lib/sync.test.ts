import { beforeEach, describe, expect, it, vi } from "vitest";

const { fromMock, downloadMock } = vi.hoisted(() => ({
  fromMock: vi.fn(),
  downloadMock: vi.fn()
}));

vi.mock("./supabase", () => ({
  apiBaseUrl: "https://api.example.test",
  supabase: { storage: { from: fromMock } }
}));

import { downloadIngredientCoa } from "./sync";

describe("ingredient COA download", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    fromMock.mockReturnValue({ download: downloadMock });
  });

  it("downloads the exact tenant-scoped object from the private COA bucket", async () => {
    const blob = new Blob(["verified-coa"], { type: "application/pdf" });
    downloadMock.mockResolvedValue({ data: blob, error: null });

    const result = await downloadIngredientCoa("tenant-1/lot-1/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa_report.pdf");

    expect(fromMock).toHaveBeenCalledWith("ingredient-coa");
    expect(downloadMock).toHaveBeenCalledWith("tenant-1/lot-1/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa_report.pdf");
    expect(result.fileName).toBe("report.pdf");
    expect(result.contentType).toBe("application/pdf");
    expect(await result.blob.text()).toBe("verified-coa");
  });

  it("does not return a file when storage access fails", async () => {
    downloadMock.mockResolvedValue({ data: null, error: { message: "denied" } });
    await expect(downloadIngredientCoa("tenant-1/lot-1/private.pdf")).rejects.toThrow("COA could not be downloaded");
  });

  it("rejects empty object references", async () => {
    await expect(downloadIngredientCoa(" ")).rejects.toThrow("reference is missing");
    expect(fromMock).not.toHaveBeenCalled();
  });
});
