export class SyncConflictError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SyncConflictError";
  }
}

export class SyncRejectedError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SyncRejectedError";
  }
}

export function syncFailureStatus(error: unknown): "conflict" | "failed" | "pending" {
  if (error instanceof SyncConflictError) return "conflict";
  if (error instanceof SyncRejectedError) return "failed";
  return "pending";
}
