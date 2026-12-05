export class SyncConflictError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SyncConflictError";
  }
}

export function syncFailureStatus(error: unknown): "conflict" | "pending" {
  return error instanceof SyncConflictError ? "conflict" : "pending";
}
