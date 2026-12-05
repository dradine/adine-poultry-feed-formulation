
export interface ApprovedIngredientUsePolicy {
  policyId: string;
  policyVersion: string;
  minInclusion: number;
  maxInclusion: number;
  sourceVersionId: string;
  evidenceLocator: string;
  scopeFingerprint: string;
  /** Informational provenance only; licensing is not an inclusion-policy execution gate. */
  licenseStatus: string;
}

export function getApprovedIngredientUsePolicy(policyRows: unknown, ingredientId: string): ApprovedIngredientUsePolicy | null {
  if (!Array.isArray(policyRows) || !ingredientId.trim()) return null;
  const matches = policyRows.filter((row) =>
    row && typeof row === "object" && (row as Record<string, unknown>).ingredient_id === ingredientId
  ) as Array<Record<string, unknown>>;
  if (matches.length !== 1) return null;
  const row = matches[0];
  const min = row.min_inclusion;
  const max = row.max_inclusion;
  if (row.approval_status !== "approved"
    || row.scope_match !== true
    || typeof row.policy_id !== "string" || !row.policy_id.trim()
    || typeof row.policy_version !== "string" || !row.policy_version.trim()
    || typeof row.source_version_id !== "string" || !row.source_version_id.trim()
    || typeof row.evidence_locator !== "string" || !row.evidence_locator.trim()
    || typeof row.scope_fingerprint !== "string" || !row.scope_fingerprint.trim()
    || typeof min !== "number" || !Number.isFinite(min) || min < 0 || min > 1
    || typeof max !== "number" || !Number.isFinite(max) || max < 0 || max > 1 || min > max) {
    return null;
  }
  return {
    policyId: row.policy_id,
    policyVersion: row.policy_version,
    minInclusion: min,
    maxInclusion: max,
    sourceVersionId: row.source_version_id,
    evidenceLocator: row.evidence_locator,
    scopeFingerprint: row.scope_fingerprint,
    licenseStatus: typeof row.license_status === "string" && row.license_status.trim()
      ? row.license_status
      : "unknown"
  };
}

export function hasApprovedIngredientUsePolicies(ingredientIds: string[], policyRows: unknown): boolean {
  const uniqueIds = [...new Set(ingredientIds)];
  return uniqueIds.length > 0 && uniqueIds.every((id) => getApprovedIngredientUsePolicy(policyRows, id) !== null);
}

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
    if (observation.value < 0) throw new Error(`غلظت ${constraint.nutrientId} نمی‌تواند منفی باشد.`);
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
    if (observation.value < 0) throw new Error(`غلظت انرژی ${constraint.ratioEnergyNutrientId} نمی‌تواند منفی باشد.`);
    if (!ratioEnergyMatches(observation, constraint)) {
      throw new Error(`عدم تطابق واحد، basis یا سیستم انرژی برای مخرج نسبت ${constraint.ratioEnergyNutrientId}.`);
    }
    return observation.value;
  });
}

export function validateOfflineRequest(request: OfflineLpRequest): void {
  if (!request || typeof request !== "object") throw new Error("درخواست حل‌گر معتبر نیست.");
  if (!/^[A-Z]{3}$/.test(request.currency)) throw new Error("واحد پول باید کد سه‌حرفی بزرگ باشد.");
  if (!Array.isArray(request.ingredients) || request.ingredients.length < 1) {
    throw new Error("حداقل یک ماده اولیه لازم است.");
  }
  if (!Array.isArray(request.requirements) || request.requirements.length < 1) {
    throw new Error("حداقل یک محدودیت تغذیه‌ای لازم است.");
  }
  if (request.decimals !== undefined && (!Number.isInteger(request.decimals) || request.decimals < 2 || request.decimals > 8)) {
    throw new Error("دقت خروجی باید عدد صحیح بین ۲ تا ۸ رقم اعشار باشد.");
  }

  const ids = request.ingredients.map((item) => item.id);
  if (ids.some((id) => typeof id !== "string" || !id.trim()) || new Set(ids).size !== ids.length) {
    throw new Error("شناسه مواد اولیه باید غیرخالی و یکتا باشد.");
  }
  let minimumMass = 0;
  let maximumMass = 0;
  for (const item of request.ingredients) {
    if (!Number.isFinite(item.costPerKg) || item.costPerKg <= 0) {
      throw new Error(`قیمت ماده اولیه ${item.id} باید عدد متناهی و مثبت باشد؛ قیمت صفر به معنی داده نامعتبر/ثبت‌نشده است.`);
    }
    if (!Number.isFinite(item.minInclusion) || !Number.isFinite(item.maxInclusion)
      || item.minInclusion < 0 || item.maxInclusion > 1 || item.minInclusion > item.maxInclusion) {
      throw new Error(`محدوده مصرف ماده اولیه ${item.id} معتبر نیست.`);
    }
    minimumMass += item.minInclusion;
    maximumMass += item.maxInclusion;
  }
  if (minimumMass > 1 + 1e-10 || maximumMass < 1 - 1e-10) {
    throw new Error("محدوده حداقل/حداکثر مواد اولیه امکان تراز جرمی ۱۰۰٪ را نمی‌دهد.");
  }

  const requirementIds = request.requirements.map((item) => item.nutrientId);
  if (requirementIds.some((id) => typeof id !== "string" || !id.trim())
    || new Set(requirementIds).size !== requirementIds.length) {
    throw new Error("شناسه محدودیت‌های تغذیه‌ای باید غیرخالی و یکتا باشد.");
  }
  for (const constraint of request.requirements) {
    if (constraint.lower === undefined && constraint.upper === undefined) {
      throw new Error(`برای ${constraint.nutrientId} حداقل یا حداکثر تعریف نشده است.`);
    }
    if ((constraint.lower !== undefined && (!Number.isFinite(constraint.lower) || constraint.lower < 0))
      || (constraint.upper !== undefined && (!Number.isFinite(constraint.upper) || constraint.upper < 0))
      || (constraint.lower !== undefined && constraint.upper !== undefined && constraint.lower > constraint.upper)) {
      throw new Error(`حدود تغذیه‌ای ${constraint.nutrientId} معتبر نیست.`);
    }
    const numerator = nutrientValues(request, constraint);
    if (numerator.some((value) => value < 0)) {
      throw new Error(`غلظت ${constraint.nutrientId} نمی‌تواند منفی باشد.`);
    }
    if (constraint.ratioEnergyNutrientId) {
      const energy = ratioEnergyValues(request, constraint);
      if (energy.some((value) => value < 0) || !energy.some((value) => value > 0)) {
        throw new Error(`مقادیر انرژی برای نسبت ${constraint.nutrientId} معتبر نیستند.`);
      }
    }
  }
}

