import { useMemo, useState } from "react";
import { EXISTING_RATION_GROUP_ORDER, existingRationGroupLabel } from "../lib/rationIngredientGroups";
import { getIngredientProfileFields } from "../lib/ingredientProfileFields";

export type RationCatalogIngredient = {
  ingredient_id: string;
  canonical_name: string;
  ingredient_group: string;
  data_status?: string;
  grade?: string;
  aliases?: string[];
  manufacturer?: string;
  sku?: string;
  custom?: boolean;
  archived?: boolean;
  nutrient_profile?: Record<string, unknown>;
};

export type RationCompositionRow = {
  ingredientId: string;
  percent: string;
  weightKg: string;
  priceTomanPerKg: string;
  /** Which field the user last edited; used when batch size changes. */
  basis: "percent" | "weight";
  /** Immutable display snapshot so later catalog edits do not rewrite old formulas. */
  ingredientNameSnapshot?: string;
  ingredientGroupSnapshot?: string;
  ingredientGradeSnapshot?: string;
};

type Props = {
  catalog: RationCatalogIngredient[];
  batchSizeKg: number;
  rows: RationCompositionRow[];
  onRowsChange: (rows: RationCompositionRow[]) => void;
  onBatchSizeChange: (value: number) => void;
  onBack?: () => void;
  onCustomIngredientAdd?: (ingredient: RationCatalogIngredient) => void | Promise<void>;
  disabled?: boolean;
  /** Optional initial expansion for focused component tests. */
  initialExpandedGroups?: string[];
};

const normalizeNumericInput = (value: string): string => {
  let normalized = value
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
    .replace(/٫/g, ".")
    .replace(/[٬\s]/g, "");
  if (!normalized.includes(".") && /[,،]/.test(normalized)) normalized = normalized.replace(/[,،]/g, ".");
  else normalized = normalized.replace(/[,،]/g, "");
  return normalized;
};
const numberOrNull = (value: string): number | null => {
  if (!value.trim()) return null;
  const parsed = Number(normalizeNumericInput(value));
  return Number.isFinite(parsed) ? parsed : null;
};
const format = (value: number): string => value.toString();
const toman = (value: number): string => new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 2 }).format(value);
const numeric = (value: number): string => new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 4 }).format(value);

