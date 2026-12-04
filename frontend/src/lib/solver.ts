export interface NutrientObservation {
  value: number;
  unit: string;
  basis: "as_fed" | "dry_matter";
  digestibilitySystem: "total" | "AID" | "SID" | "available" | "available_classical" | "available_cobb_unspecified" | "available_hubbard_unspecified" | "digestible" | "not_applicable";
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
  ratioEnergyNutrientId?: string;
  ratioNumeratorUnit?: string;
  ratioDenominatorUnit?: string;
}

export interface OfflineLpRequest {
  ingredients: IngredientInput[];
  requirements: NutrientConstraint[];
  currency: string;
  decimals?: number;
}

export interface OfflineLpResult {
  status: "CANDIDATE_NOT_APPROVED" | "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION";
  objective: number;
  inclusions: Record<string, number>;
  massBalance: number;
  validation: { valid: boolean; violations: string[] };
  roundedInclusions: Record<string, number>;
  roundedObjective: number;
  roundedValidation: { valid: boolean; violations: string[]; massBalance: number };
}

function metadataMatches(observation: NutrientObservation, requirement: NutrientConstraint) {
  return observation.unit === requirement.unit
    && observation.basis === requirement.basis
    && observation.digestibilitySystem === requirement.digestibilitySystem
    && (observation.energySystem ?? null) === (requirement.energySystem ?? null);
}

function ratioNumeratorMatches(observation: NutrientObservation, requirement: NutrientConstraint) {
  return observation.unit === requirement.ratioNumeratorUnit
    && observation.basis === requirement.basis
    && observation.digestibilitySystem === requirement.digestibilitySystem
    && (observation.energySystem ?? null) === null;
}

function ratioEnergyMatches(observation: NutrientObservation, requirement: NutrientConstraint) {
  return observation.unit === requirement.ratioDenominatorUnit
    && observation.basis === requirement.basis
    && observation.digestibilitySystem === "not_applicable"
    && (observation.energySystem ?? null) === (requirement.energySystem ?? null);
}

function nutrientValues(request: OfflineLpRequest, constraint: NutrientConstraint) {
  return request.ingredients.map((item) => {
    const observation = item.nutrients[constraint.nutrientId];
    if (!observation || !Number.isFinite(observation.value)) {
      throw new Error(`مقدار ${constraint.nutrientId} برای همه مواد اولیه موجود نیست؛ داده ناشناخته صفر فرض نمی‌شود.`);
    }
    const matches = constraint.ratioEnergyNutrientId
      ? ratioNumeratorMatches(observation, constraint)
      : metadataMatches(observation, constraint);
    if (!matches) {
      throw new Error(`عدم تطابق واحد، basis، سیستم قابلیت هضم یا سیستم انرژی برای ${constraint.nutrientId}.`);
    }
    return observation.value;
  });
}

function ratioEnergyValues(request: OfflineLpRequest, constraint: NutrientConstraint) {
  if (!constraint.ratioEnergyNutrientId || !constraint.ratioNumeratorUnit || !constraint.ratioDenominatorUnit || !constraint.energySystem) {
    throw new Error(`فراداده نسبت انرژی برای ${constraint.nutrientId} ناقص است.`);
  }
  return request.ingredients.map((item) => {
    const observation = item.nutrients[constraint.ratioEnergyNutrientId!];
    if (!observation || !Number.isFinite(observation.value)) {
      throw new Error(`مقدار ${constraint.ratioEnergyNutrientId} برای همه مواد اولیه موجود نیست؛ داده ناشناخته صفر فرض نمی‌شود.`);
    }
    if (!ratioEnergyMatches(observation, constraint)) {
      throw new Error(`عدم تطابق واحد، basis یا سیستم انرژی برای مخرج نسبت ${constraint.ratioEnergyNutrientId}.`);
    }
    return observation.value;
  });
}

