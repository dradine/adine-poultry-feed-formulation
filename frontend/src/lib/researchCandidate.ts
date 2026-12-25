export type ResearchCandidateRow = {
  ingredientId: string;
  priceTomanPerKg: string;
  ingredientNameSnapshot?: string;
};

export type ResearchCandidateCatalogItem = {
  ingredient_id: string;
  canonical_name: string;
};

export type ResearchCandidateTenantRecord = {
  code: string;
  name?: string;
  record_version?: number;
  nutrient_profile?: Record<string, any>;
};

export type ResearchCandidateDecision = {
  nutrient_id: string;
  unit: string;
  basis: string;
  digestibility_system?: string | null;
  energy_system?: string | null;
  lower_value?: number | null;
  upper_value?: number | null;
  target_value?: number | null;
  value_redacted?: boolean;
  ratio_energy_nutrient_id?: string | null;
  ratio_numerator_unit?: string | null;
  ratio_denominator_unit?: string | null;
  constraint_role?: string | null;
};

const ZERO_HASH = "0".repeat(64);

const nutrientFieldById: Record<string, {
  key: string;
  factor?: number;
  byDigestibility?: Record<string, string>;
}> = {
  CP: { key: "crude_protein_pct", factor: 10 },
  CRUDE_PROTEIN: { key: "crude_protein_pct", factor: 10 },
  EE: { key: "ether_extract_pct", factor: 10 },
  ETHER_EXTRACT: { key: "ether_extract_pct", factor: 10 },
  CF: { key: "crude_fibre_pct", factor: 10 },
  CRUDE_FIBRE: { key: "crude_fibre_pct", factor: 10 },
  ASH: { key: "ash_pct", factor: 10 },
  CALCIUM: { key: "calcium_pct", factor: 10 },
  CALCIUM_TOTAL: { key: "calcium_pct", factor: 10 },
  PHOSPHORUS_TOTAL: { key: "phosphorus_total_pct", factor: 10 },
  PHOSPHORUS_AVAILABLE: { key: "available_phosphorus_pct", factor: 10 },
  AVAILABLE_P_BROILER: { key: "available_phosphorus_pct", factor: 10 },
  SODIUM: { key: "sodium_pct", factor: 10 },
  CHLORIDE: { key: "chloride_pct", factor: 10 },
  POTASSIUM: { key: "potassium_pct", factor: 10 },
  MAGNESIUM: { key: "magnesium_pct", factor: 10 },
  CHOLINE: { key: "choline_mg_kg" },
  LINOLEIC_ACID: { key: "linoleic_acid_pct", factor: 10 },
  AME: { key: "ame_kcal_kg" },
  AMEn: { key: "amen_kcal_kg" },
  AMEN: { key: "amen_kcal_kg" },
  AMEN_BROILER: { key: "amen_kcal_kg" },
  ME: { key: "me_kcal_kg" },
  AA_LYS_TOTAL: { key: "total_lysine_pct", factor: 10 },
  AA_MET_TOTAL: { key: "total_methionine_pct", factor: 10 },
  AA_CYS_TOTAL: { key: "total_cystine_pct", factor: 10 },
  AA_MET_CYS_TOTAL: { key: "total_met_cys_pct", factor: 10 },
  AA_THR_TOTAL: { key: "total_threonine_pct", factor: 10 },
  AA_VAL_TOTAL: { key: "total_valine_pct", factor: 10 },
  AA_ILE_TOTAL: { key: "total_isoleucine_pct", factor: 10 },
  AA_ARG_TOTAL: { key: "total_arginine_pct", factor: 10 },
  AA_TRP_TOTAL: { key: "total_tryptophan_pct", factor: 10 },
  AA_LEU_TOTAL: { key: "total_leucine_pct", factor: 10 },
  LYSINE: {
    key: "total_lysine_pct", factor: 10,
    byDigestibility: { total: "total_lysine_pct", digestible: "digestible_lysine_pct", SID: "sid_lysine_pct" }
  },
  METHIONINE: {
    key: "total_methionine_pct", factor: 10,
    byDigestibility: { total: "total_methionine_pct", digestible: "digestible_methionine_pct", SID: "sid_methionine_pct" }
  },
  MET_CYS: {
    key: "total_met_cys_pct", factor: 10,
    byDigestibility: { total: "total_met_cys_pct", digestible: "digestible_met_cys_pct", SID: "sid_met_cys_pct" }
  },
  THREONINE: {
    key: "total_threonine_pct", factor: 10,
    byDigestibility: { total: "total_threonine_pct", digestible: "digestible_threonine_pct", SID: "sid_threonine_pct" }
  },
  VALINE: {
    key: "total_valine_pct", factor: 10,
    byDigestibility: { total: "total_valine_pct", digestible: "digestible_valine_pct", SID: "sid_valine_pct" }
  },
  ISOLEUCINE: {
    key: "total_isoleucine_pct", factor: 10,
    byDigestibility: { total: "total_isoleucine_pct", digestible: "digestible_isoleucine_pct", SID: "sid_isoleucine_pct" }
  },
  ARGININE: {
    key: "total_arginine_pct", factor: 10,
    byDigestibility: { total: "total_arginine_pct", digestible: "digestible_arginine_pct", SID: "sid_arginine_pct" }
  },
  TRYPTOPHAN: {
    key: "total_tryptophan_pct", factor: 10,
    byDigestibility: { total: "total_tryptophan_pct", digestible: "digestible_tryptophan_pct", SID: "sid_tryptophan_pct" }
  },
  LEUCINE: {
    key: "total_leucine_pct", factor: 10,
    byDigestibility: { total: "total_leucine_pct", digestible: "digestible_leucine_pct", SID: "sid_leucine_pct" }
  },
};

