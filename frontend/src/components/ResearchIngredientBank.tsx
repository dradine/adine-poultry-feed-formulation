import { useEffect, useMemo, useState } from "react";
import { tenantAuthHeaders } from "../lib/api";

type Summary = {
  bank_version: string; variants: number; sources: number; observations: number;
  energy_quarantine_count: number; source_prior_records: number;
  supporting_records: Record<string, number>;
  solver_eligible: false; production_eligible: false;
};
type Variant = { variant_id: string; ingredient_id: string; name_fa: string; name_en: string; variant_definition: string; solver_eligible_default: false };
type Source = { source_id: string; title: string; solver_eligible: false };
type Observation = {
  observation_id: string; source_id: string; ingredient_id: string; variant_id: string;
  analyte: string; value: string; unit: string; basis: string; energy_system: string;
  digestibility_system: string; geography: string; sample_n: string; replicate_n: string;
  sd: string; min: string; max: string; method: string; source_locator: string;
  solver_eligible: false;
};
type Props = { apiBaseUrl: string; accessToken?: string | null; tenantId?: string | null };

const url = (base: string, path: string) => `${base.endsWith("/") ? base.slice(0, -1) : base}${path}`;

export function ResearchIngredientBank({ apiBaseUrl, accessToken, tenantId }: Props) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [variants, setVariants] = useState<Variant[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [observations, setObservations] = useState<Observation[]>([]);
  const [ingredientId, setIngredientId] = useState("");
  const [variantId, setVariantId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [observationLoading, setObservationLoading] = useState(false);
  const [observationError, setObservationError] = useState("");

  const headers = useMemo(() => {
    if (!accessToken || !tenantId) return null;
    try { return tenantAuthHeaders(accessToken, tenantId); } catch { return null; }
  }, [accessToken, tenantId]);
  const ingredientOptions = useMemo(() => {
    const first = new Map<string, Variant>();
    variants.forEach((v) => { if (!first.has(v.ingredient_id)) first.set(v.ingredient_id, v); });
    return [...first.entries()].map(([id, v]) => ({ id, label: `${v.name_fa} · ${id}` }));
  }, [variants]);
  const visibleVariants = useMemo(() => variants.filter((v) => v.ingredient_id === ingredientId), [variants, ingredientId]);
  const sourceNames = useMemo(() => new Map<string, string>(sources.map((s) => [s.source_id, s.title] as const)), [sources]);

  useEffect(() => {
    if (!headers || !apiBaseUrl) { setSummary(null); setVariants([]); setSources([]); setObservations([]); return; }
    let active = true;
    (async () => {
      setLoading(true); setError("");
      try {
        const base = apiBaseUrl.endsWith("/") ? apiBaseUrl.slice(0, -1) : apiBaseUrl;
        const [a, b, c] = await Promise.all([
          fetch(`${base}/v1/research/iran-ingredient-bank/summary`, { headers }),
          fetch(`${base}/v1/research/iran-ingredient-bank/variants`, { headers }),
          fetch(`${base}/v1/research/iran-ingredient-bank/sources`, { headers })
        ]);
        const [sj, vj, cj] = await Promise.all([a.json(), b.json(), c.json()]);
        if (!a.ok || !b.ok || !c.ok) throw new Error(String(sj.detail ?? vj.detail ?? cj.detail ?? "دریافت بانک پژوهشی ناموفق بود."));
        if (!active) return;
        const next = Array.isArray(vj.items) ? vj.items as Variant[] : [];
        setSummary(sj as Summary); setVariants(next); setSources(Array.isArray(cj.items) ? cj.items as Source[] : []);
        if (next.length) { setIngredientId((old) => old || next[0].ingredient_id); setVariantId((old) => old || next[0].variant_id); }
      } catch (e) { if (active) setError(e instanceof Error ? e.message : "خطای دریافت بانک پژوهشی."); }
      finally { if (active) setLoading(false); }
    })();
    return () => { active = false; };
  }, [apiBaseUrl, headers]);

  useEffect(() => {
    if (!headers || !apiBaseUrl || !ingredientId) { setObservations([]); setObservationError(""); return; }
    let active = true;
    (async () => {
      setObservationLoading(true); setObservationError("");
      try {
        const q = new URLSearchParams({ ingredient_id: ingredientId, limit: "500" });
        if (variantId) q.set("variant_id", variantId);
        const response = await fetch(url(apiBaseUrl, `/v1/research/iran-ingredient-bank/observations?${q}`), { headers });
        const body = await response.json();
        if (!response.ok) throw new Error(String(body.detail ?? "دریافت مشاهدات ناموفق بود."));
        if (active) setObservations(Array.isArray(body.items) ? body.items as Observation[] : []);
      } catch (e) { if (active) { setObservations([]); setObservationError(e instanceof Error ? e.message : "دریافت مشاهدات ناموفق بود."); } }
      finally { if (active) setObservationLoading(false); }
    })();
    return () => { active = false; };
  }, [apiBaseUrl, headers, ingredientId, variantId]);

  return (
    <details className="draft-section research-bank-panel">
      <summary className="draft-section-heading research-bank-summary">
        <strong>بانک پژوهشی ایران · واریانت‌ها و مشاهدات تغذیه‌ای</strong>
        <span>{summary ? `${summary.variants.toLocaleString("fa-IR")} واریانت · ${summary.observations.toLocaleString("fa-IR")} مشاهده` : "داده پژوهشی فقط‌خواندنی"}</span>
      </summary>
      <p className="muted-note">نسخه {summary?.bank_version ?? "۱٫۶٫۳"}؛ داده‌های پژوهشی و مقاله‌ای هستند، نه COA محموله واقعی. تمام رکوردها solver_eligible=false و production_eligible=false هستند و مستقیماً وارد حل‌گر عملیاتی نمی‌شوند.</p>
      {!headers ? <div className="inline-message">برای مشاهده بانک پژوهشی ایران، ابتدا با حساب کاربری و فضای کاری وارد سامانه شوید؛ حالت محلی به این API متصل نیست.</div>
        : loading ? <div className="inline-message">در حال بارگذاری بانک پژوهشی ایران…</div>
        : error ? <div className="field-error">{error}</div>
        : summary ? <>
          <div className="research-bank-metrics">
            <span><strong>{summary.sources.toLocaleString("fa-IR")}</strong> منبع</span>
            <span><strong>{summary.energy_quarantine_count.toLocaleString("fa-IR")}</strong> انرژی قرنطینه</span>
            <span><strong>{summary.source_prior_records.toLocaleString("fa-IR")}</strong> prior منبعی</span>
            <span><strong>{(summary.supporting_records.study_diet_formulations ?? 0).toLocaleString("fa-IR")}</strong> ردیف جیره پژوهشی</span>
          </div>
          <div className="reference-filter-grid">
            <label className="reference-filter-label">ماده اولیه
              <select value={ingredientId} onChange={(e) => { const id=e.target.value; setIngredientId(id); setVariantId(variants.find((v) => v.ingredient_id===id)?.variant_id ?? ""); }}>
                {ingredientOptions.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
              </select>
            </label>
            <label className="reference-filter-label">واریانت / شکل فرآوری
              <select value={variantId} onChange={(e) => setVariantId(e.target.value)}>
                {visibleVariants.map((v) => <option key={v.variant_id} value={v.variant_id}>{v.name_fa} · {v.name_en}</option>)}
              </select>
            </label>
          </div>
          {visibleVariants.find((v) => v.variant_id===variantId)?.variant_definition && <p className="muted-note">تعریف و محدودیت واریانت: {visibleVariants.find((v) => v.variant_id===variantId)?.variant_definition}</p>}
          {observationLoading ? <div className="inline-message">در حال دریافت مشاهدات…</div>
             : observationError ? <div className="field-error">{observationError}</div>
            : observations.length === 0 ? <div className="muted-note">برای این واریانت مشاهده‌ای ثبت نشده است.</div>
            : <div className="table-wrap research-bank-table-wrap"><table>
              <thead><tr><th>شاخص</th><th>مقدار</th><th>واحد</th><th>مبنا</th><th>سیستم انرژی / هضم</th><th>منبع</th><th>نمونه / روش</th><th>محدوده / محل منبع</th></tr></thead>
              <tbody>{observations.map((o) => <tr key={o.observation_id}>
                <td>{o.analyte}</td><td>{o.value}{o.sd ? ` ± ${o.sd}` : ""}{o.min || o.max ? ` · ${o.min || "—"}–${o.max || "—"}` : ""}</td>
                <td>{o.unit || "—"}</td><td>{o.basis || "نامشخص"}</td>
                <td>{[o.energy_system,o.digestibility_system].filter(Boolean).join(" · ") || "—"}</td>
                <td>{sourceNames.get(o.source_id) ?? o.source_id}</td>
                <td>{[o.sample_n,o.replicate_n,o.method].filter(Boolean).join(" · ") || "—"}</td>
                <td>{[o.geography,o.source_locator].filter(Boolean).join(" · ") || "—"}</td>
              </tr>)}</tbody>
            </table></div>}
          <p className="muted-note">این مقادیر برای بررسی منبع و سناریوی پژوهشی‌اند؛ برای جیره تولیدی، آنالیز معتبر همان محموله، مبنای واحد، قیمت و مجوز منبع باید جداگانه تأیید شوند.</p>
        </> : null}
    </details>
  );
}
