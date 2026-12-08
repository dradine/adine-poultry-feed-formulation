export interface IngredientAnalysisNutrientOption {
  id: string;
  label: string;
  dimension: "energy" | "concentration";
}

/**
 * Nutrient identifiers are database canonical IDs. Do not use display aliases
 * such as LYSINE or PHOSPHORUS_AVAILABLE in persisted assay records.
 * Total amino-acid concentrations remain distinct from digestibility systems.
 */
export const INGREDIENT_ANALYSIS_NUTRIENTS: readonly IngredientAnalysisNutrientOption[] = [
  { id: "ME", label: "انرژی متابولیزه (ME)", dimension: "energy" },
  { id: "AME", label: "انرژی متابولیزه ظاهری (AME)", dimension: "energy" },
  { id: "AMEn", label: "انرژی متابولیزه ظاهری تصحیح‌شده ازت (AMEn)", dimension: "energy" },
  { id: "DRY_MATTER", label: "ماده خشک", dimension: "concentration" },
  { id: "CRUDE_PROTEIN", label: "پروتئین خام", dimension: "concentration" },
  { id: "CRUDE_FIBRE", label: "فیبر خام", dimension: "concentration" },
  { id: "ETHER_EXTRACT", label: "چربی خام / عصاره اتری", dimension: "concentration" },
  { id: "ASH", label: "خاکستر", dimension: "concentration" },
  { id: "NDF", label: "فیبر نامحلول در شوینده خنثی (NDF)", dimension: "concentration" },
  { id: "ADF", label: "فیبر نامحلول در شوینده اسیدی (ADF)", dimension: "concentration" },
  { id: "LIGNIN", label: "لیگنین", dimension: "concentration" },
  { id: "STARCH", label: "نشاسته", dimension: "concentration" },
  { id: "SUGAR", label: "قند", dimension: "concentration" },
  { id: "CALCIUM_TOTAL", label: "کلسیم کل", dimension: "concentration" },
  { id: "PHOSPHORUS_TOTAL", label: "فسفر کل", dimension: "concentration" },
  { id: "AVAILABLE_P_BROILER", label: "فسفر قابل استفاده جوجه گوشتی", dimension: "concentration" },
  { id: "SODIUM", label: "سدیم", dimension: "concentration" },
  { id: "CHLORIDE", label: "کلر", dimension: "concentration" },
  { id: "POTASSIUM", label: "پتاسیم", dimension: "concentration" },
  { id: "MAGNESIUM", label: "منیزیم", dimension: "concentration" },
  { id: "IRON", label: "آهن", dimension: "concentration" },
  { id: "COPPER", label: "مس", dimension: "concentration" },
  { id: "MANGANESE", label: "منگنز", dimension: "concentration" },
  { id: "ZINC", label: "روی", dimension: "concentration" },
  { id: "AA_ARG_TOTAL", label: "آرژینین کل", dimension: "concentration" },
  { id: "AA_HIS_TOTAL", label: "هیستیدین کل", dimension: "concentration" },
  { id: "AA_ILE_TOTAL", label: "ایزولوسین کل", dimension: "concentration" },
  { id: "AA_LEU_TOTAL", label: "لوسین کل", dimension: "concentration" },
  { id: "AA_LYS_TOTAL", label: "لیزین کل", dimension: "concentration" },
  { id: "AA_MET_TOTAL", label: "متیونین کل", dimension: "concentration" },
  { id: "AA_CYS_TOTAL", label: "سیستین کل", dimension: "concentration" },
  { id: "AA_PHE_TOTAL", label: "فنیل‌آلانین کل", dimension: "concentration" },
  { id: "AA_THR_TOTAL", label: "ترئونین کل", dimension: "concentration" },
  { id: "AA_TRP_TOTAL", label: "تریپتوفان کل", dimension: "concentration" },
  { id: "AA_VAL_TOTAL", label: "والین کل", dimension: "concentration" },
  { id: "AA_ALA_TOTAL", label: "آلانین کل", dimension: "concentration" },
  { id: "AA_ASP_TOTAL", label: "اسید آسپارتیک کل", dimension: "concentration" },
  { id: "AA_GLU_TOTAL", label: "اسید گلوتامیک کل", dimension: "concentration" },
  { id: "AA_GLY_TOTAL", label: "گلیسین کل", dimension: "concentration" },
  { id: "AA_PRO_TOTAL", label: "پرولین کل", dimension: "concentration" },
  // Legacy analyte IDs are required by the active optimizer's SID/digestible contract.
  // They are intentionally labelled separately from canonical total-composition IDs.
  { id: "LYSINE", label: "لیزین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "METHIONINE", label: "متیونین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "MET_CYS", label: "متیونین + سیستین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "THREONINE", label: "ترئونین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "VALINE", label: "والین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "ISOLEUCINE", label: "ایزولوسین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "ARGININE", label: "آرژینین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "TRYPTOPHAN", label: "تریپتوفان با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "LEUCINE", label: "لوسین با سیستم قابلیت هضم (SID / digestible)", dimension: "concentration" },
  { id: "LINOLEIC_ACID", label: "اسید لینولئیک", dimension: "concentration" },
  { id: "AA_SER_TOTAL", label: "سرین کل", dimension: "concentration" },
  { id: "AA_TYR_TOTAL", label: "تیروزین کل", dimension: "concentration" }
] as const;

export const INGREDIENT_ANALYSIS_NUTRIENT_IDS = new Set(
  INGREDIENT_ANALYSIS_NUTRIENTS.map((item) => item.id)
);

const LEGACY_DIGESTIBLE_AMINO_ACIDS = new Set([
  "LYSINE", "METHIONINE", "MET_CYS", "THREONINE", "VALINE",
  "ISOLEUCINE", "ARGININE", "TRYPTOPHAN", "LEUCINE"
]);

const TOTAL_SYSTEM_NUTRIENTS = new Set([
  "CALCIUM_TOTAL", "PHOSPHORUS_TOTAL", "SODIUM", "CHLORIDE",
  "POTASSIUM", "MAGNESIUM", "LINOLEIC_ACID",
  ...INGREDIENT_ANALYSIS_NUTRIENTS
    .filter((item) => item.id.startsWith("AA_") && item.id.endsWith("_TOTAL"))
    .map((item) => item.id)
]);

export function defaultDigestibilitySystem(nutrientId: string): string {
  if (LEGACY_DIGESTIBLE_AMINO_ACIDS.has(nutrientId)) return "SID";
  if (nutrientId === "AVAILABLE_P_BROILER") return "available";
  if (TOTAL_SYSTEM_NUTRIENTS.has(nutrientId)) return "total";
  return "not_applicable";
}

export function defaultEnergySystem(nutrientId: string): string | null {
  return nutrientId === "ME" || nutrientId === "AME" || nutrientId === "AMEn"
    ? nutrientId
    : null;
}

export function defaultAssayUnit(nutrientId: string): string {
  if (["ME", "AME", "AMEn", "NE"].includes(nutrientId)) return "kcal/kg";
  if (["IRON", "COPPER", "MANGANESE", "ZINC", "SELENIUM"].includes(nutrientId)) return "mg/kg";
  return "%";
}
