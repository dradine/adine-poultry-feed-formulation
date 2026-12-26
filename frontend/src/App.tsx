import { useEffect, useMemo, useRef, useState } from "react";
import {
  Archive, Beaker, BookOpen, Boxes, ChevronLeft, CircleHelp, Database,
  Cloud, CloudOff, FileChartColumn, FlaskConical, Home, Menu,
  Plus, Settings, ShieldAlert, ShieldCheck, Sprout, Wheat, X, LogOut
} from "lucide-react";
import { localDb, adoptLocalOnlyDataToWorkspace, getLocalCounts, getLocalFormulaDrafts, getLocalIngredientLots, getLocalIngredientAnalyses, getConflictOutbox, resolveConflictUseServer, resolveConflictKeepLocal, saveFormulaDraftLocal, updateFormulaDraftLocal, queueDeleteFormulaDraftLocal, saveIngredientLotLocal, saveIngredientLotPriceLocal, saveIngredientAnalysisLocal, markAnalysisReviewed, markLotCoaReviewed, markLotReviewed, type LocalFormulaDraft, type LocalIngredientLot, type LocalIngredientAnalysis, type OutboxOperation } from "./lib/db";
import { apiBaseUrl, supabase } from "./lib/supabase";
import { fetchNativeStrainCataloguePreview, fetchV11LotMatrixPreview, formulationEndpoint, tenantAuthHeaders } from "./lib/api";
import { downloadIngredientCoa, pullWorkspaceSnapshot, syncPendingOperations } from "./lib/sync";
import { getApprovedIngredientUsePolicy, hasApprovedIngredientUsePolicies, type OfflineLpRequest, type NutrientObservation } from "./lib/solver";
import { useAuthWorkspace } from "./lib/auth";
import { PersianDateInput } from "./components/PersianDateInput";
import { INGREDIENT_ANALYSIS_NUTRIENTS, defaultAssayUnit, defaultDigestibilitySystem, defaultEnergySystem } from "./lib/nutrients";
import { isPositiveInclusion } from "./lib/rationInput";
import { analysisSourceGatePassed, candidateSourceGatePassed } from "./lib/requirementGates";
import { groupExistingRationItems } from "./lib/rationIngredientGroups";
import { InventoryWorkspace } from "./components/InventoryWorkspace";
import { ResearchIngredientBank } from "./components/ResearchIngredientBank";
import { RationCompositionEditor, type RationCompositionRow, type RationCatalogIngredient } from "./components/RationCompositionEditor";
import { TenantIngredientManager, type ManagedTenantIngredient, type TenantIngredientRevision } from "./components/TenantIngredientManager";
import { buildResearchCandidateInputs } from "./lib/researchCandidate";
import { filterFormulaDraftsByMode, getFormulaDraftMode } from "./lib/formulaDraftModes";

type Page = "dashboard" | "formulation" | "ingredients" | "profiles" | "reports" | "inventory" | "settings";

const navigation: { id: Page; label: string; icon: typeof Home }[] = [
  { id: "dashboard", label: "نمای کلی", icon: Home },
  { id: "formulation", label: "تحلیل جیره موجود", icon: Beaker },
  { id: "ingredients", label: "بانک مواد اولیه", icon: Boxes },
  { id: "profiles", label: "استانداردهای تغذیه‌ای", icon: BookOpen },
  { id: "reports", label: "گزارش‌ها", icon: FileChartColumn },
  { id: "inventory", label: "انبار و واریانت‌ها", icon: Database },
  { id: "settings", label: "تنظیمات", icon: Settings }
];

const pageTitles: Record<Page, string> = {
  dashboard: "نمای کلی سامانه",
  formulation: "تحلیل جیره موجود",
  ingredients: "بانک مواد اولیه",
  profiles: "پروفایل‌های تغذیه‌ای",
  reports: "گزارش‌ها و سوابق",
  inventory: "انبار و واریانت‌های مواد اولیه",
  settings: "تنظیمات سامانه"
};


const formatPersianDate = (value: string) => new Intl.DateTimeFormat("fa-IR-u-ca-persian", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

const referenceNutrientLabels: Record<string, string> = {
  DRY_MATTER: "ماده خشک", CRUDE_PROTEIN: "پروتئین خام", CRUDE_FIBRE: "فیبر خام",
  ETHER_EXTRACT: "چربی خام", ASH: "خاکستر", NDF: "NDF", ADF: "ADF", LIGNIN: "لیگنین",
  STARCH: "نشاسته", SUGAR: "قند", CALCIUM_TOTAL: "کلسیم کل", PHOSPHORUS_TOTAL: "فسفر کل", SODIUM: "سدیم", POTASSIUM: "پتاسیم", MAGNESIUM: "منیزیم", CHLORIDE: "کلر", FLUORIDE: "فلوراید", SULFUR: "گوگرد", IRON: "آهن", COPPER: "مس", MANGANESE: "منگنز", ZINC: "روی",
  PHYTATE_PHOSPHORUS: "فسفر فیتاتی", GROSS_ENERGY: "انرژی ناخالص",
  AME: "انرژی متابولیزه ظاهری (AME)", AMEn: "انرژی متابولیزه ظاهری تصحیح‌شده ازت (AMEn)", ME: "انرژی متابولیزه (ME)", AMEN_BROILER: "AMEn جوجه گوشتی", AVAILABLE_P_BROILER: "فسفر قابل استفاده طیور",
  AA_ARG_TOTAL: "آرژینین کل", AA_HIS_TOTAL: "هیستیدین کل", AA_ILE_TOTAL: "ایزولوسین کل",
  AA_LEU_TOTAL: "لوسین کل", AA_LYS_TOTAL: "لیزین کل", AA_MET_TOTAL: "متیونین کل",
  AA_PHE_TOTAL: "فنیل‌آلانین کل", AA_THR_TOTAL: "ترئونین کل", AA_VAL_TOTAL: "والین کل",
  AA_ALA_TOTAL: "آلانین کل", AA_ASP_TOTAL: "اسید آسپارتیک کل", AA_CYS_TOTAL: "سیستین کل",
  AA_GLU_TOTAL: "اسید گلوتامیک کل", AA_GLY_TOTAL: "گلیسین کل", AA_PRO_TOTAL: "پرولین کل",
  AA_SER_TOTAL: "سرین کل", AA_TYR_TOTAL: "تیروزین کل", AA_TRP_TOTAL: "تریپتوفان کل",
  AA_MET_CYS_TOTAL: "مجموع اسیدهای آمینه گوگرددار", AA_PHE_TYR_TOTAL: "فنیل‌آلانین + تیروزین"
};
const referenceNutrientLabel = (id: string) => referenceNutrientLabels[id] ?? id;

const DEFAULT_INGREDIENTS = [
  ["MAIZE_GRAIN","ذرت دانه‌ای","grains"],["WHEAT_GRAIN","گندم","grains"],["BARLEY_GRAIN","جو","grains"],
  ["SORGHUM_GRAIN","سورگوم","grains"],["RICE_BRAN","سبوس برنج","byproducts"],["WHEAT_BRAN","سبوس گندم","byproducts"],
  ["SOYBEAN_MEAL_44","کنجاله سویا ۴۴٪","protein_meals"],["SOYBEAN_MEAL_46","کنجاله سویا ۴۶٪","protein_meals"],["SOYBEAN_MEAL_48","کنجاله سویا ۴۸٪","protein_meals"],
  ["SUNFLOWER_MEAL","کنجاله آفتابگردان","protein_meals"],["CANOLA_MEAL","کنجاله کانولا","protein_meals"],
  ["FISH_MEAL","پودر ماهی","protein_meals"],["POULTRY_BYPRODUCT_MEAL","پودر ضایعات طیور","protein_meals"],
  ["VEGETABLE_OIL","روغن گیاهی","oils"],["LIMESTONE","کربنات کلسیم","minerals"],
  ["MONOCALCIUM_PHOSPHATE","مونوکلسیم فسفات","minerals"],["DICALCIUM_PHOSPHATE","دی‌کلسیم فسفات","minerals"],
  ["SALT","نمک","minerals"],["SODIUM_BICARBONATE","بی‌کربنات سدیم","minerals"],
  ["DL_METHIONINE","دی‌ال متیونین","amino_acids"],["L_LYSINE_HCL","ال‌لیزین هیدروکلراید","amino_acids"],
  ["L_THR","ال‌ترئونین","amino_acids"],["L_TRP","ال‌تریپتوفان","amino_acids"],
  ["L_VAL","ال‌والین","amino_acids"],["BROILER_VIT_MIN_PREMIX","پرمیکس ویتامین و مواد معدنی گوشتی","premixes"]
].map(([ingredient_id, canonical_name, ingredient_group]) => ({ ingredient_id, canonical_name, ingredient_group }));


function lotReadinessReason(lot: LocalIngredientLot, analyses: LocalIngredientAnalysis[], decisions: Array<Record<string, any>>, requirePrice = true, requireCompleteNutrients = true) {
  if (lot.syncState !== "synced") return "ابتدا محموله را با سرور همگام کنید.";
  if (lot.status !== "verified") return "محموله هنوز توسط مسئول مجاز تأیید نشده است.";
  if (!lot.coaDocumentRef) return "برای ورود محموله به موتور، COA معتبر باید پیوست شود.";
  if (lot.coaReviewStatus !== "approved") return "COA پیوست‌شده هنوز تأیید نشده است.";
  if (requirePrice && (lot.pricePerKg === null || !Number.isFinite(lot.pricePerKg) || lot.pricePerKg <= 0)) return "قیمت معتبر و مثبت برای این محموله ثبت نشده است.";
  const activeCohort = analyses.filter((item) => item.lotId === lot.id && item.syncState === "synced" && item.reviewStatus === "approved");
  if (activeCohort.some((item) => !item.labName?.trim())) return "نام آزمایشگاه برای همه آنالیزهای تأییدشده باید ثبت شده باشد.";
  if (new Set(activeCohort.map((item) => item.sampleDate)).size > 1 || new Set(activeCohort.map((item) => item.labName?.trim())).size > 1) {
    return "آنالیزهای فعال از تاریخ نمونه‌گیری یا آزمایشگاه متفاوت‌اند؛ گروه قبلی باید با تأیید صریح جایگزین شود.";
  }
  if (new Set(activeCohort.map((item) => item.nutrientId)).size !== activeCohort.length) {
    return "برای یک ماده مغذی چند آنالیز فعال وجود دارد؛ رکورد تکراری باید جایگزین یا supersede شود.";
  }
  if (!activeCohort.length) return "هیچ آنالیز آزمایشگاهی تأییدشده‌ای برای این محموله ثبت نشده است.";
  if (!decisions.length) return "ابتدا منبع نیازمندی‌های گله را بررسی کنید.";
  if (requireCompleteNutrients) {
    const has = (nutrientId: string, unit: string, basis: string, digestibility: string, energy: string | null) =>
      analyses.some((item) => item.lotId === lot.id && item.syncState === "synced" && item.reviewStatus === "approved"
        && item.nutrientId === nutrientId && item.unit === unit && item.basis === basis
        && item.digestibilitySystem === digestibility && (item.energySystem ?? null) === (energy ?? null));
    for (const decision of decisions) {
      const numeratorUnit = decision.ratio_energy_nutrient_id ? decision.ratio_numerator_unit : decision.unit;
      const numeratorEnergy = decision.ratio_energy_nutrient_id ? null : decision.energy_system ?? null;
      if (!has(decision.nutrient_id, numeratorUnit, decision.basis, decision.digestibility_system, numeratorEnergy)) {
        return `آنالیز تأییدشده و هم‌مبنا برای ${decision.nutrient_id} موجود نیست.`;
      }
      if (decision.ratio_energy_nutrient_id && !has(
        decision.ratio_energy_nutrient_id, decision.ratio_denominator_unit, decision.basis,
        "not_applicable", decision.energy_system
      )) return `آنالیز مخرج نسبت ${decision.ratio_energy_nutrient_id} با سیستم انرژی منتخب موجود نیست.`;
    }
  }
  return "";
}

export default function App() {
  const { workspace, workspaces, session, loading: authWorkspaceLoading, localOnly, signOut, selectWorkspace, switchToAccountMode } = useAuthWorkspace();
  const [page, setPage] = useState<Page>("dashboard");
  const [online, setOnline] = useState(navigator.onLine);
  const [counts, setCounts] = useState({ ingredients: 0, drafts: 0, pendingSync: 0 });
  const [mobileMenu, setMobileMenu] = useState(false);
  const [showIngredientForm, setShowIngredientForm] = useState(false);
  const [showQuickLotForm, setShowQuickLotForm] = useState(false);
  const [quickLotIngredientId, setQuickLotIngredientId] = useState("MAIZE_GRAIN");
  const [quickLotCode, setQuickLotCode] = useState("");
  const [quickLotSupplier, setQuickLotSupplier] = useState("");
  const [quickLotPrice, setQuickLotPrice] = useState("");
  const [quickLotMessage, setQuickLotMessage] = useState("");
  const [quickLotSaving, setQuickLotSaving] = useState(false);
  const [ingredients, setIngredients] = useState<LocalIngredientLot[]>([]);
  const [ingredientCategoryById, setIngredientCategoryById] = useState<Record<string, string>>({});
  const [analysisRecords, setAnalysisRecords] = useState<LocalIngredientAnalysis[]>([]);
  const [conflictOperations, setConflictOperations] = useState<OutboxOperation[]>([]);
  const [showAnalysisForm, setShowAnalysisForm] = useState(false);
  const [analysisLotId, setAnalysisLotId] = useState("");
  const [analysisNutrientId, setAnalysisNutrientId] = useState("");
  const [analysisValue, setAnalysisValue] = useState("");
  const [analysisUnit, setAnalysisUnit] = useState("");
  const [analysisBasis, setAnalysisBasis] = useState<"as_fed" | "dry_matter">("as_fed");
  const [analysisDigestibility, setAnalysisDigestibility] = useState("not_applicable");
  const [analysisEnergy, setAnalysisEnergy] = useState("none");
  const [analysisMethod, setAnalysisMethod] = useState("manual_entry");
  const [analysisLabName, setAnalysisLabName] = useState("");
  const [analysisUncertainty, setAnalysisUncertainty] = useState("");
  const [analysisSampleDate, setAnalysisSampleDate] = useState(new Date().toISOString().slice(0, 10));
  const [analysisMessage, setAnalysisMessage] = useState("");
  const [formulaDrafts, setFormulaDrafts] = useState<LocalFormulaDraft[]>([]);
  const [ingredientId, setIngredientId] = useState("MAIZE_GRAIN");
  const [lotCode, setLotCode] = useState("");
  const [supplierName, setSupplierName] = useState("");
  const [originCountry, setOriginCountry] = useState("");
  const [sampleId, setSampleId] = useState("");
  const [dryMatterPercent, setDryMatterPercent] = useState("");
  const [ingredientPrice, setIngredientPrice] = useState("");
  const [priceCurrency, setPriceCurrency] = useState("IRR");
  const [priceEditLotId, setPriceEditLotId] = useState("");
  const [priceEditValue, setPriceEditValue] = useState("");
  const [priceEditCurrency, setPriceEditCurrency] = useState("IRR");
  const [priceHistoryLotId, setPriceHistoryLotId] = useState("");
  const [priceHistoryRows, setPriceHistoryRows] = useState<Array<Record<string, any>>>([]);
  const [priceHistoryLoading, setPriceHistoryLoading] = useState(false);
  const [priceMessage, setPriceMessage] = useState("");
  const [coaFile, setCoaFile] = useState<File | null>(null);
  const [ingredientCatalog, setIngredientCatalog] = useState<RationCatalogIngredient[]>(DEFAULT_INGREDIENTS as RationCatalogIngredient[]);
  const [tenantIngredientRecords, setTenantIngredientRecords] = useState<ManagedTenantIngredient[]>([]);
  const [referenceLibrary, setReferenceLibrary] = useState<Record<string, any> | null>(null);
  const [referenceLoading, setReferenceLoading] = useState(false);
  const [referenceError, setReferenceError] = useState("");
  const [referenceLibraryCachedAt, setReferenceLibraryCachedAt] = useState<string | null>(null);
  const [referenceIngredientId, setReferenceIngredientId] = useState("MAIZE_GRAIN");
  const [nasemAgeDay, setNasemAgeDay] = useState("1");
  const [nasemSex, setNasemSex] = useState<"male" | "female">("male");
  const [nasemPreview, setNasemPreview] = useState<Record<string, any> | null>(null);
  const [nasemPreviewLoading, setNasemPreviewLoading] = useState(false);
  const [nasemPreviewError, setNasemPreviewError] = useState("");
  const [nativeStrainId, setNativeStrainId] = useState<"INDIAN_RIVER" | "ARIAN_BROILER">("INDIAN_RIVER");
  const [nativeStrainAge, setNativeStrainAge] = useState("21");
  const [nativeStrainWeightKg, setNativeStrainWeightKg] = useState("2.5");
  const [nativeStrainProfileCode, setNativeStrainProfileCode] = useState("IR_STD_2_0_TO_3_5KG");
  const [nativeArianSourceTable, setNativeArianSourceTable] = useState("");
  const [nativeStrainPreview, setNativeStrainPreview] = useState<Record<string, any> | null>(null);
  const [nativeStrainPreviewLoading, setNativeStrainPreviewLoading] = useState(false);
  const [nativeStrainPreviewError, setNativeStrainPreviewError] = useState("");
  const [v11MatrixStrain, setV11MatrixStrain] = useState("ARIAN_BROILER");
  const [v11MatrixPreview, setV11MatrixPreview] = useState<Record<string, any> | null>(null);
  const [v11MatrixPreviewLotId, setV11MatrixPreviewLotId] = useState("");
  const [v11MatrixLoadingLotId, setV11MatrixLoadingLotId] = useState("");
  const [v11MatrixPreviewError, setV11MatrixPreviewError] = useState("");

  const [profileSources, setProfileSources] = useState<Array<Record<string, any>>>([]);
  const [sourceReviewAllowed, setSourceReviewAllowed] = useState(false);
  const [ingredientPolicyQueue, setIngredientPolicyQueue] = useState<Record<string, any>[]>([]);
  const [ingredientPolicyQueueMessage, setIngredientPolicyQueueMessage] = useState("");
  const [ingredientPolicyQueueLoading, setIngredientPolicyQueueLoading] = useState(false);
  const [ingredientPolicyForm, setIngredientPolicyForm] = useState({
    ingredientId: "", policyVersion: "1.0", sourceVersionId: "", minInclusion: "", maxInclusion: "",
    evidenceLocator: "", policyLabel: "", creationNote: "", scopeJson: ""
  });
  const [supplementSpecCount, setSupplementSpecCount] = useState(0);
  const [supplementSpecs, setSupplementSpecs] = useState<Array<Record<string, any>>>([]);
  const [profileReviewMessage, setProfileReviewMessage] = useState("");
  const [reports, setReports] = useState<Array<Record<string, any>>>([]);
  const [reportMessage, setReportMessage] = useState("");
  const [syncMessage, setSyncMessage] = useState("");
  const [saveMessage, setSaveMessage] = useState("");
  const [draftName, setDraftName] = useState("");
  const [draftStrain, setDraftStrain] = useState("COBB500");
  const [indianRiverProfileKind, setIndianRiverProfileKind] = useState<"standard_corn_wheat_soy" | "all_plant_protein_based">("standard_corn_wheat_soy");
  const [indianRiverProfileCode, setIndianRiverProfileCode] = useState("");
  const [draftAge, setDraftAge] = useState("21");
  const [draftSex, setDraftSex] = useState<"male" | "female" | "as_hatched" | "mixed">("mixed");
  const [draftPhase, setDraftPhase] = useState("grower");
  const [draftDecimals, setDraftDecimals] = useState("5");
  const [draftMarketWeight, setDraftMarketWeight] = useState("2800");
  const [draftMarketClass, setDraftMarketClass] = useState("medium_large");
  const [draftLiveWeight, setDraftLiveWeight] = useState("");
  const [draftDigestibilityPreference, setDraftDigestibilityPreference] = useState("auto");
  const [arianProxyAcknowledged, setArianProxyAcknowledged] = useState(false);
  const [earlyDeveloping, setEarlyDeveloping] = useState(false);
  const [requirementPreview, setRequirementPreview] = useState<Record<string, any> | null>(null);
  const [selectedLotIds, setSelectedLotIds] = useState<string[]>([]);
  const [candidateLoading, setCandidateLoading] = useState(false);
  const [candidateMessage, setCandidateMessage] = useState("");
  const [candidateResult, setCandidateResult] = useState<Record<string, any> | null>(null);
  const [formulationMode, setFormulationMode] = useState<"build" | "analyze">("analyze");
  const [manualBatchSizeKg, setManualBatchSizeKg] = useState("1000");
  const [rationCompositionRows, setRationCompositionRows] = useState<RationCompositionRow[]>([]);
  const [candidateIngredientRows, setCandidateIngredientRows] = useState<RationCompositionRow[]>([]);
  const [candidateIngredientRowsRestoredFor, setCandidateIngredientRowsRestoredFor] = useState<string | null>(null);
  const [rationCompositionRestoredFor, setRationCompositionRestoredFor] = useState<string | null>(null);
  const [rationCompositionCloudMessage, setRationCompositionCloudMessage] = useState("");
  const [manualAnalysisLoading, setManualAnalysisLoading] = useState(false);
  const [manualAnalysisMessage, setManualAnalysisMessage] = useState("");
  const [manualAnalysisResult, setManualAnalysisResult] = useState<Record<string, any> | null>(null);
  const [targetPricePerKg, setTargetPricePerKg] = useState("");
  const [targetPricePerTon, setTargetPricePerTon] = useState("");
  const [autoBirdCount, setAutoBirdCount] = useState("");
  const [totalBudget, setTotalBudget] = useState("");
  const [batchSizeKg, setBatchSizeKg] = useState("5000");
  const [balancedMaxPricePremiumPct, setBalancedMaxPricePremiumPct] = useState("5");
  const [unavailableIngredientIds, setUnavailableIngredientIds] = useState<string[]>([]);
  const [lastFormulationRequest, setLastFormulationRequest] = useState<Record<string, any> | null>(null);
  const [workbenchBaseInclusions, setWorkbenchBaseInclusions] = useState<Record<string, number> | null>(null);
  const [workbenchBaseLabel, setWorkbenchBaseLabel] = useState("");
  const [workbenchRemoveIds, setWorkbenchRemoveIds] = useState<string[]>([]);
  const [workbenchAddIds, setWorkbenchAddIds] = useState<string[]>([]);
  const [workbenchReplaceMap, setWorkbenchReplaceMap] = useState<Record<string, string>>({});
  const [workbenchBounds, setWorkbenchBounds] = useState<Record<string, { min: string; max: string }>>({});
  const [workbenchLockedInputs, setWorkbenchLockedInputs] = useState<Record<string, string>>({});
  const [workbenchPriceOverrides, setWorkbenchPriceOverrides] = useState<Record<string, string>>({});
  const [workbenchReason, setWorkbenchReason] = useState("");
  const [workbenchLoading, setWorkbenchLoading] = useState(false);
  const [workbenchMessage, setWorkbenchMessage] = useState("");
  const [workbenchResult, setWorkbenchResult] = useState<Record<string, any> | null>(null);
  const [draftMessage, setDraftMessage] = useState("");
  const [editingDraftId, setEditingDraftId] = useState<string | null>(null);
  const [selectedDraftId, setSelectedDraftId] = useState<string | null>(null);
  const [draftToDelete, setDraftToDelete] = useState<LocalFormulaDraft | null>(null);
  const [draftDeleteConfirmation, setDraftDeleteConfirmation] = useState("");
  const localScopeId = workspace?.tenantId ?? "local-only";
  const candidateLotRows = useMemo(() => {
    const decisions = (requirementPreview?.decisions ?? []) as Array<Record<string, any>>;
    return ingredients.map((lot) => ({
      lot,
      reason: lotReadinessReason(lot, analysisRecords, decisions)
        || (getApprovedIngredientUsePolicy(requirementPreview?.ingredient_use_policies, lot.ingredientId) ? "" : "سیاست مجاز و منبع‌دار حداقل/حداکثر مصرف این ماده برای دامنه فعلی ثبت نشده است.")
    }));
  }, [ingredients, analysisRecords, requirementPreview]);
  const resolvedIngredientCategoryById = useMemo(() => ({
    ...Object.fromEntries(ingredientCatalog.map((item) => [item.ingredient_id, item.ingredient_group])),
    ...ingredientCategoryById
  }), [ingredientCatalog, ingredientCategoryById]);
  const candidateIngredientGroups = useMemo(
    () => groupExistingRationItems(candidateLotRows, (row) => resolvedIngredientCategoryById[row.lot.ingredientId]?.trim()),
    [candidateLotRows, resolvedIngredientCategoryById]
  );
  const lotCreationCatalog = useMemo(() => {
    const byId = new Map<string, RationCatalogIngredient>();
    for (const item of DEFAULT_INGREDIENTS) byId.set(item.ingredient_id, item as RationCatalogIngredient);
    for (const item of ingredientCatalog) byId.set(item.ingredient_id, item);
    return [...byId.values()].filter((item) => !item.archived)
      .sort((a, b) => a.canonical_name.localeCompare(b.canonical_name, "fa"));
  }, [ingredientCatalog]);
  const selectedCandidateLots = useMemo(
    () => ingredients.filter((lot) => selectedLotIds.includes(lot.id)),
    [ingredients, selectedLotIds]
  );
  const manualBatchSize = Number(manualBatchSizeKg);
  const parseCompositionPercent = (raw: string) => {
    const normalized = raw.replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
      .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
      .replace(/٫/g, ".").replace(/[٬,،\s]/g, "");
    return normalized.trim() ? Number(normalized) : 0;
  };
  const manualIncludedCompositionRows = rationCompositionRows
    .map((row) => ({ row, value: parseCompositionPercent(row.percent) }))
    .filter(({ value }) => value > 0);
  const manualPercentageTotal = rationCompositionRows.reduce(
    (sum, row) => sum + parseCompositionPercent(row.percent), 0
  );
  const selectedCurrencies = useMemo(
    () => Array.from(new Set(selectedCandidateLots.map((lot) => lot.currency))),
    [selectedCandidateLots]
  );
  const requirementContextKey = JSON.stringify({
    tenantId: workspace?.tenantId ?? null, userId: session?.user.id ?? null,
    strain: draftStrain, ageDay: Number(draftAge), sexBasis: draftSex, phaseCode: draftPhase,
    targetMarketWeightG: Number(draftMarketWeight), liveWeightG: draftLiveWeight.trim() ? Number(draftLiveWeight) : null,
    marketClass: draftStrain === "COBB500" ? draftMarketClass : null,
    earlyDeveloping, digestibilityPreference: draftDigestibilityPreference, proxyAcknowledged: arianProxyAcknowledged
  });
  const previousRequirementContextKey = useRef(requirementContextKey);
  const currentRequirementContextKey = useRef(requirementContextKey);
  currentRequirementContextKey.current = requirementContextKey;
  const candidateContextKey = JSON.stringify({ requirementContextKey, decimals: Number(draftDecimals) });
  const requirementCacheKey = workspace?.tenantId && session?.user.id
    ? `approvedRequirementPreview:${workspace.tenantId}:${session.user.id}` : null;
  const sourceSnapshotFresh = Boolean(
    requirementPreview?.offline_cached_at
    && Number.isFinite(Date.parse(requirementPreview.offline_cached_at))
    && Date.now() - Date.parse(requirementPreview.offline_cached_at) <= 7 * 24 * 60 * 60 * 1000
  );
  const candidateOfflineCanRun = Boolean(
    candidateSourceGatePassed(requirementPreview) && sourceSnapshotFresh && workspace?.tenantId && session?.user.id
    && requirementPreview?.server_enforced_inclusion_policy === true
    && hasApprovedIngredientUsePolicies(selectedCandidateLots.map((lot) => lot.ingredientId), requirementPreview?.ingredient_use_policies)
    && !["ARIAN", "ARIAN_BROILER"].includes(draftStrain) && selectedCandidateLots.length >= 2
    && selectedCandidateLots.length === new Set(selectedCandidateLots.map((lot) => lot.ingredientId)).size
    && selectedCandidateLots.every((lot) => !lotReadinessReason(lot, analysisRecords, requirementPreview.decisions ?? []))
    && selectedCurrencies.length === 1
  );
  const candidateCanRun = Boolean(candidateOfflineCanRun && online && apiBaseUrl && session?.access_token);
  const candidateReadinessBlockers = [
    ...(authWorkspaceLoading ? ["در حال بارگذاری نشست و فضای کاری؛ چند لحظه صبر کنید."] : (!workspace?.tenantId || !session?.user.id ? ["نشست معتبر و فضای کاری فعال لازم است."] : [])),
    ...(!requirementPreview ? ["ابتدا منبع نیازمندی‌های سویه، جنس و سن را بررسی کنید."] : []),
    ...(requirementPreview && !candidateSourceGatePassed(requirementPreview) ? ["منبع نیازمندی یا پوشش کامل مواد مغذی هنوز از گیت علمی عبور نکرده است."] : []),
    ...(requirementPreview && !sourceSnapshotFresh ? ["نسخه منبع تازه نیست؛ snapshot نیازمندی‌ها را دوباره بررسی کنید."] : []),
    ...(requirementPreview?.server_enforced_inclusion_policy !== true ? ["سیاست مصرف نسخه‌دار و تأییدشده مواد اولیه در resolver حاضر نیست."] : []),
    ...(selectedCandidateLots.length > 0 && !hasApprovedIngredientUsePolicies(selectedCandidateLots.map((lot) => lot.ingredientId), requirementPreview?.ingredient_use_policies) ? ["برای یک یا چند ماده، سیاست حداقل/حداکثر مصرف با منبع و تأیید معتبر وجود ندارد."] : []),
    ...(["ARIAN", "ARIAN_BROILER"].includes(draftStrain) ? ["پروفایل آرین هنوز به resolver عملیاتی و رجیستری تأییدشده این مسیر متصل نیست؛ پروفایل جایگزین اعمال نمی‌شود."] : []),
    ...(selectedCandidateLots.length === 0 ? ["هنوز محموله‌ای ثبت/انتخاب نشده است؛ ابتدا ماده اولیه، محموله و آنالیز همان محموله را ثبت کنید."] : selectedCandidateLots.length < 2 ? ["حداقل دو محموله واقعی از دو ماده اولیه متمایز لازم است."] : []),
    ...(selectedCandidateLots.length !== new Set(selectedCandidateLots.map((lot) => lot.ingredientId)).size ? ["برای هر ماده اولیه فقط یک محموله یکتا انتخاب کنید."] : []),
    ...selectedCandidateLots.flatMap((lot) => {
      const reason = lotReadinessReason(lot, analysisRecords, requirementPreview?.decisions ?? []);
      return reason ? [`${lot.ingredientName}: ${reason}`] : [];
    }),
    ...(selectedCandidateLots.length > 0 && selectedCurrencies.length !== 1 ? ["واحد پول تمام قیمت‌های انتخاب‌شده باید یکسان باشد."] : []),
    ...selectedCandidateLots.flatMap((lot) => lot.pricePerKg === null || !Number.isFinite(lot.pricePerKg) || lot.pricePerKg <= 0
      ? [`${lot.ingredientName}: قیمت معتبر و مثبت ثبت نشده است.`] : []),
  ];
  const analysisSourceGatesPassed = analysisSourceGatePassed(requirementPreview);
  const requirementAnalysisGateBlockers = (() => {
    if (!requirementPreview || analysisSourceGatesPassed) return [];
    const decisions = (requirementPreview.decisions ?? []) as Array<Record<string, any>>;
    const issues: string[] = [];
    const pendingChecks = [
      ["approval_status", "تأیید علمی پروفایل نیازمندی"],
      ["source_version_approval_status", "تأیید نسخه منبع"],
      ["strain_profile_approval_status", "تأیید نسخه سویه"],
    ] as const;
    for (const [field, label] of pendingChecks) {
      const states = Array.from(new Set(decisions
        .map((item) => String(item[field] ?? "unknown"))
        .filter((state) => state !== "approved")));
      if (states.length) issues.push(`${label} کامل نیست (وضعیت: ${states.join("، ")}).`);
    }
    const missing = (requirementPreview.missing_nutrients ?? []) as string[];
    if (missing.length) issues.push(`نیازمندی‌های فاقد ردیف معتبر در منبع: ${missing.join("، ")}.`);
    const ambiguous = (requirementPreview.ambiguous_nutrients ?? []) as string[];
    if (ambiguous.length) issues.push(`منبع برای این مواد مغذی مبهم است و باید رفع ابهام شود: ${ambiguous.join("، ")}.`);
    if (requirementPreview.status === "SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION") {
      issues.push("پروفایل این سویه هنوز به رجیستری عملیاتی متصل نشده است.");
    }
    if (decisions.length === 0 && requirementPreview.detail) issues.push(String(requirementPreview.detail));
    if (!issues.length) issues.push("منبع یا نسخه آن هنوز تأیید علمی نشده یا سناریو با دامنه منبع تطبیق ندارد.");
    return Array.from(new Set(issues));
  })();
  const analysisNutrientProfileKeys = new Set([
    "crude_protein_pct", "ether_extract_pct", "crude_fibre_pct", "ash_pct",
    "calcium_pct", "phosphorus_total_pct", "available_phosphorus_pct",
    "sodium_pct", "chloride_pct", "potassium_pct", "magnesium_pct", "choline_mg_kg", "linoleic_acid_pct",
    "ame_kcal_kg", "amen_kcal_kg",
    "total_lysine_pct", "total_methionine_pct", "total_cystine_pct", "total_met_cys_pct",
    "total_threonine_pct", "total_valine_pct", "total_isoleucine_pct", "total_arginine_pct",
    "total_tryptophan_pct", "total_leucine_pct",
    "digestible_lysine_pct", "digestible_methionine_pct", "digestible_met_cys_pct",
    "digestible_threonine_pct", "digestible_valine_pct", "digestible_isoleucine_pct",
    "digestible_arginine_pct", "digestible_tryptophan_pct", "digestible_leucine_pct",
    "sid_lysine_pct", "sid_methionine_pct", "sid_met_cys_pct", "sid_threonine_pct",
    "sid_valine_pct", "sid_isoleucine_pct", "sid_arginine_pct", "sid_tryptophan_pct", "sid_leucine_pct"
  ]);
  const manualAnalysisBlockers = [
    ...(!online ? ["اتصال اینترنت برقرار نیست؛ تحلیل آنلاین پس از برقراری اتصال در دسترس است."] : []),
    ...(!apiBaseUrl ? ["نشانی سرویس تحلیل پیکربندی نشده است؛ سرویس API در دسترس نیست."] : []),
    ...(!session?.access_token ? ["نشست کاربری فعال نیست؛ از دکمه «ورود به فضای کاری برای ساخت جیره» وارد حساب شوید. اطلاعات محلی پس از ورود به فضای کاری شما منتقل می‌شود."] : []),
    ...(session?.access_token && !workspace?.tenantId ? ["حساب وارد شده است، اما فضای کاری انتخاب نشده؛ یک فضای کاری را انتخاب کنید."] : []),
    ...(!requirementPreview ? ["منبع نیازمندی‌های سویه، سن و جنس هنوز بارگذاری نشده است."] : []),
    ...(requirementPreview?.status === "LOADING" ? ["در حال دریافت منبع نیازمندی‌ها از سرور؛ چند لحظه صبر کنید."] : []),
    ...requirementAnalysisGateBlockers,
    ...(analysisSourceGatesPassed && !sourceSnapshotFresh ? ["نسخه منبع نیازمندی‌ها منقضی یا نامعتبر است؛ دوباره بررسی کنید."] : []),
    ...(analysisSourceGatesPassed && !(requirementPreview?.decisions?.length > 0) ? ["برای این سناریو هیچ نیازمندی قابل استفاده‌ای resolve نشده است."] : []),
    ...(["ARIAN", "ARIAN_BROILER"].includes(draftStrain) ? ["پروفایل آرین در این مسیر به resolver عملیاتی متصل نیست؛ هیچ پروکسی خودکاری اعمال نمی‌شود."] : []),
    ...(manualIncludedCompositionRows.length === 0 ? ["حداقل یک ماده با درصد بیشتر از صفر به ترکیب اضافه کنید."] : []),
    ...(rationCompositionRows.some((row) => { const value = parseCompositionPercent(row.percent); return !Number.isFinite(value) || value < 0 || value > 100; }) ? ["درصد ورود هر ماده باید عددی معتبر بین صفر تا ۱۰۰ باشد."] : []),
    ...(Math.abs(manualPercentageTotal - 100) > 0.000001 ? ["جمع درصدهای فرمول باید دقیقاً ۱۰۰٪ باشد؛ هیچ نرمال‌سازی خودکاری انجام نمی‌شود."] : []),
    ...(manualIncludedCompositionRows.length !== new Set(manualIncludedCompositionRows.map(({ row }) => row.ingredientId)).size ? ["هر ماده باید فقط یک‌بار در ترکیب جیره وجود داشته باشد."] : []),
    ...manualIncludedCompositionRows.flatMap(({ row }) => {
      const record = tenantIngredientRecords.find((item) => item.code === row.ingredientId);
      const hasProfile = Object.entries(record?.nutrient_profile ?? {}).some(([key, entry]: [string, any]) =>
        analysisNutrientProfileKeys.has(key) && entry && typeof entry === "object"
        && Number.isFinite(Number(entry.value)) && entry.basis === "as_fed"
      );
      return hasProfile ? [] : [(row.ingredientNameSnapshot ?? ingredientCatalog.find((item) => item.ingredient_id === row.ingredientId)?.canonical_name ?? row.ingredientId) + ": مقدار تغذیه‌ای قابل استفاده برای تحلیل (با مبنای As-fed) ثبت نشده است؛ داده ناموجود صفر فرض نمی‌شود."];
    })
  ];
  const manualAnalysisCanRun = manualAnalysisBlockers.length === 0;
  const tenantIngredientManagerRecords = useMemo<ManagedTenantIngredient[]>(() => {
    const byCode = new Map(tenantIngredientRecords.map((record) => [record.code, record]));
    for (const row of [...rationCompositionRows, ...candidateIngredientRows]) {
      if (byCode.has(row.ingredientId)) continue;
      const catalogItem = ingredientCatalog.find((item) => item.ingredient_id === row.ingredientId);
      if (!catalogItem) continue;
      byCode.set(row.ingredientId, {
        id: row.ingredientId, code: row.ingredientId, name: catalogItem.canonical_name,
        category: catalogItem.ingredient_group, grade: catalogItem.grade ?? null,
        manufacturer: catalogItem.manufacturer ?? null, sku: catalogItem.sku ?? null,
        aliases: catalogItem.aliases ?? [], nutrient_profile: catalogItem.nutrient_profile ?? {},
        scientific_status: "nutrient_profile_missing", archived_at: null, record_version: 0,
        created_at: null, updated_at: null, cloud: false
      });
    }
    return [...byCode.values()].sort((a, b) => a.name.localeCompare(b.name, "fa"));
  }, [tenantIngredientRecords, rationCompositionRows, candidateIngredientRows, ingredientCatalog]);
  const workbenchBaseIds = Object.keys(workbenchBaseInclusions ?? {});
  const workbenchReplacementSources = Object.keys(workbenchReplaceMap).filter((id) => Boolean(workbenchReplaceMap[id]));
  const workbenchReplacementTargets = workbenchReplacementSources.map((id) => workbenchReplaceMap[id]);
  const workbenchActiveIds = [
    ...workbenchBaseIds.filter((id) => !workbenchRemoveIds.includes(id) && !workbenchReplacementSources.includes(id)),
    ...workbenchAddIds,
    ...workbenchReplacementTargets,
  ];
  const workbenchHasEdits = Boolean(
    workbenchRemoveIds.length || workbenchAddIds.length || workbenchReplacementSources.length
    || Object.entries(workbenchBounds).some(([id, bounds]) => workbenchActiveIds.includes(id) && (bounds.min.trim() || bounds.max.trim()))
    || Object.entries(workbenchLockedInputs).some(([id, value]) => workbenchActiveIds.includes(id) && value.trim())
    || Object.entries(workbenchPriceOverrides).some(([id, value]) => workbenchActiveIds.includes(id) && value.trim())
  );
  const workbenchBoundsInvalid = Object.entries(workbenchBounds).some(([id, bounds]) => {
    if (!workbenchActiveIds.includes(id) || (!bounds.min.trim() && !bounds.max.trim())) return false;
    const min = Number(bounds.min), max = Number(bounds.max);
    return !bounds.min.trim() || !bounds.max.trim() || !Number.isFinite(min) || !Number.isFinite(max) || min < 0 || max > 100 || min > max;
  });
  const workbenchLocksInvalid = Object.entries(workbenchLockedInputs).some(([id, value]) => {
    if (!workbenchActiveIds.includes(id) || !value.trim()) return false;
    const amount = Number(value);
    return !Number.isFinite(amount) || amount < 0 || amount > 100;
  });
  const workbenchPricesInvalid = Object.entries(workbenchPriceOverrides).some(([id, value]) => {
    if (!workbenchActiveIds.includes(id) || !value.trim()) return false;
    const amount = Number(value);
    return !Number.isFinite(amount) || amount <= 0;
  });
  const workbenchCanRun = Boolean(
    lastFormulationRequest && workbenchBaseInclusions && workbenchBaseIds.length > 0
    && online && apiBaseUrl && session?.access_token && workspace?.tenantId
    && workbenchReason.trim().length >= 3 && workbenchHasEdits
    && workbenchActiveIds.length > 0
    && workbenchActiveIds.length === new Set(workbenchActiveIds).size
    && workbenchActiveIds.every((id) => selectedCandidateLots.some((lot) => lot.ingredientId === id))
    && workbenchReplacementTargets.every((id) => !workbenchBaseIds.includes(id))
    && !workbenchBoundsInvalid && !workbenchLocksInvalid && !workbenchPricesInvalid
    && selectedCurrencies.length === 1
  );

  useEffect(() => {
    setRequirementPreview(null);
    setSelectedLotIds([]);
    setCandidateResult(null);
    setCandidateMessage("");
    setManualAnalysisResult(null);
    setManualAnalysisMessage("");
    setUnavailableIngredientIds([]);
    setLastFormulationRequest(null);
    setWorkbenchBaseInclusions(null);
    setWorkbenchRemoveIds([]);
    setWorkbenchAddIds([]);
    setWorkbenchReplaceMap({});
    setWorkbenchBounds({});
    setWorkbenchLockedInputs({});
    setWorkbenchPriceOverrides({});
    setWorkbenchResult(null);
    setWorkbenchMessage("");
  }, [localScopeId]);

  useEffect(() => {
    setRequirementPreview(null);
    setSelectedLotIds([]);
    setCandidateResult(null);
    setCandidateMessage("");
    setManualAnalysisResult(null);
    setManualAnalysisMessage("");
    setUnavailableIngredientIds([]);
    setLastFormulationRequest(null);
    setWorkbenchBaseInclusions(null);
    setWorkbenchRemoveIds([]);
    setWorkbenchAddIds([]);
    setWorkbenchReplaceMap({});
    setWorkbenchBounds({});
    setWorkbenchLockedInputs({});
    setWorkbenchPriceOverrides({});
    setWorkbenchResult(null);
    setWorkbenchMessage("");
  }, [draftStrain, draftAge, draftSex, draftPhase, draftMarketWeight, draftMarketClass, draftLiveWeight, draftDigestibilityPreference, earlyDeveloping, arianProxyAcknowledged]);
  useEffect(() => {
    setCandidateResult(null);
    setCandidateMessage("");
  }, [draftDecimals]);

  useEffect(() => {
    let alive = true;
    const restoreOfflineState = async () => {
      if (online || !requirementCacheKey || !workspace?.tenantId || !session?.user.id) return;
      const cachedPreview = await localDb.settings.get(requirementCacheKey);
      const previewValue = cachedPreview?.value as { contextKey?: string; preview?: Record<string, any>; savedAt?: string } | undefined;
      if (alive && previewValue?.contextKey === requirementContextKey && analysisSourceGatePassed(previewValue.preview)) {
        setRequirementPreview({ ...previewValue.preview, offline_cached_at: previewValue.savedAt ?? null });
      }
      const candidateKey = `latestOfflineCandidate:${workspace.tenantId}:${session.user.id}`;
      const cachedCandidate = await localDb.settings.get(candidateKey);
      const candidateValue = cachedCandidate?.value as { contextKey?: string; result?: Record<string, any>; savedAt?: string } | undefined;
      if (alive && candidateValue?.contextKey === candidateContextKey && candidateValue.result) {
        setCandidateResult(candidateValue.result);
        setCandidateMessage("آخرین Candidate آفلاین از حافظه همین فضای کاری بازیابی شد؛ پیش از استفاده عملی باید آنلاین بازاعتبارسنجی شود.");
      }
    };
    void restoreOfflineState();
    return () => { alive = false; };
  }, [requirementCacheKey, requirementContextKey, candidateContextKey, workspace?.tenantId, session?.user.id, online]);

  useEffect(() => {
    if (previousRequirementContextKey.current === requirementContextKey) return;
    previousRequirementContextKey.current = requirementContextKey;
    setRequirementPreview(null);
    setCandidateResult(null);
    setCandidateMessage("");
    setManualAnalysisResult(null);
    setManualAnalysisMessage("");
  }, [requirementContextKey]);

  useEffect(() => {
    if (page !== "formulation" || !["analyze", "build"].includes(formulationMode) || requirementPreview
      || !workspace?.tenantId || !session?.access_token || !online || !apiBaseUrl) return;
    void handleResolveRequirements();
  }, [page, formulationMode, requirementContextKey, requirementPreview, workspace?.tenantId, session?.access_token, online]);


  useEffect(() => {
    const updateOnline = () => setOnline(navigator.onLine);
    window.addEventListener("online", updateOnline);
    window.addEventListener("offline", updateOnline);
    return () => {
      window.removeEventListener("online", updateOnline);
      window.removeEventListener("offline", updateOnline);
    };
  }, []);

  useEffect(() => {
    let alive = true;
    const refresh = async () => {
      if (online && session?.access_token && workspace?.tenantId && apiBaseUrl) {
        try {
          await pullWorkspaceSnapshot(workspace.tenantId, session.access_token);
        } catch (error) {
          if (alive) setSyncMessage(error instanceof Error ? error.message : "دریافت نسخه ابری فضای کاری ناموفق بود.");
        }
      }
      const next = await getLocalCounts(localScopeId);
      const rows = await getLocalIngredientLots(localScopeId);
      const drafts = await getLocalFormulaDrafts(localScopeId);
      const analyses = await getLocalIngredientAnalyses(localScopeId);
      const conflicts = await getConflictOutbox(localScopeId);
      const catalogRows = await localDb.ingredients.toArray();
      const categoryMap = Object.fromEntries(catalogRows.map((item) => [item.id, item.category]));
      if (alive) {
        setCounts(next);
        setIngredientCategoryById(categoryMap);
        setIngredients(rows);
        setFormulaDrafts(drafts);
        setAnalysisRecords(analyses);
        setConflictOperations(conflicts);
      }
    };
    void refresh();
    return () => { alive = false; };
  }, [localScopeId, online, session?.access_token, workspace?.tenantId]);



  useEffect(() => {
    let alive = true;
    setTenantIngredientRecords([]);
    const loadCatalog = async () => {
      let base: RationCatalogIngredient[] = DEFAULT_INGREDIENTS;
      if (supabase) {
        const { data, error } = await supabase.from("ingredient_catalog")
          .select("ingredient_id,canonical_name,ingredient_group")
          .eq("is_active", true).order("canonical_name");
        if (!error && data?.length) base = data as RationCatalogIngredient[];
      }
      const tenantId = workspace?.tenantId ?? "local-only";
      // When the user has exactly one workspace, safely adopt unassigned local
      // drafts, formula rows, lots and analyses into that workspace. Values and
      // scientific approval states are preserved unchanged.
      if (workspace?.tenantId && online && workspaces.length === 1) {
        try {
          const adoption = await adoptLocalOnlyDataToWorkspace(workspace.tenantId);
          if (adoption.adopted > 0) {
            setCounts(await getLocalCounts(workspace.tenantId));
            setFormulaDrafts(await getLocalFormulaDrafts(workspace.tenantId));
            setIngredients(await getLocalIngredientLots(workspace.tenantId));
            setAnalysisRecords(await getLocalIngredientAnalyses(workspace.tenantId));
            setSyncMessage("اطلاعات محلی قبلی به فضای کاری منتقل شد؛ همگام‌سازی ابری در حال انجام است.");
          }
        } catch (error) {
          setSyncMessage(error instanceof Error
            ? `انتقال اطلاعات محلی انجام نشد؛ نسخه محلی حفظ شده است: ${error.message}`
            : "انتقال اطلاعات محلی انجام نشد؛ نسخه محلی حفظ شده است.");
        }
      }
      const localRows = await localDb.ingredients.where("tenantId").equals(tenantId).toArray();
      let cloudRows: Array<Record<string, any>> = [];
      if (workspace?.tenantId && supabase && online) {
        const { data, error } = await supabase.from("tenant_ingredients")
          .select("tenant_ingredient_id,ingredient_code,canonical_name,ingredient_group,grade,manufacturer,sku,aliases,nutrient_profile,scientific_status,archived_at,record_version,created_at,updated_at")
          .eq("tenant_id", workspace.tenantId).order("updated_at", { ascending: false });
        if (!error) cloudRows = data ?? [];
      }
      if (!alive) return;
      const cloudManaged: ManagedTenantIngredient[] = cloudRows.map((row) => ({
        id: String(row.ingredient_code), serverId: String(row.tenant_ingredient_id),
        code: String(row.ingredient_code), name: String(row.canonical_name),
        category: String(row.ingredient_group), grade: row.grade ?? null,
        manufacturer: row.manufacturer ?? null, sku: row.sku ?? null,
        aliases: Array.isArray(row.aliases) ? row.aliases : [],
        nutrient_profile: row.nutrient_profile ?? {},
        scientific_status: String(row.scientific_status ?? "nutrient_profile_missing"),
        archived_at: row.archived_at ?? null, record_version: Number(row.record_version ?? 1),
        created_at: row.created_at ?? null, updated_at: row.updated_at ?? null, cloud: true
      }));
      await Promise.all(cloudManaged.map((row) => localDb.ingredients.put({
        id: row.code, tenantId: workspace?.tenantId ?? "local-only",
        name: row.name, category: row.category, grade: row.grade ?? null,
        manufacturer: row.manufacturer ?? null, sku: row.sku ?? null,
        aliases: row.aliases, nutrientProfile: row.nutrient_profile,
        archivedAt: row.archived_at ?? null, recordVersion: row.record_version ?? 1,
        scientificStatus: row.scientific_status, serverId: row.serverId ?? null,
        cloud: true, updatedAt: row.updated_at ?? new Date().toISOString()
      })));
      const cloudCodes = new Set(cloudManaged.map((row) => row.code));
      const localManaged: ManagedTenantIngredient[] = localRows
        .filter((row: any) => !cloudCodes.has(row.id))
        .map((row: any) => ({
          id: row.id, code: row.id, name: row.name, category: row.category,
          grade: row.grade ?? null, manufacturer: row.manufacturer ?? null, sku: row.sku ?? null,
          aliases: row.aliases ?? [], nutrient_profile: row.nutrientProfile ?? {},
          scientific_status: row.scientificStatus ?? (Object.keys(row.nutrientProfile ?? {}).length ? "awaiting_review" : "nutrient_profile_missing"),
          archived_at: row.archivedAt ?? null, record_version: row.recordVersion ?? 1,
          created_at: null, updated_at: row.updatedAt ?? null, serverId: row.serverId ?? null, cloud: Boolean(row.cloud)
        }));
      const managed = [...cloudManaged, ...localManaged].sort((a, b) => a.name.localeCompare(b.name));
      setTenantIngredientRecords((current) => {
        const byCode = new Map(current.map((row) => [row.code, row]));
        for (const row of managed) byCode.set(row.code, row);
        return [...byCode.values()];
      });
      // Local-only ingredients become workspace-scoped records after sign-in.
      // Empty profiles remain explicitly missing; this sync never invents assays.
      if (workspace?.tenantId && supabase && online) {
        for (const row of localManaged.filter((item) => !item.cloud)) {
          try { await syncLocalTenantIngredient(row); }
          catch (error) {
            setSyncMessage(error instanceof Error ? error.message : "همگام‌سازی ماده محلی انجام نشد.");
          }
        }
      }
      const custom: RationCatalogIngredient[] = managed.map((row) => ({
        ingredient_id: row.code, canonical_name: row.name, ingredient_group: row.category,
        grade: row.grade ?? undefined, manufacturer: row.manufacturer ?? undefined, sku: row.sku ?? undefined,
        aliases: row.aliases, nutrient_profile: row.nutrient_profile,
        data_status: row.archived_at ? "ماده بایگانی‌شده؛ فقط برای سوابق جیره"
          : row.scientific_status === "nutrient_profile_missing" ? "ماده شخصی؛ آنالیز تغذیه‌ای ثبت نشده"
          : row.scientific_status === "awaiting_review" ? "آنالیز کاربر؛ در انتظار بررسی علمی" : row.scientific_status,
        custom: true, archived: Boolean(row.archived_at)
      }));
      setIngredientCatalog((current) => {
        const knownIds = new Set([...base, ...custom].map((row) => row.ingredient_id));
        const concurrentCustom = current.filter((row) => row.custom && !knownIds.has(row.ingredient_id));
        return [...base, ...custom.filter((row) => !base.some((item) => item.ingredient_id === row.ingredient_id)), ...concurrentCustom];
      });
    };
    void loadCatalog();
    return () => { alive = false; };
  }, [workspace?.tenantId, online, workspaces.length]);

  useEffect(() => {
    let alive = true;
    setRationCompositionRestoredFor(null);
    const restore = async () => {
      const key = `rationComposition:${localScopeId}`;
      const saved = await localDb.settings.get(key);
      let value = saved?.value as { rows?: RationCompositionRow[]; batchSizeKg?: number } | undefined;
      if (workspace?.tenantId && supabase && online) {
        const { data, error } = await supabase.from("tenant_ration_compositions")
          .select("rows,batch_size_kg").eq("tenant_id", workspace.tenantId)
          .eq("composition_key", "working").maybeSingle();
        if (!error && data && Array.isArray(data.rows)) {
          value = { rows: data.rows as RationCompositionRow[], batchSizeKg: Number(data.batch_size_kg) };
          await localDb.settings.put({ key, value: { ...value, savedAt: new Date().toISOString() } });
        } else if (!error) {
          const localOnlySaved = await localDb.settings.get("rationComposition:local-only");
          const localOnlyValue = localOnlySaved?.value as { rows?: RationCompositionRow[]; batchSizeKg?: number } | undefined;
          if (Array.isArray(localOnlyValue?.rows)) {
            value = localOnlyValue;
            const { error: adoptError } = await supabase.from("tenant_ration_compositions").upsert({
              tenant_id: workspace.tenantId, composition_key: "working",
              composition_name: "ترکیب فعلی", batch_size_kg: Number(localOnlyValue.batchSizeKg ?? 1000),
              rows: localOnlyValue.rows
            }, { onConflict: "tenant_id,composition_key" });
            if (adoptError) setRationCompositionCloudMessage("ترکیب محلی حفظ شد، اما انتقال ابری آن انجام نشد: " + adoptError.message);
            else setRationCompositionCloudMessage("ترکیب ذخیره‌شده قبلی به فضای کاری منتقل شد.");
          }
        }
      }
      if (!alive) return;
      if (Array.isArray(value?.rows)) setRationCompositionRows(value.rows);
      if (Number.isFinite(value?.batchSizeKg) && Number(value?.batchSizeKg) > 0) setManualBatchSizeKg(String(value?.batchSizeKg));
      setRationCompositionRestoredFor(localScopeId);
    };
    void restore();
    return () => { alive = false; };
  }, [localScopeId, workspace?.tenantId, online]);

  useEffect(() => {
    if (rationCompositionRestoredFor !== localScopeId) return;
    void localDb.settings.put({
      key: `rationComposition:${localScopeId}`,
      value: { rows: rationCompositionRows, batchSizeKg: Number(manualBatchSizeKg), savedAt: new Date().toISOString() }
    });
  }, [localScopeId, rationCompositionRestoredFor, rationCompositionRows, manualBatchSizeKg]);

  useEffect(() => {
    let alive = true;
    setCandidateIngredientRows([]);
    setCandidateIngredientRowsRestoredFor(null);
    const restoreCandidateRows = async () => {
      const key = `candidateIngredientRows:${localScopeId}`;
      const saved = await localDb.settings.get(key);
      let rows = (saved?.value as { rows?: RationCompositionRow[] } | undefined)?.rows;
      if (!Array.isArray(rows) && localScopeId !== "local-only") {
        const localOnly = await localDb.settings.get("candidateIngredientRows:local-only");
        const localRows = (localOnly?.value as { rows?: RationCompositionRow[] } | undefined)?.rows;
        if (Array.isArray(localRows)) rows = localRows;
      }
      if (!alive) return;
      if (Array.isArray(rows)) setCandidateIngredientRows(rows);
      setCandidateIngredientRowsRestoredFor(localScopeId);
    };
    void restoreCandidateRows();
    return () => { alive = false; };
  }, [localScopeId]);

  useEffect(() => {
    if (candidateIngredientRowsRestoredFor !== localScopeId) return;
    void localDb.settings.put({
      key: `candidateIngredientRows:${localScopeId}`,
      value: { rows: candidateIngredientRows, savedAt: new Date().toISOString() }
    });
  }, [localScopeId, candidateIngredientRowsRestoredFor, candidateIngredientRows]);


  useEffect(() => {
    let alive = true;
    let hasCached = false;
    const loadReferenceLibrary = async () => {
      try {
        const cached = await localDb.settings.get("ingredientReferenceLibrary");
        const cachedValue = cached?.value as { data?: Record<string, any>; savedAt?: string } | undefined;
        if (alive && cachedValue?.data) {
          hasCached = true;
          setReferenceLibrary(cachedValue.data);
          setReferenceLibraryCachedAt(cachedValue.savedAt ?? null);
        }
      } catch {
        // IndexedDB may be unavailable in private or restricted browser contexts.
      }
      if (!online || !session?.access_token || !apiBaseUrl || !workspace?.tenantId) return;
      setReferenceLoading(true);
      setReferenceError("");
      try {
        const response = await fetch(apiBaseUrl + "/v1/ingredients/reference-library", {
          headers: tenantAuthHeaders(session.access_token, workspace.tenantId)
        });
        if (!response.ok) throw new Error("دریافت بانک علمی مواد اولیه ناموفق بود.");
        const data = await response.json();
        if (!alive) return;
        const savedAt = new Date().toISOString();
        setReferenceLibrary(data);
        setReferenceLibraryCachedAt(savedAt);
        const available: string[] = Array.from(new Set<string>((data.profiles ?? []).map((item: Record<string, any>) => String(item.ingredient_id))));
        if (available.length && !available.includes(referenceIngredientId)) setReferenceIngredientId(available[0]);
        try { await localDb.settings.put({ key: "ingredientReferenceLibrary", value: { data, savedAt } }); } catch { /* Keep the live snapshot in memory if IndexedDB is unavailable. */ }
      } catch (error) {
        if (alive && !hasCached) setReferenceError(error instanceof Error ? error.message : "خطا در دریافت بانک علمی.");
      } finally {
        if (alive) setReferenceLoading(false);
      }
    };
    void loadReferenceLibrary();
    return () => { alive = false; };
  }, [online, session?.access_token, workspace?.tenantId, apiBaseUrl]);

  useEffect(() => {
    setSourceReviewAllowed(false);
    const client = supabase;
    if (!client) return;
    let alive = true;
    const loadSourceProfiles = async () => {
      let profiles: Array<Record<string, any>> | null = null;
      if (workspace?.role === "owner" && workspace.tenantId && session?.access_token && apiBaseUrl) {
        try {
          const response = await fetch(apiBaseUrl + "/v1/requirements/profiles/review", {
            headers: tenantAuthHeaders(session.access_token, workspace.tenantId)
          });
          if (response.ok) {
            const body = await response.json();
            profiles = (body.profiles ?? []) as Array<Record<string, any>>;
            setSourceReviewAllowed(body.can_review === true);
          }
        } catch {
          // Fall back to the RLS-filtered approved list if the review queue is unavailable.
        }
      }
      if (profiles === null) {
        setSourceReviewAllowed(false);
        const { data } = await client.from("requirement_profiles")
          .select("requirement_profile_id,evidence_class,approval_status,policy_label,source_selection_note,scope,priority,market_class,market_weight_min_g,market_weight_max_g,strain_profile_versions(strain_profile_id,version_label,sex_basis,start_day,end_day,approval_status),source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url))")
          .order("policy_label");
        profiles = (data ?? []) as Array<Record<string, any>>;
      }
      if (alive) setProfileSources(profiles);
    };
    void loadSourceProfiles();
    void client.from("added_supplement_specs").select("supplement_spec_id,nutrient_id,value,unit,basis,source_locator,scope,approval_status")
      .then(({ data, count }) => { if (alive) { setSupplementSpecs(data ?? []); setSupplementSpecCount(count ?? data?.length ?? 0); } });
    return () => { alive = false; };
  }, [workspace?.tenantId, workspace?.role, session?.access_token]);


  useEffect(() => {
    if (!online || !session?.access_token || !workspace?.tenantId || !apiBaseUrl || counts.pendingSync < 1) return;
    let alive = true;
    void syncPendingOperations(workspace.tenantId, session.access_token)
      .then(async (summary) => {
        if (!alive) return;
        await pullWorkspaceSnapshot(workspace.tenantId, session.access_token);
        setSyncMessage(`همگام‌سازی: ${summary.applied} موفق، ${summary.conflicts} تعارض، ${summary.failed} خطا.`);
        setCounts(await getLocalCounts(workspace.tenantId));
        setIngredients(await getLocalIngredientLots(workspace.tenantId));
        setFormulaDrafts(await getLocalFormulaDrafts(workspace.tenantId));
        setAnalysisRecords(await getLocalIngredientAnalyses(workspace.tenantId));
      })
      .catch((error: unknown) => {
        if (alive) setSyncMessage(error instanceof Error ? error.message : "همگام‌سازی ناموفق بود.");
      });
    return () => { alive = false; };
  }, [online, session?.access_token, workspace?.tenantId, counts.pendingSync]);


  useEffect(() => {
    if (page !== "reports" || !supabase || !workspace?.tenantId) return;
    let alive = true;
    setReportMessage("در حال دریافت سوابق محاسبات...");
    void supabase.from("engine_runs")
      .select("engine_run_id,engine_version_id,source_snapshot_hash,output_snapshot_hash,status,result_class,created_at,completed_at,output_snapshot,validation_snapshot,source_manifest,engine_versions(engine_id,semantic_version)")
      .eq("tenant_id", workspace.tenantId)
      .order("created_at", { ascending: false })
      .limit(100)
      .then(({ data, error }) => {
        if (!alive) return;
        if (error) {
          setReportMessage("دریافت گزارش‌ها ممکن نشد؛ اتصال و مجوز خواندن را بررسی کنید.");
          setReports([]);
        } else {
          setReports((data ?? []) as Array<Record<string, any>>);
          setReportMessage(data?.length ? "" : "هنوز گزارشی در فضای کاری ذخیره نشده است.");
        }
      });
    return () => { alive = false; };
  }, [page, workspace?.tenantId]);

  const syncStatus = useMemo(() => {
    if (!online) return { label: "حالت آفلاین", detail: "اطلاعات روی همین دستگاه ذخیره می‌شود.", icon: CloudOff };
    if (counts.pendingSync > 0) return { label: "در انتظار همگام‌سازی", detail: "اطلاعات محلی هنوز به سرور ارسال نشده است.", icon: Cloud };
    return { label: "اتصال برقرار", detail: syncMessage || (apiBaseUrl ? "درگاه همگام‌سازی آماده است." : "نشانی API امن هنوز پیکربندی نشده است."), icon: Cloud };
  }, [online, counts.pendingSync]);

  async function handleAddLotFromAnalysis() {
    const selected = lotCreationCatalog.find((item) => item.ingredient_id === quickLotIngredientId);
    const code = quickLotCode.trim();
    const price = quickLotPrice.trim() ? Number(quickLotPrice) : null;
    if (!selected || !code) {
      setQuickLotMessage("ماده اولیه و کد محموله را وارد کنید.");
      return;
    }
    if (price !== null && (!Number.isFinite(price) || price <= 0)) {
      setQuickLotMessage("قیمت باید خالی یا عددی مثبت باشد.");
      return;
    }
    setQuickLotSaving(true);
    setQuickLotMessage("");
    try {
      const savedLot = await saveIngredientLotLocal({
        tenantId: localScopeId,
        ingredientId: selected.ingredient_id,
        ingredientName: selected.canonical_name,
        lotCode: code,
        supplierName: quickLotSupplier,
        pricePerKg: price,
        currency: priceCurrency
      });
      const refreshed = await getLocalIngredientLots(localScopeId);
      setIngredients(refreshed);
      setSelectedLotIds((current) => [
        ...current.filter((id) => ingredients.find((lot) => lot.id === id)?.ingredientId !== savedLot.ingredientId),
        savedLot.id
      ]);
      setQuickLotCode("");
      setQuickLotSupplier("");
      setQuickLotPrice("");
      setShowQuickLotForm(false);
      setQuickLotMessage("محموله ثبت و در همین بخش انتخاب شد. وضعیت آن تا ثبت آنالیز و تأیید COA، تأییدنشده باقی می‌ماند.");
    } catch (error) {
      setQuickLotMessage(error instanceof Error ? error.message : "ثبت محموله انجام نشد.");
    } finally {
      setQuickLotSaving(false);
    }
  }

  async function handleSaveIngredient(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const selected = ingredientCatalog.find((item) => item.ingredient_id === ingredientId);
    if (!selected || !lotCode.trim()) { setSaveMessage("ماده مرجع و کد محموله را وارد کنید."); return; }
    const price = ingredientPrice.trim() ? Number(ingredientPrice) : null;
    const dmPercent = dryMatterPercent.trim() ? Number(dryMatterPercent) : null;
    if (price !== null && (!Number.isFinite(price) || price <= 0)) { setSaveMessage("قیمت باید عددی مثبت باشد؛ مقدار صفر به‌عنوان قیمت معتبر پذیرفته نمی‌شود."); return; }
    if (dmPercent !== null && (!Number.isFinite(dmPercent) || dmPercent <= 0 || dmPercent > 100)) { setSaveMessage("درصد ماده خشک باید بین صفر و صد باشد."); return; }
    if (coaFile && (coaFile.size > 10 * 1024 * 1024 || !["application/pdf", "image/jpeg", "image/png"].includes(coaFile.type))) { setSaveMessage("فایل COA باید PDF/JPG/PNG و حداکثر ۱۰ مگابایت باشد."); return; }
    try {
      await saveIngredientLotLocal({
        tenantId: localScopeId, ingredientId, ingredientName: selected.canonical_name, lotCode: lotCode.trim(),
        supplierName, originCountry, sampleId, dryMatterFraction: dmPercent === null ? null : dmPercent / 100,
        pricePerKg: price, currency: priceCurrency, coaFile
      });
      setLotCode(""); setSupplierName(""); setOriginCountry(""); setSampleId(""); setDryMatterPercent(""); setIngredientPrice(""); setCoaFile(null);
      setShowIngredientForm(false);
      setSaveMessage("محموله در حافظه محلی ثبت شد؛ تا دریافت آنالیز معتبر و بررسی COA، تأییدنشده است.");
      setCounts(await getLocalCounts(localScopeId));
      setIngredients(await getLocalIngredientLots(localScopeId));

    } catch (error) {
      setSaveMessage(error instanceof Error ? error.message : "ذخیره محموله انجام نشد.");
    }
  }

  async function handleResolveRequirements() {
    const requestedContextKey = requirementContextKey;
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId) { setDraftMessage("برای بررسی منبع نیازمندی‌ها باید وارد فضای کاری معتبر شوید و API امن پیکربندی شده باشد."); return; }
    const ageDay = Number(draftAge);
    const targetWeight = Number(draftMarketWeight);
    const liveWeight = draftLiveWeight.trim() ? Number(draftLiveWeight) : null;
    if (!Number.isInteger(ageDay) || ageDay < 1 || ageDay > 70 || !Number.isFinite(targetWeight) || targetWeight <= 0) { setDraftMessage("سن و وزن هدف معتبر را وارد کنید."); return; }
    if (liveWeight !== null && (!Number.isFinite(liveWeight) || liveWeight <= 0)) { setDraftMessage("وزن زنده فعلی باید عددی مثبت باشد."); return; }
    setRequirementPreview({ status: "LOADING", decisions: [] });
    setSelectedLotIds([]);
    setCandidateResult(null);
    setCandidateMessage("");
    let response: Response | null = null;
    try {
    const requestBody = JSON.stringify({
      strain_profile_id: draftStrain === "COBB800" ? "COBB_800" : draftStrain, sex_basis: draftSex, age_day: ageDay,
      target_market_weight_g: targetWeight,
      market_class: draftStrain === "COBB500" ? draftMarketClass : null,
      live_weight_g: liveWeight, early_developing: earlyDeveloping,
      proxy_acknowledged: arianProxyAcknowledged, allow_nasem_fallback: true,
      digestibility_preference: draftDigestibilityPreference === "auto" ? null : draftDigestibilityPreference,
      include_research_preview_values: true,
      required_nutrients: [
        ...(["COBB500", "COBB_700", "COBB800", "INDIAN_RIVER"].includes(draftStrain) ? ["AMEn"] : ["ME"]),
        ...(formulationMode === "build" ? ["CRUDE_PROTEIN"] : []), "LYSINE", "MET_CYS", "METHIONINE", "THREONINE", "VALINE", "ISOLEUCINE",
        "ARGININE", "TRYPTOPHAN", "LEUCINE", "CALCIUM_TOTAL", "PHOSPHORUS_AVAILABLE",
        ...(draftStrain === "HUBBARD_EFFICIENCY_PLUS" ? [] : ["SODIUM", "CHLORIDE", "POTASSIUM", "LINOLEIC_ACID"]),
        ...(draftStrain === "ROSS_308_AP" || draftStrain === "ARBOR_ACRES_PLUS" || draftStrain === "COBB800" || draftStrain === "INDIAN_RIVER" ? ["CHOLINE"] : []),
        ...(draftStrain === "INDIAN_RIVER" ? ["MAGNESIUM"] : [])
      ]
    });
    let lastNetworkError: unknown = null;
    for (let attempt = 0; attempt < 3; attempt += 1) {
      try {
        response = await fetch(apiBaseUrl.replace(/\/+$/, "") + "/v1/requirements/resolve", {
          method: "POST",
          headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
          body: requestBody,
          signal: AbortSignal.timeout(60000)
        });
        if ([502, 503, 504].includes(response.status) && attempt < 2) {
          await response.body?.cancel();
          response = null;
          await new Promise((resolve) => window.setTimeout(resolve, (attempt + 1) * 2500));
          continue;
        }
        break;
      } catch (error) {
        lastNetworkError = error;
        if (attempt < 2) await new Promise((resolve) => window.setTimeout(resolve, (attempt + 1) * 2500));
      }
    }
    if (!response) throw lastNetworkError instanceof Error ? lastNetworkError : new Error("Requirement API did not respond.");
    } catch (error) {
      if (currentRequirementContextKey.current !== requestedContextKey) return;
      const message = error instanceof Error ? error.message : "ارتباط با سرور برقرار نشد.";
      setRequirementPreview({
        status: "CONNECTION_ERROR",
        detail: "پس از سه تلاش و انتظار برای بیدارشدن سرویس، پاسخ API دریافت نشد. اتصال شبکه، نشانی API و وضعیت نشست را بررسی و دوباره تلاش کنید.",
        technical_error: message,
        error_code: "REQUIREMENT_PROFILE_SERVER_UNREACHABLE",
        production_eligible: false,
        source_gates_passed: false,
        decisions: []
      });
      setDraftMessage("بارگذاری پروفایل نیازهای تغذیه‌ای ناموفق بود؛ پس از چند لحظه دوباره تلاش کنید.");
      return;
    }
    const body = await response.json().catch(() => ({}));
    if (currentRequirementContextKey.current !== requestedContextKey) return;
    if (!response.ok) {
      const detail = typeof body.detail === "string" ? body.detail : body.detail?.message ?? JSON.stringify(body.detail ?? "منبع تأییدشده برای این دامنه یافت نشد.");
      setRequirementPreview({
        status: "BLOCKED",
        detail,
        error_code: body.detail?.code ?? body.code ?? "REQUIREMENT_RESOLUTION_FAILED",
        production_eligible: false,
        decisions: [],
      });
      return;
    }
    const savedAt = new Date().toISOString();
    setRequirementPreview({ ...body, offline_cached_at: savedAt });
    if (requirementCacheKey) {
      try {
        if (analysisSourceGatePassed(body)) {
          await localDb.settings.put({ key: requirementCacheKey, value: { contextKey: requirementContextKey, preview: body, savedAt } });
        } else {
          await localDb.settings.delete(requirementCacheKey);
        }
      } catch (cacheError) {
        setDraftMessage(cacheError instanceof Error
          ? `پروفایل از سرور دریافت شد، اما ذخیره آفلاین آن انجام نشد: ${cacheError.message}`
          : "پروفایل از سرور دریافت شد، اما ذخیره آفلاین آن انجام نشد.");
      }
    }
  }

  async function handleAnalyzeManualFormula() {
    const parsePercent = (raw: string) => {
      const normalized = raw.replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
        .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
        .replace(/٫/g, ".").replace(/[٬,،\s]/g, "");
      return normalized.trim() ? Number(normalized) : 0;
    };
    const referenceProfileConfig: Record<string, { ingredientId: string; profileCode: string }> = {
      MAIZE_GRAIN: { ingredientId: "MAIZE_GRAIN", profileCode: "MAIZE_GRAIN_GLOBAL" },
      SOYBEAN_MEAL_46: { ingredientId: "SOYBEAN_MEAL_46", profileCode: "SBM_46_GLOBAL" },
      SOYBEAN_OIL: { ingredientId: "SOYBEAN_OIL", profileCode: "SOYBEAN_OIL_FEEDTABLES" },
      PALM_OIL: { ingredientId: "PALM_OIL", profileCode: "PALM_OIL_FEEDTABLES" },
      DICALCIUM_PHOSPHATE: { ingredientId: "DICALCIUM_PHOSPHATE", profileCode: "NASEM2026_TABLE6_1_AS_FED" },
      SALT: { ingredientId: "SODIUM_CHLORIDE", profileCode: "NASEM2026_TABLE6_1_AS_FED" },
      SODIUM_CHLORIDE: { ingredientId: "SODIUM_CHLORIDE", profileCode: "NASEM2026_TABLE6_1_AS_FED" }
    };
    const referenceNutrientAliases: Record<string, string[]> = {
      AMEn: ["AMEN_BROILER", "AMEn", "AMEN"],
      AMEN: ["AMEN_BROILER", "AMEn", "AMEN"],
      PHOSPHORUS_AVAILABLE: ["AVAILABLE_P_BROILER", "PHOSPHORUS_AVAILABLE"]
    };
    const percentages = rationCompositionRows.map((row) => ({
      lot: {
        id: row.ingredientId,
        ingredientId: row.ingredientId,
        ingredientName: ingredientCatalog.find((item) => item.ingredient_id === row.ingredientId)?.canonical_name
          ?? row.ingredientNameSnapshot ?? row.ingredientId,
      },
      value: parsePercent(row.percent),
    }));
    const activePercentages = percentages.filter(({ value }) => isPositiveInclusion(value));
    const activeLots = activePercentages.map(({ lot }) => lot);
    const blockers: string[] = [];
    if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      blockers.push("اتصال آنلاین، نشست معتبر و فضای کاری انتخاب‌شده لازم است.");
    }
    if (!requirementPreview) {
      blockers.push("ابتدا «بررسی منبع نیازمندی‌ها» را اجرا کنید.");
    } else {
      if (!analysisSourceGatesPassed) {
        blockers.push(...requirementAnalysisGateBlockers);
      }
      if (!sourceSnapshotFresh) {
        blockers.push("نسخه منبع تازه نیست؛ snapshot منبع را دوباره بررسی کنید.");
      }
      if (!(requirementPreview.decisions?.length > 0)) {
        blockers.push("هیچ مجموعه نیازمندی قابل استفاده‌ای برای این سناریو resolve نشده است.");
      }
    }
    if (draftStrain === "ARIAN" || draftStrain === "ARIAN_BROILER") {
      blockers.push("پروفایل آرین در این مسیر هنوز به resolver عملیاتی متصل نیست؛ پروفایل Ross به‌جای آرین استفاده نمی‌شود.");
    }
    if (activeLots.length === 0) {
      blockers.push("ابتدا حداقل یک ماده را به ترکیب جیره اضافه و درصد آن را وارد کنید.");
    }
    if (activeLots.length !== new Set(activeLots.map((lot) => lot.ingredientId)).size) {
      blockers.push("هر ماده باید فقط یک‌بار در ترکیب جیره وجود داشته باشد.");
    }
    if (draftStrain === "INDIAN_RIVER") {
      if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
        setManualAnalysisMessage("برای تحلیل مرجع Indian River، اتصال آنلاین و فضای کاری واردشده لازم است.");
        return;
      }
      if (activeLots.length === 0 || activeLots.length !== new Set(activeLots.map((lot) => lot.ingredientId)).size) {
        setManualAnalysisMessage("حداقل یک ماده یکتا با درصد ورود معتبر وارد کنید.");
        return;
      }
      if (percentages.some(({ value }) => !Number.isFinite(value) || value < 0 || value > 100)
        || Math.abs(percentages.reduce((sum, item) => sum + item.value, 0) - 100) > 0.000001) {
        setManualAnalysisMessage("جمع درصد مواد باید دقیقاً ۱۰۰٪ باشد؛ فرمول به‌صورت خودکار نرمال نمی‌شود.");
        return;
      }
      const marketWeightG = Number(draftMarketWeight);
      const ageDay = Number(draftAge);
      if (!Number.isFinite(marketWeightG) || marketWeightG <= 0 || !Number.isInteger(ageDay) || ageDay < 0 || ageDay > 70) {
        setManualAnalysisMessage("برای Indian River، سن معتبر و وزن هدف بازار بر حسب گرم الزامی است.");
        return;
      }
      if (Math.abs(marketWeightG - 2000) < 1e-8 && !indianRiverProfileCode) {
        setManualAnalysisMessage("وزن هدف دقیقاً ۲۰۰۰ گرم مرز دو کلاس منبع Indian River است؛ کلاس وزن مرجع را در فرم مشخصات گله انتخاب کنید.");
        return;
      }

      const irNutrientInputs: Array<{
        id: string; key: string; unit: string; digestibility: string; energy?: string;
      }> = [
        { id: "AMEn", key: "amen_kcal_kg", unit: "kcal/kg", digestibility: "not_applicable", energy: "AMEn" },
        { id: "LYSINE", key: "sid_lysine_pct", unit: "%", digestibility: "SID" },
        { id: "MET_CYS", key: "sid_met_cys_pct", unit: "%", digestibility: "SID" },
        { id: "METHIONINE", key: "sid_methionine_pct", unit: "%", digestibility: "SID" },
        { id: "THREONINE", key: "sid_threonine_pct", unit: "%", digestibility: "SID" },
        { id: "VALINE", key: "sid_valine_pct", unit: "%", digestibility: "SID" },
        { id: "ISOLEUCINE", key: "sid_isoleucine_pct", unit: "%", digestibility: "SID" },
        { id: "ARGININE", key: "sid_arginine_pct", unit: "%", digestibility: "SID" },
        { id: "TRYPTOPHAN", key: "sid_tryptophan_pct", unit: "%", digestibility: "SID" },
        { id: "LEUCINE", key: "sid_leucine_pct", unit: "%", digestibility: "SID" },
        { id: "CRUDE_PROTEIN", key: "crude_protein_pct", unit: "%", digestibility: "not_applicable" },
        { id: "CALCIUM_TOTAL", key: "calcium_pct", unit: "%", digestibility: "total" },
        { id: "AVAILABLE_P_BROILER", key: "available_phosphorus_pct", unit: "%", digestibility: "available_classical" },
        { id: "MAGNESIUM", key: "magnesium_pct", unit: "%", digestibility: "total" },
        { id: "SODIUM", key: "sodium_pct", unit: "%", digestibility: "total" },
        { id: "CHLORIDE", key: "chloride_pct", unit: "%", digestibility: "total" },
        { id: "POTASSIUM", key: "potassium_pct", unit: "%", digestibility: "total" },
      ];
      const irIngredients = activePercentages.map(({ lot }) => {
        const record = tenantIngredientRecords.find((item) => item.code === lot.ingredientId);
        const profile = record?.nutrient_profile ?? {};
        const nutrients: Record<string, any> = {};
        for (const config of irNutrientInputs) {
          const entry = profile[config.key] ?? profile[config.id];
          if (!entry || typeof entry !== "object" || entry.basis !== "as_fed") continue;
          const value = Number(entry.value);
          if (!Number.isFinite(value) || value < 0) continue;
          if (config.digestibility === "available_classical" && entry.digestibility_system !== "available_classical") continue;
          if (entry.digestibility_system && entry.digestibility_system !== config.digestibility) continue;
          if (config.energy && entry.energy_system && entry.energy_system !== config.energy) continue;
          nutrients[config.id] = {
            value,
            unit: String(entry.unit ?? config.unit),
            basis: "as_fed",
            digestibility_system: config.digestibility,
            energy_system: config.energy ?? null,
            provenance: {
              source_id: "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
              source_version: `user-entered-v${record?.record_version ?? 1}`,
              source_hash: "0".repeat(64),
              locator: `tenant_ingredients/${lot.ingredientId}/nutrient_profile/${config.key}`,
              evidence_class: "user_entered",
            },
          };
        }
        return {
          ingredient_id: lot.ingredientId,
          canonical_name: lot.ingredientName,
          nutrients,
        };
      });
      setManualAnalysisLoading(true);
      setManualAnalysisMessage("");
      setManualAnalysisResult(null);
      try {
        const response = await fetch(apiBaseUrl + "/v1/rations/analyze/indian-river-reference", {
          method: "POST",
          headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
          body: JSON.stringify({
            age_day: ageDay,
            target_market_weight_kg: marketWeightG / 1000,
            profile_kind: indianRiverProfileKind,
            ...(indianRiverProfileCode ? { profile_code: indianRiverProfileCode } : {}),
            inclusions: Object.fromEntries(activePercentages.map(({ lot, value }) => [lot.ingredientId, value / 100])),
            ingredients: irIngredients,
          }),
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) {
          setManualAnalysisMessage(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? "تحلیل مرجع Indian River ناموفق بود."));
          return;
        }
        if (body.status !== "ANALYSIS_ONLY_NO_FORMULA_CHANGE" || body.result_class !== "analysis"
          || body.production_eligible !== false || body.solver_eligible !== false) {
          setManualAnalysisMessage("پاسخ موتور با قرارداد تحلیل مرجع Indian River سازگار نیست؛ نتیجه پذیرفته نشد.");
          return;
        }
        setManualAnalysisResult(body);
        setManualAnalysisMessage("فرمول با مرجع بومی Indian River نسخه ۲۰۲۲ مقایسه شد؛ داده‌های مواد اولیه تأیید مستقل نشده‌اند و این گزارش مجوز ساخت یا تولید نیست. هیچ تغییری در فرمول اعمال نشد.");
      } catch (error) {
        setManualAnalysisMessage(error instanceof Error ? error.message : "ارتباط با موتور تحلیل مرجع Indian River ناموفق بود.");
      } finally {
        setManualAnalysisLoading(false);
      }
      return;
    }

    // Missing nutrient profiles are reported by the API as an explicit partial result; they no longer prevent the exact formula from being submitted.
    if (blockers.length) {
      setManualAnalysisMessage("تحلیل هنوز قابل اجرا نیست: " + blockers.join("؛ "));
      return;
    }
    if (draftStrain === "ARIAN") {
      setManualAnalysisMessage("تحلیل آرین با Proxy روس ۳۰۸ در این مسیر فعال نیست؛ تا ثبت پروفایل معتبر اختصاصی آرین، نتیجه‌ای به‌جای استاندارد رسمی ارائه نمی‌شود.");
      return;
    }
    const decisions = (requirementPreview?.decisions ?? []) as Array<Record<string, any>>;
    if (!decisions.length || !activePercentages.length) {
      setManualAnalysisMessage("ابتدا منبع نیازمندی‌ها را بررسی و حداقل یک ماده با درصد ورود بیشتر از صفر وارد کنید.");
      return;
    }
    if (percentages.some(({ value }) => !Number.isFinite(value) || value < 0 || value > 100)) {
      setManualAnalysisMessage("درصد ورود تمام مواد باید عددی معتبر بین صفر تا ۱۰۰ باشد.");
      return;
    }
    const percentageTotal = percentages.reduce((sum, item) => sum + item.value, 0);
    if (Math.abs(percentageTotal - 100) > 0.000001) {
      setManualAnalysisMessage(`جمع درصدهای واردشده باید دقیقاً ۱۰۰٪ باشد؛ مجموع فعلی ${percentageTotal.toLocaleString("fa-IR", { maximumFractionDigits: 6 })}٪ است. برنامه فرمول را خودکار نرمال نمی‌کند.`);
      return;
    }
    const firstDecision = decisions[0];
    const profileVersionMatch = profileSources.map((row) => {
      const strain = Array.isArray(row.strain_profile_versions) ? row.strain_profile_versions[0] : row.strain_profile_versions;
      const version = Array.isArray(row.source_versions) ? row.source_versions[0] : row.source_versions;
      const source = Array.isArray(version?.source_documents) ? version.source_documents[0] : version?.source_documents;
      return { strain, version, source, row };
    }).find(({ strain, version, source, row }) => {
      const scopedStrains = Array.isArray(row?.scope?.strain_profile_ids)
        ? row.scope.strain_profile_ids
        : [strain?.strain_profile_id];
      return scopedStrains.includes(draftStrain)
        && source?.source_id === firstDecision.source_id
        && version?.version_label === firstDecision.source_version;
    });
    if (!profileVersionMatch?.strain?.version_label || !profileVersionMatch.version?.sha256 || !profileVersionMatch.source?.source_id) {
      setManualAnalysisMessage("نسخه و منبع پروفایل سویه با منبع انتخاب‌شده تطبیق ندارد؛ تحلیل متوقف شد.");
      return;
    }
    const profileProvenance = {
      source_id: profileVersionMatch.source.source_id,
      source_version: profileVersionMatch.version.version_label,
      source_hash: profileVersionMatch.version.sha256,
      locator: profileVersionMatch.version.locator ?? firstDecision.source_locator,
      evidence_class: firstDecision.evidence_class,
    };
    const sourceProvenance = (decision: Record<string, any>) => ({
      source_id: decision.source_id,
      source_version: decision.source_version,
      source_hash: decision.source_hash,
      locator: decision.source_locator,
      evidence_class: decision.evidence_class,
    });
    const requirements = decisions.map((decision) => ({
      nutrient_id: decision.nutrient_id,
      unit: decision.unit,
      basis: decision.basis,
      digestibility_system: decision.digestibility_system,
      energy_system: decision.energy_system ?? null,
      lower: decision.lower_value ?? decision.target_value ?? null,
      upper: decision.upper_value ?? decision.target_value ?? null,
      ratio_energy_nutrient_id: decision.ratio_energy_nutrient_id ?? null,
      ratio_numerator_unit: decision.ratio_numerator_unit ?? null,
      ratio_denominator_unit: decision.ratio_denominator_unit ?? null,
      provenance: sourceProvenance(decision),
    }));
    if (requirements.some((item) => item.lower === null && item.upper === null)) {
      setManualAnalysisMessage("حداقل یا حداکثر معتبر برای یک یا چند نیازمندی موجود نیست؛ تحلیل استاندارد متوقف شد.");
      return;
    }
    const digestibilityPreference = draftDigestibilityPreference === "auto"
      ? (["ROSS_308", "ROSS_308_AP", "ROSS_708", "ROSS_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "COBB_700"].includes(draftStrain) ? "SID"
        : ["COBB500", "HUBBARD_EFFICIENCY_PLUS"].includes(draftStrain) ? "digestible" : null)
      : draftDigestibilityPreference;
    const liveWeight = draftLiveWeight.trim() ? Number(draftLiveWeight) : null;
    const payload = {
      strain_profile_id: draftStrain === "COBB800" ? "COBB_800" : draftStrain,
      profile_version: profileVersionMatch.strain.version_label,
      profile_provenance: profileProvenance,
      phase_code: draftPhase.toUpperCase(),
      age_day: Number(draftAge),
      sex_basis: draftSex,
      live_weight_g: liveWeight,
      target_market_weight_g: Number(draftMarketWeight),
      market_class: draftStrain === "COBB500" ? draftMarketClass : null,
      early_developing: earlyDeveloping,
      digestibility_preference: digestibilityPreference,
      requirement_policy: "auto",
      currency: "IRR",
      inclusions: Object.fromEntries(activePercentages.map(({ lot, value }) => [lot.ingredientId, value / 100])),
      ingredients: activePercentages.map(({ lot }) => {
        const record = tenantIngredientRecords.find((item) => item.code === lot.ingredientId);
        const profile = record?.nutrient_profile ?? {};
        const hasUserProfile = Object.values(profile).some((entry: any) =>
          entry && typeof entry === "object" && Number.isFinite(Number(entry.value)) && entry.basis === "as_fed"
        );
        const referenceConfig = referenceProfileConfig[lot.ingredientId];
        const referenceProfile = !hasUserProfile && referenceConfig
          ? (referenceLibrary?.profiles ?? []).find((item: Record<string, any>) =>
              item.ingredient_id === referenceConfig.ingredientId && item.profile_code === referenceConfig.profileCode
              && item.basis === "as_fed" && ["partial", "approved"].includes(String(item.profile_status))
            )
          : null;
        const nutrientFieldById: Record<string, {
          key: string; factor?: number; byDigestibility?: Record<string, string>;
        }> = {
          CP: { key: "crude_protein_pct", factor: 10 }, CRUDE_PROTEIN: { key: "crude_protein_pct", factor: 10 },
          EE: { key: "ether_extract_pct", factor: 10 }, ETHER_EXTRACT: { key: "ether_extract_pct", factor: 10 },
          CF: { key: "crude_fibre_pct", factor: 10 }, CRUDE_FIBRE: { key: "crude_fibre_pct", factor: 10 },
          ASH: { key: "ash_pct", factor: 10 }, CALCIUM: { key: "calcium_pct", factor: 10 },
          CALCIUM_TOTAL: { key: "calcium_pct", factor: 10 },
          PHOSPHORUS_TOTAL: { key: "phosphorus_total_pct", factor: 10 },
          PHOSPHORUS_AVAILABLE: { key: "available_phosphorus_pct", factor: 10 },
          SODIUM: { key: "sodium_pct", factor: 10 }, CHLORIDE: { key: "chloride_pct", factor: 10 },
          POTASSIUM: { key: "potassium_pct", factor: 10 }, MAGNESIUM: { key: "magnesium_pct", factor: 10 },
          CHOLINE: { key: "choline_mg_kg" }, LINOLEIC_ACID: { key: "linoleic_acid_pct", factor: 10 },
          AME: { key: "ame_kcal_kg" }, AMEn: { key: "amen_kcal_kg" }, AMEN: { key: "amen_kcal_kg" },
          AMEN_BROILER: { key: "amen_kcal_kg" }, ME: { key: "me_kcal_kg" },
          AA_LYS_TOTAL: { key: "total_lysine_pct", factor: 10 }, AA_MET_TOTAL: { key: "total_methionine_pct", factor: 10 },
          AA_CYS_TOTAL: { key: "total_cystine_pct", factor: 10 },
          AA_MET_CYS_TOTAL: { key: "total_met_cys_pct", factor: 10 },
          AA_THR_TOTAL: { key: "total_threonine_pct", factor: 10 },
          AA_VAL_TOTAL: { key: "total_valine_pct", factor: 10 },
          AA_ILE_TOTAL: { key: "total_isoleucine_pct", factor: 10 },
          AA_ARG_TOTAL: { key: "total_arginine_pct", factor: 10 },
          AA_TRP_TOTAL: { key: "total_tryptophan_pct", factor: 10 },
          AA_LEU_TOTAL: { key: "total_leucine_pct", factor: 10 },
          LYSINE: { key: "total_lysine_pct", factor: 10, byDigestibility: { total: "total_lysine_pct", digestible: "digestible_lysine_pct", SID: "sid_lysine_pct" } },
          METHIONINE: { key: "total_methionine_pct", factor: 10, byDigestibility: { total: "total_methionine_pct", digestible: "digestible_methionine_pct", SID: "sid_methionine_pct" } },
          MET_CYS: { key: "total_met_cys_pct", factor: 10, byDigestibility: { total: "total_met_cys_pct", digestible: "digestible_met_cys_pct", SID: "sid_met_cys_pct" } },
          THREONINE: { key: "total_threonine_pct", factor: 10, byDigestibility: { total: "total_threonine_pct", digestible: "digestible_threonine_pct", SID: "sid_threonine_pct" } },
          VALINE: { key: "total_valine_pct", factor: 10, byDigestibility: { total: "total_valine_pct", digestible: "digestible_valine_pct", SID: "sid_valine_pct" } },
          ISOLEUCINE: { key: "total_isoleucine_pct", factor: 10, byDigestibility: { total: "total_isoleucine_pct", digestible: "digestible_isoleucine_pct", SID: "sid_isoleucine_pct" } },
          ARGININE: { key: "total_arginine_pct", factor: 10, byDigestibility: { total: "total_arginine_pct", digestible: "digestible_arginine_pct", SID: "sid_arginine_pct" } },
          TRYPTOPHAN: { key: "total_tryptophan_pct", factor: 10, byDigestibility: { total: "total_tryptophan_pct", digestible: "digestible_tryptophan_pct", SID: "sid_tryptophan_pct" } },
          LEUCINE: { key: "total_leucine_pct", factor: 10, byDigestibility: { total: "total_leucine_pct", digestible: "digestible_leucine_pct", SID: "sid_leucine_pct" } },
        };
        const nutrients: Record<string, any> = {};
        for (const decision of decisions) {
          const mapping = nutrientFieldById[String(decision.nutrient_id)];
          if (!mapping) continue;
          const digestibilitySystem = String(decision.digestibility_system ?? "not_applicable");
          const profileKey = mapping.byDigestibility?.[digestibilitySystem] ?? mapping.key;
          const entry = hasUserProfile ? profile[profileKey] : null;
          if (entry && typeof entry === "object") {
            if (entry.digestibility_system && entry.digestibility_system !== digestibilitySystem) continue;
            const rawValue = Number(entry.value);
            if (!Number.isFinite(rawValue) || entry.basis !== "as_fed") continue;
            const unit = String(entry.unit ?? "");
            const factor = mapping.factor ?? 1;
            const expectedUnit = decision.unit;
            const value = factor === 10 && expectedUnit === "g/kg" ? rawValue * 10
              : factor === 1 && expectedUnit === unit ? rawValue : Number.NaN;
            if (!Number.isFinite(value)) continue;
            nutrients[String(decision.nutrient_id)] = {
              value, unit: expectedUnit, basis: "as_fed",
              digestibility_system: decision.digestibility_system ?? "not_applicable",
              energy_system: decision.energy_system ?? null,
              provenance: {
                source_id: "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
                source_version: `user-entered-v${record?.record_version ?? 1}`,
                source_hash: "0000000000000000000000000000000000000000000000000000000000000000",
                locator: `tenant_ingredients/${lot.ingredientId}/nutrient_profile/${decision.nutrient_id}`,
                evidence_class: "user_entered",
              },
            };
            continue;
          }
          if (!referenceProfile) continue;
          const aliases = referenceNutrientAliases[String(decision.nutrient_id)] ?? [String(decision.nutrient_id)];
          const referenceValue = (referenceProfile.values ?? []).find((item: Record<string, any>) =>
            aliases.includes(String(item.nutrient_id)) && item.basis === "as_fed"
          );
          if (!referenceValue) continue;
          const source = referenceProfile.source_versions?.source_documents ?? {};
          const sourceVersion = referenceProfile.source_versions ?? {};
          const rawValue = Number(referenceValue.mean_value);
          const sourceUnit = String(referenceValue.unit ?? "");
          const expectedUnit = String(decision.unit);
          const value = sourceUnit === "%" && expectedUnit === "g/kg" ? rawValue * 10
            : sourceUnit === expectedUnit ? rawValue : Number.NaN;
          if (!Number.isFinite(rawValue) || !Number.isFinite(value) || !source.source_id || !sourceVersion.sha256) continue;
          nutrients[String(decision.nutrient_id)] = {
            value, unit: expectedUnit, basis: "as_fed",
            digestibility_system: decision.digestibility_system ?? "not_applicable",
            energy_system: decision.energy_system ?? null,
            provenance: {
              source_id: source.source_id,
              source_version: sourceVersion.version_label,
              source_hash: sourceVersion.sha256,
              locator: `ingredient_reference_values/${referenceValue.reference_value_id}`,
              evidence_class: "literature_prior",
              license_status: source.license_status ?? "unknown",
            },
          };
        }
        const usedReferenceProfile = Boolean(referenceProfile && Object.values(nutrients).some((item: any) => item.provenance?.evidence_class === "literature_prior"));
        const referenceSource = referenceProfile?.source_versions?.source_documents ?? {};
        const referenceVersion = referenceProfile?.source_versions ?? {};
        const ingredientProvenance = usedReferenceProfile ? {
          source_id: referenceSource.source_id,
          source_version: referenceVersion.version_label,
          source_hash: referenceVersion.sha256,
          locator: `ingredient_reference_profiles/${referenceProfile.profile_id}`,
          evidence_class: "literature_prior",
          license_status: referenceSource.license_status ?? "unknown",
        } : Object.keys(nutrients).length ? {
          source_id: "USER_ENTERED_TENANT_INGREDIENT_PROFILE",
          source_version: `user-entered-v${record?.record_version ?? 1}`,
          source_hash: "0000000000000000000000000000000000000000000000000000000000000000",
          locator: `tenant_ingredients/${lot.ingredientId}/nutrient_profile`,
          evidence_class: "user_entered",
        } : undefined;
        return {
          ingredient_id: lot.ingredientId,
          canonical_name: lot.ingredientName,
          nutrients,
          min_inclusion: 0,
          max_inclusion: 1,
          provenance: ingredientProvenance,
        };
      }),
      requirements,
    };
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      setManualAnalysisMessage("اتصال آنلاین، نشست معتبر و فضای کاری انتخاب‌شده لازم است.");
      return;
    }
    setManualAnalysisLoading(true);
    setManualAnalysisMessage("");
    setManualAnalysisResult(null);
    try {
      const response = await fetch(apiBaseUrl + "/v1/rations/analyze/v1.6.3", {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify(payload),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        setManualAnalysisMessage(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? "تحلیل جیره با گیت‌های علمی متوقف شد."));
        return;
      }
      if (body.status !== "ANALYSIS_ONLY_NO_FORMULA_CHANGE" || body.result_class !== "analysis") {
        setManualAnalysisMessage("پاسخ موتور با قرارداد تحلیل فرمول ثابت سازگار نیست؛ نتیجه پذیرفته نشد.");
        return;
      }
      setManualAnalysisResult(body);
      const workbenchRequest = Object.fromEntries(Object.entries(payload).filter(([key]) => key !== "inclusions"));
      setLastFormulationRequest({
        ...workbenchRequest,
        currency: selectedCurrencies[0],
        decimals: Number(draftDecimals),
      });
      setManualAnalysisMessage(body.persistence?.persisted
        ? "تحلیل با حفظ دقیق درصدهای ورودی انجام و در سوابق ثبت شد؛ هیچ تغییری در فرمول اعمال نشده است."
        : "تحلیل دریافت شد اما ثبت پایدار آن تأیید نشد؛ نتیجه فقط برای بررسی است.");
    } catch (error) {
      setManualAnalysisMessage(error instanceof Error ? error.message : "ارتباط با موتور تحلیل ناموفق بود.");
    } finally {
      setManualAnalysisLoading(false);
    }
  }

  async function saveRationCompositionToWorkspace() {
    if (!workspace?.tenantId || !supabase || !online) {
      setRationCompositionCloudMessage("برای ذخیره بین دستگاه‌ها، اتصال آنلاین و فضای کاری واردشده لازم است.");
      return;
    }
    const batchSize = Number(manualBatchSizeKg);
    if (!Number.isFinite(batchSize) || batchSize <= 0) {
      setRationCompositionCloudMessage("وزن کل بچ باید عددی بزرگ‌تر از صفر باشد.");
      return;
    }
    setRationCompositionCloudMessage("در حال ذخیره در فضای کاری...");
    const { error } = await supabase.from("tenant_ration_compositions").upsert({
      tenant_id: workspace.tenantId, composition_key: "working",
      composition_name: "ترکیب فعلی", batch_size_kg: batchSize, rows: rationCompositionRows
    }, { onConflict: "tenant_id,composition_key" });
    setRationCompositionCloudMessage(error
      ? "ذخیره ابری انجام نشد: " + error.message
      : "ترکیب جیره در فضای کاری ذخیره شد و پس از ورود به همین فضا در دستگاه‌های دیگر قابل بازیابی است.");
  }

  async function persistCandidateCustomIngredient(item: RationCatalogIngredient) {
    const existing = tenantIngredientRecords.find((record) => record.code === item.ingredient_id);
    const record: ManagedTenantIngredient = existing ?? {
      id: item.ingredient_id,
      code: item.ingredient_id,
      name: item.canonical_name,
      category: item.ingredient_group,
      grade: item.grade ?? null,
      manufacturer: item.manufacturer ?? null,
      sku: item.sku ?? null,
      aliases: item.aliases ?? [],
      nutrient_profile: {},
      scientific_status: "nutrient_profile_missing",
      archived_at: null,
      record_version: 0,
      cloud: false,
    };
    const nutrientProfile = { ...(record.nutrient_profile ?? {}), ...(item.nutrient_profile ?? {}) };
    const hasNumericProfile = Object.values(nutrientProfile).some((entry: any) =>
      entry && typeof entry === "object" && entry.value !== null && entry.value !== undefined && entry.value !== "" && Number.isFinite(Number(entry.value))
    );
    await updateManagedTenantIngredient(record, {
      canonical_name: item.canonical_name,
      grade: item.grade ?? record.grade ?? null,
      manufacturer: item.manufacturer ?? record.manufacturer ?? null,
      sku: item.sku ?? record.sku ?? null,
      aliases: [...new Set([...(record.aliases ?? []), ...(item.aliases ?? [])])],
      nutrient_profile: nutrientProfile,
      scientific_status: hasNumericProfile ? "awaiting_review" : "nutrient_profile_missing",
    }, "updated");
  }

  async function updateManagedTenantIngredient(
    record: ManagedTenantIngredient,
    changes: Record<string, any>,
    changeKind: "updated" | "archived" | "restored" = "updated"
  ) {
    const tenantId = workspace?.tenantId ?? "local-only";
    let updated: ManagedTenantIngredient = { ...record, ...changes };
    if (record.cloud) {
      if (!workspace?.tenantId || !supabase || !online || !record.serverId) {
        throw new Error("برای ویرایش ماده ابری، اتصال آنلاین و دسترسی فضای کاری لازم است.");
      }
      const { data, error } = await supabase.from("tenant_ingredients")
        .update({
          canonical_name: changes.canonical_name ?? record.name,
          grade: changes.grade !== undefined ? changes.grade : record.grade ?? null,
          manufacturer: changes.manufacturer !== undefined ? changes.manufacturer : record.manufacturer ?? null,
          sku: changes.sku !== undefined ? changes.sku : record.sku ?? null,
          aliases: changes.aliases ?? record.aliases,
          nutrient_profile: changes.nutrient_profile ?? record.nutrient_profile,
          scientific_status: changes.scientific_status ?? record.scientific_status,
          archived_at: changes.archived_at !== undefined ? changes.archived_at : record.archived_at ?? null
        })
        .eq("tenant_id", workspace.tenantId)
        .eq("tenant_ingredient_id", record.serverId)
        .select("tenant_ingredient_id,ingredient_code,canonical_name,ingredient_group,grade,manufacturer,sku,aliases,nutrient_profile,scientific_status,archived_at,record_version,created_at,updated_at")
        .maybeSingle();
      if (error) throw new Error(error.message);
      if (!data) throw new Error("ماده به‌روزرسانی نشد؛ دسترسی و عضویت فضای کاری را بررسی کنید.");
      updated = {
        id: String(data.ingredient_code), serverId: String(data.tenant_ingredient_id),
        code: String(data.ingredient_code), name: String(data.canonical_name), category: String(data.ingredient_group),
        grade: data.grade ?? null, manufacturer: data.manufacturer ?? null, sku: data.sku ?? null,
        aliases: Array.isArray(data.aliases) ? data.aliases : [],
        nutrient_profile: data.nutrient_profile ?? {}, scientific_status: String(data.scientific_status),
        archived_at: data.archived_at ?? null, record_version: Number(data.record_version ?? 1),
        created_at: data.created_at ?? null, updated_at: data.updated_at ?? null, cloud: true
      };
    } else {
      updated = {
        ...record, name: changes.canonical_name ?? record.name,
        grade: changes.grade !== undefined ? changes.grade : record.grade ?? null,
        manufacturer: changes.manufacturer !== undefined ? changes.manufacturer : record.manufacturer ?? null,
        sku: changes.sku !== undefined ? changes.sku : record.sku ?? null,
        aliases: changes.aliases ?? record.aliases,
        nutrient_profile: changes.nutrient_profile ?? record.nutrient_profile,
        scientific_status: changes.scientific_status ?? record.scientific_status,
        archived_at: changes.archived_at !== undefined ? changes.archived_at : record.archived_at ?? null,
        record_version: (record.record_version ?? 1) + 1,
        updated_at: new Date().toISOString()
      };
      const historyKey = `tenantIngredientHistory:${tenantId}:${record.code}`;
      const savedHistory = await localDb.settings.get(historyKey);
      const history = Array.isArray(savedHistory?.value) ? savedHistory.value as TenantIngredientRevision[] : [];
      history.unshift({
        revision_id: crypto.randomUUID(), record_version: updated.record_version ?? 1, change_kind: changeKind,
        snapshot: {
          canonical_name: updated.name, ingredient_group: updated.category, grade: updated.grade,
          manufacturer: updated.manufacturer, sku: updated.sku, aliases: updated.aliases,
          nutrient_profile: updated.nutrient_profile, scientific_status: updated.scientific_status,
          archived_at: updated.archived_at
        },
        changed_at: updated.updated_at ?? new Date().toISOString()
      });
      await localDb.settings.put({ key: historyKey, value: history });
    }
    await localDb.ingredients.put({
      id: updated.code, tenantId, name: updated.name, category: updated.category,
      grade: updated.grade ?? null, manufacturer: updated.manufacturer ?? null, sku: updated.sku ?? null,
      aliases: updated.aliases ?? [], nutrientProfile: updated.nutrient_profile ?? {},
      archivedAt: updated.archived_at ?? null, recordVersion: updated.record_version ?? 1,
      scientificStatus: updated.scientific_status, serverId: updated.serverId ?? null, cloud: updated.cloud,
      updatedAt: updated.updated_at ?? new Date().toISOString()
    });
    if (!updated.cloud && workspace?.tenantId && supabase && online) {
      try {
        updated = await syncLocalTenantIngredient(updated);
      } catch (error) {
        setSyncMessage(error instanceof Error
          ? `پروفایل محلی ذخیره شد، اما همگام‌سازی ابری انجام نشد: ${error.message}`
          : "پروفایل محلی ذخیره شد، اما همگام‌سازی ابری انجام نشد.");
      }
    }
    setTenantIngredientRecords((current) => [
      ...current.filter((item) => item.code !== updated.code), updated
    ]);
    setIngredientCatalog((current) => {
      const without = current.filter((item) => item.ingredient_id !== updated.code);
      return [...without, {
        ingredient_id: updated.code, canonical_name: updated.name, ingredient_group: updated.category,
        grade: updated.grade ?? undefined, manufacturer: updated.manufacturer ?? undefined, sku: updated.sku ?? undefined,
        aliases: updated.aliases, nutrient_profile: updated.nutrient_profile,
        data_status: updated.archived_at ? "ماده بایگانی‌شده؛ فقط برای سوابق جیره"
          : updated.scientific_status === "nutrient_profile_missing" ? "ماده شخصی؛ آنالیز تغذیه‌ای ثبت نشده"
          : updated.scientific_status === "awaiting_review" ? "آنالیز کاربر؛ در انتظار بررسی علمی" : updated.scientific_status,
        custom: true, archived: Boolean(updated.archived_at)
      }];
    });
  }

  async function loadTenantIngredientHistory(record: ManagedTenantIngredient): Promise<TenantIngredientRevision[]> {
    if (record.cloud) {
      if (!workspace?.tenantId || !supabase || !record.serverId) return [];
      const { data, error } = await supabase.from("tenant_ingredient_revisions")
        .select("revision_id,record_version,change_kind,snapshot,changed_at")
        .eq("tenant_id", workspace.tenantId)
        .eq("tenant_ingredient_id", record.serverId)
        .order("record_version", { ascending: false });
      if (error) throw new Error(error.message);
      return (data ?? []) as TenantIngredientRevision[];
    }
    const key = `tenantIngredientHistory:${workspace?.tenantId ?? "local-only"}:${record.code}`;
    const saved = await localDb.settings.get(key);
    return Array.isArray(saved?.value) ? saved.value as TenantIngredientRevision[] : [];
  }

  async function archiveTenantIngredient(record: ManagedTenantIngredient) {
    await updateManagedTenantIngredient(record, { archived_at: new Date().toISOString() }, "archived");
  }

  async function restoreTenantIngredient(record: ManagedTenantIngredient) {
    await updateManagedTenantIngredient(record, { archived_at: null }, "restored");
  }

  async function syncLocalTenantIngredient(record: ManagedTenantIngredient) {
    if (!workspace?.tenantId || !supabase || !online) {
      throw new Error("برای ذخیره در فضای کاری، ورود به حساب و اتصال آنلاین لازم است.");
    }
    const selectFields = "tenant_ingredient_id,ingredient_code,canonical_name,ingredient_group,grade,manufacturer,sku,aliases,nutrient_profile,scientific_status,archived_at,record_version,created_at,updated_at";
    const { data: existing, error: lookupError } = await supabase.from("tenant_ingredients")
      .select(selectFields).eq("tenant_id", workspace.tenantId)
      .eq("ingredient_code", record.code).maybeSingle();
    if (lookupError) throw new Error(lookupError.message);
    let data: Record<string, any> | null = existing as Record<string, any> | null;
    if (!data) {
      const { data: inserted, error } = await supabase.from("tenant_ingredients").insert({
        tenant_id: workspace.tenantId, ingredient_code: record.code,
        canonical_name: record.name, ingredient_group: record.category,
        grade: record.grade ?? null, manufacturer: record.manufacturer ?? null,
        sku: record.sku ?? null, aliases: record.aliases ?? [],
        nutrient_profile: record.nutrient_profile ?? {},
        scientific_status: record.scientific_status,
        archived_at: record.archived_at ?? null
      }).select(selectFields).single();
      if (error) throw new Error(error.message);
      data = inserted as Record<string, any>;
    }
    const synced: ManagedTenantIngredient = {
      id: String(data.ingredient_code), serverId: String(data.tenant_ingredient_id),
      code: String(data.ingredient_code), name: String(data.canonical_name), category: String(data.ingredient_group),
      grade: data.grade ?? null, manufacturer: data.manufacturer ?? null, sku: data.sku ?? null,
      aliases: Array.isArray(data.aliases) ? data.aliases : [],
      nutrient_profile: data.nutrient_profile ?? {}, scientific_status: String(data.scientific_status),
      archived_at: data.archived_at ?? null, record_version: Number(data.record_version ?? 1),
      created_at: data.created_at ?? null, updated_at: data.updated_at ?? null, cloud: true
    };
    await localDb.ingredients.put({
      id: synced.code, tenantId: workspace.tenantId, name: synced.name, category: synced.category,
      grade: synced.grade ?? null, manufacturer: synced.manufacturer ?? null, sku: synced.sku ?? null,
      aliases: synced.aliases, nutrientProfile: synced.nutrient_profile,
      archivedAt: synced.archived_at ?? null, recordVersion: synced.record_version ?? 1,
      scientificStatus: synced.scientific_status, serverId: synced.serverId ?? null,
      cloud: true, updatedAt: synced.updated_at ?? new Date().toISOString()
    });
    setTenantIngredientRecords((current) => [
      ...current.filter((item) => item.code !== synced.code), synced
    ]);
    setIngredientCatalog((current) => [
      ...current.filter((item) => item.ingredient_id !== synced.code),
      {
        ingredient_id: synced.code, canonical_name: synced.name, ingredient_group: synced.category,
        grade: synced.grade ?? undefined, manufacturer: synced.manufacturer ?? undefined, sku: synced.sku ?? undefined,
        aliases: synced.aliases, nutrient_profile: synced.nutrient_profile,
        data_status: synced.archived_at ? "ماده بایگانی‌شده؛ فقط برای سوابق جیره"
          : synced.scientific_status === "nutrient_profile_missing" ? "ماده شخصی؛ آنالیز تغذیه‌ای ثبت نشده"
          : synced.scientific_status === "awaiting_review" ? "آنالیز کاربر؛ در انتظار بررسی علمی" : synced.scientific_status,
        custom: true, archived: Boolean(synced.archived_at)
      }
    ]);
    return synced;
  }

  function selectWorkbenchBase(inclusions: Record<string, number>, label: string) {
    if (!inclusions || !Object.keys(inclusions).length) return;
    setWorkbenchBaseInclusions(inclusions);
    setWorkbenchBaseLabel(label);
    setWorkbenchRemoveIds([]);
    setWorkbenchAddIds([]);
    setWorkbenchReplaceMap({});
    setWorkbenchBounds({});
    setWorkbenchLockedInputs({});
    setWorkbenchPriceOverrides({});
    setWorkbenchReason("");
    setWorkbenchResult(null);
    setWorkbenchMessage("");
  }

  async function handleReoptimizeWorkbench() {
    if (!workbenchCanRun || !lastFormulationRequest || !workbenchBaseInclusions || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      setWorkbenchMessage("برای بازبهینه‌سازی، فرمول پایه، حداقل یک تغییر معتبر، دلیل اصلاح و اتصال آنلاین لازم است.");
      return;
    }
    const replacementMap = Object.fromEntries(
      Object.entries(workbenchReplaceMap).filter(([sourceId, targetId]) => Boolean(targetId) && !workbenchRemoveIds.includes(sourceId))
    );
    const replacementTargets = Object.values(replacementMap);
    const addIds = workbenchAddIds.filter((id) => !replacementTargets.includes(id));
    const bounds = Object.fromEntries(
      Object.entries(workbenchBounds)
        .filter(([id, value]) => workbenchActiveIds.includes(id) && value.min.trim() && value.max.trim())
        .map(([id, value]) => [id, [Number(value.min) / 100, Number(value.max) / 100]])
    );
    const locks = Object.fromEntries(
      Object.entries(workbenchLockedInputs)
        .filter(([id, value]) => workbenchActiveIds.includes(id) && value.trim())
        .map(([id, value]) => [id, Number(value) / 100])
    );
    const maxCost = targetPricePerKg.trim() ? Number(targetPricePerKg) : undefined;
    const totalBudgetValue = totalBudget.trim() ? Number(totalBudget) : undefined;
    const batchSize = batchSizeKg.trim() ? Number(batchSizeKg) : undefined;
    if ((maxCost !== undefined && (!Number.isFinite(maxCost) || maxCost <= 0))
      || (totalBudgetValue !== undefined && (!Number.isFinite(totalBudgetValue) || totalBudgetValue <= 0))
      || (batchSize !== undefined && (!Number.isFinite(batchSize) || batchSize <= 0))
      || (totalBudgetValue !== undefined && batchSize === undefined)) {
      setWorkbenchMessage("سقف قیمت و بودجه باید مثبت باشند؛ برای بودجه کل، وزن بچ نیز باید مثبت و مشخص باشد.");
      return;
    }
    const priceOverrides = Object.fromEntries(
      Object.entries(workbenchPriceOverrides)
        .filter(([id, value]) => workbenchActiveIds.includes(id) && value.trim())
        .map(([id, value]) => [id, Number(value)])
    );
    const requestPayload = {
      ...lastFormulationRequest,
      base_inclusions: workbenchBaseInclusions,
      add_ingredient_ids: addIds,
      remove_ingredient_ids: workbenchRemoveIds.filter((id) => !replacementMap[id]),
      replace_ingredient_ids: replacementMap,
      ingredient_bounds: bounds,
      locked_inclusions: locks,
      forced_inclusion_minimums: {},
      manual_price_overrides: priceOverrides,
      change_reason: workbenchReason.trim(),
      max_cost_per_kg: maxCost,
      total_budget: totalBudgetValue,
      batch_size_kg: batchSize,
    };
    setWorkbenchLoading(true);
    setWorkbenchMessage("");
    setWorkbenchResult(null);
    try {
      const response = await fetch(apiBaseUrl + "/v1/rations/manual-workbench/reoptimize", {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify(requestPayload),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        setWorkbenchMessage(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? "بازبهینه‌سازی با گیت‌های علمی متوقف شد."));
        return;
      }
      setWorkbenchResult(body);
      setWorkbenchMessage(body.persistence?.persisted
        ? "نسخه جدید Workbench، همراه با دلیل تغییرات و audit log، در سوابق مستقل ثبت شد."
        : "نتیجه محاسبه شد اما ثبت پایدار آن تأیید نشد؛ برای تولید قابل استفاده نیست.");
    } catch (error) {
      setWorkbenchMessage(error instanceof Error ? error.message : "ارتباط با Workbench ناموفق بود.");
    } finally {
      setWorkbenchLoading(false);
    }
  }

  async function handleRunAutoCandidate() {
    if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      setCandidateMessage("ساخت خودکار به اتصال آنلاین، ورود معتبر و فضای کاری فعال نیاز دارد.");
      return;
    }
    const ageDay = Number(draftAge);
    const liveWeight = Number(draftLiveWeight);
    const targetWeight = draftMarketWeight.trim() ? Number(draftMarketWeight) : null;
    if (!Number.isInteger(ageDay) || ageDay < 1 || ageDay > 70 || !Number.isFinite(liveWeight) || liveWeight <= 0 || (targetWeight !== null && (!Number.isFinite(targetWeight) || targetWeight <= 0))) {
      setCandidateMessage("برای ساخت خودکار، سن و وزن زنده فعلی را معتبر وارد کنید؛ وزن هدف بازار اختیاری است و فقط در صورت نیاز منبع پرسیده می‌شود.");
      return;
    }
    const targetPrice = targetPricePerTon.trim() ? Number(targetPricePerTon) : null;
    const birdCount = autoBirdCount.trim() ? Number(autoBirdCount) : null;
    if (birdCount !== null && (!Number.isInteger(birdCount) || birdCount <= 0)) {
      setCandidateMessage("تعداد قطعه باید خالی یا عدد صحیح مثبت باشد.");
      return;
    }
    if (targetPrice !== null && (!Number.isFinite(targetPrice) || targetPrice <= 0)) {
      setCandidateMessage("قیمت هدف باید خالی یا عددی مثبت به ریال برای هر تن باشد.");
      return;
    }
    const requestBody = {
      strain_profile_id: draftStrain === "COBB800" ? "COBB_800" : draftStrain,
      age_day: ageDay,
      live_weight_g: liveWeight,
      sex_basis: draftSex,
      target_market_weight_g: targetWeight,
      market_class: draftStrain === "COBB500" ? draftMarketClass : null,
      early_developing: Boolean(earlyDeveloping),
      target_price_per_kg: targetPrice === null ? null : targetPrice / 1000,
      bird_count: birdCount,
      currency: "IRR"
    };
    setCandidateLoading(true);
    setCandidateMessage("");
    setCandidateResult(null);
    try {
      const response = await fetch(apiBaseUrl + "/v1/rations/formulate/auto", {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify(requestBody)
      });
      const body = await response.json().catch(() => ({}));
      setCandidateResult(body);
      if (!response.ok) {
        const detail = typeof body.detail === "string" ? body.detail : body.detail?.message ?? body.detail?.code ?? "ساخت خودکار به دلیل گیت‌های داده‌ای متوقف شد.";
        setCandidateMessage(String(detail));
      } else if (body.status === "BLOCKED") {
        const messages = (body.blockers ?? []).map((item: any) => item.message ?? item.code).filter(Boolean);
        setCandidateMessage("جیره هنوز ساخته نشد: " + (messages.join("؛ ") || "گیت‌های علمی و عملیاتی کامل نیستند."));
      } else if (body.status === "CANDIDATE_NOT_APPROVED") {
        setCandidateMessage("پیش‌نویس خودکار ساخته شد؛ پیش از مصرف در فارم، تأیید متخصص تغذیه و بازبینی فنی لازم است.");
      } else {
        setCandidateMessage(body.message ?? body.solver_message ?? "موتور نتیجه نهایی قابل استفاده برنگرداند.");
      }
    } catch (error) {
      setCandidateMessage(error instanceof Error ? error.message : "ارتباط با موتور ساخت خودکار برقرار نشد.");
    } finally {
      setCandidateLoading(false);
    }
  }

  async function handleRunCandidate(engine: "legacy" | "v163" | "multi" | "research" = "v163") {
    if (engine !== "research" && (!candidateOfflineCanRun || !workspace?.tenantId || !session?.user.id)) {
      setCandidateMessage("ساخت Candidate عملیاتی متوقف شد: " + (candidateReadinessBlockers.length
        ? candidateReadinessBlockers.join("؛ ")
        : "گیت‌های علمی و عملیاتی هنوز کامل نیستند."));
      return;
    }
    if (engine !== "legacy" && engine !== "research" && !candidateCanRun) {
      setCandidateMessage("ساخت Candidate عملیاتی متوقف شد: برای اجرای موتور آنلاین v1.6.3 اتصال اینترنت و API لازم است؛ Candidate آفلاین جایگزین اجرای آنلاین و بازاعتبارسنجی قیمت/منبع نیست.");
      return;
    }
    const decisions = (requirementPreview?.decisions ?? []) as Array<Record<string, any>>;
    let activeDecisions = decisions;
    let researchIngredientInputs: Array<Record<string, any>> = [];
    let researchOmittedRequirementIds: string[] = [];
    if (engine === "research") {
      const blockers: string[] = [];
      if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
        blockers.push("پیش‌نمایش پژوهشی به اتصال آنلاین، نشست معتبر و فضای کاری نیاز دارد.");
      }
      if (!requirementPreview) {
        blockers.push("ابتدا منبع نیازمندی‌های سویه/جنس/سن را بررسی کنید.");
      }
      if (!decisions.length) {
        blockers.push("هیچ نیازمندی عددی قابل استفاده resolve نشده است؛ منبع ممکن است ناقص، مبهم یا فاقد مجوز نمایش مقدار پژوهشی باشد.");
      }
      if (!profileSources.length) blockers.push("فهرست نسخه‌های منبع سویه هنوز از فضای کاری بارگذاری نشده یا منبعی در دسترس نیست؛ چند لحظه بعد دوباره تلاش کنید.");
      if (["ARIAN", "ARIAN_BROILER"].includes(draftStrain)) {
        blockers.push("پروفایل آرین هنوز به resolver عملیاتی این مسیر متصل نیست؛ تا تکمیل نگاشت و تأیید مستقل، خروجی برای آرین ساخته نمی‌شود.");
      }
      const selectedRows = candidateIngredientRows.filter((row) => row.ingredientId.trim());
      if (selectedRows.length < 2) blockers.push("برای ساخت پیش‌نمایش پژوهشی، حداقل دو ماده از کاتالوگ انتخاب کنید؛ ثبت محموله لازم نیست.");
      const built = buildResearchCandidateInputs({
        rows: selectedRows,
        catalog: ingredientCatalog,
        tenantRecords: tenantIngredientRecords,
        decisions: decisions as any,
      });
      if (built.duplicateIds.length) blockers.push("هر ماده باید فقط یک‌بار در فهرست مواد انتخابی ثبت شود.");
      if (built.unknownIngredientIds.length) blockers.push("یک یا چند ماده انتخابی در کاتالوگ/مواد اختصاصی این فضای کاری شناخته‌شده نیست؛ آن‌ها را دوباره از کاتالوگ انتخاب کنید.");
      if (built.missingPrices.length) blockers.push("برای همه مواد انتخابی قیمت مثبت به تومان وارد کنید؛ قیمت خالی یا صفر پذیرفته نیست.");
      if (!built.supportedDecisions.length) blockers.push("هیچ قید تغذیه‌ای مشترکی برای تمام مواد منتخب، با پروفایل عددی As-fed پیدا نشد. پروفایل مواد را در بخش زیر تکمیل کنید؛ داده مفقود صفر فرض نمی‌شود.");
      const supportedIds = new Set(built.supportedDecisions.map((item) => item.nutrient_id));
      const hasEnergy = built.supportedDecisions.some((item) => ["AMEn", "AMEN", "AMEN_BROILER", "ME", "AME"].includes(String(item.nutrient_id)));
      const hasProtein = built.supportedDecisions.some((item) => ["CP", "CRUDE_PROTEIN"].includes(String(item.nutrient_id)));
      if (built.supportedDecisions.length && (!hasEnergy || !hasProtein)) blockers.push("برای پیش‌نمایش حداقلی، انرژی AMEn و پروتئین خام باید برای تمام مواد منتخب با مبنای As-fed موجود باشد.");
      if (blockers.length) {
        const missingSummary = built.missingByIngredient.map((item) => {
          const missing = item.missingNutrientIds.slice(0, 5).join("، ");
          return missing ? `${item.ingredientName}: ${missing}${item.missingNutrientIds.length > 5 ? " و موارد دیگر" : ""}` : "";
        }).filter(Boolean).join("؛ ");
        setCandidateMessage("پیش‌نمایش پژوهشی متوقف شد: " + blockers.join("؛ ") + (missingSummary ? " | داده‌های ناموجود: " + missingSummary : ""));
        return;
      }
      activeDecisions = built.supportedDecisions as Array<Record<string, any>>;
      researchIngredientInputs = built.ingredients as Array<Record<string, any>>;
      researchOmittedRequirementIds = built.omittedRequirementIds;
      if (researchIngredientInputs.some((item) => !Number.isFinite(Number(item.cost_per_kg)) || Number(item.cost_per_kg) <= 0)) {
        setCandidateMessage("قیمت مثبت و معتبر برای تمام مواد انتخابی لازم است.");
        return;
      }
      if (!supportedIds.size) {
        setCandidateMessage("هیچ قید تغذیه‌ای مشترک و قابل استفاده‌ای وجود ندارد؛ حل‌گر اجرا نشد.");
        return;
      }
    } else if (!decisions.length || selectedCandidateLots.length < 2) {
      setCandidateMessage("ساخت Candidate عملیاتی متوقف شد: حداقل دو ماده اولیه متمایز با محموله، آنالیز، سیاست مصرف و قیمت تأییدشده لازم است.");
      return;
    }
    const sourceProvenance = (decision: Record<string, any>) => ({
      source_id: decision.source_id,
      source_version: decision.source_version,
      source_hash: decision.source_hash,
      locator: decision.source_locator,
      evidence_class: decision.evidence_class,
    });
    const firstDecision = activeDecisions[0];
    const profileVersionMatch = profileSources.map((row) => {
      const strain = Array.isArray(row.strain_profile_versions) ? row.strain_profile_versions[0] : row.strain_profile_versions;
      const version = Array.isArray(row.source_versions) ? row.source_versions[0] : row.source_versions;
      const source = Array.isArray(version?.source_documents) ? version.source_documents[0] : version?.source_documents;
      return { strain, version, source };
    }).find(({ strain, version, source }, index) => {
      const row = profileSources[index];
      const scopedStrains = Array.isArray(row?.scope?.strain_profile_ids)
        ? row.scope.strain_profile_ids
        : [strain?.strain_profile_id];
      const resolvedStrain = draftStrain === "ARIAN" ? "ROSS_308" : draftStrain === "COBB800" ? "COBB_800" : draftStrain;
      return scopedStrains.includes(resolvedStrain)
        && source?.source_id === firstDecision.source_id
        && version?.version_label === firstDecision.source_version;
    });
    const matchedProfileVersion = Boolean(
      profileVersionMatch?.strain?.version_label
      && profileVersionMatch.version?.sha256
      && profileVersionMatch.source?.source_id
    );
    if (!matchedProfileVersion) {
      setCandidateMessage("نسخه و منبع پروفایل سویه با منبع نیازمندی انتخاب‌شده تطبیق ندارد؛ برای جلوگیری از ساخت بر پایه منبع نامعتبر، پیش‌نمایش متوقف شد.");
      return;
    }
    const profileVersionRow = profileVersionMatch!.strain;
    const provenance = {
      source_id: profileVersionMatch!.source.source_id,
      source_version: profileVersionMatch!.version.version_label,
      source_hash: profileVersionMatch!.version.sha256,
      locator: profileVersionMatch!.version.locator ?? firstDecision.source_locator,
      evidence_class: draftStrain === "ARIAN" ? "owner_proxy" : firstDecision.evidence_class,
    };
    const requirements = activeDecisions.map((decision) => ({
      nutrient_id: decision.nutrient_id,
      unit: decision.unit,
      basis: decision.basis,
      digestibility_system: decision.digestibility_system,
      energy_system: decision.energy_system ?? null,
      lower: decision.lower_value ?? decision.target_value ?? null,
      upper: decision.upper_value ?? decision.target_value ?? null,
      ratio_energy_nutrient_id: decision.ratio_energy_nutrient_id ?? null,
      ratio_numerator_unit: decision.ratio_numerator_unit ?? null,
      ratio_denominator_unit: decision.ratio_denominator_unit ?? null,
      provenance: sourceProvenance(decision)
    }));
    if (requirements.some((item) => item.lower === null && item.upper === null)) {
      setCandidateMessage("یک یا چند نیازمندی حد پایین/بالای قابل‌استفاده ندارند؛ این پروفایل هنوز برای LP آماده نیست.");
      return;
    }
    if (engine !== "research") {
      const invalidPriceLot = selectedCandidateLots.find((lot) =>
        lot.pricePerKg === null || !Number.isFinite(lot.pricePerKg) || lot.pricePerKg <= 0
      );
      if (invalidPriceLot) {
        setCandidateMessage(`قیمت معتبر و مثبت برای محموله ${invalidPriceLot.lotCode} ثبت نشده است؛ قیمت صفر یا خالی به‌عنوان ورودی حل‌گر پذیرفته نمی‌شود.`);
        return;
      }
    }
    const isOnlineRun = Boolean(online && apiBaseUrl && session?.access_token);
    if (engine === "research" && !isOnlineRun) {
      setCandidateMessage("پیش‌نمایش پژوهشی به اتصال آنلاین و نشست معتبر نیاز دارد.");
      return;
    }
    if (engine === "multi" && !isOnlineRun) {
      setCandidateMessage("ساخت چندسناریویی فقط با قیمت‌ها و آنالیزهای معتبر سمت سرور و اتصال آنلاین مجاز است.");
      return;
    }
    if (!isOnlineRun) {
      if (decisions.some((decision) => !["as_fed", "dry_matter"].includes(decision.basis))) {
        setCandidateMessage("این پروفایل مبنایی دارد که حل‌گر آفلاین فعلی پشتیبانی نمی‌کند؛ برای محاسبه به API آنلاین متصل شوید.");
        return;
      }
      const offlineRequest: OfflineLpRequest = {
        currency: selectedCurrencies[0],
        decimals: Number(draftDecimals),
        ingredients: selectedCandidateLots.map((lot) => {
          const nutrients: OfflineLpRequest["ingredients"][number]["nutrients"] = {};
          const rows = analysisRecords
            .filter((item) => item.lotId === lot.id && item.syncState === "synced" && item.reviewStatus === "approved")
            .sort((a, b) => b.sampleDate.localeCompare(a.sampleDate) || b.createdAt.localeCompare(a.createdAt));
          for (const item of rows) {
            if (nutrients[item.nutrientId]) continue;
            nutrients[item.nutrientId] = {
              value: item.value, unit: item.unit, basis: item.basis,
              digestibilitySystem: item.digestibilitySystem as NutrientObservation["digestibilitySystem"],
              energySystem: item.energySystem as NutrientObservation["energySystem"]
            };
          }
          const policy = getApprovedIngredientUsePolicy(requirementPreview?.ingredient_use_policies, lot.ingredientId);
          if (!policy) throw new Error(`سیاست مصرف تأییدشده برای ${lot.ingredientName} موجود نیست.`);
          return { id: lot.ingredientId, costPerKg: lot.pricePerKg!, minInclusion: policy.minInclusion, maxInclusion: policy.maxInclusion, nutrients };
        }),
        requirements: decisions.map((decision) => ({
          nutrientId: decision.nutrient_id,
          unit: decision.unit,
          basis: decision.basis,
          digestibilitySystem: decision.digestibility_system as NutrientObservation["digestibilitySystem"],
          energySystem: decision.energy_system as NutrientObservation["energySystem"],
          lower: decision.lower_value ?? decision.target_value ?? undefined,
          upper: decision.upper_value ?? decision.target_value ?? undefined,
          ratioEnergyNutrientId: decision.ratio_energy_nutrient_id ?? undefined,
          ratioNumeratorUnit: decision.ratio_numerator_unit ?? undefined,
          ratioDenominatorUnit: decision.ratio_denominator_unit ?? undefined
        }))
      };
      setCandidateLoading(true);
      setCandidateMessage("");
      setCandidateResult(null);
      try {
        type OfflineResult = {
          status: "CANDIDATE_NOT_APPROVED" | "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION";
          objective: number; inclusions: Record<string, number>; roundedInclusions: Record<string, number>;
          roundedObjective: number; massBalance: number; validation: { valid: boolean; violations: string[] };
          roundedValidation: { valid: boolean; violations: string[]; massBalance: number };
        };
        const worker = new Worker(new URL("./lib/solver.worker.ts", import.meta.url), { type: "module" });
        const offlineResult = await new Promise<OfflineResult>((resolve, reject) => {
          worker.onmessage = (event: MessageEvent<{ ok: boolean; result?: OfflineResult; error?: string }>) => {
            worker.terminate();
            if (event.data.ok && event.data.result) resolve(event.data.result);
            else reject(new Error(event.data.error ?? "حل‌گر آفلاین نتیجه معتبر برنگرداند."));
          };
          worker.onerror = (event) => { worker.terminate(); reject(new Error(event.message || "خطای Worker محاسباتی")); };
          worker.postMessage(offlineRequest);
        });
        const offlineBody = {
          status: offlineResult.status,
          currency: selectedCurrencies[0],
          cost_per_kg_as_fed: offlineResult.roundedObjective,
          inclusions: offlineResult.roundedInclusions,
          unrounded_inclusions: offlineResult.inclusions,
          independent_validation: { valid: offlineResult.validation.valid, violations: offlineResult.validation.violations, mass_balance: offlineResult.massBalance },
          rounded_validation: { valid: offlineResult.roundedValidation.valid, violations: offlineResult.roundedValidation.violations, mass_balance: offlineResult.roundedValidation.massBalance },
          ingredient_use_policy_manifest: selectedCandidateLots.map((lot) =>
            getApprovedIngredientUsePolicy(requirementPreview?.ingredient_use_policies, lot.ingredientId)
          ),
          persistence: { persisted: false, reason: "offline_only" },
          offline: true,
          warnings: [
            "Offline candidate only: the source snapshot, approved ingredient-use policies and ingredient records were previously synchronized and approved.",
            "Local price freshness cannot be revalidated without the server; rerun online before production use.",
            "Nutritionist approval and feed-mill feasibility are not included."
          ]
        };
        setCandidateResult(offlineBody);
        const savedAt = new Date().toISOString();
        await localDb.settings.put({
          key: `latestOfflineCandidate:${workspace?.tenantId ?? "local-only"}:${session?.user.id ?? "local-only"}`,
          value: { contextKey: candidateContextKey, result: offlineBody, savedAt }
        });
        setCandidateMessage(offlineResult.roundedValidation.valid ? "Candidate آفلاین پس از گرد کردن هم معتبر است و فقط در حافظه همین فضای کاری ذخیره شد؛ پیش از استفاده عملی آنلاین بازاعتبارسنجی شود." : "پس از گرد کردن، محدودیت‌ها نقض می‌شوند؛ دقت بیشتر یا بازتنظیم جیره لازم است. خروجی فقط محلی ذخیره شد.");
      } catch (error) {
        setCandidateMessage(error instanceof Error ? error.message : "محاسبه آفلاین ناموفق بود.");
      } finally {
        setCandidateLoading(false);
      }
      return;
    }
    if ((engine !== "research" && !candidateCanRun) || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      setCandidateMessage(engine === "research"
        ? "برای پیش‌نمایش پژوهشی اتصال آنلاین و نشست معتبر لازم است."
        : "برای ذخیره پایدار Candidate، اتصال آنلاین و نشست معتبر لازم است.");
      return;
    }
    const serverComposition = {
      source_id: "SERVER_APPROVED_LOT_ANALYSIS",
      source_version: "server-resolved",
      source_hash: "0".repeat(64),
      locator: "resolved by authenticated API from approved lot analyses",
      evidence_class: "laboratory",
      license_status: "unknown"
    };
    const serverPrice = {
      source_id: "SERVER_VALID_LOT_PRICE",
      source_version: "server-resolved",
      source_hash: "0".repeat(64),
      locator: "resolved by authenticated API from valid lot prices",
      evidence_class: "price_quote",
      license_status: "unknown"
    };
    const digestibilityPreference = draftDigestibilityPreference === "auto"
      ? (["ROSS_308", "ROSS_308_AP", "ROSS_708", "ROSS_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "COBB_700"].includes(draftStrain) ? "SID"
        : ["COBB500", "HUBBARD_EFFICIENCY_PLUS"].includes(draftStrain) ? "digestible" : null)
      : draftDigestibilityPreference;
    const targetWeight = Number(draftMarketWeight);
    const liveWeight = draftLiveWeight.trim() ? Number(draftLiveWeight) : null;
    const payload = {
      strain_profile_id: draftStrain,
      profile_version: profileVersionRow.version_label,
      profile_provenance: provenance,
      proxy_declaration: draftStrain === "ARIAN" ? {
        is_proxy: true,
        requested_profile: "ARIAN",
        proxy_profile: "ROSS_308",
        source_version: provenance.source_version,
        source_hash: provenance.source_hash,
        user_acknowledgement: arianProxyAcknowledged
      } : undefined,
      phase_code: draftPhase.toUpperCase(),
      age_day: Number(draftAge),
      sex_basis: draftSex,
      target_weight_g: liveWeight ?? undefined,
      live_weight_g: liveWeight,
      target_market_weight_g: targetWeight,
      market_class: draftStrain === "COBB500" ? draftMarketClass : null,
      early_developing: earlyDeveloping,
      digestibility_preference: digestibilityPreference,
      requirement_policy: "auto",
      ingredients: researchIngredientInputs.length > 0 ? researchIngredientInputs : selectedCandidateLots.map((lot) => {
        if (engine !== "research") {
          return {
            ingredient_id: lot.ingredientId,
            lot_id: lot.id,
            canonical_name: lot.ingredientName,
            nutrients: {},
            cost_per_kg: lot.pricePerKg!,
            cost_currency: lot.currency,
            cost_basis: "per_kg_as_fed",
            min_inclusion: getApprovedIngredientUsePolicy(requirementPreview?.ingredient_use_policies, lot.ingredientId)!.minInclusion,
            max_inclusion: getApprovedIngredientUsePolicy(requirementPreview?.ingredient_use_policies, lot.ingredientId)!.maxInclusion,
            provenance: serverComposition,
            cost_provenance: serverPrice
          };
        }
        const nutrients: Record<string, any> = {};
        const rows = analysisRecords
          .filter((item) => item.lotId === lot.id && !["rejected", "superseded"].includes(item.reviewStatus))
          .sort((a, b) => b.sampleDate.localeCompare(a.sampleDate) || b.createdAt.localeCompare(a.createdAt));
        for (const item of rows) {
          if (nutrients[item.nutrientId]) continue;
          nutrients[item.nutrientId] = {
            value: item.value,
            unit: item.unit,
            basis: item.basis,
            digestibility_system: item.digestibilitySystem,
            energy_system: item.energySystem ?? null,
            provenance: {
              source_id: "USER_ENTERED_LOT_ANALYSIS",
              source_version: `local-entry-${item.version}`,
              source_hash: "0".repeat(64),
              locator: `lot:${lot.id}/analysis:${item.id}`,
              evidence_class: "user_entered",
              license_status: "unknown"
            }
          };
        }
        const manualProvenance = {
          source_id: "USER_ENTERED_RESEARCH_PREVIEW",
          source_version: "manual-matrix-v1",
          source_hash: "0".repeat(64),
          locator: `lot:${lot.id}/manual-matrix`,
          evidence_class: "user_entered",
          license_status: "unknown"
        };
        return {
          ingredient_id: lot.ingredientId,
          lot_id: lot.id,
          canonical_name: lot.ingredientName,
          nutrients,
          cost_per_kg: lot.pricePerKg!,
          cost_currency: lot.currency,
          cost_basis: "per_kg_as_fed",
          min_inclusion: 0,
          max_inclusion: 1,
          provenance: manualProvenance,
          cost_provenance: {
            ...manualProvenance,
            source_id: "USER_ENTERED_PRICE",
            locator: `lot:${lot.id}/price`
          }
        };
      }),
      requirements,
      currency: researchIngredientInputs.length > 0 ? "IRR" : selectedCurrencies[0],
      research_omitted_requirement_ids: researchIngredientInputs.length > 0 ? researchOmittedRequirementIds : [],
      decimals: Number(draftDecimals)
    };
    setCandidateLoading(true);
    setCandidateMessage("");
    setCandidateResult(null);
    try {
      const targetPriceValue = targetPricePerKg.trim() ? Number(targetPricePerKg) : undefined;
      const totalBudgetValue = totalBudget.trim() ? Number(totalBudget) : undefined;
      const batchSizeValue = batchSizeKg.trim() ? Number(batchSizeKg) : undefined;
      const balancedPremiumValue = Number(balancedMaxPricePremiumPct);
      if (engine === "multi" && (
        (targetPriceValue !== undefined && (!Number.isFinite(targetPriceValue) || targetPriceValue <= 0))
        || (totalBudgetValue !== undefined && (!Number.isFinite(totalBudgetValue) || totalBudgetValue <= 0))
        || (batchSizeValue !== undefined && (!Number.isFinite(batchSizeValue) || batchSizeValue <= 0))
        || (totalBudgetValue !== undefined && batchSizeValue === undefined)
        || (!Number.isFinite(balancedPremiumValue) || balancedPremiumValue < 0 || balancedPremiumValue > 100)
      )) {
        setCandidateMessage("سقف قیمت و بودجه باید مثبت باشند؛ برای بودجه کل، وزن بچ نیز باید مثبت و مشخص باشد.");
        return;
      }
      const requestPayload = engine === "multi" ? {
        ...payload,
        target_price_per_kg: targetPriceValue,
        total_budget: totalBudgetValue,
        batch_size_kg: batchSizeValue,
        balanced_max_price_premium_pct: balancedPremiumValue,
        diversified_max_price_premium_pct: balancedPremiumValue,
        unavailable_ingredient_ids: unavailableIngredientIds.filter((id) => selectedCandidateLots.some((lot) => lot.ingredientId === id)),
      } : payload;
      const endpoint = engine === "research"
        ? "/v1/rations/formulate/research-preview"
        : engine === "multi" ? "/v1/rations/formulate/multi-scenario" : formulationEndpoint(engine);
      const response = await fetch(apiBaseUrl + endpoint, {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify(requestPayload)
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        setCandidateMessage(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? "اجرای موتور با گیت ایمنی متوقف شد."));
        return;
      }
      setCandidateResult(body);
      setLastFormulationRequest(payload);
      setWorkbenchBaseInclusions(null);
      setWorkbenchResult(null);
      setWorkbenchMessage("");
      setCandidateMessage(engine === "research"
        ? `پیش‌نمایش پژوهشی محاسبه شد؛ ${activeDecisions.length} قید تغذیه‌ای مشترک استفاده شد و ${researchOmittedRequirementIds.length} نیازمندی خارج از پوشش به‌صورت نامشخص ثبت شد. این خروجی مجوز تولید یا مصرف فارم نیست.`
        : body.persistence?.persisted
          ? (engine === "multi" ? "سناریوهای جیره محاسبه و با snapshot ورودی، خروجی و منشأ داده ثبت شدند؛ هنوز تأیید تولید نیست." : "Candidate محاسبه و با snapshot ورودی، خروجی و منشأ داده در سوابق ذخیره شد؛ هنوز تأیید تولید نیست.")
          : "محاسبه برگشت، اما ذخیره پایدار تأیید نشد؛ این خروجی را برای تولید استفاده نکنید.");
    } catch (error) {
      setCandidateMessage(error instanceof Error ? error.message : "ارتباط با موتور محاسباتی ناموفق بود.");
    } finally {
      setCandidateLoading(false);
    }
  }

  const canReviewData = ["owner", "nutritionist", "lab_technician"].includes(workspace?.role ?? "");
  const supplementGroups = useMemo(() => {
    const groups = new Map<string, { strain: string; table: string; min: number | null; max: number | null; items: Array<Record<string, any>> }>();
    for (const item of supplementSpecs) {
      const scope = item.scope ?? {};
      const strain = String(scope.strain_profile_id ?? "نامشخص");
      const table = String(scope.table_number ?? "—");
      const key = strain + "|" + table;
      if (!groups.has(key)) groups.set(key, { strain, table, min: scope.market_weight_min_g ?? null, max: scope.market_weight_max_g ?? null, items: [] });
      groups.get(key)!.items.push(item);
    }
    return Array.from(groups.values()).sort((a,b) => a.strain.localeCompare(b.strain) || Number(a.table)-Number(b.table));
  }, [supplementSpecs]);

  async function handleReviewSourceProfile(row: Record<string, any>, decision: "approved" | "blocked") {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || workspace?.role !== "owner" || !sourceReviewAllowed) return;
    const reviewNote = window.prompt("یادداشت مستند بازبینی منبع، نسخه و دامنه کاربرد را وارد کنید:");
    if (!reviewNote?.trim()) { setProfileReviewMessage("برای ثبت بازبینی، یادداشت مستند لازم است."); return; }
    const response = await fetch(apiBaseUrl + "/v1/requirements/profiles/" + row.requirement_profile_id + "/review", {
      method: "POST", headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
      body: JSON.stringify({ decision, review_note: reviewNote.trim() })
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) { setProfileReviewMessage(typeof body.detail === "string" ? body.detail : "تأیید علمی منبع انجام نشد؛ دسترسی بازبین را بررسی کنید."); return; }
    setProfileSources((rows) => rows.map((item) => {
      if (item.requirement_profile_id !== row.requirement_profile_id) return item;
      const version = Array.isArray(item.source_versions) ? item.source_versions[0] : item.source_versions;
      const nextVersion = { ...version, approval_status: body.source_version?.approval_status ?? (decision === "approved" ? "approved" : version?.approval_status) };
      const strainProfileVersion = Array.isArray(item.strain_profile_versions) ? item.strain_profile_versions[0] : item.strain_profile_versions;
      const nextStrainVersion = { ...strainProfileVersion, approval_status: body.strain_profile_version?.approval_status ?? (decision === "approved" ? "approved" : strainProfileVersion?.approval_status) };
      return { ...item, strain_profile_versions: Array.isArray(item.strain_profile_versions) ? [nextStrainVersion] : nextStrainVersion, approval_status: body.requirement_profile?.approval_status ?? (decision === "approved" ? "approved" : "blocked"), source_versions: Array.isArray(item.source_versions) ? [nextVersion] : nextVersion };
    }));
    setProfileReviewMessage(decision === "approved" ? "پروفایل تأیید شد؛ فقط همین جدول در موتور فعال می‌شود." : "پروفایل مسدود شد.");
  }
  async function handleLoadIngredientPolicyQueue() {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || workspace?.role !== "owner" || !sourceReviewAllowed) {
      setIngredientPolicyQueueMessage("برای مشاهده صف سیاست‌های مصرف، دسترسی Platform Source Reviewer لازم است.");
      return;
    }
    setIngredientPolicyQueueLoading(true);
    setIngredientPolicyQueueMessage("");
    try {
      const response = await fetch(apiBaseUrl + "/v1/ingredients/use-policies/review-queue", {
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId)
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "دریافت صف سیاست‌ها ناموفق بود.");
      setIngredientPolicyQueue(Array.isArray(body.items) ? body.items : []);
      setIngredientPolicyQueueMessage("صف سیاست‌های در انتظار بازبینی به‌روزرسانی شد.");
    } catch (error) {
      setIngredientPolicyQueueMessage(error instanceof Error ? error.message : "دریافت صف سیاست‌ها ناموفق بود.");
    } finally {
      setIngredientPolicyQueueLoading(false);
    }
  }

  async function handleCreateIngredientUsePolicy(event: { preventDefault: () => void }) {
    event.preventDefault();
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || workspace?.role !== "owner" || !sourceReviewAllowed) {
      setIngredientPolicyQueueMessage("ایجاد سیاست فقط برای Platform Source Reviewer فعال است.");
      return;
    }
    let scope: Record<string, any>;
    try {
      const parsed = JSON.parse(ingredientPolicyForm.scopeJson);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("دامنه باید یک شیء JSON باشد.");
      scope = parsed as Record<string, any>;
    } catch (error) {
      setIngredientPolicyQueueMessage(error instanceof Error ? error.message : "JSON دامنه معتبر نیست.");
      return;
    }
    const minInclusion = Number(ingredientPolicyForm.minInclusion);
    const maxInclusion = Number(ingredientPolicyForm.maxInclusion);
    if (!Number.isFinite(minInclusion) || !Number.isFinite(maxInclusion) || minInclusion < 0 || maxInclusion > 1 || minInclusion > maxInclusion) {
      setIngredientPolicyQueueMessage("حداقل و حداکثر باید کسر معتبر بین صفر و یک باشند و حداقل از حداکثر بیشتر نباشد.");
      return;
    }
    setIngredientPolicyQueueLoading(true);
    setIngredientPolicyQueueMessage("");
    try {
      const response = await fetch(apiBaseUrl + "/v1/ingredients/use-policies", {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify({
          ingredient_id: ingredientPolicyForm.ingredientId.trim(),
          policy_version: ingredientPolicyForm.policyVersion.trim(),
          source_version_id: ingredientPolicyForm.sourceVersionId.trim(),
          scope,
          min_inclusion: minInclusion,
          max_inclusion: maxInclusion,
          evidence_locator: ingredientPolicyForm.evidenceLocator.trim(),
          policy_label: ingredientPolicyForm.policyLabel.trim(),
          creation_note: ingredientPolicyForm.creationNote.trim()
        })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "ثبت پیش‌نویس سیاست ناموفق بود.");
      setIngredientPolicyQueueMessage("پیش‌نویس سیاست ثبت شد؛ تا تأیید منبع و بازبینی مستقل وارد حل‌گر نمی‌شود.");
      await handleLoadIngredientPolicyQueue();
    } catch (error) {
      setIngredientPolicyQueueMessage(error instanceof Error ? error.message : "ثبت پیش‌نویس سیاست ناموفق بود.");
    } finally {
      setIngredientPolicyQueueLoading(false);
    }
  }

  async function handleReviewIngredientUsePolicy(row: Record<string, any>, decision: "approved" | "blocked") {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || workspace?.role !== "owner" || !sourceReviewAllowed) return;
    const reviewNote = window.prompt("یادداشت مستند بازبینی سیاست، منبع، دامنه و حد مصرف را وارد کنید:");
    if (!reviewNote?.trim()) {
      setIngredientPolicyQueueMessage("برای ثبت بازبینی، یادداشت مستند لازم است.");
      return;
    }
    setIngredientPolicyQueueLoading(true);
    setIngredientPolicyQueueMessage("");
    try {
      const response = await fetch(apiBaseUrl + "/v1/ingredients/use-policies/" + row.policy_id + "/review", {
        method: "POST",
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }),
        body: JSON.stringify({ decision, review_note: reviewNote.trim() })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "بازبینی سیاست انجام نشد.");
      setIngredientPolicyQueueMessage(decision === "approved" ? "سیاست تأیید شد و فقط در دامنه ثبت‌شده قابل استفاده است." : "سیاست مسدود شد.");
      await handleLoadIngredientPolicyQueue();
    } catch (error) {
      setIngredientPolicyQueueMessage(error instanceof Error ? error.message : "بازبینی سیاست انجام نشد.");
    } finally {
      setIngredientPolicyQueueLoading(false);
    }
  }

  async function handleLoadNasemPreview() {
    const ageDay = Number(nasemAgeDay);
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || !["owner", "nutritionist"].includes(workspace.role)) {
      setNasemPreviewError("پیش‌نمایش منبع فقط برای مالک یا متخصص تغذیه در فضای کاری احراز‌شده فعال است.");
      return;
    }
    if (!Number.isInteger(ageDay) || ageDay < 1 || ageDay > 56) {
      setNasemPreviewError("سن جدول ۱۴-۱ باید عدد صحیح بین ۱ تا ۵۶ روز باشد.");
      return;
    }
    setNasemPreviewLoading(true);
    setNasemPreviewError("");
    setNasemPreview(null);
    try {
      const query = new URLSearchParams({ age_day: String(ageDay), sex: nasemSex });
      const response = await fetch(apiBaseUrl + "/v1/research/nasem2026/table14-1?" + query.toString(), {
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId)
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "دریافت پیش‌نمایش NASEM 2026 ناموفق بود.");
      if (body.preview_only !== true || body.operational_use_allowed !== false) {
        throw new Error("پاسخ منبع با قرارداد ایمنی پیش‌نمایش مطابقت ندارد.");
      }
      setNasemPreview(body);
    } catch (error) {
      setNasemPreviewError(error instanceof Error ? error.message : "خطا در دریافت پیش‌نمایش NASEM 2026.");
    } finally {
      setNasemPreviewLoading(false);
    }
  }

  async function handleLoadNativeStrainPreview() {
    if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId || !["owner", "nutritionist"].includes(workspace.role)) {
      setNativeStrainPreviewError("پیش‌نمایش منبع فقط برای مالک یا متخصص تغذیه در فضای کاری احراز‌شده و متصل فعال است.");
      return;
    }
    const ageDay = Number(nativeStrainAge);
    if (!Number.isInteger(ageDay) || ageDay < 0 || ageDay > 70) {
      setNativeStrainPreviewError("سن باید عدد صحیح بین صفر تا ۷۰ روز باشد.");
      return;
    }
    setNativeStrainPreviewLoading(true);
    setNativeStrainPreviewError("");
    setNativeStrainPreview(null);
    try {
      const request = nativeStrainId === "INDIAN_RIVER"
        ? {
            strain_profile_id: "INDIAN_RIVER" as const,
            age_day: ageDay,
            target_market_weight_kg: Number(nativeStrainWeightKg),
            profile_code: nativeStrainProfileCode,
            profile_kind: nativeStrainProfileCode === "IR_ALL_PLANT_1_7_TO_3_5KG"
              ? "all_plant_protein_based" as const : "standard_corn_wheat_soy" as const,
          }
        : {
            strain_profile_id: "ARIAN_BROILER" as const,
            age_day: ageDay,
            ...(nativeArianSourceTable ? { source_table: nativeArianSourceTable as "15" | "16" | "17" | "18" | "19" } : {}),
          };
      const result = await fetchNativeStrainCataloguePreview(
        apiBaseUrl, session.access_token, workspace.tenantId, request
      );
      setNativeStrainPreview(result as Record<string, any>);
    } catch (error) {
      setNativeStrainPreviewError(error instanceof Error ? error.message : "خطا در دریافت کاتالوگ سویه.");
    } finally {
      setNativeStrainPreviewLoading(false);
    }
  }

  async function handleV11MatrixPreview(lot: LocalIngredientLot) {
    if (!online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId) {
      setV11MatrixPreviewError("برای دریافت ماتریس تأییدشده، اتصال اینترنت، حساب کاربری و API امن لازم است.");
      setV11MatrixPreview(null);
      setV11MatrixPreviewLotId(lot.id);
      return;
    }
    setV11MatrixLoadingLotId(lot.id);
    setV11MatrixPreviewLotId(lot.id);
    setV11MatrixPreview(null);
    setV11MatrixPreviewError("");
    try {
      const result = await fetchV11LotMatrixPreview(
        apiBaseUrl, session.access_token, workspace.tenantId, lot.id, v11MatrixStrain
      );
      setV11MatrixPreview(result as Record<string, any>);
    } catch (error) {
      setV11MatrixPreviewError(error instanceof Error ? error.message : "خطا در پیش‌نمایش ماتریس موتور v1.1.");
    } finally {
      setV11MatrixLoadingLotId("");
    }
  }

  async function handleSyncNow() {
    if (!workspace?.tenantId || !session?.access_token || !apiBaseUrl || !online) {
      setSyncMessage("برای همگام‌سازی، اینترنت، حساب کاربری و API امن لازم است.");
      return;
    }
    try {
      const summary = await syncPendingOperations(workspace.tenantId, session.access_token);
      const pulled = await pullWorkspaceSnapshot(workspace.tenantId, session.access_token);
      setSyncMessage(`همگام‌سازی: ${summary.applied} موفق، ${summary.conflicts} تعارض، ${summary.failed} خطا، ${summary.pending} در انتظار؛ ${pulled.lots} محموله، ${pulled.analyses} آنالیز و ${pulled.drafts} پیش‌نویس دریافت شد؛ ${pulled.ambiguousPrices} قیمت مبهم کنار گذاشته شد.`);
      setCounts(await getLocalCounts(workspace.tenantId));
      setIngredients(await getLocalIngredientLots(workspace.tenantId));
      setFormulaDrafts(await getLocalFormulaDrafts(workspace.tenantId));
      setAnalysisRecords(await getLocalIngredientAnalyses(workspace.tenantId));
      setConflictOperations(await getConflictOutbox(workspace.tenantId));
    } catch (error) {
      setSyncMessage(error instanceof Error ? error.message : "همگام‌سازی ناموفق بود؛ عملیات در صف باقی می‌ماند.");
    }
  }

  async function handleResolveConflict(operation: OutboxOperation, choice: "server" | "local") {
    if (choice === "server" && !window.confirm("تغییرات محلی این رکورد کنار گذاشته و نسخه سرور جایگزین شود؟")) return;
    if (choice === "local" && !window.confirm("نسخه محلی با نسخه جدید و بر مبنای نسخه فعلی سرور دوباره ارسال شود؟ این کار تغییرات سرور را با نسخه محلی جایگزین می‌کند.")) return;
    try {
      if (choice === "server") await resolveConflictUseServer(operation.opId); else await resolveConflictKeepLocal(operation.opId);
      setConflictOperations(await getConflictOutbox(localScopeId));
      setIngredients(await getLocalIngredientLots(localScopeId));
      setFormulaDrafts(await getLocalFormulaDrafts(localScopeId));
      setAnalysisRecords(await getLocalIngredientAnalyses(localScopeId));
      setCounts(await getLocalCounts(localScopeId));
    } catch { setSyncMessage("حل تعارض انجام نشد؛ نسخه سرور یا وضعیت محلی را بررسی کنید."); }
  }
  async function handleSaveLotPrice(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const price = Number(priceEditValue);
    if (!priceEditLotId || !Number.isFinite(price) || price <= 0) {
      setPriceMessage("قیمت باید عددی متناهی و بزرگ‌تر از صفر باشد.");
      return;
    }
    try {
      await saveIngredientLotPriceLocal({
        tenantId: localScopeId,
        lotId: priceEditLotId,
        pricePerKg: price,
        currency: priceEditCurrency
      });
      setIngredients(await getLocalIngredientLots(localScopeId));
      setCounts(await getLocalCounts(localScopeId));
      setPriceEditLotId("");
      setPriceEditValue("");
      setPriceMessage("قیمت جدید به‌صورت نسخه مستقل ثبت شد؛ پس از همگام‌سازی بازه قیمت قبلی بسته می‌شود و سوابق قبلی باقی می‌مانند.");
    } catch (error) {
      setPriceMessage(error instanceof Error ? error.message : "ثبت قیمت جدید ناموفق بود.");
    }
  }

  async function handleLoadPriceHistory(lot: LocalIngredientLot) {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || !online || lot.syncState !== "synced") {
      setPriceMessage("برای مشاهده تاریخچه قیمت، اتصال آنلاین و محموله همگام‌شده لازم است.");
      return;
    }
    setPriceHistoryLotId(lot.id);
    setPriceHistoryLoading(true);
    setPriceHistoryRows([]);
    setPriceMessage("");
    try {
      const response = await fetch(apiBaseUrl + "/v1/ingredients/lots/" + lot.id + "/price-history", {
        headers: tenantAuthHeaders(session.access_token, workspace.tenantId)
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "دریافت تاریخچه قیمت ناموفق بود.");
      setPriceHistoryRows(Array.isArray(body.prices) ? body.prices : []);
    } catch (error) {
      setPriceMessage(error instanceof Error ? error.message : "دریافت تاریخچه قیمت ناموفق بود.");
    } finally {
      setPriceHistoryLoading(false);
    }
  }

  async function handleSaveAnalysis(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = Number(analysisValue);
    const uncertainty = analysisUncertainty.trim() ? Number(analysisUncertainty) : null;
    if (!analysisLotId || !analysisNutrientId || !analysisValue.trim() || !Number.isFinite(value) || value < 0 || !analysisUnit.trim() || !analysisMethod.trim() || !analysisLabName.trim() || !analysisSampleDate) {
      setAnalysisMessage("محموله، ماده مغذی، مقدار، واحد، روش، نام آزمایشگاه و تاریخ نمونه‌گیری را کامل کنید."); return;
    }
    if (uncertainty !== null && (!Number.isFinite(uncertainty) || uncertainty < 0)) {
      setAnalysisMessage("عدم‌قطعیت باید عددی متناهی و غیرمنفی باشد."); return;
    }
    try {
      await saveIngredientAnalysisLocal({
        tenantId: localScopeId, lotId: analysisLotId, nutrientId: analysisNutrientId, value,
        unit: analysisUnit, basis: analysisBasis, digestibilitySystem: analysisDigestibility,
        energySystem: analysisEnergy === "none" ? null : analysisEnergy, method: analysisMethod,
        labName: analysisLabName || null, uncertainty, sampleDate: analysisSampleDate
      });
      setAnalysisValue(""); setShowAnalysisForm(false);
      setAnalysisMessage("آنالیز در دستگاه ثبت شد و پس از همگام‌سازی در وضعیت «در انتظار بازبینی» قرار می‌گیرد؛ تا تأیید متخصص وارد موتور نمی‌شود.");
      setAnalysisRecords(await getLocalIngredientAnalyses(localScopeId));
      setCounts(await getLocalCounts(localScopeId));
    } catch (error) {
      setAnalysisMessage(error instanceof Error ? error.message : "ذخیره آنالیز انجام نشد.");
    }
  }

  async function handleReviewAnalysis(item: LocalIngredientAnalysis, decision: "approved" | "rejected") {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || !canReviewData) return;
    const activeApproved = analysisRecords.filter((row) => row.id !== item.id && row.lotId === item.lotId && row.reviewStatus === "approved");
    const existing = activeApproved.find((row) => row.nutrientId === item.nutrientId);
    const cohortMismatch = activeApproved.some((row) => row.sampleDate !== item.sampleDate || (row.labName ?? "").trim() !== (item.labName ?? "").trim());
    const requiresReplacement = Boolean(existing || cohortMismatch);
    const replaceExisting = decision === "approved" && requiresReplacement && window.confirm(
      cohortMismatch
        ? "تاریخ نمونه‌گیری یا آزمایشگاه با گروه فعال این محموله متفاوت است. برای حفظ یکپارچگی داده، کل گروه آنالیز تأییدشده قبلی جایگزین شود؟"
        : "برای این ماده مغذی مقدار تأییدشده قبلی وجود دارد. آیا مقدار قبلی با این آنالیز جایگزین شود؟"
    );
    if (requiresReplacement && decision === "approved" && !replaceExisting) return;
    const response = await fetch(apiBaseUrl + "/v1/ingredients/lots/" + item.lotId + "/analyses/" + item.id + "/review", { method: "POST", headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }), body: JSON.stringify({ decision, replace_existing: replaceExisting, review_note: null }) });
    if (!response.ok) { setAnalysisMessage("بازبینی آنالیز ناموفق بود؛ ممکن است نسخه قبلی نیاز به جایگزینی صریح داشته باشد."); return; }
    await markAnalysisReviewed(item.id, decision);
    if (replaceExisting) {
      for (const prior of activeApproved) {
        if (cohortMismatch || prior.nutrientId === item.nutrientId) {
          await markAnalysisReviewed(prior.id, "superseded");
        }
      }
    }
    setAnalysisRecords(await getLocalIngredientAnalyses(localScopeId));
    setAnalysisMessage(decision === "approved" ? "آنالیز تأیید شد و اکنون برای موتور قابل استفاده است." : "آنالیز رد شد و وارد موتور نخواهد شد.");
  }

  async function handleDownloadCoa(item: LocalIngredientLot) {
    if (!item.coaDocumentRef || !online || !workspace?.tenantId) {
      setSaveMessage("برای دریافت COA، اتصال اینترنت و فضای کاری فعال لازم است.");
      return;
    }
    try {
      const { blob, fileName } = await downloadIngredientCoa(item.coaDocumentRef, workspace.tenantId, item.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = fileName;
      link.rel = "noopener";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
      setSaveMessage("دریافت فایل COA آغاز شد.");
    } catch (error) {
      setSaveMessage(error instanceof Error ? error.message : "دریافت فایل COA ناموفق بود.");
    }
  }

  async function handleReviewCoa(item: LocalIngredientLot, decision: "approved" | "rejected") {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || !canReviewData) return;
    const response = await fetch(apiBaseUrl + "/v1/ingredients/lots/" + item.id + "/coa/review", { method: "POST", headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }), body: JSON.stringify({ decision, review_note: null }) });
    if (!response.ok) { setAnalysisMessage("بازبینی COA ناموفق بود."); return; }
    await markLotCoaReviewed(item.id, decision);
    setIngredients(await getLocalIngredientLots(localScopeId));
    setAnalysisMessage(decision === "approved" ? "COA تأیید شد." : "COA رد شد.");
  }

  async function handleReviewLot(item: LocalIngredientLot, decision: "verified" | "rejected" | "provisional") {
    if (!apiBaseUrl || !session?.access_token || !workspace?.tenantId || !canReviewData) return;
    const response = await fetch(apiBaseUrl + "/v1/ingredients/lots/" + item.id + "/review", { method: "POST", headers: tenantAuthHeaders(session.access_token, workspace.tenantId, { json: true }), body: JSON.stringify({ decision, review_note: null }) });
    if (!response.ok) { setAnalysisMessage("تأیید محموله ناموفق بود؛ ابتدا COA پیوست‌شده را تأیید کنید."); return; }
    await markLotReviewed(item.id, decision);
    setIngredients(await getLocalIngredientLots(localScopeId));
    setAnalysisMessage(decision === "verified" ? "محموله تأیید شد؛ استفاده از آن همچنان به COA، آنالیزهای تأییدشده و قیمت معتبر وابسته است." : "وضعیت محموله به‌روزرسانی شد.");
  }
  async function handleSaveFormulaDraft(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const ageDay = Number(draftAge);
    if (!draftName.trim() || !Number.isInteger(ageDay) || ageDay < 1 || ageDay > 70) {
      setDraftMessage("نام جیره و سن معتبر بین ۱ تا ۷۰ روز را وارد کنید.");
      return;
    }
    const draftInput = {
      tenantId: localScopeId, name: draftName.trim(), strainProfileId: draftStrain, phaseCode: draftPhase, ageDay,
      sexBasis: draftSex, targetMarketWeightG: Number(draftMarketWeight) || null,
      marketClass: draftStrain === "COBB500" ? draftMarketClass : null,
      liveWeightG: draftLiveWeight.trim() ? Number(draftLiveWeight) : null, earlyDeveloping,
      digestibilityPreference: draftDigestibilityPreference === "auto" ? null : draftDigestibilityPreference as "SID" | "digestible" | "total",
      proxyAcknowledged: arianProxyAcknowledged, mode: formulationMode, compositionRows: formulationMode === "build" ? candidateIngredientRows : rationCompositionRows, batchSizeKg: formulationMode === "build" ? Number(batchSizeKg) : Number(manualBatchSizeKg)
    };
    try {
      // A draft opened with «انتخاب برای تحلیل» remains the selected record.
      // Saving from the analysis screen must update that record, not silently
      // create a second draft while leaving the selected legacy draft empty.
      const targetDraftId = editingDraftId ?? selectedDraftId;
      const savedDraft = targetDraftId
        ? await updateFormulaDraftLocal(targetDraftId, draftInput)
        : await saveFormulaDraftLocal(draftInput);
      setEditingDraftId(savedDraft.id);
      setSelectedDraftId(savedDraft.id);
      const syncStatusMessage = session && workspace && online && !localOnly
        ? "در صف همگام‌سازی با فضای کاری قرار گرفت."
        : "فعلاً فقط روی این دستگاه ذخیره شد؛ پس از ورود به فضای کاری و اتصال آنلاین همگام می‌شود.";
      setDraftMessage(targetDraftId
        ? (formulationMode === "build"
          ? `اطلاعات همین پیش‌نویس ذخیره شد؛ ${syncStatusMessage} ساخت Candidate از ذخیره پیش‌نویس مستقل است.`
          : `ترکیب و مشخصات همین پیش‌نویس ذخیره شد؛ ${syncStatusMessage} تحلیل مستقل از ذخیره است.`)
        : `پیش‌نویس جدید همراه با ${formulationMode === "build" ? "مواد انتخابی و قیمت‌ها" : "ترکیب دقیق مواد"} ذخیره شد؛ ${syncStatusMessage}`);
      setCounts(await getLocalCounts(localScopeId));
      setFormulaDrafts(await getLocalFormulaDrafts(localScopeId));
    } catch (error) {
      setDraftMessage(error instanceof Error ? "ذخیره پیش‌نویس انجام نشد: " + error.message : "ذخیره پیش‌نویس ناموفق بود.");
    }
  }

  function loadDraftIntoMode(draft: LocalFormulaDraft, expectedMode: "build" | "analyze", edit: boolean) {
    const storedMode = getFormulaDraftMode(draft);
    if (storedMode !== expectedMode) {
      setDraftMessage("نوع این پیش‌نویس با محیط فعلی یکسان نیست؛ هیچ داده‌ای بارگذاری نشد.");
      return;
    }
    const targetMode = expectedMode;
    setDraftName(draft.name); setDraftStrain(draft.strainProfileId); setDraftAge(String(draft.ageDay));
    setDraftSex(draft.sexBasis === "unknown" ? "mixed" : draft.sexBasis); setDraftPhase(draft.phaseCode);
    setDraftMarketWeight(draft.targetMarketWeightG == null ? "" : String(draft.targetMarketWeightG));
    setDraftMarketClass(draft.marketClass ?? "medium_large");
    setDraftLiveWeight(draft.liveWeightG == null ? "" : String(draft.liveWeightG));
    setDraftDigestibilityPreference(draft.digestibilityPreference ?? "auto");
    setEarlyDeveloping(draft.earlyDeveloping); setArianProxyAcknowledged(draft.proxyAcknowledged);
    if (targetMode === "build") {
      setManualBatchSizeKg("1000");
      setRationCompositionRows([]);
      setBatchSizeKg(String(draft.batchSizeKg && draft.batchSizeKg > 0 ? draft.batchSizeKg : 5000));
      setCandidateIngredientRows(draft.compositionRows ?? []);
    } else {
      setBatchSizeKg("5000");
      setCandidateIngredientRows([]);
      setManualBatchSizeKg(String(draft.batchSizeKg && draft.batchSizeKg > 0 ? draft.batchSizeKg : 1000));
      setRationCompositionRows(draft.compositionRows ?? []);
    }
    setSelectedDraftId(draft.id);
    setDraftToDelete(null);
    setEditingDraftId(edit ? draft.id : null); setFormulationMode(targetMode);
    setManualAnalysisResult(null); setManualAnalysisMessage("");
    setCandidateResult(null); setCandidateMessage("");
    setRequirementPreview(null); setLastFormulationRequest(null);
    setWorkbenchBaseInclusions(null); setWorkbenchResult(null); setWorkbenchMessage("");
    setDraftMessage(draft.compositionRows?.length
      ? (targetMode === "build" ? "پیش‌نویس ساخت بارگذاری شد؛ مواد انتخابی و قیمت‌های ثبت‌شده حفظ شده‌اند." : "پیش‌نویس برای تحلیل بارگذاری شد؛ درصدهای ذخیره‌شده بدون تغییر باقی مانده‌اند.")
      : "این پیش‌نویس قدیمی ترکیب مواد ذخیره‌شده ندارد؛ هیچ ترکیب دیگری به آن نسبت داده نشد. مواد را وارد و سپس ذخیره کنید.");
    setPage("formulation");
  }

  async function handleDeleteSavedDraft() {
    if (!draftToDelete || draftDeleteConfirmation.trim() !== draftToDelete.name) return;
    const target = draftToDelete;
    try {
      if (target.version > 0 && workspace?.role && !["owner", "nutritionist"].includes(workspace.role)) {
        throw new Error("نقش فعلی اجازه حذف پیش‌نویس همگام‌شده را ندارد؛ فقط مالک یا متخصص تغذیه می‌تواند آن را حذف کند.");
      }
      const result = await queueDeleteFormulaDraftLocal(localScopeId, target.id);
      if (editingDraftId === target.id) setEditingDraftId(null);
      if (selectedDraftId === target.id) setSelectedDraftId(null);
      setFormulaDrafts(await getLocalFormulaDrafts(localScopeId));
      setCounts(await getLocalCounts(localScopeId));
      setDraftMessage(result.queued
        ? "درخواست حذف به صف امن همگام‌سازی رفت؛ پیش‌نویس پس از تأیید سرور به‌طور نهایی از حافظه محلی پاک می‌شود."
        : "پیش‌نویس محلیِ همگام‌نشده حذف شد؛ رکورد ابری برای آن وجود نداشت.");
      setDraftToDelete(null); setDraftDeleteConfirmation("");
    } catch (error) {
      setDraftMessage(error instanceof Error ? "حذف انجام نشد: " + error.message : "حذف پیش‌نویس ناموفق بود.");
    }
  }
  return (
    <div className={`app-shell ${page === "formulation" ? "analysis-only-shell" : ""}`} dir="rtl">
      {page !== "dashboard" && <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Sprout size={22} strokeWidth={2.2} /></div>
          <div>
            <strong>آدینه</strong>
            <span>سامانه تخصصی جیره طیور</span>
          </div>
          <button className="icon-button mobile-close" onClick={() => setMobileMenu(false)} aria-label="بستن منو"><X size={18} /></button>
        </div>
        <div className="workspace-switch">
          <span className="workspace-dot" />
          <div><small>فضای کاری</small><strong>{workspace?.name ?? "حافظه محلی این دستگاه"}</strong></div>
          <ChevronLeft size={16} />
        </div>
        <nav className="side-nav" aria-label="منوی اصلی">
          <small className="nav-caption">محیط کار</small>
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button key={item.id} className={`nav-item ${page === item.id ? "active" : ""}`} onClick={() => { setPage(item.id); setMobileMenu(false); }}>
                <Icon size={18} /><span>{item.id === "formulation" ? (formulationMode === "build" ? "ساخت جیره" : "تحلیل جیره موجود") : item.label}</span>{page === item.id && <span className="active-mark" />}
              </button>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="safety-note"><ShieldCheck size={18} /><span>خروجی‌های محاسباتی تا تأیید متخصص، کاندیدا هستند.</span></div>
          <div className="sidebar-version"><span>نسخه توسعه</span><strong>0.10.2</strong></div>
        </div>
      </aside>}

      {page !== "dashboard" && mobileMenu && <button className="scrim" onClick={() => setMobileMenu(false)} aria-label="بستن منو" />}

      <main className="main-area">
        {page !== "dashboard" && <header className="topbar">
          <div className="topbar-heading">
            <button className="icon-button mobile-menu-button" onClick={() => setMobileMenu(true)} aria-label="بازکردن منو"><Menu size={20} /></button>
            <div><span className="eyebrow">آدینه / {page === "formulation" ? (formulationMode === "build" ? "ساخت جیره" : "تحلیل جیره موجود") : navigation.find((item) => item.id === page)?.label}</span><h1>{page === "formulation" ? (formulationMode === "build" ? "ساخت جیره جدید" : "تحلیل جیره موجود") : pageTitles[page]}</h1></div>
          </div>
          <div className="topbar-actions">
            <div className={`connection-pill ${online ? "online" : "offline"}`}>
              {online ? <Cloud size={15} /> : <CloudOff size={15} />}
              <span>{online ? "آنلاین" : "آفلاین"}</span>
            </div>
            <div className="workspace-label">{workspace?.name ?? (localOnly ? "حافظه محلی" : "فضای کاری")}</div>
            {localOnly && !session && <button type="button" className="secondary-button" onClick={switchToAccountMode}>ورود به فضای کاری برای اجرای تحلیل</button>}
            {session && workspaces.length > 1 && <select className="workspace-select" value={workspace?.tenantId ?? ""} onChange={(event) => void selectWorkspace(event.target.value)} aria-label="انتخاب فضای کاری">{workspaces.map((item) => <option key={item.tenantId} value={item.tenantId}>{item.name}</option>)}</select>}
            <div className="avatar">{session?.user.email?.slice(0, 1).toLocaleUpperCase("fa-IR") ?? "آ"}</div>
            {session && <button className="icon-button signout-button" onClick={() => void signOut()} aria-label="خروج از حساب" title="خروج"><LogOut size={17} /></button>}
          </div>
        </header>}

        <div className={`page-content ${page === "dashboard" ? "dashboard-page-content" : ""}`}>
          {page === "dashboard" && (
            <section className="dashboard-launcher" aria-label="انتخاب عملیات اصلی">
              <div className="dashboard-brand">
                <div className="dashboard-brand-mark"><Sprout size={28} strokeWidth={2.1} /></div>
                <h1>آدینه</h1>
                <p>سامانه تخصصی فرمولاسیون جیره گوشتی</p>
              </div>
              <div className="dashboard-actions">
                <button type="button" className="dashboard-action dashboard-action-build" onClick={() => {
                  setSelectedDraftId(null); setEditingDraftId(null); setDraftToDelete(null); setDraftName(""); setRationCompositionRows([]); setManualBatchSizeKg("1000"); setDraftMessage("");
                  setCandidateIngredientRows([]); setBatchSizeKg("5000"); setRequirementPreview(null); setLastFormulationRequest(null); setWorkbenchBaseInclusions(null); setWorkbenchResult(null); setWorkbenchMessage("");
                  setFormulationMode("build");
                  setManualAnalysisResult(null); setManualAnalysisMessage("");
                  setCandidateMessage(""); setCandidateResult(null); setDraftMarketWeight(""); setTargetPricePerTon(""); setAutoBirdCount(""); setPage("formulation");
                }}>
                  <Wheat size={25} />
                  <span>ساخت جیره جدید</span>
                </button>
                <button type="button" className="dashboard-action dashboard-action-analysis" onClick={() => {
                  setSelectedDraftId(null); setEditingDraftId(null); setDraftToDelete(null); setDraftName(""); setRationCompositionRows([]); setManualBatchSizeKg("1000"); setDraftMessage("");
                  setCandidateIngredientRows([]); setBatchSizeKg("5000"); setRequirementPreview(null); setLastFormulationRequest(null); setWorkbenchBaseInclusions(null); setWorkbenchResult(null); setWorkbenchMessage("");
                  setFormulationMode("analyze");
                  setManualAnalysisResult(null); setManualAnalysisMessage("");
                  setCandidateMessage(""); setCandidateResult(null); setPage("formulation");
                }}>
                  <Beaker size={25} />
                  <span>تحلیل جیره موجود</span>
                </button>
              </div>
            </section>
          )}

          {page === "formulation" && (
            <section className="panel workspace-panel">
              <div className="panel-heading workspace-heading">
                <button type="button" className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50" onClick={() => setPage("dashboard")} aria-label="بازگشت به صفحه اصلی" title="بازگشت به صفحه اصلی">
                  <ChevronLeft size={19} />
                  <span>بازگشت</span>
                </button>
                <div className="min-w-0 flex-1">
                  <h3>{formulationMode === "analyze" ? "تحلیل جیره موجود" : "ساخت جیره جدید"}</h3>
                  <p>{formulationMode === "analyze" ? "ترکیب جیره را وارد کنید؛ سپس برای بررسی کفایت مواد مغذی، تحلیل را اجرا کنید." : "استاندارد گله، مواد اولیه و محدودیت‌های تولید را مشخص کنید تا موتور جیره جدید را محاسبه و سناریوها را مقایسه کند."}</p>
                </div>
                <span className="panel-icon">{formulationMode === "analyze" ? <Beaker size={18} /> : <Wheat size={18} />}</span>
              </div>
              <section className="candidate-launch-panel" aria-label={formulationMode === "analyze" ? "ورود اطلاعات جیره موجود" : "ورود اطلاعات ساخت جیره جدید"}>
                <div className="draft-section-heading"><strong>{formulationMode === "analyze" ? "ورود اطلاعات جیره موجود" : "ورود اطلاعات جیره"}</strong><span>{formulationMode === "analyze" ? "فرمول ثابت · بدون بهینه‌سازی" : "حل‌گر inclusion مواد را تعیین می‌کند"}</span></div>
                <div className="form-grid">
                  <p className="muted-note">{formulationMode === "analyze" ? "ابتدا مشخصات گله و مواد اولیه را تکمیل کنید؛ دکمه تحلیل در انتهای بخش ترکیب جیره قرار دارد." : "فقط مشخصات گله را وارد کنید؛ موتور نیازمندی‌ها و مواد اولیه واجد شرایط را از داده‌های تأییدشده سمت سرور resolve می‌کند. قیمت هدف هر تن اختیاری است."}</p>
                </div>
                {formulationMode === "build" && candidateMessage && <div className="inline-message"><Beaker size={17} />{candidateMessage}</div>}
                {false && formulationMode === "build" && candidateReadinessBlockers.length > 0 && (
                  <div className="notice-banner compact"><ShieldAlert size={18} /><div><strong>مسیر Candidate عملیاتی هنوز آماده نیست</strong><p>{candidateReadinessBlockers.join("؛ ")}</p><p>این فهرست مخصوص مسیر عملیاتی است؛ پیش‌نمایش پژوهشی به lot و policy تأییدشده نیاز ندارد، اما نشست و فضای کاری معتبر، منبع نیازمندی قابل resolve و پروفایل عددی As-fed مواد را لازم دارد.</p></div></div>
                )}
                {false && selectedCandidateLots.length === 0 && formulationMode === "build" && (
                  <>
                  <p className="muted-note">ثبت محموله برای پیش‌نمایش پژوهشی کاتالوگ‌محور لازم نیست؛ محموله و آنالیز تأییدشده فقط برای مسیر عملیاتی لازم است.</p>
                  <div className="row-actions">
                    <button type="button" className="secondary-button" onClick={() => { setPage("ingredients"); setShowIngredientForm(true); }}>
                      ثبت محموله و آنالیز (برای مسیر عملیاتی)
                    </button>
                    <button type="button" className="secondary-button" onClick={() => setPage("profiles")}>
                      بررسی منبع و پروفایل نیازها
                    </button>
                  </div>
                  </>
                )}
                <p className="muted-note">{formulationMode === "analyze" ? (manualAnalysisCanRun ? "ورودی‌ها آماده‌اند؛ با اجرای تحلیل، فرمول بدون تغییر ارزیابی می‌شود." : "برای تحلیل معتبر، سویه، سن، جنس، فاز، مواد و درصد ورود آن‌ها و شواهد ترکیب مغذی باید مشخص باشند. در صورت نبود داده معتبر، مورد نامشخص گزارش می‌شود و داده تخمینی جایگزین نخواهد شد.") : "موانع نمایش‌داده‌شده فقط مربوط به Candidate عملیاتی هستند؛ مسیر پژوهشی از کاتالوگ و پروفایل‌های صریحاً واردشده استفاده می‌کند و بدون محموله اجرا می‌شود."}</p>
              </section>
              <p className="muted-note">{formulationMode === "analyze" ? "در این مسیر، درصدهای واردشده ثابت می‌مانند؛ تأمین مواد مغذی تحلیل می‌شود و هزینه فقط در صورت وجود قیمت معتبر گزارش خواهد شد. هیچ بهینه‌سازی یا اصلاح خودکاری انجام نمی‌شود." : "مسیر پژوهشی از کاتالوگ، قیمت دستی و داده تغذیه‌ای صریحاً واردشده استفاده می‌کند و بدون محموله قابل اجراست؛ مسیر عملیاتی همچنان به تمام گیت‌های علمی و انبار نیاز دارد."}</p>
              {formulationMode === "build" && ["ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP", "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "INDIAN_RIVER", "ARIAN_BROILER", "COBB700", "COBB_700", "ROSS_708", "COBB800", "COBB_MVx500", "HUBBARD_EDGE", "HUBBARD_REDBRO", "HUBBARD_MINI"].includes(draftStrain) && <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>وضعیت اتصال این لاین</strong><p>{["ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP"].includes(draftStrain) ? "راهنمای عددی Ross 2022 عمومی است و پروفایل اختصاصی Ross 308 یا 308 AP محسوب نمی‌شود. برای جلوگیری از انتساب نادرست نیازها، تا تأیید تطبیق محصول، ساخت Candidate عملیاتی مسدود است؛ پیش‌نمایش پژوهشی فقط با نیازمندی‌های منبع‌دار resolve‌شده ممکن است." : ["ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS"].includes(draftStrain) ? "راهنمای عددی Arbor Acres موجود است، اما دامنه آن عمومی است و تطبیق دقیق با محصول Plus هنوز تأیید نشده است؛ ساخت Candidate عملیاتی مسدود می‌ماند؛ پیش‌نمایش پژوهشی فقط با نیازمندی‌های منبع‌دار resolve‌شده ممکن است." : draftStrain === "INDIAN_RIVER" ? "کاتالوگ مستقل ۲۰۲۲، چهار کلاس وزنی و فازهای تغذیه‌ای در بسته علمی موجود است؛ اتصال کامل به resolver نیازهای تغذیه‌ای و بانک تأیید منابع هنوز انجام نشده است. تا آن زمان ساخت Candidate عملیاتی با این انتخاب مسدود می‌ماند؛ پیش‌نمایش پژوهشی فقط با نیازمندی‌های منبع‌دار resolve‌شده ممکن است." : draftStrain === "ARIAN_BROILER" ? "راهنمای تغذیه‌ای مستقل آرین ۱۳۹۹ در کاتالوگ داخلی موجود است؛ این انتخاب دیگر به‌صورت خودکار به Ross 308 تبدیل نمی‌شود. اتصال منبع و تأیید آن در حال تکمیل است." : draftStrain === "ROSS_308_AP" ? "Ross 308 AP با صفحه رسمی محصول و سند تغذیه گوشتی 2022 به‌صورت پروفایل مستقل تأیید شده است؛ پوشش جزئی و وزن هدف دقیق 2,000 گرم مسدود است. ساخت Candidate عملیاتی و تولید مجاز نیست؛ پیش‌نمایش پژوهشی فقط در محدوده داده‌های عددی منبع و با هشدار عدم پوشش کامل قابل بررسی است." : draftStrain === "ARBOR_ACRES_BROILER_2022" ? "Arbor Acres Broiler عمومی با سند رسمی 2022 و سه جدول وزن مستقل تأیید شده است؛ وزن هدف دقیق 2,000 گرم و روزهای خارج از پوشش هر جدول مسدودند. ساخت جیره و تولید مجاز نیست." : draftStrain === "COBB_700" ? "Cobb 700 فقط برای تحلیل دقیق محدود با جدول p.7 و منبع undated تأیید شده است؛ روز 52 و داده‌های افزوده p.8/نسبت‌های p.9 خارج از تحلیل‌اند. ساخت جیره و تولید مجاز نیست." : draftStrain === "COBB800" ? "Cobb 800 فقط برای تحلیل محدود جدول p.20 منبع 2026 تأیید شده است؛ روز 50 مسدود، کلسیم و فسفر مرجع‌محور و نسبت‌های p.21 غیرقیدی هستند. ساخت جیره و تولید مجاز نیست." : draftStrain === "COBB700" ? "شناسه قدیمی Cobb700 به پروفایل canonical COBB_700 نگاشت نشده است؛ آن را از انتخابگر canonical انتخاب کنید." : "این لاین در رجیستری شناخته شده است، اما پروفایل عددی مستقل و تأییدشده برای فرمولاسیون در نسخه عملیاتی موجود نیست؛ هیچ پروکسی خودکاری اعمال نمی‌شود."}</p></div></div>}
              <form onSubmit={handleSaveFormulaDraft}>
                <div className="form-grid draft-name-row">
                  <label>{formulationMode === "build" ? "نام گله / یادداشت (اختیاری برای ساخت)" : "نام جیره / نام گله"}<input value={draftName} onChange={(event) => setDraftName(event.target.value)} maxLength={120} placeholder="مثلاً گله سالن ۲ ـ دوره پرورش آذر" required={formulationMode === "analyze"} /></label>
                </div>

                <details className="analysis-step-card analysis-step-profile" open={formulationMode === "build"}>
                  <summary><span className="analysis-step-index">۰۱</span><span className="analysis-step-copy"><strong>مشخصات گله و استاندارد</strong><small>سویه، سن، جنسیت و مرحله پرورش</small></span><span className="analysis-step-state">برای باز کردن کلیک کنید</span></summary>
                  <div className="analysis-step-body">
                <div className="form-grid">
                  <label>سویه / لاین<select value={draftStrain} onChange={(event) => {
                    setDraftStrain(event.target.value);
                    setRequirementPreview(null);
                    setCandidateResult(null);
                    setCandidateMessage("");
                    setManualAnalysisResult(null);
                    setManualAnalysisMessage("");
                  }}>
                    <optgroup label="منبع رسمی متصل؛ تحلیل فقط در محدوده داده تأییدشده">
                      <option value="COBB500">Cobb 500 · تحلیل محدود</option>
                      <option value="COBB_700">Cobb 700 · منبع رسمی undated، تحلیل محدود</option>
                      <option value="COBB800">Cobb 800 · منبع رسمی 2026، تحلیل محدود</option>
                      <option value="HUBBARD_EFFICIENCY_PLUS">Hubbard Efficiency Plus · تحلیل محدود</option>
                      <option value="ROSS_BROILER_2022">Ross Broiler عمومی 2022 · تحلیل محدود</option>
                      <option value="ROSS_308">Ross 308 · منبع رسمی 2022</option>
                      <option value="ROSS_308_AP">Ross 308 AP · منبع رسمی 2022</option>
                      <option value="ROSS_708">Ross 708 · منبع رسمی 2022</option>
                      <option value="ARBOR_ACRES_PLUS">Arbor Acres Plus · منبع رسمی 2022</option>
                      <option value="ARBOR_ACRES_BROILER_2022">Arbor Acres Broiler عمومی · منبع رسمی 2022</option>
                      <option value="ARBOR_ACRES_PLUS_S">Arbor Acres Plus S · منبع رسمی 2022</option>
                    </optgroup>
                    <optgroup label="منبع یا اتصال عملیاتی نیازمند تکمیل؛ پیش‌نمایش با هشدار">
                      <option value="INDIAN_RIVER">Indian River (Lohmann Indian River)</option>
                      <option value="ARIAN_BROILER">آرین گوشتی (پروفایل مستقل ۱۳۹۹)</option>
                    </optgroup>
                    <optgroup label="لاین‌های ثبت‌شده؛ منبع عددی مستقل گوشتی هنوز تأیید نشده">
                      <option value="HUBBARD_EDGE">Hubbard EDGE</option>
                      <option value="HUBBARD_REDBRO">Hubbard REDBRO (راهنمای گوشتی تأییدنشده)</option>
                      <option value="HUBBARD_MINI">Hubbard MINI (دامنه سند گوشتی تأییدنشده)</option>
                      <option value="COBB_MVx500">Cobb MVx500 (پژوهشی؛ فاقد مشخصات تغذیه‌ای مستقل)</option>
                    </optgroup>
                  </select></label>
                  <label>سن گله (روز)<input type="number" min="1" max="70" value={draftAge} onChange={(event) => setDraftAge(event.target.value)} required /></label>
                  <label>جنسیت<select value={draftSex} onChange={(event) => setDraftSex(event.target.value as typeof draftSex)}><option value="mixed">مخلوط</option><option value="male">نر</option><option value="female">ماده</option><option value="as_hatched">As-hatched</option></select></label>
                  {formulationMode === "analyze" && <label>مرحله پرورش<select value={draftPhase} onChange={(event) => setDraftPhase(event.target.value)}><option value="pre_starter">پری‌استارتر (نیازمند پروفایل اختصاصی)</option><option value="starter">آغازین / Starter</option><option value="grower">رشد / Grower</option><option value="grower_1">رشد ۱ / Grower 1</option><option value="grower_2">رشد ۲ / Grower 2</option><option value="finisher">پایانی / Finisher</option><option value="finisher_1">پایانی ۱ / Finisher 1</option><option value="finisher_2">پایانی ۲ / Finisher 2</option><option value="finisher_3">پایانی ۳ / Finisher 3</option></select></label>}
                  {formulationMode === "analyze" && <label>دقت گرد کردن درصد ورود<select value={draftDecimals} onChange={(event) => setDraftDecimals(event.target.value)}><option value="5">۵ رقم اعشار</option><option value="6">۶ رقم اعشار</option><option value="7">۷ رقم اعشار</option><option value="8">۸ رقم اعشار</option></select></label>}
                </div>
                {formulationMode === "analyze" && <p className="muted-note">فازهای چندمرحله‌ای مانند Grower 1/2 و Finisher 1/2/3 فقط زمانی قابل اجرا هستند که پروفایل همان سویه، جنس، سن و وزن بازار آن‌ها را پوشش دهد؛ نام فاز به‌تنهایی نیاز تغذیه‌ای را تعیین نمی‌کند.</p>}
                {formulationMode === "analyze" && draftPhase === "pre_starter" && <p className="muted-note">پری‌استارتر فقط با پروفایل تغذیه‌ای تأییدشده برای همین سویه، جنس و سن فعال می‌شود؛ استاندارد Starter به‌صورت خودکار جایگزین آن نخواهد شد.</p>}
                <div className="form-grid source-context-grid">
                  <label>{formulationMode === "build" ? "وزن هدف بازار (گرم، اختیاری)" : "وزن هدف کشتار (گرم)"}<input type="number" min="500" max="8000" value={draftMarketWeight} onChange={(event) => setDraftMarketWeight(event.target.value)} /></label>
                  {formulationMode === "analyze" && draftStrain === "INDIAN_RIVER" && <>
                    <label>نوع پروفایل تغذیه‌ای Indian River<select value={indianRiverProfileKind} onChange={(event) => {
                      setIndianRiverProfileKind(event.target.value as typeof indianRiverProfileKind);
                      setIndianRiverProfileCode("");
                    }}><option value="standard_corn_wheat_soy">استاندارد ذرت / گندم / سویا</option><option value="all_plant_protein_based">تماماً گیاهی (All Plant Protein)</option></select></label>
                    <label>کلاس وزن مرجع<select value={indianRiverProfileCode} onChange={(event) => setIndianRiverProfileCode(event.target.value)}>
                      <option value="">انتخاب خودکار بر اساس وزن هدف</option>
                      {indianRiverProfileKind === "standard_corn_wheat_soy" ? <>
                        <option value="IR_STD_LE_2KG">تا ۲ کیلوگرم</option>
                        <option value="IR_STD_2_0_TO_3_5KG">۲ تا ۳.۵ کیلوگرم</option>
                        <option value="IR_STD_GT_3_5KG">بیش از ۳.۵ کیلوگرم</option>
                      </> : <option value="IR_ALL_PLANT_1_7_TO_3_5KG">تماماً گیاهی · ۱.۷ تا ۳.۵ کیلوگرم</option>}
                    </select></label>
                    <p className="muted-note">جداول تغذیه‌ای Indian River بر مبنای As-hatched و اسیدهای آمینه SID هستند؛ فاز از سن گله و جدول مرجع تعیین می‌شود. انتخاب جنسیت یا فاز دستی، اعداد منبع را تغییر نمی‌دهد.</p>
                  </>}
                  {draftStrain === "COBB500" && <label>طبقه بازار Cobb<select value={draftMarketClass} onChange={(event) => setDraftMarketClass(event.target.value)}><option value="medium_large">متوسط / درشت</option><option value="small">کوچک</option></select></label>}
                  <label>{formulationMode === "build" ? "میانگین وزن زنده فعلی (گرم)" : "وزن زنده فعلی (گرم)"}<input type="number" min="50" max="8000" value={draftLiveWeight} required={formulationMode === "build"} onChange={(event) => setDraftLiveWeight(event.target.value)} placeholder="برای NASEM 14-3 لازم است" /></label>
                  {formulationMode === "analyze" && draftStrain !== "INDIAN_RIVER" && <label>مبنای اسیدهای آمینه<select value={draftDigestibilityPreference} onChange={(event) => setDraftDigestibilityPreference(event.target.value)}><option value="auto">پیش‌فرض منبع سویه</option><option value="SID">SID</option><option value="digestible">قابل‌هضم (Digestible)</option><option value="total">کل (Total)</option></select></label>}
                  {formulationMode === "analyze" && <label className="checkbox-field"><input type="checkbox" checked={earlyDeveloping} onChange={(event) => setEarlyDeveloping(event.target.checked)} />گله با دامنه رشد Early-developing</label>}
                  {draftStrain === "ARIAN" && <label className="checkbox-field"><input type="checkbox" checked={arianProxyAcknowledged} onChange={(event) => setArianProxyAcknowledged(event.target.checked)} />تأیید می‌کنم که Ross 308 فقط Proxy است، نه استاندارد رسمی آرین</label>}
                </div>
                {formulationMode === "analyze" && <div className="panel-footer source-actions"><span className="muted-note">ابتدا منبع و دامنه سویه بررسی می‌شود؛ ذخیره پیش‌نویس به‌تنهایی محاسبه نیست.</span><button type="button" className="secondary-button" onClick={handleResolveRequirements}>بررسی منبع نیازمندی‌ها</button></div>}
                {formulationMode === "analyze" && requirementPreview && <div className="source-preview">
                  <div className="draft-section-heading"><strong>نتیجه انتخاب منبع</strong><span>{requirementPreview.status}</span></div>
                  {requirementPreview.detail && <p className="muted-note">{typeof requirementPreview.detail === "string" ? requirementPreview.detail : JSON.stringify(requirementPreview.detail)}</p>}
                  {requirementPreview.missing_nutrients?.length > 0 && <p className="muted-note">نیازمندی‌های فاقد منبع واجد شرایط: {requirementPreview.missing_nutrients.join("، ")}</p>}
                  {requirementPreview.ambiguous_nutrients?.length > 0 && <p className="muted-note">برای این مواد مغذی بیش از یک منبع هم‌اولویت منطبق وجود دارد: {requirementPreview.ambiguous_nutrients.join("، ")}. تا تعیین اولویت معتبر، موتور اجازه انتخاب خودکار نمی‌دهد.</p>}
                  {requirementPreview.preview_only && <p className="muted-note">این فقط پیش‌نمایش انتخاب منبع است. {requirementPreview.source_gates_passed ? "تأیید علمی منبع و پوشش کامل نیازمندی‌ها برقرار است؛ آمادگی ساخت جیره همچنان به سایر گیت‌های عملیاتی وابسته است." : requirementPreview.analysis_source_gates_passed ? "منبع برای تحلیل دقیق همین فرمول تأیید شده است، اما پوشش کلی آن جزئی است؛ پیش‌نمایش پژوهشی فقط با قیود مشترک قابل استفاده و فهرست نیازمندی‌های نامشخص ممکن است و مجوز Candidate عملیاتی/تولید نیست." : "منبع هنوز در وضعیت پیش‌نویس/نیازمند بازبینی است؛ فقط پیش‌نمایش پژوهشی با داده‌های عددی قابل resolve و هشدار صریح مجاز است، نه Candidate عملیاتی یا تولید."}</p>}
                  {!online && requirementPreview.offline_cached_at && <p className="muted-note">حالت آفلاین: snapshot منبع در {formatPersianDate(requirementPreview.offline_cached_at)} بررسی شده است؛ وضعیت نسخه و منبع از آن زمان قابل بازبینی زنده نیست.</p>}
                  {requirementPreview.source_gates_passed && !sourceSnapshotFresh && <p className="field-error">Snapshot تأیید منبع بیش از ۷ روز عمر دارد یا تاریخ آن نامعتبر است؛ پیش از اجرا دوباره آنلاین منبع را بررسی کنید.</p>}
                  {requirementPreview.server_enforced_inclusion_policy !== true && <p className="field-error">سیاست نسخه‌دار و تأییدشده محدودیت مصرف مواد اولیه هنوز در سرور پیاده‌سازی و تأیید نشده است. تا آن زمان بهینه‌سازی جیره مسدود است؛ حدهای ۰ تا ۱ صرفاً مقدار پیش‌فرض نرم‌افزاری‌اند و حد ایمن علمی محسوب نمی‌شوند.</p>}
                  {requirementPreview.warnings?.map((warning: string, index: number) => <p className="muted-note" key={index}>{warning}</p>)}
                  {requirementPreview.decisions?.map((decision: any) => <div className="source-decision" key={decision.nutrient_id}>
                    <strong>{decision.nutrient_id}</strong>
                    <span>{decision.evidence_class === "breeder_recommendation" ? "توصیه شرکت اصلاح‌کننده" : "NASEM با دامنه محدود"}</span>
                    {decision.value_redacted ? (
                      <small>مقادیر عددی تا تأیید علمی نسخه منبع و تکمیل پوشش دامنه نمایش داده نمی‌شوند.</small>
                    ) : (
                      <>
                        <small>مقدار: {decision.value?.toLocaleString("fa-IR")} {decision.unit} · مبنا: {decision.basis} · قابلیت هضم: {decision.digestibility_system}</small>
                        <small>حد پایین: {decision.lower_value ?? "—"} · هدف: {decision.target_value ?? "—"} · حد بالا: {decision.upper_value ?? "—"} · نقش: {decision.constraint_role}</small>
                      </>
                    )}
                    <small>{decision.source_id} · نسخه {decision.source_version} · پوشش: {decision.coverage_status}</small>
                    <small>{decision.source_locator}</small>
                    <small>وضعیت: {decision.approval_status === "approved" && decision.source_version_approval_status === "approved" && decision.strain_profile_approval_status === "approved" ? "تأیید علمی" : "پیش‌نویس / نیازمند بازبینی"}</small>
                  </div>)}
                </div>}
                  </div>
                </details>
                {false && formulationMode === "build" && (
                  <details className="analysis-step-card analysis-step-composition">
                    <summary><span className="analysis-step-index">۰۲</span><span className="analysis-step-copy"><strong>ورودی‌های دستی اختیاری</strong><small>برای سناریوی پژوهشی یا محدودکردن مواد؛ برای ساخت خودکار لازم نیست</small></span><span className="analysis-step-state">{candidateIngredientRows.length.toLocaleString("fa-IR")} ماده</span></summary>
                    <div className="analysis-step-body">
                      <p className="muted-note">در این مسیر، حل‌گر درصد ورود مواد را تعیین می‌کند؛ وزن و درصد دستی وارد نکنید. قیمت هر کیلو ماده به شکل خریداری‌شده (As-fed) را به تومان وارد کنید. برای هر ماده، پروفایل تغذیه‌ای عددی As-fed لازم است. اطلاعات دستی فقط برای پیش‌نمایش پژوهشی استفاده می‌شود و تأیید آزمایشگاهی یا مجوز تولید نیست.</p>
                      <div className="row-actions">
                        <button type="button" className="secondary-button" onClick={() => void handleResolveRequirements()} disabled={authWorkspaceLoading || !online || !session?.access_token || !workspace?.tenantId}>بررسی منبع نیازهای همین سویه و سن</button>
                        <span className="muted-note">{requirementPreview ? `وضعیت منبع: ${requirementPreview.status} · ${(requirementPreview.decisions ?? []).length} قید عددی · ${profileSources.length} نسخه منبع` : "منبع نیازها هنوز در این نشست بارگذاری نشده است."}</span>
                      </div>
                      <RationCompositionEditor
                        catalog={ingredientCatalog}
                        batchSizeKg={1000}
                        rows={candidateIngredientRows}
                        selectionOnly
                        onBatchSizeChange={() => undefined}
                        onRowsChange={(rows) => {
                          setCandidateIngredientRows(rows);
                          setCandidateResult(null);
                          setCandidateMessage("");
                        }}
                        onCustomIngredientAdd={persistCandidateCustomIngredient}
                        disabled={candidateLoading}
                      />
                      <TenantIngredientManager
                        records={tenantIngredientManagerRecords.filter((record) => candidateIngredientRows.some((row) => row.ingredientId === record.code))}
                        canManage={!workspace || ["owner", "nutritionist", "farm_manager"].includes(workspace.role)}
                        online={online}
                        collapsedByDefault={true}
                        canSyncLocal={Boolean(workspace?.tenantId && online)}
                        onSync={async (record) => { await syncLocalTenantIngredient(record); }}
                        onSave={(record, changes) => updateManagedTenantIngredient(record, changes, "updated")}
                        onArchive={archiveTenantIngredient}
                        onRestore={restoreTenantIngredient}
                        onLoadHistory={loadTenantIngredientHistory}
                      />
                    </div>
                  </details>
                )}
                <section className="candidate-launch-panel">
                  {formulationMode === "build" && (
                    <div className="candidate-launch-card">
                      <div className="draft-section-heading"><strong>ساخت خودکار جیره</strong><span>انتخاب مواد و محموله‌ها با موتور</span></div>
                      <p className="muted-note">سویه، سن و وزن زنده را مشخص کنید. وزن هدف و قیمت هدف اختیاری‌اند. موتور مواد اولیه و واریانت‌های واجد شرایط را از داده‌های تأییدشده انتخاب می‌کند؛ نیازی به انتخاب دستی مواد نیست.</p>
                      <label>تعداد قطعه (اختیاری؛ ثبت در مشخصات گله)<input aria-label="تعداد قطعه" type="number" min="1" step="1" value={autoBirdCount} onChange={(event) => { setAutoBirdCount(event.target.value); setCandidateResult(null); setCandidateMessage(""); }} placeholder="اختیاری" /></label>
                      <label>قیمت هدف هر تن (ریال، اختیاری)<input aria-label="قیمت هدف هر تن" type="number" min="1" step="any" value={targetPricePerTon} onChange={(event) => { setTargetPricePerTon(event.target.value); setCandidateResult(null); setCandidateMessage(""); }} placeholder="بدون هدف قیمت" /></label>
                      <button type="button" className="primary-button" disabled={candidateLoading || !online || !apiBaseUrl || !session?.access_token || !workspace?.tenantId} onClick={() => void handleRunAutoCandidate()}>
                        {candidateLoading ? "در حال بررسی داده‌ها و ساخت جیره..." : "ساخت جیره خودکار"}
                      </button>
                      {candidateMessage && <p className="inline-message" role="status">{candidateMessage}</p>}
                    </div>
                  )}
                    {false && formulationMode === "build" && (
                    <details className="analysis-step-card analysis-step-lots">
                    <summary><span className="analysis-step-index">۰۳</span><span className="analysis-step-copy"><strong>محموله‌های واقعی برای مسیر عملیاتی</strong><small>فقط برای Candidate عملیاتی؛ نیازمند آنالیز و تأیید lot</small></span><span className="analysis-step-state">{selectedCandidateLots.length.toLocaleString("fa-IR")} انتخاب‌شده</span></summary>
                    <div className="analysis-step-body">
                    <div className="draft-section-heading"><strong>انتخاب محموله‌های قابل استفاده</strong><span>{selectedCandidateLots.length.toLocaleString("fa-IR")} ماده انتخاب‌شده</span></div>
                    <p className="muted-note">محموله، خرید/بار واقعی یک ماده با آنالیز و قیمت مستقل است. این بخش فقط برای Candidate عملیاتی است؛ برای پیش‌نمایش پژوهشی از کاتالوگ و قیمت دستی در بخش قبل استفاده کنید و نیازی به lot ندارید.</p>
                    {formulationMode === "build" && (
                      <>
                        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-dashed border-cyan-200 bg-cyan-50/60 p-3">
                          <span className="min-w-0 flex-1 text-sm text-slate-700">ثبت محموله جدید ذرت، کنجاله سویا و سایر مواد از کاتالوگ</span>
                          <button type="button" className="primary-button" aria-expanded={showQuickLotForm}
                            onClick={() => { setShowQuickLotForm((value) => !value); setQuickLotMessage(""); }}>
                            <Plus size={16} /> {showQuickLotForm ? "بستن فرم" : "افزودن محموله"}
                          </button>
                        </div>
                        {showQuickLotForm && <div className="ingredient-form">
                          <label>ماده اولیه
                            <select aria-label="ماده محموله جدید" value={quickLotIngredientId}
                              onChange={(event) => setQuickLotIngredientId(event.target.value)} required>
                              {lotCreationCatalog.map((item) => <option key={item.ingredient_id} value={item.ingredient_id}>{item.canonical_name}</option>)}
                            </select>
                          </label>
                          <label>کد محموله / Lot
                            <input aria-label="کد محموله جدید" value={quickLotCode} onChange={(event) => setQuickLotCode(event.target.value)}
                              maxLength={100} required placeholder="مثلاً MAIZE-1405-01" />
                          </label>
                          <label>تأمین‌کننده (اختیاری)
                            <input value={quickLotSupplier} onChange={(event) => setQuickLotSupplier(event.target.value)} maxLength={160} />
                          </label>
                          <label>قیمت هر کیلوگرم (اختیاری)
                            <input aria-label="قیمت محموله جدید" type="number" min="0.001" step="any" value={quickLotPrice}
                              onChange={(event) => setQuickLotPrice(event.target.value)} placeholder="قیمت واقعی محموله" />
                          </label>
                          <div className="form-actions">
                            <button type="button" className="secondary-button" onClick={() => setShowQuickLotForm(false)}>انصراف</button>
                            <button type="button" className="primary-button" disabled={quickLotSaving || !quickLotCode.trim()} onClick={() => void handleAddLotFromAnalysis()}>
                              {quickLotSaving ? "در حال ثبت..." : "ثبت و انتخاب محموله"}
                            </button>
                          </div>
                        </div>}
                        {quickLotMessage && <p className="inline-message" role="status">{quickLotMessage}</p>}
                      </>
                    )}
                    <div className="analysis-accordion-list">
                        {candidateIngredientGroups.map(([category, rows], groupIndex) => (
                          <details className="analysis-accordion" key={category} open={groupIndex === 0}>
                            <summary><span>{category}</span><small>{rows.length.toLocaleString("fa-IR")} محموله · {rows.filter(({ lot }) => selectedLotIds.includes(lot.id)).length.toLocaleString("fa-IR")} انتخاب‌شده</small></summary>
                            <div className="candidate-lot-list">
                              {rows.length === 0 && <p className="muted-note">برای تحلیل علمی، هنوز محموله‌ای با آنالیز معتبر در این دسته موجود نیست؛ ثبت ماده در ترکیب جیره به محموله وابسته نیست.</p>}
                              {rows.map(({ lot, reason }) => {
                                const selected = selectedLotIds.includes(lot.id);
                                const duplicate = selectedCandidateLots.some((item) => item.id !== lot.id && item.ingredientId === lot.ingredientId);
                                const blockingReason = reason;
                                const disabled = duplicate;
                                return <label className="candidate-lot-row" key={lot.id}>
                                  <input type="checkbox" checked={selected} disabled={disabled && !selected}
                                    onChange={(event) => {
                                      setCandidateResult(null); setCandidateMessage("");
                                      setLastFormulationRequest(null); setWorkbenchBaseInclusions(null); setWorkbenchPriceOverrides({}); setWorkbenchResult(null); setWorkbenchMessage("");
                                      setManualAnalysisResult(null); setManualAnalysisMessage("");
                                      setSelectedLotIds((current) => event.target.checked
                                        ? [...current.filter((id) => ingredients.find((item) => item.id === id)?.ingredientId !== lot.ingredientId), lot.id]
                                        : current.filter((id) => id !== lot.id));
                                    }} />
                                  <span className="candidate-lot-main"><strong>{lot.ingredientName}</strong><small>{lot.lotCode} · {lot.supplierName || "تأمین‌کننده ثبت‌نشده"} · {lot.originCountry || "مبدأ ثبت‌نشده"}</small><small>{blockingReason || (duplicate ? "از این ماده اولیه یک محموله دیگر انتخاب شده است." : "آماده استفاده در Candidate")}</small></span>
                                  <span className="candidate-lot-price">{lot.pricePerKg?.toLocaleString("fa-IR") ?? "—"} {lot.currency}</span>
                                </label>;
                              })}
                            </div>
                          </details>
                        ))}
                      </div>
                    </div>
                    </details>
                    )}
                    {false && formulationMode === "build" && selectedCurrencies.length > 1 && <p className="field-error">واحد پول قیمت تمام محموله‌های انتخاب‌شده باید یکسان باشد.</p>}
                    {false && formulationMode === "build" && selectedCandidateLots.length > 0 && (
                      <div className="draft-section">
                        <div className="draft-section-heading"><strong>هدف اقتصادی و دسترسی مواد</strong><span>اختیاری</span></div>
                        <div className="form-grid">
                          <label>سقف قیمت هر کیلو ({selectedCurrencies[0] ?? "واحد پول"})
                            <input type="number" min="0" step="any" value={targetPricePerKg} onChange={(event) => { setTargetPricePerKg(event.target.value); setCandidateResult(null); setCandidateMessage(""); setWorkbenchResult(null); setWorkbenchMessage(""); }} placeholder="بدون سقف قیمت" />
                          </label>
                          <label>بودجه کل بچ ({selectedCurrencies[0] ?? "واحد پول"})
                            <input type="number" min="0" step="any" value={totalBudget} onChange={(event) => { setTotalBudget(event.target.value); setCandidateResult(null); setCandidateMessage(""); setWorkbenchResult(null); setWorkbenchMessage(""); }} placeholder="اختیاری" />
                          </label>
                          <label>وزن بچ (کیلوگرم)
                            <input type="number" min="0" step="any" value={batchSizeKg} onChange={(event) => { setBatchSizeKg(event.target.value); setCandidateResult(null); setCandidateMessage(""); setWorkbenchResult(null); setWorkbenchMessage(""); }} />
                          </label>
                          <label>حداکثر افزایش هزینه گزینه متعادل نسبت به اقتصادی (%)
                            <input type="number" min="0" max="100" step="0.5" value={balancedMaxPricePremiumPct} onChange={(event) => { setBalancedMaxPricePremiumPct(event.target.value); setCandidateResult(null); setCandidateMessage(""); }} />
                          </label>
                        </div>
                        <p className="muted-note">سقف قیمت و بودجه، قید سخت هستند. اگر با حفظ نیازهای تغذیه‌ای قابل دستیابی نباشند، موتور وضعیت عدم امکان را گزارش می‌کند و استاندارد را کاهش نمی‌دهد.</p>
                        <strong>مواد ناموجود در این سناریو</strong>
                        {selectedCandidateLots.map((lot) => (
                          <label className="candidate-lot-row" key={lot.id}>
                            <input type="checkbox" checked={unavailableIngredientIds.includes(lot.ingredientId)} onChange={(event) => { setUnavailableIngredientIds((current) => event.target.checked ? [...new Set([...current, lot.ingredientId])] : current.filter((id) => id !== lot.ingredientId)); setCandidateResult(null); setCandidateMessage(""); setLastFormulationRequest(null); setWorkbenchBaseInclusions(null); setWorkbenchResult(null); setWorkbenchMessage(""); }} />
                            <span className="candidate-lot-main"><strong>{lot.ingredientName}</strong><small>در صورت انتخاب، این ماده از کل مسئله حذف و تمام جیره دوباره بهینه‌سازی می‌شود.</small></span>
                          </label>
                        ))}
                      </div>
                    )}
                    {formulationMode === "analyze" && (
                      <details open className="analysis-step-card analysis-step-composition">
                        <summary><span className="analysis-step-index">۰۳</span><span className="analysis-step-copy"><strong>ترکیب مواد اولیه جیره</strong><small>افزودن مواد و ورود وزن یا درصد هر ماده</small></span><span className="analysis-step-state">{rationCompositionRows.length.toLocaleString("fa-IR")} ماده</span></summary>
                        <div className="analysis-step-body">
                      <div className="candidate-result analysis-formula-editor">
                        <div className="draft-section-heading"><strong>ترکیب جیره موجود</strong><span>ورود بر اساس وزن یا درصد</span></div>
                        <p className="muted-note">وزن بچ را مشخص کنید. با تغییر وزن هر ماده، درصد آن و با تغییر درصد، وزن آن به‌صورت خودکار محاسبه می‌شود. هیچ مقداری در فرمول اصلی نرمال یا اصلاح نمی‌شود.</p>
                        <p className="muted-note">وزن‌ها بر مبنای کیلوگرم محصول به‌صورت as-fed هستند. برای افزودنی‌های دوزمحور (مانند FTU، CFU یا mL/ton)، واحد مصرف و در صورت نیاز چگالی باید در مشخصات معتبر همان محصول تعریف شده باشد؛ تبدیل حدسی انجام نمی‌شود.</p>
                        <RationCompositionEditor
                          onBack={() => setPage("dashboard")}
                          catalog={ingredientCatalog}
                          batchSizeKg={Number(manualBatchSizeKg)}
                          rows={rationCompositionRows}
                          onBatchSizeChange={(value) => setManualBatchSizeKg(Number.isFinite(value) ? String(value) : "")}
                          onRowsChange={(rows) => {
                            setRationCompositionRows(rows);
                            setManualAnalysisResult(null);
                          }}
                          onCustomIngredientAdd={async (item) => {
                            const tenantId = workspace?.tenantId ?? "local-only";
                            const scientificStatus = Object.values(item.nutrient_profile ?? {}).some((entry: any) => entry && typeof entry === "object" && typeof entry.value === "number") ? "awaiting_review" : "nutrient_profile_missing";
                            const updatedAt = new Date().toISOString();
                            const existingTenantRecord = tenantIngredientRecords.find((record) => record.code === item.ingredient_id);
                            if (existingTenantRecord) {
                              await updateManagedTenantIngredient(existingTenantRecord, {
                                grade: item.grade ?? existingTenantRecord.grade,
                                manufacturer: item.manufacturer ?? existingTenantRecord.manufacturer,
                                sku: item.sku ?? existingTenantRecord.sku,
                                aliases: [...new Set([...(existingTenantRecord.aliases ?? []), ...(item.aliases ?? [])])],
                                nutrient_profile: { ...(existingTenantRecord.nutrient_profile ?? {}), ...(item.nutrient_profile ?? {}) },
                                scientific_status: scientificStatus
                              }, "updated");
                              setManualAnalysisMessage("آنالیز دستی ماده در پروفایل اختصاصی فضای کاری ذخیره شد؛ وضعیت آن در انتظار بررسی علمی است.");
                              return;
                            }
                            await localDb.ingredients.put({
                              id: item.ingredient_id, tenantId, name: item.canonical_name,
                              category: item.ingredient_group, grade: item.grade ?? null,
                              manufacturer: item.manufacturer ?? null, sku: item.sku ?? null,
                              aliases: item.aliases ?? [], nutrientProfile: item.nutrient_profile ?? {},
                              archivedAt: null, recordVersion: 1, scientificStatus, updatedAt
                            });
                            let cloudRow: Record<string, any> | null = null;
                            if (workspace?.tenantId && supabase && online) {
                              const { data, error } = await supabase.from("tenant_ingredients").insert({
                                tenant_id: workspace.tenantId, ingredient_code: item.ingredient_id,
                                canonical_name: item.canonical_name, ingredient_group: item.ingredient_group,
                                grade: item.grade ?? null, manufacturer: item.manufacturer ?? null,
                                sku: item.sku ?? null, aliases: item.aliases ?? [],
                                nutrient_profile: item.nutrient_profile ?? {}, scientific_status: scientificStatus
                              }).select("tenant_ingredient_id,record_version,archived_at,created_at,updated_at").single();
                              if (!error && data) cloudRow = data as Record<string, any>;
                            }
                            const managedRecord: ManagedTenantIngredient = {
                              id: item.ingredient_id, serverId: cloudRow?.tenant_ingredient_id ?? null,
                              code: item.ingredient_id, name: item.canonical_name, category: item.ingredient_group,
                              grade: item.grade ?? null, manufacturer: item.manufacturer ?? null, sku: item.sku ?? null,
                              aliases: item.aliases ?? [], nutrient_profile: item.nutrient_profile ?? {},
                              scientific_status: scientificStatus, archived_at: cloudRow?.archived_at ?? null,
                              record_version: Number(cloudRow?.record_version ?? 1), created_at: cloudRow?.created_at ?? updatedAt,
                              updated_at: cloudRow?.updated_at ?? updatedAt, cloud: Boolean(cloudRow)
                            };
                            await localDb.ingredients.put({
                              id: item.ingredient_id, tenantId, name: item.canonical_name, category: item.ingredient_group,
                              grade: item.grade ?? null, manufacturer: item.manufacturer ?? null, sku: item.sku ?? null,
                              aliases: item.aliases ?? [], nutrientProfile: item.nutrient_profile ?? {},
                              archivedAt: null, recordVersion: managedRecord.record_version ?? 1,
                              scientificStatus, serverId: managedRecord.serverId ?? null, cloud: managedRecord.cloud,
                              updatedAt
                            });
                            if (!managedRecord.cloud) {
                              const historyKey = `tenantIngredientHistory:${tenantId}:${item.ingredient_id}`;
                              await localDb.settings.put({
                                key: historyKey,
                                value: [{
                                  revision_id: crypto.randomUUID(), record_version: 1, change_kind: "created",
                                  snapshot: {
                                    canonical_name: item.canonical_name, ingredient_group: item.ingredient_group,
                                    grade: item.grade ?? null, manufacturer: item.manufacturer ?? null,
                                    sku: item.sku ?? null, aliases: item.aliases ?? [],
                                    nutrient_profile: item.nutrient_profile ?? {}, scientific_status: scientificStatus,
                                    archived_at: null
                                  },
                                  changed_at: updatedAt
                                } satisfies TenantIngredientRevision]
                              });
                            }
                            setTenantIngredientRecords((current) => [managedRecord, ...current.filter((row) => row.code !== item.ingredient_id)]);
                            setManualAnalysisMessage(cloudRow
                              ? "ماده در فهرست اختصاصی فضای کاری ذخیره شد؛ پروفایل تغذیه‌ای آن هنوز تأیید نشده است."
                              : "ماده در حافظه محلی این دستگاه ذخیره شد؛ برای دسترسی روی دستگاه‌های دیگر، ذخیره ابری لازم است.");
                            setIngredientCatalog((current) => current.some((row) => row.ingredient_id === item.ingredient_id)
                              ? current : [...current, item]);
                          }}
                          disabled={manualAnalysisLoading}
                        />
                        <TenantIngredientManager
                          records={tenantIngredientManagerRecords}
                          canManage={!workspace || ["owner", "nutritionist", "farm_manager"].includes(workspace.role)}
                          online={online}
                          collapsedByDefault={manualIncludedCompositionRows.length === 0 || manualIncludedCompositionRows.every(({ row }) => {
                            const record = tenantIngredientManagerRecords.find((item) => item.code === row.ingredientId);
                            return Object.entries(record?.nutrient_profile ?? {}).some(([key, entry]: [string, any]) =>
                              analysisNutrientProfileKeys.has(key) && entry && typeof entry === "object"
                              && Number.isFinite(Number(entry.value)) && entry.basis === "as_fed"
                            );
                          })}
                          canSyncLocal={Boolean(workspace?.tenantId && online)}
                          onSync={async (record) => { await syncLocalTenantIngredient(record); }}
                          onSave={(record, changes) => updateManagedTenantIngredient(record, changes, "updated")}
                          onArchive={archiveTenantIngredient}
                          onRestore={restoreTenantIngredient}
                          onLoadHistory={loadTenantIngredientHistory}
                        />
                        <div className="mt-3 flex flex-wrap items-center gap-3">
                          <button type="button" className="secondary-button" onClick={() => void saveRationCompositionToWorkspace()}
                            disabled={!workspace?.tenantId || !online || manualAnalysisLoading}>ذخیره ترکیب در فضای کاری</button>
                          {rationCompositionCloudMessage && <span className="muted-note">{rationCompositionCloudMessage}</span>}
                        </div>
                        <p className="muted-note mt-2">مواد شخصی با اتصال آنلاین در فهرست اختصاصی فضای کاری ذخیره می‌شوند؛ در حالت آفلاین نسخه محلی باقی می‌ماند. ثبت ماده یا آنالیز گزارش‌شده توسط کاربر به‌تنهایی تأیید علمی نیست.</p>
                        <button type="button" className="primary-button" disabled={manualAnalysisLoading || !Number.isFinite(manualBatchSize) || manualBatchSize <= 0 || manualIncludedCompositionRows.length === 0 || !Number.isFinite(manualPercentageTotal) || Math.abs(manualPercentageTotal - 100) > 0.000001 || rationCompositionRows.some((row) => { const value = parseCompositionPercent(row.percent); return !Number.isFinite(value) || value < 0 || value > 100; })} onClick={() => void handleAnalyzeManualFormula()}>{manualAnalysisLoading ? "در حال تحلیل..." : "تحلیل جیره موجود (بدون تغییر فرمول)"}</button>
    
                        {manualAnalysisResult && (
                          <div className="source-preview">
                            <div className="draft-section-heading"><strong>گزارش تحلیل جیره</strong><span>{manualAnalysisResult.compliance_status ?? manualAnalysisResult.status}</span></div>
                            {(manualAnalysisResult.warnings ?? []).map((warning: string, index: number) => (
                              <p className="muted-note" key={index}>{warning}</p>
                            ))}
                            {manualAnalysisResult.production_eligible === false && <p className="muted-note">این خروجی برای بررسی ترکیب است و تأیید تولید یا جایگزین آنالیز آزمایشگاهی معتبر نیست.</p>}
                            <p>هزینه هر کیلو خوراک: <strong>{manualAnalysisResult.cost_status === "COMPLETE" && manualAnalysisResult.cost_per_kg_as_fed !== null ? `${Number(manualAnalysisResult.cost_per_kg_as_fed).toLocaleString("fa-IR")} ${manualAnalysisResult.currency}` : "قیمت کامل/قابل‌محاسبه نیست"}</strong></p>
                            <p>موازنه جرمی: <strong>{(Number(manualAnalysisResult.mass_balance) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 6 })}٪</strong></p>
                            {manualAnalysisResult.partial_data_only && <p className="muted-note">گزارش تشخیصی با داده‌های ناقص: فقط جمع مشارکت‌های دارای منبع نمایش داده می‌شود؛ سهم مواد فاقد پروفایل نامشخص است و هیچ کمبود/مازاد قطعی یا مجوز تولید صادر نمی‌شود.</p>}
                            {(manualAnalysisResult.nutrients ?? []).map((item: Record<string, any>) => (
                              <div className="source-decision" key={item.nutrient_id}>
                                <strong>{item.nutrient_name_fa ?? referenceNutrientLabel(item.nutrient_id)}</strong>
                                <span className={["WITHIN_RANGE", "AT_REFERENCE"].includes(item.status) ? "status-tag success" : "status-tag warn"}>{item.status === "MISSING" || item.status === "MISSING_INPUT_DATA" ? "داده ناکافی" : item.status === "WITHIN_RANGE" ? "در محدوده مرجع" : item.status === "AT_REFERENCE" ? "برابر مرجع" : item.status === "BELOW_REFERENCE" ? "پایین‌تر از مرجع" : item.status === "ABOVE_REFERENCE" ? "بالاتر از مرجع" : item.status === "GUIDANCE_BELOW" ? "پایین‌تر از راهنمایی (نه الزام)" : item.status === "GUIDANCE_ABOVE" ? "بالاتر از راهنمایی (نه الزام)" : item.status === "GUIDANCE_AT_REFERENCE" ? "مطابق راهنمایی (نه الزام)" : item.status === "ADDED_AMOUNT_REFERENCE_ONLY" ? "مقدار افزوده مرجع" : item.status === "SOURCE_CONFLICT" ? "تعارض منبع" : item.status === "SOURCE_SYSTEM_MAPPING_NOT_AVAILABLE" ? "سیستم تطبیق‌نیافته" : item.status === "BELOW_RANGE" ? "پایین‌تر از محدوده" : item.status === "ABOVE_RANGE" ? "بالاتر از محدوده" : "مقایسه مرجع"}</span>
                                <small>مقدار کل جیره: {item.supply === null ? "نامشخص" : Number(item.supply).toLocaleString("fa-IR")} {item.unit}</small>
                                {item.status === "MISSING" && item.known_subtotal !== undefined && item.known_subtotal !== null && <small>جمع مشارکت داده‌های موجود (نه مقدار کل): {Number(item.known_subtotal).toLocaleString("fa-IR")} {item.unit}</small>}
                                {(item.missing_ingredients ?? []).length > 0 && <small>مواد فاقد داده: {item.missing_ingredients.map((id: string) => rationCompositionRows.find((row) => row.ingredientId === id)?.ingredientNameSnapshot ?? ingredientCatalog.find((row) => row.ingredient_id === id)?.canonical_name ?? id).join("، ")}</small>}
                                {(item.lower !== null || item.upper !== null) && <small>محدوده مرجع: {item.lower ?? "—"} تا {item.upper ?? "—"} {item.unit}</small>}
                                {item.reference_value !== null && item.reference_value !== undefined && <small>مقدار مرجع چاپی: {Number(item.reference_value).toLocaleString("fa-IR")} {item.unit}</small>}
                                {item.delta_to_reference !== null && item.delta_to_reference !== undefined && <small>اختلاف با مقدار مرجع: {Number(item.delta_to_reference).toLocaleString("fa-IR")} {item.unit}</small>}
                                {item.margin_to_lower !== null && item.margin_to_lower !== undefined && <small>فاصله از حداقل: {Number(item.margin_to_lower).toLocaleString("fa-IR")} {item.unit}</small>}
                                {item.margin_to_upper !== null && item.margin_to_upper !== undefined && <small>فاصله تا حد بالا: {Number(item.margin_to_upper).toLocaleString("fa-IR")} {item.unit}</small>}
                                {item.coverage_issue?.message && <small>علت محاسبه‌نشدن: {item.coverage_issue.message}</small>}
                                <small>منبع: {item.source_id} · نسخه {item.source_version}</small>
                              </div>
                            ))}
                            <div className="draft-section-heading"><strong>سهم مواد در تأمین مواد مغذی</strong><span>بر اساس همان درصدهای ورودی</span></div>
                            {Object.entries(manualAnalysisResult.ingredient_breakdown ?? {}).map(([ingredientId, breakdown]: [string, any]) => {
                              const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                              const catalogItem = ingredientCatalog.find((item) => item.ingredient_id === ingredientId);
                              const compositionRow = rationCompositionRows.find((row) => row.ingredientId === ingredientId);
                              return (
                                <div className="source-decision" key={ingredientId}>
                                  <strong>{lot?.ingredientName ?? catalogItem?.canonical_name ?? compositionRow?.ingredientNameSnapshot ?? ingredientId}</strong>
                                  <small>ورود: {Number(breakdown.inclusion_percent ?? 0).toLocaleString("fa-IR", { maximumFractionDigits: 5 })}٪ · مقدار در تن: {Number(breakdown.amount_kg_per_tonne ?? 0).toLocaleString("fa-IR", { maximumFractionDigits: 3 })} کیلوگرم</small>
                                  {Object.entries(breakdown.nutrient_contribution ?? {}).map(([nutrientId, contribution]) => (
                                    <small key={nutrientId}>{referenceNutrientLabel(nutrientId)}: {Number(contribution).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}</small>
                                  ))}
                                </div>
                              );
                            })}
                            {(manualAnalysisResult.ingredient_use_policy_assessment ?? []).map((item: Record<string, any>) => (
                              <small key={item.ingredient_id}>سیاست مصرف {item.ingredient_id}: {item.status === "OUTSIDE_POLICY" ? "خارج از محدوده مجاز مستند" : item.status === "NO_APPROVED_POLICY" ? "سیاست تأییدشده موجود نیست" : item.status === "AMBIGUOUS_POLICY" ? "سیاست مبهم است" : "در محدوده سیاست تأییدشده"}</small>
                            ))}
                            {(manualAnalysisResult.analysis_suggestions ?? []).length > 0 && (
                              <>
                                <div className="draft-section-heading"><strong>اهرم‌های احتمالی اصلاح برای بررسی متخصص</strong><span>بدون تغییر فرمول</span></div>
                                {manualAnalysisResult.analysis_suggestions.map((suggestion: Record<string, any>) => (
                                  <div className="source-decision" key={suggestion.nutrient_id}>
                                    <strong>{referenceNutrientLabel(suggestion.nutrient_id)} · {suggestion.issue === "DEFICIT" ? "کمبود" : "مازاد"}</strong>
                                    <small>{suggestion.message}</small>
                                    {(suggestion.candidate_ingredients ?? []).map((candidate: Record<string, any>) => {
                                      const lot = selectedCandidateLots.find((item) => item.ingredientId === candidate.ingredient_id);
                                      const catalogItem = ingredientCatalog.find((item) => item.ingredient_id === candidate.ingredient_id);
                                      const compositionRow = rationCompositionRows.find((row) => row.ingredientId === candidate.ingredient_id);
                                      return <small key={candidate.ingredient_id}>{lot?.ingredientName ?? catalogItem?.canonical_name ?? compositionRow?.ingredientNameSnapshot ?? candidate.ingredient_id}: مشارکت فعلی {Number(candidate.nutrient_contribution).toLocaleString("fa-IR", { maximumFractionDigits: 4 })} · سیاست: {candidate.policy_status === "WITHIN_POLICY" ? "در محدوده تأییدشده" : candidate.policy_status === "OUTSIDE_POLICY" ? "خارج از سیاست" : "فاقد سیاست تأییدشده"}</small>;
                                    })}
                                    <small>{suggestion.warning}</small>
                                  </div>
                                ))}
                              </>
                            )}
                            <p className="muted-note">این گزارش فقط تحلیل فرمول ورودی است؛ پیشنهادها مقدار اصلاحی یا مجوز تغییر/تولید نیستند و هر تغییر احتمالی نیازمند تحلیل مجدد و تأیید متخصص است.</p>
                          </div>
                        )}
                      </div>
                        </div>
                      </details>
                    )}
                    {formulationMode === "build" && <>


                    <div className="panel-footer">
                      <span className="muted-note">ساخت خودکار فقط از مشخصات گله و داده‌های تأییدشده سمت سرور استفاده می‌کند؛ اگر هر گیت علمی یا عملیاتی ناقص باشد، علت توقف نمایش داده می‌شود و فرمول حدسی ساخته نمی‌شود.</span>
                    </div>
                    {candidateResult && (
                      <div className="candidate-result">
                        <div className="draft-section-heading"><strong>نتیجه Candidate</strong><span>{candidateResult.status}</span></div>
                        {candidateResult.status === "BLOCKED" && <div className="notice-banner compact"><ShieldAlert size={18} /><div><strong>دلایل توقف ساخت خودکار</strong>{(!Array.isArray(candidateResult.blockers) || candidateResult.blockers.length === 0) && <p><strong>{candidateResult.code ?? "BLOCKED"}</strong> · {candidateResult.message ?? "داده‌های معتبر برای ساخت جیره کافی نیست."}</p>}{(candidateResult.blockers ?? []).map((item: Record<string, any>, index: number) => <div key={index}><p><strong>{item.code}</strong> · {item.message ?? (typeof item.detail === "string" ? item.detail : item.detail?.message ?? item.detail?.code ?? (item.detail ? JSON.stringify(item.detail) : (item.nutrients ?? item.missing_nutrients ?? []).join("، ")))}</p>{Array.isArray(item.excluded_lots) && item.excluded_lots.map((lot: Record<string, any>, lotIndex: number) => <small key={lotIndex}>Lot {lot.lot_id} · {lot.ingredient_id} · {lot.reason}</small>)}</div>)}</div></div>}
                        {candidateResult.status === "BLOCKED" && candidateResult.ingredient_pool && <p className="muted-note">محموله‌های بررسی‌شده: {Number(candidateResult.ingredient_pool.candidate_lot_count ?? 0).toLocaleString("fa-IR")} · مواد واجد شرایط: {Number(candidateResult.ingredient_pool.eligible_ingredient_count ?? 0).toLocaleString("fa-IR")} · مجموعه قیمت کامل: {candidateResult.ingredient_pool.price_pool_complete ? "بله" : "خیر"}</p>}
                        {candidateResult.objective_name === "MIN_NORMALIZED_NUTRIENT_SUPPLY" && <p className="muted-note">قیمت کامل در دسترس نبود؛ این Candidate با هدف غیر‌اقتصادی و بدون قیمت ساختگی محاسبه شده است.</p>}
                        {candidateResult.target_price_per_kg !== null && candidateResult.target_price_per_kg !== undefined && <p className="muted-note">هدف قیمت: {(Number(candidateResult.target_price_per_kg) * 1000).toLocaleString("fa-IR")} ریال/تن · فاصله: {candidateResult.target_price_gap_per_kg === null || candidateResult.target_price_gap_per_kg === undefined ? "قابل ارزیابی نیست" : (Number(candidateResult.target_price_gap_per_kg) * 1000).toLocaleString("fa-IR") + " ریال/تن"}</p>}
                        {candidateResult.preview_only && <p className="muted-note">پیش‌نمایش پژوهشی · واجد شرایط تولید: خیر · پوشش کامل همه نیازمندی‌ها: خیر</p>}
                        {candidateResult.engine === "Adineh v1.6.3 auto formulation" && Array.isArray(candidateResult.ingredients) && <div className="table-wrap"><table className="report-table"><thead><tr><th>ماده اولیه</th><th>درصد</th><th>کیلوگرم در تن</th><th>واریانت / محموله</th><th>قیمت هر کیلو</th></tr></thead><tbody>{candidateResult.ingredients.map((item: Record<string, any>) => <tr key={item.ingredient_id}><td>{item.canonical_name ?? item.ingredient_id}</td><td>{Number(item.percentage).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}٪</td><td>{Number(item.kg_per_ton).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}</td><td><small>{item.variant_id ?? "—"}<br />{item.lot_id ?? "—"}</small></td><td>{item.price_per_kg == null ? "—" : Number(item.price_per_kg).toLocaleString("fa-IR") + " " + (item.price_currency ?? "")}</td></tr>)}</tbody><tfoot><tr><th>جمع</th><th>{candidateResult.ingredients.reduce((sum: number, item: Record<string, any>) => sum + Number(item.percentage ?? 0), 0).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}٪</th><th>{candidateResult.ingredients.reduce((sum: number, item: Record<string, any>) => sum + Number(item.kg_per_ton ?? 0), 0).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}</th><th colSpan={2}>کنترل جرم توسط اعتبارسنج مستقل</th></tr></tfoot></table></div>}
                        {candidateResult.engine === "Adineh v1.6.3 auto formulation" && Array.isArray(candidateResult.analysis) && <div className="table-wrap"><table className="report-table"><thead><tr><th>شاخص</th><th>نیاز / دامنه</th><th>تأمین جیره</th><th>اختلاف با حد پایین</th><th>وضعیت</th><th>منبع</th></tr></thead><tbody>{candidateResult.analysis.map((item: Record<string, any>) => <tr key={item.nutrient_id}><td>{referenceNutrientLabel(item.nutrient_id)}</td><td>{item.lower == null ? "—" : Number(item.lower).toLocaleString("fa-IR")} تا {item.upper == null ? "—" : Number(item.upper).toLocaleString("fa-IR")} {item.unit}</td><td>{item.supply == null ? "—" : Number(item.supply).toLocaleString("fa-IR")} {item.unit}</td><td>{item.supply == null || item.lower == null ? "—" : (Number(item.supply) - Number(item.lower)).toLocaleString("fa-IR")}</td><td>{item.status === "WITHIN_RANGE" ? "در محدوده" : "خارج از محدوده"}</td><td><small>{item.source_id} · {item.source_version}<br />{item.basis} · {item.digestibility_system} · {item.energy_system ?? "—"}<br />{item.source_locator}</small></td></tr>)}</tbody></table></div>}
                        {candidateResult.engine === "Adineh v1.6.3 auto formulation" && <div className="muted-note"><strong>اعتبارسنجی خام:</strong> {candidateResult.independent_validation?.passed ? "موفق" : "ناموفق"} · اعتبارسنجی پس از گردکردن: {candidateResult.rounded_validation?.valid ? "موفق" : "ناموفق"} · دقت: {candidateResult.rounding_decimals_used ?? "—"} رقم · مجموع جرم: {Number(candidateResult.independent_validation?.mass_fraction ?? 0).toLocaleString("fa-IR", { maximumFractionDigits: 8 })} · وضعیت ثبت: {candidateResult.persistence?.persisted ? "ثبت پایدار در سرور" : "ثبت پایدار ناموفق"} · شناسه اجرا: {candidateResult.persistence?.engine_run_id ?? "—"} · شناسه Candidate: {candidateResult.persistence?.formula_candidate_id ?? "—"}</div>}
                        {candidateResult.engine === "Adineh v1.6.3 auto formulation" && <p className="muted-note">هدف حل‌گر: {candidateResult.objective_name} · وضعیت حل‌گر: {candidateResult.solver_status} · نسخه موتور: {candidateResult.engine_version} · واجد شرایط تولید: خیر</p>}
                        {candidateResult.nutrient_coverage_status === "partial" && <div className="notice-banner compact"><ShieldAlert size={18} /><div><strong>نیازمندی‌های خارج از پوشش مواد منتخب</strong><p>{(candidateResult.omitted_requirement_ids ?? []).map((id: string) => referenceNutrientLabel(id)).join("، ") || "فهرست در دسترس نیست"}</p><p>این موارد نامشخص هستند، نه صفر؛ حل‌گر فقط قیود دارای داده مشترک را رعایت کرده است.</p></div></div>}
                        {candidateResult.cost_per_kg_as_fed !== undefined && candidateResult.cost_per_kg_as_fed !== null && <p>هزینه هر کیلو خوراک: <strong>{Number(candidateResult.preview_only && candidateResult.currency === "IRR" ? Number(candidateResult.cost_per_kg_as_fed) / 10 : candidateResult.cost_per_kg_as_fed).toLocaleString("fa-IR")} {candidateResult.preview_only && candidateResult.currency === "IRR" ? "تومان" : candidateResult.currency}</strong></p>}
                        {Array.isArray(candidateResult.alternatives) ? candidateResult.alternatives.map((option: Record<string, any>) => (
                          <div className="source-decision" key={option.label}>
                            <strong>{option.label === "ECONOMIC_LEAST_COST" ? "جیره اقتصادی" : option.label === "BALANCED_SUPPLY_DIVERSIFIED" ? "جیره متعادل با تنوع تأمین" : option.label === "BALANCED_COST_QUALITY" ? "جیره متعادل با شاخص کیفیت" : option.label === "BALANCED_HIGHER_SPEC" ? "جیره متعادل با پروفایل سطح بالاتر" : option.label === "PREMIUM_HIGHER_SPEC" ? "جیره حرفه‌ای با پروفایل سطح بالاتر" : "جیره حرفه‌ای با شاخص کیفیت"}</strong>
                            <span className={["VALIDATED", "VALIDATED_SCENARIO"].includes(option.status) ? "status-tag success" : "status-tag warn"}>{option.status}</span>
                            {option.cost_per_kg !== null && option.cost_per_kg !== undefined && <small>هزینه هر کیلو: {Number(option.cost_per_kg).toLocaleString("fa-IR")} {option.cost_currency ?? selectedCurrencies[0]}</small>}
                            {option.batch_cost !== null && option.batch_cost !== undefined && <small>هزینه بچ: {Number(option.batch_cost).toLocaleString("fa-IR")} {option.cost_currency ?? candidateResult.price_currency}</small>}
                            {option.message && <small>{option.message}</small>}
                            {Object.entries(option.nutrient_totals ?? {}).map(([nutrientId, supply]) => {
                              const requirement = (requirementPreview?.decisions ?? []).find((item: Record<string, any>) => item.nutrient_id === nutrientId);
                              return <small key={nutrientId}>{referenceNutrientLabel(nutrientId)}: {Number(supply).toLocaleString("fa-IR")} {requirement?.unit ?? ""}</small>;
                            })}
                            {Object.entries(option.inclusion_fraction ?? {}).map(([ingredientId, fraction]) => {
                              const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                              return <div className="candidate-result-row" key={ingredientId}><span>{lot?.ingredientName ?? candidateResult.ingredients?.find((item: Record<string, any>) => item.ingredient_id === ingredientId)?.canonical_name ?? ingredientCatalog.find((item) => item.ingredient_id === ingredientId)?.canonical_name ?? candidateIngredientRows.find((row) => row.ingredientId === ingredientId)?.ingredientNameSnapshot ?? ingredientId}</span><strong>{(Number(fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}٪{Number(batchSizeKg) > 0 ? " · " + (Number(fraction) * Number(batchSizeKg)).toLocaleString("fa-IR", { maximumFractionDigits: 1 }) + " کیلوگرم" : ""}</strong></div>;
                            })}
                            {(option.warnings ?? []).map((warning: string, index: number) => <small key={index}>{warning}</small>)}
                            {lastFormulationRequest && option.inclusion_fraction && Object.keys(option.inclusion_fraction).length > 0 && <button type="button" className="secondary-button" onClick={() => selectWorkbenchBase(option.inclusion_fraction, option.label)}>انتخاب این جیره برای ویرایش دستی</button>}
                          </div>
                        )) : candidateResult.engine !== "Adineh v1.6.3 auto formulation" && Object.entries(candidateResult.inclusions ?? {}).map(([ingredientId, fraction]) => {
                          const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                          return <div className="candidate-result-row" key={ingredientId}><span>{lot?.ingredientName ?? ingredientCatalog.find((item) => item.ingredient_id === ingredientId)?.canonical_name ?? candidateIngredientRows.find((row) => row.ingredientId === ingredientId)?.ingredientNameSnapshot ?? ingredientId}</span><strong>{(Number(fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}٪</strong></div>;
                        })}
                        {!Array.isArray(candidateResult.alternatives) && (candidateResult.preview_only
                          ? <small>نوع خروجی: پیش‌نمایش پژوهشی · واجد شرایط تولید: خیر · وضعیت ذخیره: {candidateResult.persistence?.persisted ? "سرور" : "ثبت نشده"}</small>
                          : candidateResult.status === "BLOCKED"
                            ? <small>حل‌گر اجرا نشد؛ به علت ناقص بودن گیت‌های علمی/مواد اولیه هیچ فرمولی تولید نشده است.</small>
                            : <small>اعتبارسنجی مستقل: {candidateResult.independent_validation?.valid ? "موفق" : "ناموفق"} · پس از گرد کردن: {candidateResult.rounded_validation?.valid ? "موفق" : candidateResult.rounded_validation ? "ناموفق" : "نامشخص"} · ذخیره: {candidateResult.persistence?.persisted ? "سرور" : candidateResult.offline ? "محلی" : "ثبت نشد"}</small>)}
                        {lastFormulationRequest && !Array.isArray(candidateResult.alternatives) && (candidateResult.rounded_inclusions || candidateResult.inclusions) && <button type="button" className="secondary-button" onClick={() => selectWorkbenchBase(candidateResult.rounded_inclusions ?? candidateResult.inclusions, "Candidate فعلی")}>انتخاب این جیره برای ویرایش دستی</button>}
                        {candidateResult.warnings?.map((warning: string, index: number) => <small key={index}>{warning}</small>)}
                        {candidateResult.status === "BLOCKED" ? <p className="muted-note">هیچ جیره‌ای ساخته یا ذخیره نشده است. پس از تکمیل داده‌های تأییدشده می‌توان دوباره ساخت خودکار را اجرا کرد.</p> : <p className="muted-note">این خروجی فقط Candidate است و برای تولید یا تغذیه تأیید نشده است.</p>}
                      </div>
                    )}
                    {workbenchBaseInclusions && (
                      <div className="candidate-result">
                        <div className="draft-section-heading"><strong>کارگاه ویرایش دستی جیره (Manual Workbench)</strong><span>نسخه پایه: {workbenchBaseLabel}</span></div>
                        <p className="muted-note">نسخه پایه تغییر نمی‌کند. حذف، افزودن، جایگزینی، قفل درصد و تغییر حداقل/حداکثر به‌صورت یک اجرای جدید و با audit log ثبت می‌شود.</p>
                        <strong>مواد موجود در فرمول پایه</strong>
                        {workbenchBaseIds.map((ingredientId) => {
                          const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                          const currentReplacement = workbenchReplaceMap[ingredientId] ?? "";
                          const otherTargets = workbenchReplacementTargets.filter((id) => id !== currentReplacement);
                          const replacementOptions = selectedCandidateLots.filter((item) =>
                            !workbenchBaseIds.includes(item.ingredientId)
                            && !unavailableIngredientIds.includes(item.ingredientId)
                            && !workbenchAddIds.includes(item.ingredientId)
                            && !otherTargets.includes(item.ingredientId)
                          );
                          return (
                            <div className="source-decision" key={ingredientId}>
                              <strong>{lot?.ingredientName ?? ingredientId}</strong>
                              <small>درصد پایه: {(Number(workbenchBaseInclusions[ingredientId]) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}٪</small>
                              <label className="candidate-lot-row">
                                <input type="checkbox" checked={workbenchRemoveIds.includes(ingredientId)} disabled={Boolean(currentReplacement)} onChange={(event) => {
                                  setWorkbenchRemoveIds((current) => event.target.checked ? [...current, ingredientId] : current.filter((id) => id !== ingredientId));
                                  setWorkbenchResult(null); setWorkbenchMessage("");
                                }} />
                                <span className="candidate-lot-main"><strong>حذف این ماده از فرمول</strong></span>
                              </label>
                              <label>جایگزینی با
                                <select value={currentReplacement} disabled={workbenchRemoveIds.includes(ingredientId)} onChange={(event) => {
                                  setWorkbenchReplaceMap((current) => {
                                    const next = { ...current };
                                    if (event.target.value) next[ingredientId] = event.target.value;
                                    else delete next[ingredientId];
                                    return next;
                                  });
                                  setWorkbenchResult(null); setWorkbenchMessage("");
                                }}>
                                  <option value="">بدون جایگزینی</option>
                                  {replacementOptions.map((item) => <option key={item.ingredientId} value={item.ingredientId}>{item.ingredientName}</option>)}
                                </select>
                              </label>
                            </div>
                          );
                        })}
                        <strong>افزودن ماده جدید</strong>
                        {selectedCandidateLots.filter((lot) => !workbenchBaseIds.includes(lot.ingredientId) && !unavailableIngredientIds.includes(lot.ingredientId)).map((lot) => (
                          <label className="candidate-lot-row" key={lot.ingredientId}>
                            <input type="checkbox" checked={workbenchAddIds.includes(lot.ingredientId)} disabled={workbenchReplacementTargets.includes(lot.ingredientId)} onChange={(event) => {
                              setWorkbenchAddIds((current) => event.target.checked ? [...current, lot.ingredientId] : current.filter((id) => id !== lot.ingredientId));
                              setWorkbenchResult(null); setWorkbenchMessage("");
                            }} />
                            <span className="candidate-lot-main"><strong>{lot.ingredientName}</strong><small>افزودن به مجموعه مواد قابل استفاده برای حل مجدد</small></span>
                          </label>
                        ))}
                        <p className="muted-note">قیمت دستی فقط قیمت همان ماده را برای این سناریو تغییر می‌دهد؛ آنالیز آزمایشگاهی و ماتریس مواد مغذی را تغییر نمی‌دهد و نتیجه همچنان Scenario است.</p>
                        <strong>قیدهای ورود مواد فعال</strong>
                        {workbenchActiveIds.map((ingredientId) => {
                          const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                          const bounds = workbenchBounds[ingredientId] ?? { min: "", max: "" };
                          return (
                            <div className="source-decision" key={ingredientId}>
                              <strong>{lot?.ingredientName ?? ingredientId}</strong>
                              <div className="form-grid">
                                <label>حداقل ورود (%)
                                  <input type="number" min="0" max="100" step="0.000001" value={bounds.min} onChange={(event) => {
                                    setWorkbenchBounds((current) => ({ ...current, [ingredientId]: { ...(current[ingredientId] ?? { min: "", max: "" }), min: event.target.value } }));
                                    setWorkbenchResult(null); setWorkbenchMessage("");
                                  }} />
                                </label>
                                <label>حداکثر ورود (%)
                                  <input type="number" min="0" max="100" step="0.000001" value={bounds.max} onChange={(event) => {
                                    setWorkbenchBounds((current) => ({ ...current, [ingredientId]: { ...(current[ingredientId] ?? { min: "", max: "" }), max: event.target.value } }));
                                    setWorkbenchResult(null); setWorkbenchMessage("");
                                  }} />
                                </label>
                                <label>قفل درصد ورود (%)
                                  <input type="number" min="0" max="100" step="0.000001" value={workbenchLockedInputs[ingredientId] ?? ""} onChange={(event) => {
                                    setWorkbenchLockedInputs((current) => ({ ...current, [ingredientId]: event.target.value }));
                                    setWorkbenchResult(null); setWorkbenchMessage("");
                                  }} />
                                </label>
                              </div>
                              <label>قیمت دستی هر کیلو ({selectedCurrencies[0] ?? "واحد پول"}) — اختیاری
                                <input type="number" min="0" step="any" value={workbenchPriceOverrides[ingredientId] ?? ""} onChange={(event) => {
                                  setWorkbenchPriceOverrides((current) => ({ ...current, [ingredientId]: event.target.value }));
                                  setWorkbenchResult(null); setWorkbenchMessage("");
                                }} />
                              </label>
                            </div>
                          );
                        })}
                        <label>دلیل اصلاح متخصص
                          <textarea rows={2} value={workbenchReason} onChange={(event) => { setWorkbenchReason(event.target.value); setWorkbenchResult(null); setWorkbenchMessage(""); }} placeholder="مثلاً حذف ماده ناموجود و جایگزینی بر اساس آنالیز lot تأییدشده" />
                        </label>
                        {workbenchBoundsInvalid && <p className="field-error">برای هر ماده‌ای که حد ورود تغییر می‌کند، حداقل و حداکثر معتبر وارد کنید.</p>}
                        {workbenchLocksInvalid && <p className="field-error">درصد قفل‌شده باید بین صفر تا ۱۰۰ باشد.</p>}
                        <button type="button" className="primary-button" disabled={!workbenchCanRun || workbenchLoading} onClick={() => void handleReoptimizeWorkbench()}>{workbenchLoading ? "در حال بازبهینه‌سازی..." : "بازبهینه‌سازی کل جیره"}</button>
                        {workbenchMessage && <div className="inline-message"><Beaker size={17} />{workbenchMessage}</div>}
                        {workbenchResult && (
                          <div className="source-preview">
                            <div className="draft-section-heading"><strong>نتیجه نسخه جدید Workbench</strong><span>{workbenchResult.status}</span></div>
                            {workbenchResult.cost_per_kg !== undefined && <p>هزینه هر کیلو: <strong>{Number(workbenchResult.cost_per_kg).toLocaleString("fa-IR")} {workbenchResult.cost_currency ?? selectedCurrencies[0]}</strong></p>}
                            {workbenchResult.batch_cost !== undefined && <p>هزینه کل بچ: <strong>{Number(workbenchResult.batch_cost).toLocaleString("fa-IR")} {workbenchResult.cost_currency ?? selectedCurrencies[0]}</strong></p>}
                            {workbenchResult.base_formula_analysis?.validation && <small>اعتبارسنجی فرمول پایه: {workbenchResult.base_formula_analysis.validation.passed ? "منطبق با قیود فعال" : "دارای انحراف"}</small>}
                            {workbenchResult.active_profile_validation && <small>اعتبارسنجی نسخه جدید: {workbenchResult.active_profile_validation.passed ? "منطبق با پروفایل فعال" : "غیرمنطبق"}</small>}
                            {workbenchResult.original_profile_validation && <small>اعتبارسنجی نسبت به پروفایل اولیه: {workbenchResult.original_profile_validation.passed ? "منطبق" : "دارای انحراف از پروفایل اولیه"}</small>}
                            {Object.entries(workbenchResult.nutrient_totals ?? {}).map(([nutrientId, supply]) => {
                              const requirement = (requirementPreview?.decisions ?? []).find((item: Record<string, any>) => item.nutrient_id === nutrientId);
                              return <small key={nutrientId}>{referenceNutrientLabel(nutrientId)}: {Number(supply).toLocaleString("fa-IR")} {requirement?.unit ?? ""}</small>;
                            })}
                            {Object.entries(workbenchResult.ratio_values ?? {}).map(([ratioId, value]) => <small key={ratioId}>نسبت {ratioId}: {Number(value).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}</small>)}
                            {Object.entries(workbenchResult.inclusion_fraction ?? {}).map(([ingredientId, fraction]) => {
                              const lot = selectedCandidateLots.find((item) => item.ingredientId === ingredientId);
                              return <div className="candidate-result-row" key={ingredientId}><span>{lot?.ingredientName ?? ingredientId}</span><strong>{(Number(fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 4 })}٪</strong></div>;
                            })}
                            {(workbenchResult.workbench_audit_log ?? []).map((event: Record<string, any>, index: number) => <small key={index}>ثبت تغییر: {event.action} · {event.ingredient_id ?? ""}</small>)}
                            {(workbenchResult.workbench_warnings ?? []).map((warning: string, index: number) => <small key={index}>{warning}</small>)}
                            {workbenchResult.infeasibility_diagnostic && <div className="source-decision">
                              <strong>تشخیص علت عدم امکان ساخت Candidate عملیاتی</strong>
                              <small>{workbenchResult.infeasibility_diagnostic.status}</small>
                              {(workbenchResult.infeasibility_diagnostic.candidate_relaxations ?? []).map((item: Record<string, any>, index: number) => <small key={index}>{item.constraint_row}: انحراف تخمینی {Number(item.estimated_absolute_relaxation).toLocaleString("fa-IR")} · نیازمند بازبینی متخصص</small>)}
                              <small>هیچ قید تغذیه‌ای به‌صورت خودکار تغییر نکرده است.</small>
                            </div>}
                            <p className="muted-note">نسخه پایه و نسخه جدید جداگانه در سوابق ثبت می‌شوند؛ این Candidate مجوز تولید نیست.</p>
                          </div>
                        )}
                      </div>
                    )}
                    </>}
                  </section>
                {draftMessage && <div className="inline-message"><Beaker size={17} />{draftMessage}</div>}
                <div className="panel-footer">
                  <span className="muted-note">پیش‌نویس محلی؛ اجرای موتور فقط پس از عبور از گیت‌های منبع و محموله</span>
                  <button className="primary-button" type="submit"><Plus size={16} /> {editingDraftId ? "ذخیره تغییرات پیش‌نویس" : "ذخیره پیش‌نویس"}</button>
                </div>
              </form>
              {filterFormulaDraftsByMode(formulaDrafts, formulationMode).length > 0 && (
                <div className="draft-section">
                  <div className="draft-section-heading"><strong>{formulationMode === "build" ? "پیش‌نویس‌های ساخت جیره" : "پیش‌نویس‌های تحلیل جیره"}</strong><span>{filterFormulaDraftsByMode(formulaDrafts, formulationMode).length.toLocaleString("fa-IR")} مورد</span></div>
                  <div className="draft-list">
                    {filterFormulaDraftsByMode(formulaDrafts, formulationMode).map((draft) => <div className={"draft-row " + (selectedDraftId === draft.id ? "draft-row-selected" : "")} key={draft.id}>
                      <div className="min-w-0 flex-1"><strong>{draft.name}</strong><small>{draft.strainProfileId.replaceAll("_", " ")} · روز {draft.ageDay.toLocaleString("fa-IR")} · {draft.phaseCode} · {draft.compositionRows?.length ?? 0} ماده · {draft.syncState === "synced" ? "همگام‌شده" : draft.syncState === "conflict" ? "دارای تعارض همگام‌سازی" : "ذخیره محلی / در صف همگام‌سازی"}</small></div>
                      <span>{new Date(draft.updatedAt).toLocaleDateString("fa-IR")}</span>
                      <div className="row-actions">
                        {formulationMode === "build" ? (
                          <button type="button" className="secondary-button" onClick={() => loadDraftIntoMode(draft, "build", true)}>ویرایش پیش‌نویس ساخت</button>
                        ) : (
                          <>
                            <button type="button" className="secondary-button" onClick={() => loadDraftIntoMode(draft, "analyze", false)}>بارگذاری در تحلیل</button>
                            <button type="button" className="secondary-button" onClick={() => loadDraftIntoMode(draft, "analyze", true)}>ویرایش پیش‌نویس تحلیل</button>
                          </>
                        )}
                        <button type="button" className="secondary-button danger-button" onClick={() => { setDraftToDelete(draft); setDraftDeleteConfirmation(""); }}>حذف…</button>
                      </div>
                    </div>)}
                  </div>
                  {draftToDelete && <div className="notice-banner compact" role="alertdialog" aria-label="تأیید سخت‌گیرانه حذف پیش‌نویس">
                    <div className="w-full"><strong>حذف غیرقابل‌بازگشت از فهرست فعال</strong>
                      <p>برای جلوگیری از حذف اشتباهی، نام کامل این پیش‌نویس را دقیقاً وارد کنید: <strong>{draftToDelete.name}</strong>. پیش‌نویس همگام‌شده فقط پس از تأیید سرور از فهرست فعال خارج می‌شود.</p>
                      <label>نام دقیق پیش‌نویس<input value={draftDeleteConfirmation} onChange={(event) => setDraftDeleteConfirmation(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter") event.preventDefault(); }} autoComplete="off" /></label>
                      <div className="row-actions mt-2">
                        <button type="button" className="secondary-button" onClick={() => { setDraftToDelete(null); setDraftDeleteConfirmation(""); }}>انصراف</button>
                        <button type="button" className="primary-button danger-button" disabled={draftDeleteConfirmation.trim() !== draftToDelete.name} onClick={() => void handleDeleteSavedDraft()}>تأیید نهایی حذف</button>
                      </div>
                    </div>
                  </div>}
                </div>
              )}
              <div className="blocked-state">
                <div className="blocked-icon"><CircleHelp size={22} /></div>
                <div>
                  <strong>{formulationMode === "analyze" ? (manualAnalysisCanRun ? "ورودی‌های تحلیل آماده‌اند" : "علت‌های توقف تحلیل جیره") : (candidateCanRun ? "داده‌های لازم برای اجرای حل‌گر آماده است" : "وضعیت آمادگی حل‌گر")}</strong>
                  <p>{formulationMode === "analyze"
                    ? (manualAnalysisCanRun ? "پیش‌نیازهای اولیه آماده‌اند؛ با اجرای تحلیل، درصدهای فرمول ثابت می‌مانند." : "پیش‌نیازهای اجرای تحلیل در فهرست زیر آمده‌اند.")
                    : (!requirementPreview
                      ? "پروفایل نیازهای تغذیه‌ای هنوز بارگذاری نشده است؛ برای دریافت آن از سرور، دکمه بارگذاری را بزنید."
                      : requirementPreview.status === "LOADING"
                        ? "در حال دریافت پروفایل از سرور؛ در صورت خواب بودن سرویس رایگان، درخواست برای بیدارشدن آن تا ۶۰ ثانیه منتظر می‌ماند."
                        : requirementPreview.status === "CONNECTION_ERROR"
                          ? "ارتباط با API برقرار نشد. نشانی API، اتصال شبکه و نشست ورود را بررسی و دوباره تلاش کنید."
                          : !requirementPreview.source_gates_passed
                            ? "گیت علمی پروفایل نیازهای تغذیه‌ای عبور نکرده است."
                            : !sourceSnapshotFresh
                              ? "نسخه کش‌شده پروفایل نیازهای تغذیه‌ای منقضی یا ناموجود است."
                              : !selectedCandidateLots.length
                                ? "هنوز هیچ محموله‌ای برای مسئله انتخاب نشده است."
                                : !candidateOfflineCanRun
                                  ? "یک یا چند محموله، قیمت، آنالیز هم‌مبنا یا سیاست مصرف مواد اولیه هنوز از گیت اعتبار عبور نکرده‌اند."
                                  : !online || !apiBaseUrl || !session?.access_token
                                    ? "ورودی‌ها آماده‌اند، اما اجرای موتور v1.6.3 به اتصال آنلاین و نشست معتبر نیاز دارد."
                                    : "گیت‌های داده‌ای عبور کرده‌اند؛ از دکمه اجرای حل‌گر در بخش بالا استفاده کنید.")}</p>
                  {(!requirementPreview || requirementPreview.status === "CONNECTION_ERROR") && (
                    <button type="button" className="secondary-button" onClick={handleResolveRequirements}>
                      {requirementPreview ? "تلاش مجدد برای بارگذاری پروفایل" : "بارگذاری پروفایل نیازهای تغذیه‌ای"}
                    </button>
                  )}
                  {(requirementPreview?.decisions?.length ?? 0) > 0 && <small>نیازمندی‌های متصل: {(requirementPreview?.decisions?.length ?? 0).toLocaleString("fa-IR")} ردیف · منبع: {requirementPreview?.decisions?.[0]?.source_id ?? "نامشخص"} · نسخه: {requirementPreview?.decisions?.[0]?.source_version ?? "نامشخص"}</small>}
                  {analysisSourceGatesPassed && requirementPreview?.analysis_coverage_status === "partial" && <small className="muted-note">پوشش منبع جزئی است: تحلیل دقیق پس از تأیید منبع فقط برای ردیف‌های موجود انجام می‌شود؛ مواد مغذی خارج از پوشش «نامشخص» می‌مانند و هیچ مجوز تولیدی صادر نمی‌شود.</small>}
                  {formulationMode === "analyze"
                    ? manualAnalysisBlockers.map((blocker, index) => <small key={index}>{blocker}</small>)
                    : selectedCandidateLots.map((lot) => {
                        const reason = lotReadinessReason(lot, analysisRecords, requirementPreview?.decisions ?? []);
                        return reason ? <small key={lot.id}>{lot.ingredientName}: {reason}</small> : null;
                      })}
                </div>
              </div>
              <div className="formulation-output-actions" aria-label="اجرای نهایی فرمولاسیون">
                <div className="formulation-output-copy">
                  <strong>اجرای نهایی و دریافت نتیجه</strong>
                  <small>{formulationMode === "analyze" ? "درصدهای فرمول ثابت می‌مانند و گزارش تحلیل نمایش داده می‌شود." : "پس از تکمیل داده‌ها، خروجی حل‌گر در همین صفحه نمایش داده می‌شود."}</small>
                </div>
                <div className="formulation-output-buttons">
                  {formulationMode === "analyze" ? (
                    <button type="button" className="primary-button" disabled={manualAnalysisLoading} onClick={() => void handleAnalyzeManualFormula()}>
                      {manualAnalysisLoading ? "در حال تحلیل..." : "تحلیل و دریافت گزارش جیره"}
                    </button>
                  ) : null}
                </div>
                {(formulationMode === "analyze" ? manualAnalysisMessage : candidateMessage) && (
                  <p className="formulation-output-message" role="status">{formulationMode === "analyze" ? manualAnalysisMessage : candidateMessage}</p>
                )}
              </div>
            </section>
          )}

          {page === "ingredients" && (
            <section className="panel workspace-panel">
              <div className="panel-heading"><div><h3>بانک مواد اولیه</h3><p>هر ماده اولیه می‌تواند چند محموله و چند آنالیز مستقل داشته باشد.</p></div><div className="panel-actions"><button className="secondary-button" disabled={ingredients.length === 0} onClick={() => setShowAnalysisForm((value) => !value)}><Beaker size={16} /> ثبت آنالیز</button><button className="primary-button" onClick={() => setShowIngredientForm((value) => !value)}><Plus size={17} /> افزودن محموله</button></div></div>
              {workspace && ["owner", "nutritionist"].includes(workspace.role) && (
                <section className="draft-section">
                  <div className="draft-section-heading"><strong><FlaskConical size={16} /> پیش‌نمایش ماتریس آزمایشگاهی موتور v1.1</strong><span>فقط خواندنی</span></div>
                  <label className="reference-filter-label">پروفایل ساختاری موتور
                    <select value={v11MatrixStrain} disabled={Boolean(v11MatrixLoadingLotId)} onChange={(event) => { setV11MatrixStrain(event.target.value); setV11MatrixPreview(null); setV11MatrixPreviewError(""); }}>
                      <option value="ARIAN_BROILER">Arian Broiler</option>
                      <option value="COBB_500">Cobb 500</option>
                      <option value="ROSS_308">Ross 308</option>
                      <option value="HUBBARD_EFFICIENCY_PLUS">Hubbard Efficiency Plus</option>
                    </select>
                  </label>
                  <p className="muted-note">این انتخاب فقط قالب ماتریس را مشخص می‌کند و به معنی تأیید علمی سویه یا نیازمندی آن نیست. برای هر محموله، آنالیزهای فعال و تأییدشده، COA تأییدشده و قیمت معتبر لازم است.</p>
                </section>
              )}
              <section className="draft-section">
                <div className="draft-section-heading"><strong><BookOpen size={16} /> بانک علمی ترکیبات و قابلیت هضم مواد اولیه</strong><span>{referenceLibrary ? (referenceLibrary.profiles ?? []).length.toLocaleString("fa-IR") + " پروفایل" : "داده مرجع"}</span></div>
                <p className="muted-note">مقادیر زیر میانگین‌های منابع علمی یا آنالیز مواد آزمایشی مقالات هستند؛ جایگزین COA و آنالیز محموله واقعی نیستند و فعلاً مستقیماً وارد موتور جیره نمی‌شوند. {referenceLibraryCachedAt ? "آخرین دریافت: " + formatPersianDate(referenceLibraryCachedAt) : ""}</p>
                {!online && !referenceLibrary ? <div className="inline-message">برای دریافت نخستین نسخه بانک علمی، اتصال اینترنت لازم است.</div>
                  : referenceLoading ? <div className="inline-message">در حال دریافت داده‌های علمی مواد اولیه…</div>
                  : referenceError ? <div className="field-error">{referenceError}</div>
                  : !referenceLibrary ? <div className="muted-note">بانک علمی هنوز دریافت نشده است.</div>
                  : <>
                    <label className="reference-filter-label">انتخاب ماده اولیه
                      <select value={referenceIngredientId} onChange={(event) => setReferenceIngredientId(event.target.value)}>
                        {Array.from(new Set<string>((referenceLibrary.profiles ?? []).map((item: Record<string, any>) => String(item.ingredient_id)))).sort().map((id: string) => {
                          const name = String((referenceLibrary.profiles ?? []).find((item: Record<string, any>) => item.ingredient_id === id)?.display_name ?? id);
                          return <option key={id} value={id}>{name} · {id}</option>;
                        })}
                      </select>
                    </label>
                    {(referenceLibrary.profiles ?? []).filter((profile: Record<string, any>) => profile.ingredient_id === referenceIngredientId && (profile.profile_status !== "missing" || !(referenceLibrary.profiles ?? []).some((candidate: Record<string, any>) => candidate.ingredient_id === referenceIngredientId && candidate.profile_status !== "missing"))).map((profile: Record<string, any>) => {
                      const source = profile.source_versions?.source_documents;
                      const statusLabel = profile.profile_status === "missing" ? "داده علمی ثبت نشده" : profile.profile_status === "ambiguous_variant" ? "وابسته به نوع فرآوری" : "داده مرجع ناقص";
                      return <div className="analysis-review-row" key={profile.profile_code}>
                        <div className="analysis-review-main">
                          <strong>{profile.display_name}</strong>
                          <small>{profile.product_form} · {profile.processing ?? "فرآوری مشخص نشده"} · {statusLabel} · {profile.evidence_type}</small>
                          <small>{source?.title ?? "منبع ثبت‌نشده"}{source?.publication_year ? " · " + source.publication_year : ""} · {profile.source_versions?.approval_status === "approved" ? "نسخه منبع تأییدشده" : "نسخه منبع پیش‌نویس / بازبینی‌نشده"} · {source?.license_status === "commercial_permitted" || source?.license_status === "public_domain" ? "مجوز استفاده تجاری" : source?.license_status === "research_only" ? "مجوز فقط پژوهشی" : "مجوز استفاده نامشخص"} {source?.canonical_url && <a href={source.canonical_url} target="_blank" rel="noreferrer">مشاهده منبع</a>}</small>
                          {profile.notes && <small>{profile.notes}</small>}
                          {profile.values?.length > 0 && <div className="table-wrap"><table><thead><tr><th>شاخص</th><th>میانگین</th><th>SD</th><th>دامنه</th><th>واحد</th><th>مبنا</th><th>n</th></tr></thead><tbody>
                            {profile.values.map((value: Record<string, any>) => <tr key={value.nutrient_id + value.basis}><td>{referenceNutrientLabel(value.nutrient_id)}</td><td>{Number(value.mean_value).toLocaleString("fa-IR")}</td><td>{value.sd === null ? "—" : Number(value.sd).toLocaleString("fa-IR")}</td><td>{value.min_value === null && value.max_value === null ? "—" : (value.min_value ?? "—") + " تا " + (value.max_value ?? "—")}</td><td>{value.unit}</td><td>{value.basis === "as_fed" ? "ماده اولیه" : value.basis === "dry_matter" ? "ماده خشک" : "گزارش‌شده؛ مبنا نامشخص"}</td><td>{value.sample_count ?? "—"}</td></tr>)}
                          </tbody></table></div>}
                          {profile.antinutritional_factors && Object.keys(profile.antinutritional_factors).length > 0 && <small>عوامل ضدتغذیه‌ای / کنترل کیفیت: {Object.entries(profile.antinutritional_factors).map(([key, value]) => key + ": " + String(value)).join(" · ")}</small>}
                        </div>
                      </div>;
                    })}
                    {(referenceLibrary.aa_digestibility ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).length > 0 && <div className="analysis-review-list">
                      <div className="draft-section-heading"><strong>ضرایب قابلیت هضم ایلئومی اسیدهای آمینه (AID/SID)</strong><span>داده تجمیعی طیور</span></div>
                      <div className="table-wrap"><table><thead><tr><th>اسید آمینه</th><th>سیستم</th><th>محتوای قابل‌هضم (g/kg)</th><th>قابلیت هضم (%)</th><th>SD (%)</th><th>دامنه</th><th>n</th></tr></thead><tbody>
                        {(referenceLibrary.aa_digestibility ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).map((item: Record<string, any>) => <tr key={item.profile_code + item.amino_acid_id}><td>{referenceNutrientLabel(item.amino_acid_id)}</td><td>{item.digestibility_system}</td><td>{item.digestible_content_g_kg == null ? "—" : Number(item.digestible_content_g_kg).toLocaleString("fa-IR")}</td><td>{item.digestibility_pct == null ? "—" : Number(item.digestibility_pct).toLocaleString("fa-IR")}</td><td>{item.sd_pct == null ? "—" : Number(item.sd_pct).toLocaleString("fa-IR")}</td><td>{item.range_min_pct == null ? "—" : item.range_min_pct + "–" + item.range_max_pct}</td><td>{item.sample_count ?? "—"}</td></tr>)}
                      </tbody></table></div>
                      <small><a href={(referenceLibrary.aa_digestibility ?? []).find((item: Record<string, any>) => item.ingredient_id === referenceIngredientId)?.source_versions?.source_documents?.canonical_url ?? "https://www.feedtables.com/content/lysine-ileal-standardized-poultry"} target="_blank" rel="noreferrer">مشاهده منبع مرجع</a></small>
                    </div>}
                    {(referenceLibrary.inclusion_guidance ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).length > 0 && <div className="analysis-review-list">
                      <div className="draft-section-heading"><strong>شواهد میزان مصرف در مطالعات جوجه گوشتی</strong><span>حد ایمن عمومی نیست</span></div>
                      {(referenceLibrary.inclusion_guidance ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).map((item: Record<string, any>) => <div className="analysis-review-row" key={item.guidance_id}>
                        <div><strong>{item.phase_code} · {(Number(item.tested_inclusion_fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 1 })}٪ آزمایش‌شده</strong>
                          <small>{item.interpretation} · شواهد: {item.evidence_grade} · سن {item.age_day_min} تا {item.age_day_max ?? "—"} روز</small>
                          <small>{item.evidence_summary}</small><small>محدودیت تعمیم: {item.limitations}</small>
                          <small>{item.source_versions?.source_documents?.title ?? item.source_locator} <a href={item.source_versions?.source_documents?.canonical_url ?? item.source_locator} target="_blank" rel="noreferrer">مشاهده مقاله</a></small>
                        </div>
                      </div>)}
                    </div>}
                    {(referenceLibrary.quality_markers ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).length > 0 && <div className="analysis-review-list">
                      <div className="draft-section-heading"><strong>آزمایش‌های کنترل کیفیت پیشنهادی</strong><span>برای محموله واقعی</span></div>
                      {(referenceLibrary.quality_markers ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).map((item: Record<string, any>) => <div className="analysis-review-row" key={item.marker_id}>
                        <div className="analysis-review-main">
                          <strong>{item.marker_name} <span className="muted-note">· {item.test_priority === "critical" ? "ضروری" : item.test_priority === "high" ? "اولویت بالا" : "اولویت متوسط"}</span></strong>
                          <small>{item.marker_category} · {item.unit ?? "واحد وابسته به روش"}</small>
                          <small>روش پیشنهادی: {item.recommended_method}</small>
                          <small>{item.purpose}</small>
                          {item.notes && <small>{item.notes}</small>}{item.source_locator && <small><a href={item.source_locator} target="_blank" rel="noreferrer">مشاهده روش/منبع</a></small>}
                          <small>{item.threshold_status === "not_set" ? "حد پذیرش عمومی در بانک ثبت نشده؛ باید با مشخصات محصول، مقررات و آزمون معتبر تعیین شود." : "حد پذیرش منبع‌محور است؛ قبل از اعمال در فرمول باید دامنه آن بررسی شود."}</small>
                        </div>
                      </div>)}
                    </div>}
                    {(referenceLibrary.quality_marker_reference_values ?? []).filter((item: Record<string, any>) => item.ingredient_quality_markers?.ingredient_id === referenceIngredientId).length > 0 && <div className="analysis-review-list">
                      <div className="draft-section-heading"><strong>مقادیر مرجع شاخص‌های کیفیت</strong><span>میانگین منبع؛ نه نتیجه آزمون محموله</span></div>
                      {(referenceLibrary.quality_marker_reference_values ?? []).filter((item: Record<string, any>) => item.ingredient_quality_markers?.ingredient_id === referenceIngredientId).map((item: Record<string, any>) => <div className="analysis-review-row" key={item.quality_reference_id}>
                        <div>
                          <strong>{item.ingredient_quality_markers?.marker_name ?? item.ingredient_quality_markers?.marker_code}</strong>
                          <small>میانگین مرجع: {Number(item.mean_value).toLocaleString("fa-IR")} ± {item.sd == null ? "—" : Number(item.sd).toLocaleString("fa-IR")} {item.unit} · دامنه: {item.min_value == null || item.max_value == null ? "—" : Number(item.min_value).toLocaleString("fa-IR") + "–" + Number(item.max_value).toLocaleString("fa-IR")} · n={item.sample_count ?? "—"}</small>
                          <small>منطقه/محصول: {item.geography || "—"} · مبنا: {item.basis === "as_fed" ? "ماده اولیه" : item.basis === "dry_matter" ? "ماده خشک" : "گزارش‌شده"}</small>
                          <small>{item.source_versions?.source_documents?.title ?? item.source_locator} · {item.source_versions?.approval_status === "approved" ? "منبع تأییدشده" : "منبع پیش‌نویس"} · {item.source_versions?.source_documents?.license_status === "research_only" ? "فقط پژوهشی" : item.source_versions?.source_documents?.license_status === "commercial_permitted" ? "مجاز تجاری" : "مجوز نامشخص"} · فقط مرجع؛ در موتور فرمولاسیون استفاده نمی‌شود</small>
                          {item.source_versions?.source_documents?.canonical_url && <small><a href={item.source_versions.source_documents.canonical_url} target="_blank" rel="noreferrer">مشاهده منبع</a></small>}
                          {item.notes && <small>{item.notes}</small>}
                        </div>
                      </div>)}
                    </div>}
                    {(referenceLibrary.digestibility_summaries ?? []).filter((item: Record<string, any>) => item.ingredient_id === referenceIngredientId).map((item: Record<string, any>) => <div className="inline-message" key={item.summary_id}>
                      دامنه SID گزارش‌شده در مطالعه: {item.minimum_pct}٪ تا {item.maximum_pct}٪؛ کمترین: {item.minimum_amino_acid_id}، بیشترین: {item.maximum_amino_acid_id}. این دامنه جایگزین ضرایب SID مستقل هر اسید آمینه نیست.
                    </div>)}
                    <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>مرز استفاده علمی</strong><p>{referenceLibrary.notice}</p></div></div>
                  </>}
              </section>
              <ResearchIngredientBank apiBaseUrl={apiBaseUrl ?? ""} accessToken={session?.access_token ?? null} tenantId={workspace?.tenantId ?? null} />
              <TenantIngredientManager
                records={tenantIngredientRecords}
                canManage={!workspace || ["owner", "nutritionist", "farm_manager"].includes(workspace.role)}
                online={online}
                canSyncLocal={Boolean(workspace?.tenantId && online)}
                onSync={async (record) => { await syncLocalTenantIngredient(record); }}
                onSave={(record, changes) => updateManagedTenantIngredient(record, changes, "updated")}
                onArchive={archiveTenantIngredient}
                onRestore={restoreTenantIngredient}
                onLoadHistory={loadTenantIngredientHistory}
              />
              {showIngredientForm && (
                <form className="ingredient-form" onSubmit={handleSaveIngredient}>
                  <label>ماده مرجع<select value={ingredientId} onChange={(event) => setIngredientId(event.target.value)} required>{ingredientCatalog.map((item) => <option key={item.ingredient_id} value={item.ingredient_id}>{item.canonical_name}</option>)}</select></label>
                  <label>کد محموله / Lot<input value={lotCode} onChange={(event) => setLotCode(event.target.value)} maxLength={100} required /></label>
                  <label>تأمین‌کننده<input value={supplierName} onChange={(event) => setSupplierName(event.target.value)} maxLength={160} /></label>
                  <label>کشور مبدأ<input value={originCountry} onChange={(event) => setOriginCountry(event.target.value)} maxLength={80} /></label>
                  <label>شناسه نمونه آزمایشگاه<input value={sampleId} onChange={(event) => setSampleId(event.target.value)} maxLength={120} /></label>
                  <label>ماده خشک (%)<input type="number" min="0.1" max="100" step="0.1" value={dryMatterPercent} onChange={(event) => setDryMatterPercent(event.target.value)} placeholder="در صورت وجود، درصد واقعی را وارد کنید" /></label>
                  <label>قیمت هر کیلوگرم<input inputMode="decimal" value={ingredientPrice} onChange={(event) => setIngredientPrice(event.target.value)} placeholder="اختیاری" /></label>
                  <label>واحد پول<select value={priceCurrency} onChange={(event) => setPriceCurrency(event.target.value)}><option value="IRR">ریال (IRR)</option><option value="USD">دلار (USD)</option><option value="EUR">یورو (EUR)</option></select></label>
                  <label>گواهی آنالیز (COA)<input type="file" accept=".pdf,image/jpeg,image/png" onChange={(event) => setCoaFile(event.target.files?.[0] ?? null)} /></label>
                  {coaFile && <small className="muted-note">{coaFile.name} · {(coaFile.size / 1024).toFixed(0)} KB · پس از اتصال، در فضای خصوصی بارگذاری می‌شود.</small>}
                  <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setShowIngredientForm(false)}>انصراف</button><button type="submit" className="primary-button">ذخیره محموله</button></div>
                </form>
              )}              {priceEditLotId && (
                <form className="ingredient-form" onSubmit={handleSaveLotPrice}>
                  <div className="panel-heading"><div><h3>ثبت قیمت جدید محموله</h3><p>قیمت جدید یک نسخه مستقل است؛ قیمت‌های قبلی و گزارش‌های محاسبه‌شده تغییر نمی‌کنند.</p></div></div>
                  <label>قیمت هر کیلوگرم<input inputMode="decimal" value={priceEditValue} onChange={(event) => setPriceEditValue(event.target.value)} required /></label>
                  <label>واحد پول<select value={priceEditCurrency} onChange={(event) => setPriceEditCurrency(event.target.value)}><option value="IRR">ریال (IRR)</option><option value="USD">دلار (USD)</option><option value="EUR">یورو (EUR)</option></select></label>
                  <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setPriceEditLotId("")}>انصراف</button><button type="submit" className="primary-button">ثبت نسخه قیمت</button></div>
                </form>
              )}
              {priceMessage && <div className="inline-message"><Beaker size={17} />{priceMessage}</div>}
              {saveMessage && <div className="inline-message"><Beaker size={17} />{saveMessage}</div>}
              {ingredients.length === 0 ? <EmptyState icon={Boxes} title="هنوز محموله‌ای ثبت نشده است" text="ماده مرجع را از کاتالوگ انتخاب کنید؛ برای هر محموله قیمت و COA مستقل ثبت کنید و ماده خشک را فقط در صورت داشتن نتیجه واقعی وارد کنید." /> : (
                <div className="table-wrap"><table><thead><tr><th>ماده مرجع</th><th>کد محموله</th><th>قیمت / کیلو</th><th>COA</th><th>تأیید محموله</th><th>همگام‌سازی</th><th>اقدام</th></tr></thead><tbody>
                  {ingredients.map((item) => <tr key={item.id}><td><strong>{item.ingredientName}</strong><small>{item.supplierName ?? "تأمین‌کننده ثبت نشده"}</small></td><td>{item.lotCode}</td><td>{item.pricePerKg === null ? "ثبت نشده" : item.pricePerKg.toLocaleString("fa-IR") + " " + item.currency}</td><td>{item.coaDocumentRef ? item.coaReviewStatus === "approved" ? "تأییدشده" : item.coaReviewStatus === "rejected" ? "ردشده" : "در انتظار" : "ندارد"}</td><td>{item.status === "verified" ? "تأییدشده" : item.status === "rejected" ? "ردشده" : item.status === "provisional" ? "موقت" : item.status === "expired" ? "منقضی" : "تأییدنشده"}</td><td>{item.syncState === "synced" ? "همگام‌شده" : item.syncState === "conflict" ? "تعارض" : "در صف"}</td><td><div className="row-actions">{workspace && ["owner", "nutritionist", "farm_manager"].includes(workspace.role) && <button className="tiny-action" onClick={() => { setPriceEditLotId(item.id); setPriceEditValue(""); setPriceEditCurrency(item.currency); setPriceMessage(""); }}>قیمت جدید</button>}<button className="tiny-action" disabled={!online || item.syncState !== "synced"} onClick={() => void handleLoadPriceHistory(item)}>تاریخچه قیمت</button>{item.coaDocumentRef && <button className="tiny-action" disabled={!online} onClick={() => void handleDownloadCoa(item)}>دریافت COA</button>}{canReviewData && <>{item.coaDocumentRef && item.coaReviewStatus === "pending" && <button className="tiny-action" onClick={() => void handleReviewCoa(item,"approved")}>تأیید COA</button>}{item.status !== "verified" && item.syncState === "synced" && item.coaDocumentRef && item.coaReviewStatus === "approved" && <button className="tiny-action" onClick={() => void handleReviewLot(item,"verified")}>تأیید محموله</button>}{workspace && ["owner", "nutritionist"].includes(workspace.role) && <button className="tiny-action" disabled={Boolean(v11MatrixLoadingLotId) || item.syncState !== "synced"} onClick={() => void handleV11MatrixPreview(item)}>{v11MatrixLoadingLotId === item.id ? "در حال بررسی…" : "ماتریس v1.1"}</button>}</>}</div></td></tr>)}
                </tbody></table></div>
              )}
              {priceHistoryLotId && (
                <section className="draft-section">
                  <div className="draft-section-heading"><strong>تاریخچه قیمت · {ingredients.find((lot) => lot.id === priceHistoryLotId)?.lotCode ?? ""}</strong><button className="tiny-action" onClick={() => { setPriceHistoryLotId(""); setPriceHistoryRows([]); }}>بستن</button></div>
                  {priceHistoryLoading ? <p className="muted-note">در حال دریافت تاریخچه…</p>
                    : priceHistoryRows.length === 0 ? <p className="muted-note">برای این محموله سابقه قیمت ثبت‌شده‌ای یافت نشد.</p>
                    : <div className="table-wrap"><table><thead><tr><th>قیمت / کیلو</th><th>واحد</th><th>شروع اعتبار</th><th>پایان اعتبار</th><th>منبع ثبت</th></tr></thead><tbody>
                      {priceHistoryRows.map((row) => <tr key={String(row.price_id)}><td>{Number(row.price_per_kg_as_fed).toLocaleString("fa-IR")}</td><td>{String(row.currency)}</td><td>{formatPersianDate(String(row.valid_from))}</td><td>{row.valid_until ? formatPersianDate(String(row.valid_until)) : "قیمت جاری"}</td><td>{String(row.price_source ?? "—")}</td></tr>)}
                    </tbody></table></div>}
                </section>
              )}
              {(v11MatrixPreviewError || v11MatrixPreview) && (
                <section className="draft-section">
                  <div className="draft-section-heading"><strong>نتیجه پیش‌نمایش ماتریس v1.1</strong><span>{String(v11MatrixPreview?.status ?? "نیازمند بررسی")}</span></div>
                  <p className="muted-note">محموله: {ingredients.find((item) => item.id === v11MatrixPreviewLotId)?.lotCode ?? v11MatrixPreviewLotId} · پروفایل ساختاری: {v11MatrixStrain}</p>
                  {v11MatrixPreviewError && <div className="field-error">{v11MatrixPreviewError}</div>}
                  {v11MatrixPreview && <>
                    {v11MatrixPreview.message && <p className="muted-note">{String(v11MatrixPreview.message)}</p>}
                    {Array.isArray(v11MatrixPreview.missing_analytes) && v11MatrixPreview.missing_analytes.length > 0 && <p className="field-error">آنالیت‌های ناقص: {v11MatrixPreview.missing_analytes.join("، ")}</p>}
                    {Array.isArray(v11MatrixPreview.excluded_nutrient_ids) && v11MatrixPreview.excluded_nutrient_ids.length > 0 && <p className="muted-note">شناسه‌های خارج از crosswalk: {v11MatrixPreview.excluded_nutrient_ids.join("، ")}</p>}
                    {Object.keys(v11MatrixPreview.nutrients_per_kg ?? {}).length > 0 && <div className="table-wrap"><table><thead><tr><th>شاخص موتور</th><th>مقدار</th><th>واحد / سیستم</th></tr></thead><tbody>
                      {Object.entries(v11MatrixPreview.nutrients_per_kg as Record<string, number>).map(([nutrient, value]) => {
                        const meta = (v11MatrixPreview.nutrient_metadata ?? {})[nutrient] ?? {};
                        return <tr key={nutrient}><td>{nutrient}</td><td>{Number(value).toLocaleString("fa-IR")}</td><td>{String(meta.unit ?? "—")} · {String(meta.system_id ?? "—")}</td></tr>;
                      })}
                    </tbody></table></div>}
                    <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>صرفاً پیش‌نمایش ماتریس</strong><p>این خروجی به حل‌گر متصل نیست، سیاست مصرف و نیازمندی‌ها را ارزیابی نمی‌کند و مجوز تولید یا توصیه جیره محسوب نمی‌شود.</p></div></div>
                  </>}
                </section>
              )}
              {showAnalysisForm && <form className="ingredient-form analysis-form" onSubmit={handleSaveAnalysis}>
                <div className="panel-heading"><div><h3>ثبت آنالیز آزمایشگاهی محموله</h3><p>مقادیر فقط پس از بازبینی و تأیید متخصص وارد موتور می‌شوند.</p></div></div>
                <label>محموله<select value={analysisLotId} onChange={(event) => setAnalysisLotId(event.target.value)} required><option value="">انتخاب محموله</option>{ingredients.map((lot) => <option key={lot.id} value={lot.id}>{lot.ingredientName} · {lot.lotCode}</option>)}</select></label>
                <label>ماده مغذی<select value={analysisNutrientId} onChange={(event) => { const nutrientId = event.target.value; setAnalysisNutrientId(nutrientId); setAnalysisDigestibility(defaultDigestibilitySystem(nutrientId)); setAnalysisEnergy(defaultEnergySystem(nutrientId) ?? "none"); setAnalysisUnit(defaultAssayUnit(nutrientId)); }} required><option value="">انتخاب ماده مغذی</option>{INGREDIENT_ANALYSIS_NUTRIENTS.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select></label>
                {analysisNutrientId.startsWith("AA_") && <p className="muted">این رکورد، اسیدآمینه کل است؛ به SID تبدیل نمی‌شود و تا تأیید قرارداد runtime موتور، در preview جیره وارد نخواهد شد.</p>}
                <label>مقدار<input type="number" step="any" min="0" value={analysisValue} onChange={(event) => setAnalysisValue(event.target.value)} required /></label>
                <label>واحد<select value={analysisUnit} onChange={(event) => setAnalysisUnit(event.target.value)}><option value="">انتخاب واحد</option>{["%","g/kg","mg/kg","kcal/kg","ppm","mg/bird/day"].map((unit) => <option key={unit} value={unit}>{unit}</option>)}</select></label>
                <label>مبنای نمونه<select value={analysisBasis} onChange={(event) => setAnalysisBasis(event.target.value as "as_fed" | "dry_matter")}><option value="as_fed">As-fed</option><option value="dry_matter">Dry matter</option></select></label>
                <label>سیستم قابلیت هضم<select value={analysisDigestibility} onChange={(event) => setAnalysisDigestibility(event.target.value)}>{["not_applicable","total","AID","SID","digestible","available","available_classical","available_cobb_unspecified","available_hubbard_unspecified"].map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
                <label>سیستم انرژی<select value={analysisEnergy} onChange={(event) => setAnalysisEnergy(event.target.value)}><option value="none">ندارد</option><option value="ME">ME</option><option value="AME">AME</option><option value="AMEn">AMEn</option><option value="NE">NE</option></select></label>
                <label>روش آزمایش<select value={analysisMethod} onChange={(event) => setAnalysisMethod(event.target.value)}><option value="COA">COA</option><option value="wet_chemistry">شیمی تر</option><option value="NIR">NIR</option><option value="calculation">محاسباتی</option><option value="manual_entry">ورود دستی</option></select></label>
                <label>نام آزمایشگاه<input value={analysisLabName} onChange={(event) => setAnalysisLabName(event.target.value)} maxLength={160} required /></label>
                <label>عدم قطعیت (اختیاری)<input type="number" min="0" step="any" value={analysisUncertainty} onChange={(event) => setAnalysisUncertainty(event.target.value)} /></label>
                <PersianDateInput label="تاریخ نمونه‌گیری (شمسی)" value={analysisSampleDate} onChange={setAnalysisSampleDate} />
                <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setShowAnalysisForm(false)}>انصراف</button><button type="submit" className="primary-button">ذخیره آنالیز</button></div>
              </form>}
              {analysisMessage && <div className="inline-message"><Beaker size={17} />{analysisMessage}</div>}
              {analysisRecords.length > 0 && <div className="analysis-review-list"><div className="draft-section-heading"><strong>آنالیزها و وضعیت بازبینی</strong><span>{analysisRecords.length.toLocaleString("fa-IR")} رکورد</span></div>
                {analysisRecords.map((item) => { const lot = ingredients.find((row) => row.id === item.lotId); return <div className="analysis-review-row" key={item.id}><div><strong>{item.nutrientId} · {item.value.toLocaleString("fa-IR")} {item.unit}</strong><small>{lot?.ingredientName ?? "محموله"} · {lot?.lotCode ?? item.lotId.slice(0,8)} · {item.digestibilitySystem} · {item.basis}</small><small>{item.method} · {item.labName ?? "آزمایشگاه ثبت‌نشده"} · {formatPersianDate(item.sampleDate)}</small></div><span className={"status-tag " + (item.reviewStatus === "approved" ? "success" : item.reviewStatus === "rejected" || item.reviewStatus === "superseded" ? "muted" : "pending")}>{item.reviewStatus === "approved" ? "تأییدشده" : item.reviewStatus === "rejected" ? "ردشده" : item.reviewStatus === "superseded" ? "جایگزین‌شده" : item.syncState === "synced" ? "در انتظار بازبینی" : "در صف ارسال"}</span>{canReviewData && item.syncState === "synced" && item.reviewStatus === "pending" && <div className="row-actions"><button className="tiny-action" onClick={() => void handleReviewAnalysis(item,"approved")}>تأیید</button><button className="tiny-action danger" onClick={() => void handleReviewAnalysis(item,"rejected")}>رد</button></div>}</div>; })}
              </div>}
              <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>گیت ورود داده به موتور</strong><p>محموله باید تأیید شود، COA پیوست‌شده باید تأیید شده باشد، آنالیز هر ماده مغذی باید جداگانه تأیید شود و قیمت معتبر با واحد پول سازگار ثبت شده باشد. هیچ مقدار pending یا ردشده وارد محاسبات نمی‌شود.</p></div></div>
            </section>
          )}

          {page === "profiles" && (
            <section className="panel workspace-panel">
              {workspace && ["owner", "nutritionist"].includes(workspace.role) && (
                <section className="panel nested-panel">
                  <div className="panel-heading">
                    <div><h3>پیش‌نمایش علمی NASEM 2026 · جدول ۱۴-۱</h3><p>رکورد روزانه Cobb 500 early-developing؛ فقط برای بازبینی منبع</p></div>
                    <span className="status-tag pending">پیش‌نمایش · غیرعملیاتی</span>
                  </div>
                  <div className="form-grid">
                    <label>سن جوجه (روز)
                      <input type="number" min="1" max="56" step="1" value={nasemAgeDay} onChange={(event) => setNasemAgeDay(event.target.value)} />
                    </label>
                    <label>جنسیت
                      <select value={nasemSex} onChange={(event) => setNasemSex(event.target.value as "male" | "female")}>
                        <option value="male">نر</option><option value="female">ماده</option>
                      </select>
                    </label>
                  </div>
                  <div className="panel-footer">
                    <span className="muted-note">این مقادیر وارد حل‌گر جیره نمی‌شوند و جایگزین پروفایل تأییدشده نیستند.</span>
                    <button className="primary-button" type="button" onClick={() => void handleLoadNasemPreview()} disabled={!online || !session?.access_token || !workspace.tenantId || nasemPreviewLoading}>
                      {nasemPreviewLoading ? "در حال دریافت..." : "دریافت رکورد منبع"}
                    </button>
                  </div>
                  {nasemPreviewError && <div className="inline-message error-message">{nasemPreviewError}</div>}
                  {nasemPreview && (() => {
                    const source = nasemPreview.source_record ?? {};
                    return <div className="candidate-result">
                      <div className="candidate-result-row"><span>شناسه منبع</span><strong>{source.source_id}</strong></div>
                      <div className="candidate-result-row"><span>محل دقیق در PDF</span><strong>{source.source_locator}</strong></div>
                      <div className="candidate-result-row"><span>وزن بدن</span><strong>{Number(source.body_weight_g).toLocaleString("fa-IR")} گرم</strong></div>
                      <div className="candidate-result-row"><span>انرژی متابولیزه روزانه</span><strong>{Number(source.metabolizable_energy_kcal_bird_day).toLocaleString("fa-IR")} kcal/bird/day</strong></div>
                      <div className="candidate-result-row"><span>خوراک مصرفی روزانه</span><strong>{Number(source.feed_intake_g_bird_day).toLocaleString("fa-IR")} گرم</strong></div>
                      <div className="candidate-result-row"><span>SID Lysine در جیره</span><strong>{Number(source.sid_lysine_pct_diet).toLocaleString("fa-IR")}٪</strong></div>
                      <div className="candidate-result-row"><span>SID Lysine روزانه</span><strong>{Number(source.sid_lysine_mg_bird_day).toLocaleString("fa-IR")} mg/bird/day</strong></div>
                      <p className="muted-note">{source.scope_note}</p>
                      <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>وضعیت: Draft · مجوز استفاده نامشخص · استفاده عملیاتی ممنوع</strong><p>{nasemPreview.notice}</p></div></div>
                    </div>;
                  })()}
                </section>
              )}
              {workspace && ["owner", "nutritionist"].includes(workspace.role) && (
                <section className="panel nested-panel">
                  <div className="panel-heading">
                    <div><h3>کاتالوگ مستقل آرین و Indian River</h3><p>بازخوانی نسخه‌دار جداول اصلی؛ این پیش‌نمایش به حل‌گر جیره متصل نیست.</p></div>
                    <span className="status-tag pending">پیش‌نمایش علمی · غیرعملیاتی</span>
                  </div>
                  <div className="form-grid">
                    <label>سویه
                      <select value={nativeStrainId} onChange={(event) => {
                        const next = event.target.value as "INDIAN_RIVER" | "ARIAN_BROILER";
                        setNativeStrainId(next);
                        setNativeStrainPreview(null);
                        setNativeStrainPreviewError("");
                      }}>
                        <option value="INDIAN_RIVER">Indian River</option>
                        <option value="ARIAN_BROILER">آرین ۱۳۹۹</option>
                      </select>
                    </label>
                    <label>سن (روز)
                      <input type="number" min="0" max="70" step="1" value={nativeStrainAge} onChange={(event) => setNativeStrainAge(event.target.value)} />
                    </label>
                    {nativeStrainId === "INDIAN_RIVER" ? <>
                      <label>وزن هدف (کیلوگرم)
                        <input type="number" min="0.1" max="8" step="0.01" value={nativeStrainWeightKg} onChange={(event) => setNativeStrainWeightKg(event.target.value)} />
                      </label>
                      <label>پروفایل / کلاس منبع
                        <select value={nativeStrainProfileCode} onChange={(event) => setNativeStrainProfileCode(event.target.value)}>
                          <option value="IR_STD_LE_2KG">استاندارد · تا ۲ کیلوگرم</option>
                          <option value="IR_STD_2_0_TO_3_5KG">استاندارد · ۲ تا ۳٫۵ کیلوگرم</option>
                          <option value="IR_STD_GT_3_5KG">استاندارد · بیش از ۳٫۵ کیلوگرم</option>
                          <option value="IR_ALL_PLANT_1_7_TO_3_5KG">تماماً گیاهی · ۱٫۷ تا ۳٫۵ کیلوگرم</option>
                        </select>
                      </label>
                    </> : (
                      <label>جدول آرین
                        <select value={nativeArianSourceTable} onChange={(event) => setNativeArianSourceTable(event.target.value)}>
                          <option value="">همه جداول قابل‌اعمال</option>
                          <option value="15">جدول ۱۵ · انرژی و لیزین قابل‌هضم</option>
                          <option value="16">جدول ۱۶ · نسبت‌های اسیدآمینه</option>
                          <option value="17">جدول ۱۷ · پروتئین و اسیدهای آمینه</option>
                          <option value="18">جدول ۱۸ · افزودنی مرحله‌ای</option>
                          <option value="19">جدول ۱۹ · پرمیکس تک‌مرحله‌ای جایگزین</option>
                        </select>
                      </label>
                    )}
                  </div>
                  <div className="panel-footer">
                    <span className="muted-note">منبع خام با مبنا و سیستم خودش نمایش داده می‌شود؛ هیچ تبدیل یا پروکسی خودکاری اعمال نمی‌شود.</span>
                    <button className="primary-button" type="button" onClick={() => void handleLoadNativeStrainPreview()} disabled={!online || !session?.access_token || !workspace.tenantId || nativeStrainPreviewLoading}>
                      {nativeStrainPreviewLoading ? "در حال دریافت…" : "دریافت جداول منبع"}
                    </button>
                  </div>
                  {nativeStrainPreviewError && <div className="inline-message error-message">{nativeStrainPreviewError}</div>}
                  {nativeStrainPreview && (() => {
                    const source = nativeStrainPreview.source ?? {};
                    const rows = Array.isArray(nativeStrainPreview.nutrient_rows) ? nativeStrainPreview.nutrient_rows : [];
                    const ratioRows = Array.isArray(nativeStrainPreview.ideal_aa_ratio_reference) ? nativeStrainPreview.ideal_aa_ratio_reference : [];
                    const valueText = (row: Record<string, any>) => {
                      const value = row.parsed_value ?? row.value ?? "—";
                      return Array.isArray(value) ? value.join("–") : String(value);
                    };
                    return <div className="candidate-result">
                      <div className="candidate-result-row"><span>وضعیت کاتالوگ</span><strong>{String(nativeStrainPreview.status ?? "—")}</strong></div>
                      <div className="candidate-result-row"><span>منبع / نسخه</span><strong>{String(source.source_id ?? "—")} · {String(source.source_version ?? "—")}</strong></div>
                      <div className="candidate-result-row"><span>مرحله</span><strong>{String(nativeStrainPreview.phase?.phase ?? nativeStrainPreview.premix_mode ?? "مرجع مستقل")}</strong></div>
                      <div className="candidate-result-row"><span>تعداد رکوردهای منبع</span><strong>{rows.length.toLocaleString("fa-IR")}</strong></div>
                      {source.source_locator && <p className="muted-note">محل منبع: {String(source.source_locator)}</p>}
                      {nativeStrainPreview.release_gate?.issues?.length > 0 && <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>گیت‌های باز منبع</strong><p>{nativeStrainPreview.release_gate.issues.map((item: string) => String(item)).join(" · ")}</p></div></div>}
                      {Object.keys(nativeStrainPreview.ambiguous_nutrients ?? {}).length > 0 && <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>انتخاب جدول لازم است</strong><p>{Object.entries(nativeStrainPreview.ambiguous_nutrients as Record<string, string[]>).map(([id, tables]) => id + ": جدول " + tables.join(" / ")).join(" · ")}</p></div></div>}
                      {ratioRows.length > 0 && <div className="analysis-review-list">
                        <div className="draft-section-heading"><strong>نسبت‌های ایده‌آل اسیدهای آمینه · مرجع مستقل</strong><span>{ratioRows.length.toLocaleString("fa-IR")} ردیف</span></div>
                        {ratioRows.map((row: Record<string, any>) => <div className="analysis-review-row" key={String(row.amino_acid_code) + String(row.phase)}><strong>{String(row.amino_acid_code)}</strong><span>{String(row.ratio_percent_of_SID_lysine)}٪ لیزین SID</span><small>{String(row.phase)} · {String(row.source_id)}</small></div>)}
                      </div>}
                      {rows.length > 0 && <div className="table-wrap"><table><thead><tr><th>شاخص</th><th>مقدار منبع</th><th>واحد</th><th>جدول / فاز</th><th>سیستم / وضعیت</th></tr></thead><tbody>
                        {rows.map((row: Record<string, any>, index: number) => <tr key={String(row.nutrient_code ?? row.nutrient_id) + String(row.source_table ?? row.phase_code ?? row.phase) + index}>
                          <td>{String(row.nutrient_code ?? row.nutrient_id ?? "—")}</td>
                          <td>{valueText(row)}</td>
                          <td>{String(row.unit ?? "—")}</td>
                          <td>{String(row.source_table ? "جدول " + row.source_table : row.phase_code ?? row.phase ?? "—")}</td>
                          <td>{String(row.digestibility_system ?? row.energy_system ?? row.record_status ?? row.constraint_type ?? row.application_scope ?? "مرجع")}</td>
                        </tr>)}
                      </tbody></table></div>}
                      {Array.isArray(nativeStrainPreview.warnings) && nativeStrainPreview.warnings.map((warning: string, index: number) => <p className="muted-note" key={index}>{warning}</p>)}
                      <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>محدودیت استفاده</strong><p>این داده‌ها فقط برای بررسی علمی و تطبیق منبع هستند؛ solver_eligible=false و production_eligible=false باقی می‌مانند.</p></div></div>
                    </div>;
                  })()}
                </section>
              )}
              <div className="panel-heading"><div><h3>رجیستری استانداردها و منابع</h3><p>هر نیاز تغذیه‌ای با منبع، نسخه، دامنه و مبنای تغذیه‌ای مستقل نگهداری می‌شود.</p></div><span className="panel-icon"><BookOpen size={18} /></span></div>
              {profileReviewMessage && <div className="inline-message"><ShieldCheck size={17} />{profileReviewMessage}</div>}
              {workspace?.role === "owner" && !sourceReviewAllowed && <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>دسترسی بازبینی منبع سراسری</strong><p>تأیید علمی منابع سراسری فقط برای حسابی فعال است که به‌طور رسمی در فهرست Platform Source Reviewer ثبت شده باشد؛ مالک Workspace به‌تنهایی این اختیار را ندارد.</p></div></div>}
              {profileSources.length === 0 ? <EmptyState icon={BookOpen} title="پروفایل منبع ثبت نشده" text="منابع عددی پس از ثبت نسخه، دامنه سویه و تأیید علمی قابل استفاده خواهند شد." /> : (
                <div className="profile-list">
                  {profileSources.map((row) => {
                    const version = Array.isArray(row.source_versions) ? row.source_versions[0] : row.source_versions;
                    const doc = Array.isArray(version?.source_documents) ? version.source_documents[0] : version?.source_documents;
                    const strainVersion = Array.isArray(row.strain_profile_versions) ? row.strain_profile_versions[0] : row.strain_profile_versions;
                    const evidence = row.evidence_class === "breeder_recommendation" ? "توصیه شرکت اصلاح‌کننده" : row.evidence_class === "NASEM_minimum" ? "حداقل مرجع NASEM" : row.evidence_class;
                    const market = row.market_weight_min_g || row.market_weight_max_g ? `${row.market_weight_min_g ?? "—"} تا ${row.market_weight_max_g ?? "—"} گرم` : (row.market_class ?? "دامنه عمومی منبع");
                    const approved = row.approval_status === "approved" && version?.approval_status === "approved" && strainVersion?.approval_status === "approved";
                    return <div className="profile-row" key={row.requirement_profile_id}><span className="profile-symbol"><FlaskConical size={18} /></span><div><strong>{doc?.title ?? row.policy_label}</strong><small>{evidence} · {version?.version_label ?? "نسخه نامشخص"} · {market}</small><small>{row.source_selection_note}</small><small>وضعیت علمی: {approved ? "تأییدشده" : row.approval_status === "blocked" ? "مسدود" : "در انتظار بازبینی"}</small>{version?.locator && <a href={version.locator} target="_blank" rel="noreferrer">مشاهده نسخه دقیق منبع</a>}{doc?.canonical_url && doc.canonical_url !== version?.locator && <a href={doc.canonical_url} target="_blank" rel="noreferrer">صفحه رسمی ناشر</a>}{workspace?.role === "owner" && sourceReviewAllowed && row.approval_status !== "approved" && row.approval_status !== "blocked" && <div className="row-actions"><button className="tiny-action" onClick={() => void handleReviewSourceProfile(row,"approved")}>تأیید این جدول</button><button className="tiny-action danger" onClick={() => void handleReviewSourceProfile(row,"blocked")}>مسدودکردن</button></div>}</div><span className="profile-status">{approved ? "تأییدشده" : row.approval_status === "blocked" ? "مسدود" : "پیش‌نویس"}</span></div>;
                  })}
                </div>
              )}
              <section className="panel workspace-panel">
                 <div className="panel-heading"><div><h3>سیاست‌های مصرف مواد اولیه</h3><p>حداقل/حداکثر ورود فقط با منبع نسخه‌دار، دامنه دقیق و بازبینی مجاز می‌شود.</p></div><span className="panel-icon"><ShieldCheck size={18} /></span></div>
                 {!sourceReviewAllowed ? (
                   <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>دسترسی بازبینی سیاست فعال نیست</strong><p>ایجاد و تأیید سیاست مصرف نیازمند Platform Source Reviewer است. راهنمای ورود آزمایش‌شده یا درصد استفاده در یک مقاله، به‌تنهایی حد مجاز مصرف محسوب نمی‌شود و به سیاست عملیاتی تبدیل نخواهد شد.</p></div></div>
                 ) : (
                   <>
                     <form onSubmit={handleCreateIngredientUsePolicy}>
                       <div className="form-grid">
                         <label>شناسه ماده اولیه<input value={ingredientPolicyForm.ingredientId} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, ingredientId: event.target.value }))} required /></label>
                         <label>نسخه سیاست<input value={ingredientPolicyForm.policyVersion} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, policyVersion: event.target.value }))} required /></label>
                         <label>شناسه UUID نسخه منبع<input value={ingredientPolicyForm.sourceVersionId} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, sourceVersionId: event.target.value }))} required /></label>
                         <label>حداقل ورود (کسر ۰ تا ۱)<input type="number" min="0" max="1" step="0.0001" value={ingredientPolicyForm.minInclusion} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, minInclusion: event.target.value }))} required /></label>
                         <label>حداکثر ورود (کسر ۰ تا ۱)<input type="number" min="0" max="1" step="0.0001" value={ingredientPolicyForm.maxInclusion} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, maxInclusion: event.target.value }))} required /></label>
                         <label>محل دقیق شواهد<input value={ingredientPolicyForm.evidenceLocator} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, evidenceLocator: event.target.value }))} required /></label>
                         <label>عنوان سیاست<input value={ingredientPolicyForm.policyLabel} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, policyLabel: event.target.value }))} required /></label>
                       </div>
                       <label>دامنه سیاست (JSON دقیق؛ سویه، جنس، سن و فاز)<textarea rows={4} value={ingredientPolicyForm.scopeJson} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, scopeJson: event.target.value }))} placeholder={'{"species":"chicken","production_class":"broiler","strain_profile_ids":["COBB500"],"sex_basis":["as_hatched"],"age_day_min":1,"age_day_max":14}'} required /></label>
                       <label>دلیل ایجاد و مستند بازبینی<textarea rows={3} value={ingredientPolicyForm.creationNote} onChange={(event) => setIngredientPolicyForm((form) => ({ ...form, creationNote: event.target.value }))} required /></label>
                       <div className="panel-footer"><span className="muted-note">ثبت این فرم فقط یک پیش‌نویس ایجاد می‌کند؛ تأیید منبع، مجوز و reviewer همچنان الزامی است.</span><button className="primary-button" type="submit" disabled={ingredientPolicyQueueLoading}>ثبت پیش‌نویس سیاست</button></div>
                     </form>
                     <div className="panel-footer"><button className="secondary-button" type="button" disabled={ingredientPolicyQueueLoading} onClick={() => void handleLoadIngredientPolicyQueue()}>{ingredientPolicyQueueLoading ? "در حال دریافت..." : "بارگذاری صف سیاست‌ها"}</button></div>
                     {ingredientPolicyQueue.map((row) => {
                       const canApprove = row.source_version_approval_status === "approved" && ["commercial_permitted", "public_domain"].includes(row.license_status) && row.hash_scope === "normalized_extract" && /^[0-9a-f]{64}$/i.test(String(row.source_hash ?? ""));
                       return <div className="profile-row" key={row.policy_id}>
                         <span className="profile-symbol"><ShieldCheck size={18} /></span>
                         <div><strong>{row.policy_label} · {row.ingredient_id}</strong><small>سیاست {row.policy_version} · {row.source_id} · {row.source_version}</small><small>دامنه: {JSON.stringify(row.scope)} · ورود {(Number(row.min_inclusion) * 100).toLocaleString("fa-IR")} تا {(Number(row.max_inclusion) * 100).toLocaleString("fa-IR")}٪</small><small>مجوز: {row.license_status} · وضعیت نسخه منبع: {row.source_version_approval_status} · وضعیت: {row.approval_status}</small><small>شاهد: {row.evidence_locator}</small><small>دلیل ایجاد: {row.creation_note}</small><div className="row-actions"><button className="tiny-action" disabled={!canApprove || ingredientPolicyQueueLoading} onClick={() => void handleReviewIngredientUsePolicy(row, "approved")}>تأیید سیاست</button><button className="tiny-action danger" disabled={ingredientPolicyQueueLoading} onClick={() => void handleReviewIngredientUsePolicy(row, "blocked")}>مسدودکردن</button></div>{!canApprove && <small className="field-error">تأیید مجاز نیست: نسخه منبع باید approved، دارای مجوز تجاری/عمومی و hash_scope=normalized_extract باشد.</small>}</div>
                         <span className="profile-status">{row.approval_status}</span>
                       </div>;
                     })}
                   </>
                 )}
                 {ingredientPolicyQueueMessage && <div className="inline-message"><ShieldCheck size={17} />{ingredientPolicyQueueMessage}</div>}
               </section>
               <div className="notice-banner compact"><Database size={18} /><div><strong>مخزن نسخه‌دار داده‌ها</strong><p>{profileSources.length.toLocaleString("fa-IR")} پروفایل منبع و {supplementSpecCount.toLocaleString("fa-IR")} مشخصه افزودنیِ ثبت‌شده و دارای منبع قابل‌ردیابی قابل‌نمایش است. مقادیر ویتامین و عناصر کم‌مقدار در جدول مستقل «افزودنی به ازای هر کیلو خوراک» نگهداری می‌شوند و با حداقل کل جیره یکی نیستند.</p></div></div>
              <div className="supplement-spec-list"><div className="draft-section-heading"><strong>افزودنی‌های تأییدشده شرکت اصلاح‌کننده</strong><span>{supplementSpecCount.toLocaleString("fa-IR")} مشخصه</span></div>
                {supplementSpecCount === 0 && <p className="muted-note">در حال حاضر مشخصه عددیِ دارای تأیید علمی برای نمایش وجود ندارد.</p>}
                {supplementGroups.map((group) => <details className="supplement-group" key={group.strain + group.table}>
                  <summary>{group.strain} · جدول {group.table} · وزن بازار {group.min ?? "—"} تا {group.max ?? "—"} گرم · {group.items.length.toLocaleString("fa-IR")} ردیف</summary>
                  <div className="supplement-items">{group.items.map((item) => <div className="supplement-item" key={item.supplement_spec_id}><strong>{item.nutrient_id}</strong><span>{Number(item.value).toLocaleString("fa-IR")} {item.unit}</span><small>{item.scope?.phase_code ?? "مرحله نامشخص"} · {item.source_locator} · {item.approval_status === "approved" ? "تأییدشده" : "پیش‌نویس"}</small></div>)}</div>
                </details>)}
                <p className="muted-note">این مقادیر، سطح افزودنی موردنیاز در هر کیلوگرم خوراک نهایی هستند؛ با حداقل کل ماده مغذی جیره یکی نیستند. برای ورود ایمن به LP باید محصول پرمیکس واقعی با غلظت هر ماده مغذی به‌ازای هر کیلوگرم خودِ محصول، واحد و potency مشخص و آنالیز/COA تأییدشده ثبت شود. تا آن زمان این مشخصه‌ها فقط مرجع توصیه شرکت‌اند و وارد حل‌گر نمی‌شوند.</p>
              </div>
              <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>ترتیب انتخاب منبع در موتور: شرکت اصلاح‌کننده ← NASEM واجد شرایط</strong><p>NASEM جایگزین عمومی همه سویه‌ها نیست. هر fallback باید با جنسیت، سن، وزن زنده، سویه و نوع داده جدول مطابقت داشته باشد. مبنای انرژی و قابلیت هضم نیز بین منابع بدون تبدیل معتبر با هم ادغام نمی‌شوند.</p></div></div>
              <div className="notice-banner compact"><CircleHelp size={18} /><div><strong>پروفایل آرین مستقل است.</strong><p>تا زمان وجود توصیه عددی رسمی آرین، استفاده از Ross 308 فقط با برچسب Proxy و تأیید صریح متخصص مجاز است.</p></div></div>
            </section>
          )}
          {page === "reports" && (
            <section className="panel workspace-panel">
              <div className="panel-heading"><div><h3>گزارش‌ها و سوابق محاسبات</h3><p>هر اجرا با snapshot ورودی، خروجی، هش منبع و گزارش اعتبارسنجی نگهداری می‌شود.</p></div><span className="panel-icon"><FileChartColumn size={18} /></span></div>
              {reportMessage && <div className="inline-message"><Archive size={17} />{reportMessage}</div>}
              {candidateResult?.offline && <div className="candidate-result">
                <div className="draft-section-heading"><strong>آخرین Candidate آفلاین این نشست</strong><span>فقط محلی · نیازمند بازاعتبارسنجی آنلاین</span></div>
                <p>هزینه محلی هر کیلو: <strong>{Number(candidateResult.cost_per_kg_as_fed).toLocaleString("fa-IR")} {candidateResult.currency}</strong></p>
                {Object.entries(candidateResult.inclusions ?? {}).map(([ingredientId, fraction]) => <div className="candidate-result-row" key={ingredientId}><span>{ingredientId}</span><strong>{(Number(fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}٪</strong></div>)}
                <p className="muted-note">این محاسبه در سوابق سرور ثبت نشده و قیمت محموله در حالت آفلاین قابل بازبینی زنده نیست.</p>
              </div>}
              {reports.length === 0 && !candidateResult?.offline && <EmptyState icon={FileChartColumn} title="هنوز گزارشی ثبت نشده" text="پس از اجرای آنلاین Candidate یا تحلیل معتبر، سوابق محاسبات در این بخش نمایش داده می‌شوند." />}
              {reports.length > 0 && <div className="report-list">{reports.map((report) => {
                const engine = Array.isArray(report.engine_versions) ? report.engine_versions[0] : report.engine_versions;
                const result = report.output_snapshot ?? {};
                const manifest = Array.isArray(report.source_manifest) ? report.source_manifest : [];
                return <article className="report-row" key={report.engine_run_id}>
                  <div className="report-row-main"><strong>{engine?.engine_id === "ration_lp" ? "اجرای موتور بهینه‌سازی" : "تحلیل جیره"}</strong><small>{formatPersianDate(report.created_at)} · نسخه {engine?.semantic_version ?? "نامشخص"}</small></div>
                  <div className="report-row-meta"><span className="status-tag success">{report.result_class === "candidate_only" ? "کاندیدای جیره" : "تحلیل"}</span><span>{result.status ?? report.status}</span><small>{manifest.length.toLocaleString("fa-IR")} منبع ثبت‌شده</small><code>{String(report.engine_run_id).slice(0, 8)}</code></div>
                  <details><summary>جزئیات منشأ و اعتبارسنجی</summary>
                    <p>هش ورودی: <code>{report.source_snapshot_hash}</code></p>
                    <p>هش خروجی: <code>{report.output_snapshot_hash ?? "ثبت نشده"}</code></p>
                    <p>وضعیت اعتبارسنجی: {report.validation_snapshot?.status ?? "نامشخص"} · امکان‌سنجی کارخانه: {result.plant_feasibility ?? "NOT_ASSESSED"}</p>
                    {result.cost_per_kg_as_fed !== undefined && <p>هزینه هر کیلو: <strong>{Number(result.cost_per_kg_as_fed).toLocaleString("fa-IR")} {result.currency}</strong></p>}
                    {Object.entries(result.inclusions ?? {}).map(([ingredientId, fraction]) => <div className="candidate-result-row" key={ingredientId}><span>{ingredientId}</span><strong>{(Number(fraction) * 100).toLocaleString("fa-IR", { maximumFractionDigits: 3 })}٪</strong></div>)}
                    {result.warnings?.map((warning: string, index: number) => <p className="muted-note" key={index}>{warning}</p>)}
                    <ul>{manifest.map((source: any, index: number) => <li key={index}>{source.source_id} · {source.source_version} · {source.evidence_class ?? "منبع"}</li>)}</ul>
                  </details>
                </article>;
              })}</div>}
              <div className="notice-banner compact"><ShieldCheck size={18} /><div><strong>گزارش، خروجی را به‌عنوان جیره تأییدشده معرفی نمی‌کند.</strong><p>هر Candidate پیش از استفاده باید توسط متخصص تغذیه و بر اساس آنالیز lot و محدودیت‌های واقعی کارخانه بررسی شود.</p></div></div>
            </section>
          )}
          {page === "inventory" && (
            <InventoryWorkspace
              apiBaseUrl={apiBaseUrl ?? ""}
              tenantId={workspace?.tenantId ?? ""}
              accessToken={session?.access_token ?? ""}
              candidateInclusions={candidateResult?.inclusions ?? null}
              candidateOffline={candidateResult?.offline === true}
            />
          )}
          {page === "settings" && (
            <section className="panel workspace-panel">
              <div className="panel-heading"><div><h3>وضعیت اتصال و حافظه</h3><p>اطلاعات ساختاریافته ابتدا روی دستگاه نگهداری می‌شوند.</p></div><span className="panel-icon"><Settings size={18} /></span></div>
              <div className="settings-list">
                <div><strong>حافظه محلی</strong><span className="status-tag success">IndexedDB فعال</span></div>
                <div><strong>کش برنامه و حل‌گر WASM</strong><span className="status-tag pending">پس از build و نصب PWA</span></div>
                <div><strong>Supabase Auth</strong><span className={`status-tag ${supabase ? "success" : "pending"}`}>{supabase ? "پیکربندی شده" : "کلیدهای محیطی تنظیم نشده"}</span></div>
                <div><strong>همگام‌سازی سرور</strong><span className={"status-tag " + (apiBaseUrl && session ? "success" : "pending")}>{apiBaseUrl && session ? "API و احراز هویت فعال" : "نیازمند ورود و پیکربندی API"}</span></div>
                <div><strong>عملیات در صف</strong><strong>{counts.pendingSync.toLocaleString("fa-IR")}</strong></div>
              </div>
              <div className="inline-message"><Cloud size={17} />{syncStatus.detail}</div>
              <div className="panel-footer">
                <span className="muted-note">{syncMessage || "همگام‌سازی خودکار هنگام اتصال فعال است."}</span>
                <button className="primary-button" type="button" onClick={() => void handleSyncNow()} disabled={!workspace || !session || !apiBaseUrl || !online || counts.pendingSync === 0}>همگام‌سازی اکنون</button>
              </div>
              <div className="inline-message"><CircleHelp size={17} />همگام‌سازی آنلاین برای محموله، قیمت، آنالیز و پیش‌نویس فعال است. آنالیزها پس از ارسال در انتظار بازبینی می‌مانند.</div>
              {conflictOperations.length > 0 && <div className="analysis-review-list"><div className="draft-section-heading"><strong>تعارض‌های همگام‌سازی</strong><span>{conflictOperations.length.toLocaleString("fa-IR")} مورد</span></div>
                {conflictOperations.map((operation) => <div className="analysis-review-row" key={operation.opId}><div><strong>{operation.entityType} · {operation.entityId.slice(0,8)}</strong><small>{operation.lastError ?? "نسخه سرور با نسخه محلی متفاوت است"}</small><small>نسخه سرور: {operation.serverVersion ?? "نامشخص"}</small></div><div className="row-actions"><button className="tiny-action" disabled={!operation.serverSnapshot} onClick={() => void handleResolveConflict(operation,"server")}>استفاده از نسخه سرور</button><button className="tiny-action danger" onClick={() => void handleResolveConflict(operation,"local")}>ارسال مجدد نسخه محلی</button></div></div>)}
              </div>}
            </section>
          )}
        </div>
        <footer className="app-footer"><span>آدینه · سامانه تخصصی تحلیل جیره طیور</span><span>نسخه توسعه 0.10.2</span></footer>
      </main>

      <nav className="mobile-bottom-nav" aria-label="دسترسی سریع">
        {navigation.filter((item) => ["dashboard", "formulation", "ingredients", "profiles", "inventory"].includes(item.id)).map((item) => { const Icon = item.icon; return <button key={item.id} className={page === item.id ? "selected" : ""} onClick={() => setPage(item.id)}><Icon size={18} /><span>{item.label}</span></button>; })}
      </nav>
    </div>
  );
}

function EmptyState({ icon: Icon, title, text }: { icon: typeof Home; title: string; text: string }) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={24} /></span><strong>{title}</strong><p>{text}</p></div>;
}