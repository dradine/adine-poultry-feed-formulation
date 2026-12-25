export type IngredientProfileField = {
  key: string;
  label: string;
  unit?: string;
  type?: "number" | "text";
  placeholder?: string;
  digestibilitySystem?: "total" | "digestible" | "SID";
};

const commonFeedFields: IngredientProfileField[] = [
  { key: "moisture_pct", label: "رطوبت", unit: "%" },
  { key: "crude_protein_pct", label: "پروتئین خام", unit: "%" },
  { key: "ether_extract_pct", label: "چربی خام", unit: "%" },
  { key: "crude_fibre_pct", label: "فیبر خام", unit: "%" },
  { key: "ash_pct", label: "خاکستر", unit: "%" },
  { key: "calcium_pct", label: "کلسیم کل", unit: "%" },
  { key: "phosphorus_total_pct", label: "فسفر کل", unit: "%" },
  { key: "sodium_pct", label: "سدیم", unit: "%" },
  { key: "linoleic_acid_pct", label: "اسید لینولئیک", unit: "%" },
  { key: "ame_kcal_kg", label: "AME", unit: "kcal/kg" },
  { key: "amen_kcal_kg", label: "AMEn", unit: "kcal/kg" },
  { key: "me_kcal_kg", label: "ME", unit: "kcal/kg" }
];

const oilFields: IngredientProfileField[] = [
  { key: "moisture_pct", label: "رطوبت", unit: "%" },
  { key: "ether_extract_pct", label: "چربی خام", unit: "%" },
  { key: "free_fatty_acids_pct", label: "اسیدهای چرب آزاد (FFA)", unit: "%" },
  { key: "acid_value_mg_koh_g", label: "عدد اسیدی", unit: "mg KOH/g" },
  { key: "miu_pct", label: "رطوبت، ناخالصی و مواد غیرقابل‌حل (MIU)", unit: "%" },
  { key: "peroxide_value_meq_kg", label: "عدد پراکسید", unit: "meq O₂/kg" },
  { key: "anisidine_value", label: "عدد آنیزیدین", unit: "—" },
  { key: "totox_value", label: "TOTOX", unit: "—" },
  { key: "linoleic_acid_pct", label: "اسید لینولئیک", unit: "%" },
  { key: "ame_kcal_kg", label: "AME", unit: "kcal/kg" },
  { key: "amen_kcal_kg", label: "AMEn", unit: "kcal/kg" },
  { key: "me_kcal_kg", label: "ME", unit: "kcal/kg" },
  { key: "oil_source", label: "منبع روغن", type: "text", placeholder: "مثلاً سویا، پالم، آفتابگردان" },
  { key: "refining_status", label: "وضعیت تصفیه", type: "text", placeholder: "خام / تصفیه‌شده / اسیدول" },
  { key: "fatty_acid_profile", label: "پروفایل اسیدهای چرب", type: "text" }
];

