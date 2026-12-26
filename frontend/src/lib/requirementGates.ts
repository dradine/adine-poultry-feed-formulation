export type RequirementGateSnapshot = {
  source_gates_passed?: boolean | null;
  analysis_source_gates_passed?: boolean | null;
};

/**
 * Exact-formula analysis has a distinct gate from full-coverage production.
 * Older API snapshots may only expose source_gates_passed, so retain that
 * compatibility fallback while preferring the explicit analysis gate.
 */
export function analysisSourceGatePassed(snapshot?: RequirementGateSnapshot | null): boolean {
  return snapshot?.analysis_source_gates_passed ?? snapshot?.source_gates_passed ?? false;
}

/** Candidate generation requires the stricter, complete production gate. */
export function candidateSourceGatePassed(snapshot?: RequirementGateSnapshot | null): boolean {
  return snapshot?.source_gates_passed === true;
}
