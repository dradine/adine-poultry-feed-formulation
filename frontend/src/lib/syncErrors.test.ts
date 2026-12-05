import { describe, expect, it } from "vitest";
import { SyncConflictError, syncFailureStatus } from "./syncErrors";

describe("sync failure classification", () => {
  it("marks idempotency payload mismatches as conflicts", () => {
    expect(syncFailureStatus(new SyncConflictError("payload mismatch"))).toBe("conflict");
  });

  it("keeps ordinary transport and permission failures retryable", () => {
    expect(syncFailureStatus(new Error("network unavailable"))).toBe("pending");
    expect(syncFailureStatus("unknown")).toBe("pending");
  });
});
