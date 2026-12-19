export function weightToPercent(weightKg: number, batchSizeKg: number): number {
  if (!Number.isFinite(weightKg) || weightKg < 0) throw new RangeError("Ingredient weight must be a finite non-negative number.");
  if (!Number.isFinite(batchSizeKg) || batchSizeKg <= 0) throw new RangeError("Batch size must be a finite positive number.");
  if (weightKg > batchSizeKg) throw new RangeError("Ingredient weight cannot exceed the batch size.");
  return (weightKg / batchSizeKg) * 100;
}

export function percentToWeight(percent: number, batchSizeKg: number): number {
  if (!Number.isFinite(percent) || percent < 0 || percent > 100) throw new RangeError("Inclusion percent must be between 0 and 100.");
  if (!Number.isFinite(batchSizeKg) || batchSizeKg <= 0) throw new RangeError("Batch size must be a finite positive number.");
  return (percent / 100) * batchSizeKg;
}

export function isPositiveInclusion(value: number): boolean {
  return Number.isFinite(value) && value > 0;
}
