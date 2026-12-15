export type RequirementDecision = {
  lower_value?: unknown;
  upper_value?: unknown;
  target_value?: unknown;
};

function optionalFiniteBound(value: unknown, field: string): number | undefined {
  if (value === null || value === undefined) return undefined;
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    throw new Error(`Invalid resolved requirement bound: ${field}`);
  }
  return value;
}

/**
 * Convert only explicit hard bounds from the approved requirement resolver.
 * target_value is advisory metadata and must never become an LP constraint.
 */
export function resolvedHardBounds(decision: RequirementDecision): {
  lower: number | undefined;
  upper: number | undefined;
} {
  const lower = optionalFiniteBound(decision.lower_value, "lower_value");
  const upper = optionalFiniteBound(decision.upper_value, "upper_value");
  if (lower !== undefined && upper !== undefined && lower > upper) {
    throw new Error("Resolved lower requirement bound cannot exceed upper bound.");
  }
  return { lower, upper };
}