const aminoAcidFields: IngredientProfileField[] = [
  { key: "total_lysine_pct", label: "لیزین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_methionine_pct", label: "متیونین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_cystine_pct", label: "سیستین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_met_cys_pct", label: "مجموع متیونین + سیستین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_threonine_pct", label: "ترئونین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_valine_pct", label: "والین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_isoleucine_pct", label: "ایزولوسین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_arginine_pct", label: "آرژینین کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_tryptophan_pct", label: "تریپتوفان کل", unit: "%", digestibilitySystem: "total" },
  { key: "total_leucine_pct", label: "لوسین کل", unit: "%", digestibilitySystem: "total" },
  { key: "digestible_lysine_pct", label: "لیزین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_methionine_pct", label: "متیونین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_met_cys_pct", label: "مجموع متیونین + سیستین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_threonine_pct", label: "ترئونین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_valine_pct", label: "والین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_isoleucine_pct", label: "ایزولوسین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_arginine_pct", label: "آرژینین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_tryptophan_pct", label: "تریپتوفان قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "digestible_leucine_pct", label: "لوسین قابل‌هضم", unit: "%", digestibilitySystem: "digestible" },
  { key: "sid_lysine_pct", label: "لیزین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_methionine_pct", label: "متیونین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_met_cys_pct", label: "مجموع متیونین + سیستین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_threonine_pct", label: "ترئونین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_valine_pct", label: "والین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_isoleucine_pct", label: "ایزولوسین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_arginine_pct", label: "آرژینین SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_tryptophan_pct", label: "تریپتوفان SID", unit: "%", digestibilitySystem: "SID" },
  { key: "sid_leucine_pct", label: "لوسین SID", unit: "%", digestibilitySystem: "SID" }
];

const soybeanMealFields: IngredientProfileField[] = [
  ...commonFeedFields,
  ...aminoAcidFields,
  { key: "NDF_pct", label: "NDF", unit: "%" },
  { key: "ADF_pct", label: "ADF", unit: "%" },
  { key: "urease_activity_delta_ph", label: "فعالیت اوره‌آز", unit: "ΔpH" },
  { key: "koh_protein_solubility_pct", label: "حلالیت پروتئین در KOH", unit: "%" },
  { key: "trypsin_inhibitor_tiu_mg", label: "مهارکننده تریپسین", unit: "TIU/mg" },
  { key: "reactive_lysine_pct", label: "لیزین واکنش‌پذیر", unit: "%" },
  { key: "source_crop", label: "منشأ دانه", type: "text" },
  { key: "extraction_process", label: "روش استخراج / فرآوری حرارتی", type: "text" }
];

const fieldsByGroup: Record<string, IngredientProfileField[]> = {
  "مواد پایه و انرژی‌زا": [
    ...commonFeedFields,
    ...aminoAcidFields,
    { key: "NDF_pct", label: "NDF", unit: "%" },
    { key: "ADF_pct", label: "ADF", unit: "%" },
    { key: "starch_pct", label: "نشاسته", unit: "%" },
    { key: "available_phosphorus_pct", label: "فسفر قابل استفاده", unit: "%" },
    { key: "gross_energy_kcal_kg", label: "انرژی ناخالص", unit: "kcal/kg" },
    { key: "test_weight_kg_hl", label: "وزن هکتولیتر", unit: "kg/hl" },
    { key: "damaged_kernels_pct", label: "دانه آسیب‌دیده", unit: "%" },
    { key: "mycotoxin_aflatoxin_ug_kg", label: "آفلاتوکسین کل", unit: "µg/kg" },
    { key: "processing", label: "فرآوری / نوع محصول", type: "text", placeholder: "مثلاً اکسترود، پرک، استخراج با حلال" },
    { key: "crop_variety", label: "گونه / رقم گیاهی", type: "text" }
  ],
  "مواد معدنی": [
    { key: "calcium_pct", label: "کلسیم عنصری", unit: "%" },
    { key: "phosphorus_total_pct", label: "فسفر کل", unit: "%" },
    { key: "available_phosphorus_pct", label: "فسفر قابل استفاده", unit: "%" },
    { key: "sodium_pct", label: "سدیم", unit: "%" },
    { key: "chloride_pct", label: "کلر", unit: "%" },
    { key: "magnesium_pct", label: "منیزیم", unit: "%" },
    { key: "potassium_pct", label: "پتاسیم", unit: "%" },
    { key: "purity_pct", label: "خلوص", unit: "%" },
    { key: "solubility_pct", label: "حلالیت", unit: "%" },
    { key: "particle_size_um", label: "اندازه ذرات", unit: "µm" },
    { key: "fluorine_mg_kg", label: "فلور", unit: "mg/kg" },
    { key: "lead_mg_kg", label: "سرب", unit: "mg/kg" },
    { key: "cadmium_mg_kg", label: "کادمیم", unit: "mg/kg" },
    { key: "arsenic_mg_kg", label: "آرسنیک", unit: "mg/kg" },
    { key: "chemical_identity", label: "هویت شیمیایی / فرمول", type: "text" },
    { key: "hydration_form", label: "فرم آب‌پوشی / هیدراتاسیون", type: "text" }
  ],
  "اسیدهای آمینه": [
    { key: "active_amino_acid_pct", label: "ماده مؤثره / خلوص", unit: "%" },
    { key: "moisture_pct", label: "رطوبت", unit: "%" },
    { key: "carrier_pct", label: "حامل", unit: "%" },
    { key: "total_lysine_pct", label: "لیزین کل", unit: "%" },
    { key: "total_methionine_pct", label: "متیونین کل", unit: "%" },
    { key: "total_threonine_pct", label: "ترئونین کل", unit: "%" },
    { key: "total_tryptophan_pct", label: "تریپتوفان کل", unit: "%" },
    { key: "total_valine_pct", label: "والین کل", unit: "%" },
    { key: "digestibility_pct", label: "قابلیت هضم گزارش‌شده", unit: "%" },
    { key: "digestibility_system", label: "سیستم قابلیت هضم", type: "text", placeholder: "Total / AID / SID" },
    { key: "product_form", label: "فرم محصول", type: "text", placeholder: "مثلاً DL-Met، L-Lysine HCl، Lysine sulfate" }
  ],
  "کنسانتره‌ها": [
    ...commonFeedFields,
    ...aminoAcidFields,
    { key: "NDF_pct", label: "NDF", unit: "%" },
    { key: "ADF_pct", label: "ADF", unit: "%" },
    { key: "available_phosphorus_pct", label: "فسفر قابل استفاده", unit: "%" },
    { key: "recommended_inclusion_min_pct", label: "حداقل مصرف پیشنهادی", unit: "%" },
    { key: "recommended_inclusion_max_pct", label: "حداکثر مصرف پیشنهادی", unit: "%" },
    { key: "carrier_pct", label: "حامل", unit: "%" },
    { key: "species_phase", label: "گونه / فاز هدف", type: "text" },
    { key: "trade_name", label: "نام تجاری / SKU", type: "text" }
  ],
  "مکمل‌ها و پرمیکس‌ها": [
    ...commonFeedFields,
    { key: "vitamin_a_iu_kg", label: "ویتامین A", unit: "IU/kg" },
    { key: "vitamin_d3_iu_kg", label: "ویتامین D3", unit: "IU/kg" },
    { key: "vitamin_e_mg_kg", label: "ویتامین E", unit: "mg/kg" },
    { key: "vitamin_k3_mg_kg", label: "ویتامین K3", unit: "mg/kg" },
    { key: "vitamin_b1_mg_kg", label: "ویتامین B1", unit: "mg/kg" },
    { key: "vitamin_b2_mg_kg", label: "ویتامین B2", unit: "mg/kg" },
    { key: "vitamin_b6_mg_kg", label: "ویتامین B6", unit: "mg/kg" },
    { key: "vitamin_b12_mcg_kg", label: "ویتامین B12", unit: "µg/kg" },
    { key: "niacin_mg_kg", label: "نیاسین", unit: "mg/kg" },
    { key: "choline_mg_kg", label: "کولین", unit: "mg/kg" },
    { key: "manganese_mg_kg", label: "منگنز", unit: "mg/kg" },
    { key: "zinc_mg_kg", label: "روی", unit: "mg/kg" },
    { key: "iron_mg_kg", label: "آهن", unit: "mg/kg" },
    { key: "copper_mg_kg", label: "مس", unit: "mg/kg" },
    { key: "iodine_mg_kg", label: "ید", unit: "mg/kg" },
    { key: "selenium_mg_kg", label: "سلنیوم", unit: "mg/kg" },
    { key: "recommended_inclusion_g_ton", label: "میزان مصرف توصیه‌شده", unit: "g/ton" },
    { key: "inclusion_basis", label: "مبنای میزان مصرف", type: "text", placeholder: "در هر کیلو محصول یا هر تن دان" }
  ],
  "افزودنی‌ها و آنزیم‌ها": [
    ...commonFeedFields,
    { key: "phytase_activity_ftu_kg", label: "فعالیت فیتاز", unit: "FTU/kg" },
    { key: "xylanase_activity_xu_kg", label: "فعالیت زایلاناز", unit: "XU/kg" },
    { key: "glucanase_activity_bgu_kg", label: "فعالیت بتاگلوکاناز", unit: "BGU/kg" },
    { key: "protease_activity_u_kg", label: "فعالیت پروتئاز", unit: "U/kg" },
    { key: "amylase_activity_u_kg", label: "فعالیت آمیلاز", unit: "U/kg" },
    { key: "probiotic_cfu_g", label: "تعداد میکروبی", unit: "CFU/g" },
    { key: "active_substance_pct", label: "ماده مؤثره", unit: "%" },
    { key: "recommended_dose_g_ton", label: "دوز پیشنهادی", unit: "g/ton" },
    { key: "stability_temperature_c", label: "حد پایداری حرارتی گزارش‌شده", unit: "°C" },
    { key: "active_substance", label: "ماده مؤثره / سویه میکروبی", type: "text" },
    { key: "target_or_function", label: "هدف / عملکرد ادعاشده", type: "text" },
    { key: "processing_limitations", label: "محدودیت فرآوری", type: "text" }
  ],
  "سایر مواد اولیه": [
    ...commonFeedFields,
    ...aminoAcidFields,
    { key: "NDF_pct", label: "NDF", unit: "%" },
    { key: "ADF_pct", label: "ADF", unit: "%" },
    { key: "starch_pct", label: "نشاسته", unit: "%" },
    { key: "contaminant_notes", label: "آلاینده‌ها / ملاحظات ایمنی", type: "text" },
    { key: "processing", label: "فرآوری", type: "text" }
  ]
};

export function getIngredientProfileFields(group: string, ingredientName = ""): IngredientProfileField[] {
  const name = ingredientName.trim().toLowerCase();
  if (/(فرماسید|اسیدفورمیک|formic|acidifier|formic acid)/i.test(name)) return fieldsByGroup["افزودنی‌ها و آنزیم‌ها"];
  if (/(آنزیم|انزیم|enzyme|enzym)/i.test(name)) return fieldsByGroup["افزودنی‌ها و آنزیم‌ها"];
  if (/(ویتامین|پرمیکس|premix|vitamin)/i.test(name)) return fieldsByGroup["مکمل‌ها و پرمیکس‌ها"];
  if (group === "مواد پایه و انرژی‌زا" && /(روغن|oil|fat|چربی)/i.test(name)) return oilFields;
  if (group === "مواد پایه و انرژی‌زا" && /(سویا|soybean|soya|کنجاله|meal)/i.test(name)) return soybeanMealFields;
  return fieldsByGroup[group] ?? fieldsByGroup["سایر مواد اولیه"];
}