export function RationCompositionEditor({
  catalog, batchSizeKg, rows, onRowsChange, onBatchSizeChange, onBack, onCustomIngredientAdd, disabled = false,
  initialExpandedGroups = []
}: Props) {
  const [expanded, setExpanded] = useState<string[]>(initialExpandedGroups);
  const [manualAddGroup, setManualAddGroup] = useState("مواد پایه و انرژی‌زا");
  const [selectedCatalogIngredient, setSelectedCatalogIngredient] = useState("");
  const [showNew, setShowNew] = useState<Record<string, boolean>>({});
  const [newName, setNewName] = useState<Record<string, string>>({});
  const [newGrade, setNewGrade] = useState<Record<string, string>>({});
  const [newManufacturer, setNewManufacturer] = useState<Record<string, string>>({});
  const [newSku, setNewSku] = useState<Record<string, string>>({});
  const [newAliases, setNewAliases] = useState<Record<string, string>>({});
  const [nutrientValues, setNutrientValues] = useState<Record<string, Record<string, string>>>({});
  const [profileBasis, setProfileBasis] = useState<Record<string, string>>({});
  const [profileSource, setProfileSource] = useState<Record<string, string>>({});
  const [profileMethod, setProfileMethod] = useState<Record<string, string>>({});
  const [localCustom, setLocalCustom] = useState<RationCatalogIngredient[]>([]);
  const [manualAddMessage, setManualAddMessage] = useState("");
  const allCatalog = useMemo(() => [...catalog, ...localCustom.filter((item) => !catalog.some((base) => base.ingredient_id === item.ingredient_id))], [catalog, localCustom]);
  const groupedCatalog = useMemo(() => {
    const groups = new Map<string, RationCatalogIngredient[]>();
    for (const item of allCatalog) {
      const group = existingRationGroupLabel(item.ingredient_group);
      groups.set(group, [...(groups.get(group) ?? []), item]);
    }
    return EXISTING_RATION_GROUP_ORDER.map((label) => [label, groups.get(label) ?? []] as const);
  }, [allCatalog]);
  const selectedIds = new Set(rows.map((row) => row.ingredientId));
  const totals = rows.reduce((acc, row) => {
    acc.percent += numberOrNull(row.percent) ?? 0;
    acc.weight += numberOrNull(row.weightKg) ?? 0;
    const price = numberOrNull(row.priceTomanPerKg);
    const weight = numberOrNull(row.weightKg) ?? 0;
    if (((numberOrNull(row.percent) ?? 0) > 0 || weight > 0) && price === null) acc.missingPrice = true;
    else if (price !== null) acc.cost += weight * price;
    return acc;
  }, { percent: 0, weight: 0, cost: 0, missingPrice: false });

  function patch(index: number, update: Partial<RationCompositionRow>) {
    onRowsChange(rows.map((row, i) => i === index ? { ...row, ...update } : row));
  }
  function changePercent(index: number, value: string) {
    const percent = numberOrNull(value);
    if (percent === null) {
      patch(index, { percent: value, weightKg: "", basis: "percent" });
      return;
    }
    const weight = batchSizeKg > 0 ? percent * batchSizeKg / 100 : NaN;
    patch(index, { percent: value, weightKg: Number.isFinite(weight) ? format(weight) : "", basis: "percent" });
  }
  function changeWeight(index: number, value: string) {
    const weight = numberOrNull(value);
    if (weight === null) {
      patch(index, { weightKg: value, percent: "", basis: "weight" });
      return;
    }
    const percent = batchSizeKg > 0 ? weight * 100 / batchSizeKg : NaN;
    patch(index, { weightKg: value, percent: Number.isFinite(percent) ? format(percent) : "", basis: "weight" });
  }
  async function addCustom(group: string) {
    const name = (newName[group] ?? "").trim();
    const grade = (newGrade[group] ?? "").trim();
    const isSoy = /(سویا|soy(?:bean)?|soya)/i.test(name);
    if (!name || (isSoy && !grade)) return;
    const soyBaseName = name.replace(/\s+(?:\d{1,2}|[۰-۹]{1,2})\s*٪?$/, "").trim();
    const identity = isSoy ? `${soyBaseName} ${grade}` : name;
    const existing = allCatalog.find((item) =>
      !item.archived && item.canonical_name.trim().toLocaleLowerCase() === identity.toLocaleLowerCase()
    );
    const categoryByGroup: Record<string, string> = {
      "مواد پایه و انرژی‌زا": "base_ingredients", "مواد معدنی": "minerals", "اسیدهای آمینه": "amino_acids",
      "کنسانتره‌ها": "concentrates", "مکمل‌ها و پرمیکس‌ها": "premixes", "افزودنی‌ها و آنزیم‌ها": "additives", "سایر مواد اولیه": "other"
    };
    const rawNutrients = nutrientValues[group] ?? {};
    const profileFields = getIngredientProfileFields(group, name);
    const nutrient_profile = Object.fromEntries(profileFields.flatMap((field) => {
      const rawValue = (rawNutrients[field.key] ?? "").trim();
      if (!rawValue) return [];
      if (field.type !== "text" && (!Number.isFinite(Number(rawValue)) || Number(rawValue) < 0)) return [];
      return [[field.key, {
        value: field.type === "text" ? rawValue : Number(rawValue),
        unit: field.unit ?? null,
        basis: profileBasis[group] || "as_fed",
        source: (profileSource[group] ?? "").trim() || null,
        method: (profileMethod[group] ?? "").trim() || null,
        evidence_status: "user_reported_unverified"
      }]];
    }));
    if (existing) {
      // Existing base-catalog ingredients may also need a tenant-scoped,
      // explicitly user-entered nutrient profile for exact-formula analysis.
      const hasNumericProfile = Object.values(nutrient_profile).some((entry: any) =>
        entry && typeof entry.value === "number" && Number.isFinite(entry.value)
      );
      const selected = hasNumericProfile
        ? { ...existing, nutrient_profile: { ...(existing.nutrient_profile ?? {}), ...nutrient_profile }, custom: true }
        : existing;
      if (hasNumericProfile && onCustomIngredientAdd) {
        setManualAddMessage("");
        try {
          await onCustomIngredientAdd(selected);
          setManualAddMessage("آنالیز واردشده برای این ماده در پروفایل اختصاصی فضای کاری ذخیره شد؛ این داده هنوز تأیید آزمایشگاهی نیست.");
        } catch {
          setManualAddMessage("ماده انتخاب شد، اما ذخیره آنالیز دستی در فضای کاری ناموفق بود؛ اتصال و دسترسی را بررسی کنید.");
        }
      }
      add(existing.ingredient_id, selected);
      setNewName((current) => ({ ...current, [group]: "" }));
      setNewGrade((current) => ({ ...current, [group]: "" }));
      setNewManufacturer((current) => ({ ...current, [group]: "" }));
      setNewSku((current) => ({ ...current, [group]: "" }));
      setNewAliases((current) => ({ ...current, [group]: "" }));
      setNutrientValues((current) => ({ ...current, [group]: {} }));
      setProfileSource((current) => ({ ...current, [group]: "" }));
      setProfileMethod((current) => ({ ...current, [group]: "" }));
      setShowNew((current) => ({ ...current, [group]: false }));
      return;
    }
    const ingredient: RationCatalogIngredient = {
      ingredient_id: `CUSTOM_${crypto.randomUUID().replace(/-/g, "").toUpperCase()}`,
      canonical_name: identity, ingredient_group: categoryByGroup[group] ?? "other", grade: grade || undefined,
      data_status: profileFields.some((field) => field.type !== "text" && Boolean(nutrient_profile[field.key])) ? "آنالیز کاربر؛ تأیید علمی نشده" : "ماده شخصی؛ آنالیز تغذیه‌ای ثبت نشده",
      nutrient_profile, aliases: (newAliases[group] ?? "").split(/[,،؛;]/).map((value) => value.trim()).filter(Boolean),
      manufacturer: (newManufacturer[group] ?? "").trim() || undefined, sku: (newSku[group] ?? "").trim() || undefined, custom: true
    };
    // Add to the working formula immediately. Persistence is best-effort so a
    // temporary IndexedDB/network failure cannot make the manual-entry action disappear.
    setManualAddMessage("");
    setLocalCustom((current) => current.some((item) => item.ingredient_id === ingredient.ingredient_id)
      ? current
      : [...current, ingredient]);
    add(ingredient.ingredient_id, ingredient);
    if (onCustomIngredientAdd) {
      try {
        await onCustomIngredientAdd(ingredient);
      } catch {
        setManualAddMessage("ماده به ترکیب فعلی اضافه شد، اما ذخیره در حافظه/فضای کاری ناموفق بود؛ پس از بررسی اتصال دوباره ذخیره کنید.");
      }
    }
    // The parent catalogue refresh may be asynchronous; localCustom keeps the row visible.
    setNewName((current) => ({ ...current, [group]: "" }));
    setNewGrade((current) => ({ ...current, [group]: "" }));
    setNewManufacturer((current) => ({ ...current, [group]: "" }));
    setNewSku((current) => ({ ...current, [group]: "" }));
    setNewAliases((current) => ({ ...current, [group]: "" }));
    setNutrientValues((current) => ({ ...current, [group]: {} }));
    setProfileSource((current) => ({ ...current, [group]: "" }));
    setProfileMethod((current) => ({ ...current, [group]: "" }));
    setShowNew((current) => ({ ...current, [group]: false }));
  }
  function add(ingredientId: string, itemOverride?: RationCatalogIngredient) {
    if (selectedIds.has(ingredientId)) return;
    const item = itemOverride ?? allCatalog.find((candidate) => candidate.ingredient_id === ingredientId);
    // Newly selected ingredients must reveal their own accordion; otherwise the
    // row exists in state but its weight/percent controls remain hidden.
    if (item) {
      const group = existingRationGroupLabel(item.ingredient_group);
      setExpanded((current) => current.includes(group) ? current : [...current, group]);
    }
    onRowsChange([...rows, {
      ingredientId, percent: "", weightKg: "", priceTomanPerKg: "", basis: "percent",
      ingredientNameSnapshot: item?.canonical_name,
      ingredientGroupSnapshot: item?.ingredient_group,
      ingredientGradeSnapshot: item?.grade
    }]);
  }
  function changeBatchSize(value: string) {
    const parsed = numberOrNull(value);
    if (parsed === null || parsed <= 0) {
      onBatchSizeChange(Number.NaN);
      return;
    }
    onBatchSizeChange(parsed);
    onRowsChange(rows.map((row) => {
      if (row.basis === "weight") {
        const weight = numberOrNull(row.weightKg);
        return { ...row, percent: weight === null ? "" : format(weight * 100 / parsed) };
      }
      const percent = numberOrNull(row.percent);
      return { ...row, weightKg: percent === null ? "" : format(percent * parsed / 100) };
    }));
  }

  return (
    <section className="space-y-4" dir="rtl" aria-label="ورود ترکیب جیره">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
        <div className="text-sm font-semibold text-slate-700">ترکیب مواد اولیه جیره</div>
        {onBack && <button type="button" onClick={onBack} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-100" aria-label="بازگشت به صفحه اصلی">
          <span aria-hidden="true">→</span> بازگشت به صفحه اصلی
        </button>}
      </div>
      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-[minmax(150px,0.7fr)_minmax(240px,1.3fr)]">
          <label className="text-sm font-medium text-slate-700">
            وزن کل بچ (کیلوگرم)
            <input
              aria-label="وزن کل بچ"
              type="text" inputMode="decimal" dir="ltr"
              className="mt-1 w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2.5"
              value={Number.isFinite(batchSizeKg) ? String(batchSizeKg) : ""}
              onChange={(event) => changeBatchSize(event.target.value)}
              disabled={disabled}
            />
          </label>
          <div className="text-sm font-medium text-slate-700">
            <label htmlFor="ration-ingredient-select">انتخاب ماده اولیه از فهرست</label>
            <div className="mt-1 flex gap-2">
              <select
                id="ration-ingredient-select"
                aria-label="انتخاب ماده اولیه از فهرست"
                className="min-w-0 flex-1 rounded-lg border border-emerald-300 bg-white px-3 py-2.5"
                value={selectedCatalogIngredient}
                disabled={disabled || allCatalog.every((item) => item.archived || selectedIds.has(item.ingredient_id))}
                onChange={(event) => setSelectedCatalogIngredient(event.target.value)}
              >
                <option value="">یک ماده را انتخاب کنید…</option>
                {groupedCatalog.map(([group, items]) => (
                  <optgroup key={group} label={group}>
                    {items.filter((item) => !item.archived && !selectedIds.has(item.ingredient_id))
                      .map((item) => <option key={item.ingredient_id} value={item.ingredient_id}>
                        {item.canonical_name}{item.grade ? ` — ${item.grade}` : ""}
                      </option>)}
                  </optgroup>
                ))}
              </select>
              <button type="button"
                className="shrink-0 rounded-lg bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40"
                disabled={disabled || !selectedCatalogIngredient}
                onClick={() => {
                  const item = allCatalog.find((candidate) => candidate.ingredient_id === selectedCatalogIngredient);
                  if (item) add(item.ingredient_id, item);
                  setSelectedCatalogIngredient("");
                }}>افزودن به ترکیب</button>
            </div>
            <p className="mt-1 text-xs font-normal text-slate-500">انتخاب از کاتالوگ مستقل از ثبت محموله است.</p>
          </div>        </div>
        <div className="mt-3 border-t border-slate-100 pt-3">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <strong className="text-sm text-slate-800">ثبت دستی ماده اولیه جدید</strong>
            <label className="text-xs text-slate-600">دسته ماده
              <select aria-label="دسته ماده جدید" className="mr-2 rounded-md border border-slate-300 bg-white px-2 py-2 text-xs"
                value={manualAddGroup} onChange={(event) => setManualAddGroup(event.target.value)} disabled={disabled}>
                {groupedCatalog.map(([group]) => <option key={group} value={group}>{group}</option>)}
              </select>
            </label>
          </div>
          <div className="grid grid-cols-1 gap-2 rounded-lg border border-emerald-200 bg-emerald-50/40 p-3 sm:grid-cols-2">
            <label className="text-xs text-slate-700">نام ماده (اجباری)
              <input aria-label="نام ماده جدید" className="mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm" value={newName[manualAddGroup] ?? ""} placeholder="مثلاً ذرت، کنجاله سویا، روغن"
                onChange={(event) => setNewName((current) => ({ ...current, [manualAddGroup]: event.target.value }))} disabled={disabled} />
            </label>
            {/(سویا|soy(?:bean)?|soya)/i.test(newName[manualAddGroup] ?? "") && <label className="text-xs text-slate-700">گرید سویا (اجباری)
              <input aria-label="گرید ماده جدید" className="mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm" value={newGrade[manualAddGroup] ?? ""} placeholder="مثلاً ۴۶٪"
                onChange={(event) => setNewGrade((current) => ({ ...current, [manualAddGroup]: event.target.value }))} disabled={disabled} />
            </label>}
            <label className="text-xs text-slate-700">شرکت سازنده (اختیاری)
              <input className="mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm" value={newManufacturer[manualAddGroup] ?? ""}
                onChange={(event) => setNewManufacturer((current) => ({ ...current, [manualAddGroup]: event.target.value }))} disabled={disabled} />
            </label>
            <label className="text-xs text-slate-700">کد کالا / SKU (اختیاری)
              <input className="mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm" value={newSku[manualAddGroup] ?? ""}
                onChange={(event) => setNewSku((current) => ({ ...current, [manualAddGroup]: event.target.value }))} disabled={disabled} />
            </label>
            <label className="text-xs text-slate-700 sm:col-span-2">نام‌های جایگزین (اختیاری)
              <input className="mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm" value={newAliases[manualAddGroup] ?? ""} placeholder="با ویرگول جدا کنید"
                onChange={(event) => setNewAliases((current) => ({ ...current, [manualAddGroup]: event.target.value }))} disabled={disabled} />
            </label>
            <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs text-slate-600">آنالیز تغذیه‌ای اختیاری است؛ در صورت ثبت، تا تأیید علمی وارد تحلیل قطعی نمی‌شود.</p>
              <button type="button" className="rounded-lg bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white"
                disabled={disabled || !(newName[manualAddGroup] ?? "").trim() || (/(سویا|soy(?:bean)?|soya)/i.test(newName[manualAddGroup] ?? "") && !(newGrade[manualAddGroup] ?? "").trim())}
                onClick={() => void addCustom(manualAddGroup)}>ثبت دستی و افزودن به ترکیب</button>
            </div>
          </div>
        </div>
        {manualAddMessage && <p role="status" className="mt-2 rounded-lg bg-amber-50 p-2 text-xs text-amber-800">{manualAddMessage}</p>}
        <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-slate-600">
          <span>جمع درصد: <strong className="text-slate-900">{numeric(totals.percent)}٪</strong></span>
          <span>جمع وزن: <strong className="text-slate-900">{numeric(totals.weight)} کیلوگرم</strong></span>
          <span>مواد انتخاب‌شده: <strong className="text-slate-900">{rows.length}</strong></span>
        </div>
      </div>

      {groupedCatalog.map(([group]) => {
        const isOpen = expanded.includes(group);
        const groupRows = rows.map((row, index) => {
          const catalogItem = allCatalog.find((item) => item.ingredient_id === row.ingredientId);
          const item = catalogItem ? {
            ...catalogItem,
            canonical_name: row.ingredientNameSnapshot ?? catalogItem.canonical_name,
            ingredient_group: row.ingredientGroupSnapshot ?? catalogItem.ingredient_group,
            grade: row.ingredientGradeSnapshot ?? catalogItem.grade
          } : undefined;
          return { row, index, item };
        }).filter(({ item }) => item && existingRationGroupLabel(item.ingredient_group) === group);
        return (
          <section key={group} className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <button type="button" className="flex w-full items-center justify-between bg-slate-50 px-4 py-3 text-right font-semibold"
              aria-expanded={isOpen} onClick={() => setExpanded((old) => isOpen ? old.filter((x) => x !== group) : [...old, group])}>
              <span>{group}</span><span className="text-sm text-slate-500">{groupRows.length} ماده {isOpen ? "−" : "+"}</span>
            </button>
            {isOpen && <div className="space-y-3 p-3">
              <div className="rounded-lg border border-dashed border-slate-300 p-3">
                <button type="button" className="text-sm font-medium text-emerald-800" aria-expanded={Boolean(showNew[group])}
                  onClick={() => setShowNew((current) => ({ ...current, [group]: !current[group] }))} disabled={disabled}>
                  {showNew[group] ? "بستن فرم ماده جدید −" : "+ افزودن ماده جدید به این دسته"}
                </button>
                {showNew[group] && <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <label className="text-xs text-slate-600">نام ماده (اجباری)
                    <input className="mt-1 w-full rounded-md border px-3 py-2 text-sm" value={newName[group] ?? ""} placeholder="مثلاً کنجاله سویا"
                      onChange={(event) => setNewName((current) => ({ ...current, [group]: event.target.value }))} disabled={disabled} />
                  </label>
                  {/(سویا|soy(?:bean)?|soya)/i.test(newName[group] ?? "") && <label className="text-xs text-slate-600">گرید سویا (اجباری)
                    <input className="mt-1 w-full rounded-md border px-3 py-2 text-sm" value={newGrade[group] ?? ""} placeholder="مثلاً ۴۶٪"
                      onChange={(event) => setNewGrade((current) => ({ ...current, [group]: event.target.value }))} disabled={disabled} />
                  </label>}
                  <label className="text-xs text-slate-600">شرکت سازنده (اختیاری)
                    <input className="mt-1 w-full rounded-md border px-3 py-2 text-sm" value={newManufacturer[group] ?? ""}
                      onChange={(event) => setNewManufacturer((current) => ({ ...current, [group]: event.target.value }))} disabled={disabled} />
                  </label>
                  <label className="text-xs text-slate-600">کد کالا / SKU (اختیاری)
                    <input className="mt-1 w-full rounded-md border px-3 py-2 text-sm" value={newSku[group] ?? ""}
                      onChange={(event) => setNewSku((current) => ({ ...current, [group]: event.target.value }))} disabled={disabled} />
                  </label>
                  <label className="text-xs text-slate-600 sm:col-span-2">نام‌های جایگزین فارسی یا انگلیسی (اختیاری)
                    <input className="mt-1 w-full rounded-md border px-3 py-2 text-sm" value={newAliases[group] ?? ""} placeholder="با ویرگول جدا کنید؛ مثلاً soybean meal, SBM"
                      onChange={(event) => setNewAliases((current) => ({ ...current, [group]: event.target.value }))} disabled={disabled} />
                  </label>
                  <details className="sm:col-span-2 rounded-lg bg-slate-50 p-3">
                    <summary className="cursor-pointer text-sm font-medium">آنالیز و مشخصات تغذیه‌ای (همه اختیاری)</summary>
                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {getIngredientProfileFields(group, newName[group] ?? "").map((field) => <label key={field.key} className="text-xs text-slate-600">{field.label}{field.unit ? ` (${field.unit})` : ""}
                        <input type={field.type === "text" ? "text" : "number"} min={field.type === "text" ? undefined : "0"} step={field.type === "text" ? undefined : "any"}
                          placeholder={field.placeholder} className="mt-1 w-full rounded-md border px-2 py-2 text-sm"
                          value={nutrientValues[group]?.[field.key] ?? ""}
                          onChange={(event) => setNutrientValues((current) => ({ ...current, [group]: { ...(current[group] ?? {}), [field.key]: event.target.value } }))} disabled={disabled} />
                      </label>)}
                      <label className="text-xs text-slate-600">مبنای آنالیز
                        <select className="mt-1 w-full rounded-md border px-2 py-2 text-sm" value={profileBasis[group] ?? "as_fed"}
                          onChange={(event) => setProfileBasis((current) => ({ ...current, [group]: event.target.value }))}>
                          <option value="as_fed">As-fed</option><option value="dry_matter">Dry matter</option><option value="as_reported">As reported</option>
                        </select>
                      </label>
                      <label className="text-xs text-slate-600">منبع / شماره COA (اختیاری)
                        <input className="mt-1 w-full rounded-md border px-2 py-2 text-sm" value={profileSource[group] ?? ""}
                          onChange={(event) => setProfileSource((current) => ({ ...current, [group]: event.target.value }))} />
                      </label>
                      <label className="text-xs text-slate-600">روش / توضیح (اختیاری)
                        <input className="mt-1 w-full rounded-md border px-2 py-2 text-sm" value={profileMethod[group] ?? ""}
                          onChange={(event) => setProfileMethod((current) => ({ ...current, [group]: event.target.value }))} />
                      </label>
                    </div>
                    <p className="mt-2 text-xs text-amber-700">مقادیر ثبت‌شده با وضعیت «گزارش‌شده توسط کاربر و تأییدنشده» ذخیره می‌شوند و تا بررسی منبع وارد موتور تحلیل علمی نمی‌شوند.</p>
                  </details>
                  <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-2">
                    <p className="text-xs text-amber-700">آنالیزها اختیاری‌اند؛ نام و در صورت سویا، گرید الزامی است.</p>
                    <button type="button" className="rounded-lg bg-emerald-700 px-3 py-2 text-sm font-medium text-white"
                      disabled={disabled || !(newName[group] ?? "").trim() || (/(سویا|soy(?:bean)?|soya)/i.test(newName[group] ?? "") && !(newGrade[group] ?? "").trim())}
                      onClick={() => void addCustom(group)}>ثبت و افزودن به ترکیب</button>
                  </div>
                </div>}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-sm">
                  <thead><tr className="border-b text-right text-slate-600">
                    <th className="p-2">ماده اولیه</th><th className="p-2">درصد (%)</th><th className="p-2">وزن (کیلوگرم)</th>
                    <th className="p-2">قیمت هر کیلو (تومان)</th><th className="p-2">هزینه ردیف (تومان)</th><th className="p-2">عملیات</th>
                  </tr></thead>
                  <tbody>
                    {groupRows.map(({ row, index, item }) => {
                      const weight = numberOrNull(row.weightKg);
                      const price = numberOrNull(row.priceTomanPerKg);
                      return <tr key={row.ingredientId} className="border-b last:border-0">
                        <td className="p-2 font-medium">{item!.canonical_name}<div className="text-xs text-slate-500">{item!.data_status ?? "وضعیت آنالیز باید بررسی شود"}</div></td>
                        <td className="p-2"><input aria-label={`درصد ${item!.canonical_name}`} type="text" inputMode="decimal" dir="ltr" value={row.percent}
                          onChange={(event) => changePercent(index, event.target.value)} disabled={disabled} className="w-28 rounded-md border px-2 py-1.5" /></td>
                        <td className="p-2"><input aria-label={`وزن ${item!.canonical_name}`} type="text" inputMode="decimal" dir="ltr" value={row.weightKg}
                          onChange={(event) => changeWeight(index, event.target.value)} disabled={disabled} className="w-32 rounded-md border px-2 py-1.5" /></td>
                        <td className="p-2"><input aria-label={`قیمت ${item!.canonical_name} به تومان`} type="text" inputMode="decimal" dir="ltr" value={row.priceTomanPerKg}
                          onChange={(event) => patch(index, { priceTomanPerKg: event.target.value })} disabled={disabled} className="w-36 rounded-md border px-2 py-1.5" /></td>
                        <td className="p-2 tabular-nums">{weight !== null && price !== null ? toman(weight * price) : "—"}</td>
                        <td className="p-2"><button type="button" onClick={() => onRowsChange(rows.filter((_, i) => i !== index))} disabled={disabled}
                          className="rounded-md px-2 py-1 text-rose-700 hover:bg-rose-50">حذف</button></td>
                      </tr>;
                    })}
                    {groupRows.length === 0 && <tr><td colSpan={6} className="p-4 text-center text-slate-500">هنوز ماده‌ای به این بخش اضافه نشده؛ از فهرست بالا انتخاب کنید.</td></tr>}
                  </tbody>
                </table>
              </div>
            </div>}
          </section>
        );
      })}
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm">
        <div className="flex flex-wrap justify-between gap-2"><span>جمع هزینه بچ</span><strong>{totals.missingPrice ? "قیمت برخی مواد وارد نشده" : `${toman(totals.cost)} تومان`}</strong></div>
        <div className="mt-1 flex flex-wrap justify-between gap-2"><span>قیمت تمام‌شده هر کیلو</span><strong>{totals.missingPrice || batchSizeKg <= 0 ? "قابل محاسبه نیست" : `${toman(totals.cost / batchSizeKg)} تومان`}</strong></div>
        {Math.abs(totals.percent - 100) > 1e-8 && <p className="mt-2 text-amber-700">اختلاف جمع درصد با ۱۰۰٪: {numeric(totals.percent - 100)} واحد درصد؛ هیچ اصلاح خودکاری انجام نمی‌شود.</p>}
        {rows.length > 0 && Math.abs(totals.weight - batchSizeKg) > Math.max(1e-8, Math.abs(batchSizeKg) * 1e-8) && <p className="mt-1 text-amber-700">اختلاف جمع وزن با وزن کل بچ: {numeric(totals.weight - batchSizeKg)} کیلوگرم؛ مقدارها خودکار اصلاح نمی‌شوند.</p>}
        {totals.missingPrice && <p className="mt-1 text-amber-700">قیمت بعضی مواد واردشده خالی است؛ قیمت صفرِ واردشده معتبر و از قیمت خالی متمایز است.</p>}
      </div>
    </section>
  );
}