export function buildLpText(request: OfflineLpRequest): string {
  if (request.ingredients.length < 1) throw new Error("حداقل یک ماده اولیه لازم است.");
  if (!request.requirements.length) throw new Error("حداقل یک محدودیت تغذیه‌ای لازم است.");
  const vars = request.ingredients.map((_, i) => `x${i}`);
  const terms = (values: number[]) => values.map((value, i) => `${value < 0 ? "-" : "+"} ${Math.abs(value).toPrecision(12)} ${vars[i]}`).join(" ").replace(/^\+ /, "");
  const lines = ["Minimize", ` obj: ${terms(request.ingredients.map((item) => item.costPerKg))}`, "Subject To"];
  lines.push(` mass_balance: ${vars.join(" + ")} = 1`);
  request.requirements.forEach((constraint, index) => {
    const numeratorValues = nutrientValues(request, constraint);
    const numerator = terms(numeratorValues);
    const safeName = `n${index}_${constraint.nutrientId.replace(/[^a-zA-Z0-9_]/g, "_")}`;
    if (constraint.ratioEnergyNutrientId) {
      const energyValues = ratioEnergyValues(request, constraint);
      if (constraint.lower !== undefined) {
        const lowerCoefficients = numeratorValues.map((value, i) => -value + energyValues[i] * constraint.lower! / 1000);
        lines.push(` ${safeName}_min: ${terms(lowerCoefficients)} <= 0`);
      }
      if (constraint.upper !== undefined) {
        const upperCoefficients = numeratorValues.map((value, i) => value - energyValues[i] * constraint.upper! / 1000);
        lines.push(` ${safeName}_max: ${terms(upperCoefficients)} <= 0`);
      }
    } else {
      if (constraint.lower !== undefined) lines.push(` ${safeName}_min: ${numerator} >= ${constraint.lower}`);
      if (constraint.upper !== undefined) lines.push(` ${safeName}_max: ${numerator} <= ${constraint.upper}`);
    }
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
    const numeratorObservations = request.ingredients.map((item) => item.nutrients[constraint.nutrientId]);
    if (numeratorObservations.some((observation) => !observation || !Number.isFinite(observation.value))) {
      violations.push(`missing_nutrient:${constraint.nutrientId}`);
      continue;
    }
    const numeratorValid = numeratorObservations.every((observation) => constraint.ratioEnergyNutrientId
      ? ratioNumeratorMatches(observation, constraint)
      : metadataMatches(observation, constraint));
    if (!numeratorValid) {
      violations.push(`metadata_mismatch:${constraint.nutrientId}`);
      continue;
    }
    let supply = request.ingredients.reduce((sum, item) => sum + inclusions[item.id] * item.nutrients[constraint.nutrientId].value, 0);
    if (constraint.ratioEnergyNutrientId) {
      let energyObservations: Array<NutrientObservation | undefined>;
      try {
        energyObservations = request.ingredients.map((item) => item.nutrients[constraint.ratioEnergyNutrientId!]);
        if (energyObservations.some((observation) => !observation || !Number.isFinite(observation.value))) {
          violations.push(`missing_ratio_energy:${constraint.ratioEnergyNutrientId}`);
          continue;
        }
        if (!energyObservations.every((observation) => ratioEnergyMatches(observation!, constraint))) {
          violations.push(`metadata_mismatch_ratio_energy:${constraint.ratioEnergyNutrientId}`);
          continue;
        }
        const energySupply = request.ingredients.reduce((sum, item) => sum + inclusions[item.id] * item.nutrients[constraint.ratioEnergyNutrientId!].value, 0);
        if (!Number.isFinite(energySupply) || energySupply <= 0) {
          violations.push(`invalid_ratio_energy_supply:${constraint.ratioEnergyNutrientId}`);
          continue;
        }
        supply = 1000 * supply / energySupply;
      } catch {
        violations.push(`invalid_ratio_metadata:${constraint.nutrientId}`);
        continue;
      }
    }
    if (constraint.lower !== undefined && supply < constraint.lower - tolerance) violations.push(`lower:${constraint.nutrientId}`);
    if (constraint.upper !== undefined && supply > constraint.upper + tolerance) violations.push(`upper:${constraint.nutrientId}`);
  }
  return { valid: violations.length === 0, violations, massBalance };
}

export function roundInclusions(inclusions: Record<string, number>, decimals = 5) {
  if (!Number.isInteger(decimals) || decimals < 0 || decimals > 8) {
    throw new Error("دقت گرد کردن باید عدد صحیح بین صفر تا هشت باشد.");
  }
  return Object.fromEntries(Object.entries(inclusions).map(([id, value]) => [id, Number(value.toFixed(decimals))]));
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