function parsePriceToman(raw: string): number | null {
  const normalized = raw
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
    .replace(/٫/g, ".")
    .replace(/[٬,،\s]/g, "");
  if (!normalized.trim()) return null;
  const value = Number(normalized);
  return Number.isFinite(value) && value > 0 ? value : null;
}

function resolveNutrientValue(
  decision: ResearchCandidateDecision,
  profile: Record<string, any>,
  ingredientId: string,
  recordVersion: number
): Record<string, any> | null {
  const mapping = nutrientFieldById[String(decision.nutrient_id)];
  if (!mapping || decision.basis !== "as_fed") return null;
  const digestibility = String(decision.digestibility_system ?? "not_applicable");
  const profileKey = mapping.byDigestibility?.[digestibility] ?? mapping.key;
  const entry = profile[profileKey];
  if (!entry || typeof entry !== "object" || entry.basis !== "as_fed") return null;
  if (entry.value === null || entry.value === undefined || entry.value === "") return null;
  const raw = Number(entry.value);
  if (!Number.isFinite(raw) || raw < 0) return null;
  if (mapping.byDigestibility && entry.digestibility_system !== digestibility) return null;
  const sourceUnit = String(entry.unit ?? "");
  const targetUnit = String(decision.unit ?? "");
  let value = Number.NaN;
  if (sourceUnit === targetUnit) value = raw;
  else if (sourceUnit === "%" && targetUnit === "g/kg") value = raw * 10;
  if (!Number.isFinite(value)) return null;
  return {
    value,
    unit: targetUnit,
    basis: "as_fed",
    digestibility_system: digestibility,
    energy_system: decision.energy_system ?? null,
    provenance: {
      source_id: "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
      source_version: `user-entered-v${recordVersion}`,
      source_hash: ZERO_HASH,
      locator: `tenant_ingredients/${ingredientId}/nutrient_profile/${profileKey};reported_source=${String(entry.source ?? "unspecified")};method=${String(entry.method ?? "unspecified")}`,
      evidence_class: "user_entered",
      license_status: "unknown",
    },
  };
}

