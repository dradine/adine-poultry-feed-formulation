export interface IngredientInput {
  id: string;
  costPerKg: number;
  minInclusion: number;
  maxInclusion: number;
  nutrients: Record<string, number>;
}

export interface NutrientConstraint {
  nutrientId: string;
  lower?: number;
  upper?: number;
}

export interface OfflineLpRequest {
  ingredients: IngredientInput[];
  requirements: NutrientConstraint[];
  currency: string;
}

export interface OfflineLpResult {
  status: "CANDIDATE_NOT_APPROVED";
  objective: number;
  inclusions: Record<string, number>;
  massBalance: number;
  validation: { valid: boolean; violations: string[] };
}

export function buildLpText(request: OfflineLpRequest): string {
  if (request.ingredients.length < 2) throw new Error("حداقل دو ماده اولیه لازم است.");
  if (!request.requirements.length) throw new Error("حداقل یک محدودیت تغذیه‌ای لازم است.");
  const vars = request.ingredients.map((_, i) => `x${i}`);
  const terms = (values: number[]) => values.map((value, i) => `${value.toPrecision(12)} ${vars[i]}`).join(" + ");
  const lines = ["Minimize", ` obj: ${terms(request.ingredients.map((item) => item.costPerKg))}`, "Subject To"];
  lines.push(` mass_balance: ${vars.join(" + ")} = 1`);
  for (const constraint of request.requirements) {
    const coefficients = request.ingredients.map((item) => {
      const value = item.nutrients[constraint.nutrientId];
      if (!Number.isFinite(value)) throw new Error(`مقدار ${constraint.nutrientId} برای همه مواد اولیه موجود نیست.`);
      return value;
    });
    const expression = terms(coefficients);
    const safeName = constraint.nutrientId.replace(/[^a-zA-Z0-9_]/g, "_");
    if (constraint.lower !== undefined) lines.push(` ${safeName}_min: ${expression} >= ${constraint.lower}`);
    if (constraint.upper !== undefined) lines.push(` ${safeName}_max: ${expression} <= ${constraint.upper}`);
  }
  lines.push("Bounds");
  request.ingredients.forEach((item, i) => {
    lines.push(` ${item.minInclusion} <= ${vars[i]} <= ${item.maxInclusion}`);
  });
  lines.push("End");
  return lines.join("\n");
}

export function validateOfflineResult(request: OfflineLpRequest, inclusions: Record<string, number>, tolerance = 1e-8) {
  const violations: string[] = [];
  const values = request.ingredients.map((item) => inclusions[item.id]);
  if (values.some((value) => !Number.isFinite(value))) violations.push("missing_or_non_finite_inclusion");
  const massBalance = values.reduce((sum, value) => sum + (Number.isFinite(value) ? value : 0), 0);
  if (Math.abs(massBalance - 1) > tolerance) violations.push("mass_balance");
  request.ingredients.forEach((item) => {
    const value = inclusions[item.id];
    if (value < item.minInclusion - tolerance || value > item.maxInclusion + tolerance) violations.push(`bounds:${item.id}`);
  });
  for (const constraint of request.requirements) {
    const supply = request.ingredients.reduce((sum, item) => sum + inclusions[item.id] * item.nutrients[constraint.nutrientId], 0);
    if (constraint.lower !== undefined && supply < constraint.lower - tolerance) violations.push(`lower:${constraint.nutrientId}`);
    if (constraint.upper !== undefined && supply > constraint.upper + tolerance) violations.push(`upper:${constraint.nutrientId}`);
  }
  return { valid: violations.length === 0, violations, massBalance };
}