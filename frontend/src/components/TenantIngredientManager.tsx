import { useEffect, useState } from "react";
import { getIngredientProfileFields } from "../lib/ingredientProfileFields";

export type ManagedTenantIngredient = {
  id: string;
  serverId?: string | null;
  code: string;
  name: string;
  category: string;
  grade?: string | null;
  manufacturer?: string | null;
  sku?: string | null;
  aliases: string[];
  nutrient_profile: Record<string, any>;
  scientific_status: string;
  archived_at?: string | null;
  record_version?: number;
  created_at?: string | null;
  updated_at?: string | null;
  cloud: boolean;
};

export type TenantIngredientRevision = {
  revision_id: string;
  record_version: number;
  change_kind: "created" | "updated" | "archived" | "restored";
  snapshot: Record<string, any>;
  changed_at: string;
};

type Props = {
  records: ManagedTenantIngredient[];
  canManage: boolean;
  online: boolean;
  collapsedByDefault?: boolean;
  canSyncLocal?: boolean;
  onSync?: (record: ManagedTenantIngredient) => Promise<void>;
  onSave: (record: ManagedTenantIngredient, changes: Record<string, any>) => Promise<void>;
  onArchive: (record: ManagedTenantIngredient) => Promise<void>;
  onRestore: (record: ManagedTenantIngredient) => Promise<void>;
  onLoadHistory: (record: ManagedTenantIngredient) => Promise<TenantIngredientRevision[]>;
};

const statusLabel = (status: string) => status === "nutrient_profile_missing"
  ? "آنالیز تغذیه‌ای ثبت نشده"
  : status === "awaiting_review" ? "در انتظار بررسی علمی"
  : status === "research_only" ? "فقط پژوهشی"
  : status === "restricted" ? "محدودشده"
  : status;

const changeLabel = (kind: TenantIngredientRevision["change_kind"]) => ({
  created: "ایجاد", updated: "ویرایش", archived: "بایگانی", restored: "بازیابی"
}[kind]);