export function buildResearchCandidateInputs(args: {
  rows: ResearchCandidateRow[];
  catalog: ResearchCandidateCatalogItem[];
  tenantRecords: ResearchCandidateTenantRecord[];
  decisions: ResearchCandidateDecision[];
}) {
  const catalogById = new Map(args.catalog.map((item) => [item.ingredient_id, item]));
  const recordByCode = new Map(args.tenantRecords.map((record) => [record.code, record]));
  const ids = args.rows.map((row) => row.ingredientId);
  const duplicateIds = [...new Set(ids.filter((id, index) => ids.indexOf(id) !== index))];
  const unknownIngredientIds = [...new Set(ids.filter((id) => !catalogById.has(id) && !recordByCode.has(id)))];
  const consideredDecisions = args.decisions.filter((decision) => decision.constraint_role !== "informational");
  const missingPrices: string[] = [];
  const perIngredient = args.rows.map((row) => {
    const record = recordByCode.get(row.ingredientId);
    const profile = record?.nutrient_profile ?? {};
    const nutrients: Record<string, Record<string, any>> = {};
    for (const decision of consideredDecisions) {
      if (decision.value_redacted || (decision.lower_value == null && decision.target_value == null && decision.upper_value == null)) continue;
      const resolved = resolveNutrientValue(decision, profile, row.ingredientId, record?.record_version ?? 1);
      if (resolved) nutrients[decision.nutrient_id] = resolved;
    }
    const priceToman = parsePriceToman(row.priceTomanPerKg);
    if (priceToman === null) missingPrices.push(row.ingredientId);
    const item = catalogById.get(row.ingredientId);
    return {
      ingredient_id: row.ingredientId,
      canonical_name: item?.canonical_name ?? record?.name ?? row.ingredientNameSnapshot ?? row.ingredientId,
      nutrients,
      cost_per_kg: priceToman === null ? null : priceToman * 10,
      cost_currency: "IRR",
      cost_basis: "per_kg_as_fed",
      min_inclusion: 0,
      max_inclusion: 1,
      provenance: {
        source_id: "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
        source_version: `user-entered-v${record?.record_version ?? 1}`,
        source_hash: ZERO_HASH,
        locator: `tenant_ingredients/${row.ingredientId}/nutrient_profile`,
        evidence_class: "user_entered",
        license_status: "unknown",
      },
      cost_provenance: {
        source_id: "USER_ENTERED_CANDIDATE_PRICE",
        source_version: "manual-price-v1",
        source_hash: ZERO_HASH,
        locator: `candidate_price/${row.ingredientId}/entered_toman_converted_to_irr_x10`,
        evidence_class: "user_entered",
        license_status: "unknown",
      },
    };
  });
  const supportedDecisions = consideredDecisions.filter((decision) =>
    perIngredient.every((ingredient) => Boolean(ingredient.nutrients[decision.nutrient_id]))
    && (
      !decision.ratio_energy_nutrient_id
      || (
        Boolean(decision.ratio_numerator_unit)
        && Boolean(decision.ratio_denominator_unit)
        && Boolean(decision.energy_system)
        && perIngredient.every((ingredient) => Boolean(ingredient.nutrients[decision.ratio_energy_nutrient_id!]))
      )
    )
    && !decision.value_redacted
    && (decision.lower_value != null || decision.target_value != null || decision.upper_value != null)
  );
  const supportedIds = new Set(supportedDecisions.map((decision) => decision.nutrient_id));
  const omittedRequirementIds = consideredDecisions
    .filter((decision) => !supportedIds.has(decision.nutrient_id))
    .map((decision) => decision.nutrient_id);
  const missingByIngredient = perIngredient.map((ingredient) => ({
    ingredientId: ingredient.ingredient_id,
    ingredientName: ingredient.canonical_name,
    missingNutrientIds: consideredDecisions
      .filter((decision) => !ingredient.nutrients[decision.nutrient_id])
      .map((decision) => decision.nutrient_id),
  }));
  const ingredients = perIngredient.map((ingredient) => ({
    ...ingredient,
    nutrients: Object.fromEntries(
      Object.entries(ingredient.nutrients).filter(([nutrientId]) => supportedIds.has(nutrientId))
    ),
  }));
  return {
    ingredients,
    supportedDecisions,
    omittedRequirementIds,
    missingPrices: [...new Set(missingPrices)],
    duplicateIds,
    unknownIngredientIds,
    missingByIngredient,
  };
}
