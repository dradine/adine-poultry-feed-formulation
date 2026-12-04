export interface NutrientObservation {
  value: number;
  unit: string;
  basis: "as_fed" | "dry_matter";
  digestibilitySystem: "total" | "AID" | "SID" | "available" | "digestible" | "not_applicable";
  energySystem?: "ME" | "AME" | "AMEn" | "NE" | null;
}

export interface IngredientInput {
  id: string;
  costPerKg: number;
  minInclusion: number;
  maxInclusion: number;
  nutrients: Record<string, NutrientObservation>;
}

export interface NutrientConstraint {
  nutrientId: string;
  lower?: number;
  upper?: number;
  unit: string;
  basis: "as_fed" | "dry_matter";
  digestibilitySystem: NutrientObservation["digestibilitySystem"];
  energySystem?: NutrientObservation["energySystem"];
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

function metadataMatches(observation: NutrientObservation, requirement: NutrientConstraint) {
  return observation.unit === requirement.unit
    && observation.basis === requirement.basis
    && observation.digestibilitySystem === requirement.digestibilitySystem
    && (observation.energySystem ?? null) === (requirement.energySystem ?? null);
}

function nutrientValues(request: OfflineLpRequest, constraint: NutrientConstraint) {
  return request.ingredients.map((item) => {
    const observation = item.nutrients[constraint.nutrientId];
    if (!observation || !Number.isFinite(observation.value)) {
      throw new Error(`مقدار ${constraint.nutrientId} برای همه مواد اولیه موجود نیست؛ داده ناشناخته صفر فرض نمی‌شود.`);
    }
    if (!metadataMatches(observation, constraint)) {
      throw new Error(`عدم تطابق واحد، basis، سیستم قابلیت هضم یا سیستم انرژی برای ${constraint.nutrientId}.`);
    }
    return observation.value;
  });
}

export function buildLpText(request: OfflineLpRequest): string {
  if (request.ingredients.length < 1) throw new Error("حداقل یک ماده اولیه لازم است.");
  if (!request.requirements.length) throw new Error("حداقل یک محدودیت تغذیه‌ای لازم است.");
  const vars = request.ingredients.map((_, i) => `x${i}`);
  const terms = (values: number[]) => values.map((value, i) => `${value.toPrecision(12)} ${vars[i]}`).join(" + ");
  const lines = ["Minimize", ` obj: ${terms(request.ingredients.map((item) => item.costPerKg))}`, "Subject To"];
  lines.push(` mass_balance: ${vars.join(" + ")} = 1`);
  request.requirements.forEach((constraint, index) => {
    const expression = terms(nutrientValues(request, constraint));
    const safeName = `n${index}_${constraint.nutrientId.replace(/[^a-zA-Z0-9_]/g, "_")}`;
    if (constraint.lower !== undefined) lines.push(` ${safeName}_min: ${expression} >= ${constraint.lower}`);
    if (constraint.upper !== undefined) lines.push(` ${safeName}_max: ${expression} <= ${constraint.upper}`);
  });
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
    const observations = request.ingredients.map((item) => item.nutrients[constraint.nutrientId]);
    if (observations.some((observation) => !observation || !Number.isFinite(observation.value))) {
      violations.push(`missing_nutrient:${constraint.nutrientId}`);
      continue;
    }
    if (observations.some((observation) => !metadataMatches(observation, constraint))) {
      violations.push(`metadata_mismatch:${constraint.nutrientId}`);
      continue;
    }
    const supply = request.ingredients.reduce((sum, item) => sum + inclusions[item.id] * item.nutrients[constraint.nutrientId].value, 0);
    if (constraint.lower !== undefined && supply < constraint.lower - tolerance) violations.push(`lower:${constraint.nutrientId}`);
    if (constraint.upper !== undefined && supply > constraint.upper + tolerance) violations.push(`upper:${constraint.nutrientId}`);
  }
  return { valid: violations.length === 0, violations, massBalance };
}

export function extractHighsInclusions(
  raw: unknown,
  ingredients: Pick<IngredientInput, "id">[]
): Record<string, number> {
  if (!raw || typeof raw !== "object") throw new Error("ساختار پاسخ حل‌گر معتبر نیست.");
  const columns = (raw as { Columns?: Record<string, { Primal?: unknown }> }).Columns;
  if (!columns || typeof columns !== "object") throw new Error("ستون‌های پاسخ حل‌گر موجود نیستند.");
  return Object.fromEntries(
    ingredients.map((item, index) => {
      const value = columns[`x${index}`]?.Primal;
      if (typeof value !== "number" || !Number.isFinite(value)) {
        throw new Error(`مقدار ورود ماده اولیه ${item.id} در پاسخ حل‌گر معتبر نیست.`);
      }
      return [item.id, value];
    })
  );
}