export function TenantIngredientManager({ records, canManage, online, collapsedByDefault = false, canSyncLocal = false, onSync, onSave, onArchive, onRestore, onLoadHistory }: Props) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState({ name: "", grade: "", manufacturer: "", sku: "", aliases: "" });
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [basis, setBasis] = useState("as_fed");
  const [source, setSource] = useState("");
  const [method, setMethod] = useState("");
  const [historyById, setHistoryById] = useState<Record<string, TenantIngredientRevision[]>>({});
  const [historyOpen, setHistoryOpen] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [expanded, setExpanded] = useState(!collapsedByDefault);

  useEffect(() => {
    if (!collapsedByDefault) setExpanded(true);
  }, [collapsedByDefault]);

  function beginEdit(record: ManagedTenantIngredient) {
    const values: Record<string, string> = {};
    for (const [key, raw] of Object.entries(record.nutrient_profile ?? {})) {
      values[key] = raw && typeof raw === "object" && "value" in raw ? String(raw.value ?? "") : String(raw ?? "");
    }
    const firstProfileValue = Object.values(record.nutrient_profile ?? {}).find((value: any) => value && typeof value === "object");
    setForm({
      name: record.name,
      grade: record.grade ?? "",
      manufacturer: record.manufacturer ?? "",
      sku: record.sku ?? "",
      aliases: (record.aliases ?? []).join("، ")
    });
    setFieldValues(values);
    setBasis(String((firstProfileValue as any)?.basis ?? "as_fed"));
    setSource(String((firstProfileValue as any)?.source ?? ""));
    setMethod(String((firstProfileValue as any)?.method ?? ""));
    setEditingId(record.id);
    setMessage("");
  }

  async function save(record: ManagedTenantIngredient) {
    const isSoy = /(سویا|soy(?:bean)?|soya)/i.test(record.name) || /(سویا|soy(?:bean)?|soya)/i.test(form.name);
    if (!form.name.trim() || (isSoy && !form.grade.trim())) {
      setMessage(isSoy ? "نام ماده و گرید سویا الزامی است." : "نام ماده الزامی است.");
      return;
    }
    const profileFields = getIngredientProfileFields(recordGroupLabel(record.category), form.name);
    const nutrient_profile = { ...(record.nutrient_profile ?? {}) };
    for (const field of profileFields) {
      const raw = (fieldValues[field.key] ?? "").trim();
      if (!raw) {
        delete nutrient_profile[field.key];
        continue;
      }
      if (field.type !== "text" && (!Number.isFinite(Number(raw)) || Number(raw) < 0)) {
        setMessage(`مقدار «${field.label}» باید عددی نامنفی باشد.`);
        return;
      }
      nutrient_profile[field.key] = {
        value: field.type === "text" ? raw : Number(raw),
        unit: field.unit ?? null,
        basis,
        source: source.trim() || null,
        method: method.trim() || null,
        digestibility_system: field.digestibilitySystem ?? "not_applicable",
        evidence_status: "user_reported_unverified"
      };
    }
    setBusyId(record.id);
    try {
      await onSave(record, {
        canonical_name: isSoy
          ? `${form.name.trim().replace(/\s+(?:\d{1,2}|[۰-۹]{1,2})\s*٪?$/, "").trim()} ${record.grade ?? form.grade}`
          : form.name.trim(),
        grade: record.grade ?? null,
        manufacturer: form.manufacturer.trim() || null,
        sku: form.sku.trim() || null,
        aliases: form.aliases.split(/[,،؛;]/).map((value) => value.trim()).filter(Boolean),
        nutrient_profile,
        scientific_status: Object.values(nutrient_profile).some((entry: any) => entry && typeof entry === "object" && typeof entry.value === "number") ? "awaiting_review" : "nutrient_profile_missing"
      });
      setEditingId(null);
      await refreshHistory(record);
      setMessage("نسخه جدید ماده ذخیره شد؛ نسخه قبلی در تاریخچه باقی ماند.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "ذخیره تغییرات انجام نشد.");
    } finally {
      setBusyId(null);
    }
  }

  async function refreshHistory(record: ManagedTenantIngredient) {
    try {
      const revisions = await onLoadHistory(record);
      setHistoryById((current) => ({ ...current, [record.id]: revisions }));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "به‌روزرسانی تاریخچه ممکن نشد.");
    }
  }

  async function toggleHistory(record: ManagedTenantIngredient) {
    if (historyOpen === record.id) {
      setHistoryOpen(null);
      return;
    }
    setHistoryOpen(record.id);
    if (historyById[record.id]) return;
    setBusyId(record.id);
    try {
      const revisions = await onLoadHistory(record);
      setHistoryById((current) => ({ ...current, [record.id]: revisions }));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "دریافت تاریخچه ممکن نشد.");
    } finally {
      setBusyId(null);
    }
  }

  const active = records.filter((record) => !record.archived_at);
  const archived = records.filter((record) => Boolean(record.archived_at));

  return (
    <section className="draft-section" aria-label="مدیریت مواد شخصی">
      <button type="button" className="draft-section-heading w-full text-right" aria-expanded={expanded}
        onClick={() => setExpanded((value) => !value)}>
        <strong>پروفایل تغذیه‌ای مواد منتخب و شخصی</strong>
        <span>{active.length.toLocaleString("fa-IR")} فعال · {archived.length.toLocaleString("fa-IR")} بایگانی · {expanded ? "بستن −" : "مدیریت +"}</span>
      </button>
      {expanded && <>
      <p className="muted-note">مواد انتخاب‌شده از کاتالوگ نیز در اینجا قابل تکمیل‌اند. مقادیر ثبت‌شده با منبع و مبنای آن نگهداری می‌شوند، اما تا بررسی علمی تأییدنشده‌اند.</p>
      {records.length === 0 ? <p className="muted-note">برای مواد انتخاب‌شده یا محصولات اختصاصی، پروفایل تغذیه‌ای هنوز ایجاد نشده است.</p> : (
        <div className="analysis-review-list">
          {records.map((record) => (
            <article className="analysis-review-row" key={record.id}>
              <div className="analysis-review-main">
                <strong>{record.name}{record.grade ? ` · ${record.grade}` : ""}</strong>
                <small>{record.category} · {record.manufacturer || "شرکت ثبت نشده"} · {record.sku || "SKU ثبت نشده"}</small>
                <small>{statusLabel(record.scientific_status)} · نسخه {record.record_version ?? 1} · {record.cloud ? "فضای کاری" : "فقط این دستگاه"}{record.archived_at ? " · بایگانی‌شده" : ""}</small>
              </div>
              <div className="row-actions">
                {canManage && !record.cloud && canSyncLocal && onSync && <button className="tiny-action" disabled={busyId === record.id} onClick={async () => { setBusyId(record.id); try { await onSync(record); setMessage("ماده در فضای کاری ذخیره شد و بین دستگاه‌ها همگام می‌شود."); } catch (error) { setMessage(error instanceof Error ? error.message : "ذخیره ابری ماده انجام نشد."); } finally { setBusyId(null); } }}>ذخیره در فضای کاری</button>}
                {canManage && !record.archived_at && <button className="tiny-action" disabled={busyId === record.id || (record.cloud && !online)} onClick={() => beginEdit(record)}>ویرایش</button>}
                {canManage && !record.archived_at && <button className="tiny-action danger" disabled={busyId === record.id || (record.cloud && !online)} onClick={async () => { setBusyId(record.id); try { await onArchive(record); await refreshHistory(record); setMessage("ماده بایگانی شد؛ سوابق قبلی حفظ شدند."); } catch (error) { setMessage(error instanceof Error ? error.message : "بایگانی انجام نشد."); } finally { setBusyId(null); } }}>بایگانی</button>}
                {canManage && record.archived_at && <button className="tiny-action" disabled={busyId === record.id || (record.cloud && !online)} onClick={async () => { setBusyId(record.id); try { await onRestore(record); await refreshHistory(record); setMessage("ماده بازیابی شد و دوباره در فهرست انتخاب قرار گرفت."); } catch (error) { setMessage(error instanceof Error ? error.message : "بازیابی انجام نشد."); } finally { setBusyId(null); } }}>بازیابی</button>}
                <button className="tiny-action" disabled={busyId === record.id || (record.cloud && !online)} onClick={() => void toggleHistory(record)}>تاریخچه نسخه‌ها</button>
              </div>
              {editingId === record.id && (
                <div className="sm:col-span-2 mt-3 w-full rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <label className="text-xs">نام ماده (اجباری)<input className="mt-1 w-full rounded-md border px-3 py-2" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} /></label>
                    {/(سویا|soy(?:bean)?|soya)/i.test(record.name) && <label className="text-xs">گرید سویا (جزء هویت ثابت ماده)<input className="mt-1 w-full rounded-md border px-3 py-2 bg-slate-100" value={record.grade ?? ""} readOnly /><small className="block text-slate-500">برای ثبت گرید دیگر، ماده جدید با شناسه مستقل بسازید؛ گرید این ماده تغییرپذیر نیست.</small></label>}
                    <label className="text-xs">شرکت سازنده<input className="mt-1 w-full rounded-md border px-3 py-2" value={form.manufacturer} onChange={(event) => setForm((current) => ({ ...current, manufacturer: event.target.value }))} /></label>
                    <label className="text-xs">کد کالا / SKU<input className="mt-1 w-full rounded-md border px-3 py-2" value={form.sku} onChange={(event) => setForm((current) => ({ ...current, sku: event.target.value }))} /></label>
                    <label className="text-xs sm:col-span-2">نام‌های جایگزین<input className="mt-1 w-full rounded-md border px-3 py-2" value={form.aliases} onChange={(event) => setForm((current) => ({ ...current, aliases: event.target.value }))} /></label>
                  </div>
                  <details className="mt-3 rounded-lg bg-white p-3" open>
                    <summary className="cursor-pointer text-sm font-medium">آنالیز و مشخصات اختصاصی این گروه (اختیاری)</summary>
                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {getIngredientProfileFields(recordGroupLabel(record.category), form.name).map((field) => <label key={field.key} className="text-xs">{field.label}{field.unit ? ` (${field.unit})` : ""}
                        <input type={field.type === "text" ? "text" : "number"} min={field.type === "text" ? undefined : "0"} step={field.type === "text" ? undefined : "any"}
                          placeholder={field.placeholder} className="mt-1 w-full rounded-md border px-2 py-2" value={fieldValues[field.key] ?? ""}
                          onChange={(event) => setFieldValues((current) => ({ ...current, [field.key]: event.target.value }))} />
                      </label>)}
                    </div>
                    <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
                      <label className="text-xs">مبنای آنالیز<select className="mt-1 w-full rounded-md border px-2 py-2" value={basis} onChange={(event) => setBasis(event.target.value)}><option value="as_fed">As-fed</option><option value="dry_matter">Dry matter</option><option value="as_reported">As reported</option></select></label>
                      <label className="text-xs">منبع / COA<input className="mt-1 w-full rounded-md border px-2 py-2" value={source} onChange={(event) => setSource(event.target.value)} /></label>
                      <label className="text-xs">روش / توضیح<input className="mt-1 w-full rounded-md border px-2 py-2" value={method} onChange={(event) => setMethod(event.target.value)} /></label>
                    </div>
                    <p className="mt-2 text-xs text-amber-700">هر مقدار تغذیه‌ای که ویرایش شود، با برچسب گزارش کاربر و تأییدنشده نگهداری می‌شود؛ ویرایش، تأیید علمی ایجاد نمی‌کند.</p>
                  </details>
                  <div className="mt-3 flex justify-end gap-2">
                    <button className="secondary-button" type="button" onClick={() => setEditingId(null)}>انصراف</button>
                    <button className="primary-button" type="button" disabled={busyId === record.id} onClick={() => void save(record)}>{busyId === record.id ? "در حال ذخیره…" : "ذخیره نسخه جدید"}</button>
                  </div>
                </div>
              )}
              {historyOpen === record.id && (
                <div className="mt-3 w-full rounded-lg bg-slate-50 p-3">
                  <strong className="text-sm">تاریخچه نسخه‌ها</strong>
                  {(historyById[record.id] ?? []).length === 0 ? <p className="muted-note mt-2">نسخه تاریخی برای این ماده در دسترس نیست.</p> : (historyById[record.id] ?? []).map((revision) => (
                    <details key={revision.revision_id} className="mt-2 rounded-md border bg-white p-2">
                      <summary className="cursor-pointer text-sm">نسخه {revision.record_version} · {changeLabel(revision.change_kind)} · {new Date(revision.changed_at).toLocaleString("fa-IR")}</summary>
                      <pre className="mt-2 overflow-auto text-xs" dir="ltr">{JSON.stringify({
                        canonical_name: revision.snapshot.canonical_name,
                        ingredient_group: revision.snapshot.ingredient_group,
                        grade: revision.snapshot.grade,
                        manufacturer: revision.snapshot.manufacturer,
                        sku: revision.snapshot.sku,
                        scientific_status: revision.snapshot.scientific_status,
                        nutrient_profile: revision.snapshot.nutrient_profile,
                        archived_at: revision.snapshot.archived_at
                      }, null, 2)}</pre>
                    </details>
                  ))}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
      {message && <p className="mt-2 text-sm text-slate-600" role="status">{message}</p>}
      </>}
    </section>
  );
}

function recordGroupLabel(category: string): string {
  const normalized = category.toLowerCase();
  if (["minerals", "mineral_sources"].includes(normalized)) return "مواد معدنی";
  if (["amino_acids", "amino_acid"].includes(normalized)) return "اسیدهای آمینه";
  if (["concentrates", "concentrate", "feed_concentrates", "concentrate_products"].includes(normalized)) return "کنسانتره‌ها";
  if (["premixes", "premix", "supplements", "vitamin_mineral_supplements"].includes(normalized)) return "مکمل‌ها و پرمیکس‌ها";
  if (["additives", "enzymes", "feed_additives"].includes(normalized)) return "افزودنی‌ها و آنزیم‌ها";
  if (["grains", "byproducts", "protein_meals", "oils", "energy_sources", "base_ingredients"].includes(normalized)) return "مواد پایه و انرژی‌زا";
  return "سایر مواد اولیه";
}