export function buildLpText(request: OfflineLpRequest): string {
  validateOfflineRequest(request);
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
  try {
    validateOfflineRequest(request);
  } catch {
    violations.push("invalid_request");
    return { valid: false, violations, massBalance: 0 };
  }
  if (!inclusions || typeof inclusions !== "object" || Array.isArray(inclusions)) {
    return { valid: false, violations: ["invalid_inclusion_vector"], massBalance: 0 };
  }
  const allowedIds = new Set(request.ingredients.map((item) => item.id));
  if (Object.keys(inclusions).some((id) => !allowedIds.has(id))) violations.push("unexpected_inclusion");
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

export function roundInclusionsForRequest(
  request: OfflineLpRequest,
  inclusions: Record<string, number>,
  decimals = request.decimals ?? 5
): Record<string, number> {
  if (!Number.isInteger(decimals) || decimals < 0 || decimals > 8) {
    throw new Error("دقت گرد کردن باید عدد صحیح بین صفر تا هشت باشد.");
  }
  const ids = request.ingredients.map((item) => item.id);
  if (new Set(ids).size !== ids.length) {
    throw new Error("شناسه مواد اولیه برای گرد کردن باید یکتا باشد.");
  }
  if (ids.length !== Object.keys(inclusions).length || ids.some((id) => !(id in inclusions))) {
    return roundInclusions(inclusions, decimals);
  }

  const scale = 10 ** decimals;
  const ticks: Record<string, number> = {};
  for (const id of ids) {
    const value = inclusions[id];
    if (!Number.isFinite(value) || value < -1e-8) {
      throw new Error("کسر مصرف ماده اولیه برای گرد کردن معتبر نیست.");
    }
    ticks[id] = Math.round(Math.max(0, value) * scale + Number.EPSILON * scale * 2);
  }

  const residual = scale - ids.reduce((sum, id) => sum + ticks[id], 0);
  if (residual === 0) {
    return Object.fromEntries(ids.map((id) => [id, ticks[id] / scale]));
  }

  const direction = residual > 0 ? 1 : -1;
  const candidates = request.ingredients.flatMap((item) => {
    const minimum = item.minInclusion;
    const maximum = item.maxInclusion;
    const cost = item.costPerKg;
    if (![minimum, maximum, cost].every(Number.isFinite)
      || minimum < 0 || maximum > 1 || minimum > maximum || cost < 0) {
      throw new Error(`محدوده یا هزینه ماده اولیه ${item.id} برای گرد کردن معتبر نیست.`);
    }
    const minTicks = Math.ceil(minimum * scale - 1e-9);
    const maxTicks = Math.floor(maximum * scale + 1e-9);
    const capacity = direction > 0 ? maxTicks - ticks[item.id] : ticks[item.id] - minTicks;
    return capacity > 0 ? [{ id: item.id, cost, capacity }] : [];
  });

  candidates.sort((a, b) => direction > 0
    ? a.cost - b.cost || b.capacity - a.capacity || a.id.localeCompare(b.id)
    : b.cost - a.cost || b.capacity - a.capacity || a.id.localeCompare(b.id));

  let remaining = Math.abs(residual);
  const adjusted = { ...ticks };
  for (const candidate of candidates) {
    const delta = Math.min(remaining, candidate.capacity);
    adjusted[candidate.id] += direction * delta;
    remaining -= delta;
    if (remaining === 0) break;
  }

  if (remaining !== 0) {
    // Do not violate inclusion bounds to force a rounded mass balance.
    return Object.fromEntries(ids.map((id) => [id, ticks[id] / scale]));
  }
  return Object.fromEntries(ids.map((id) => [id, adjusted[id] / scale]));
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
