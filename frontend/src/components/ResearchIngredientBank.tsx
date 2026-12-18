import { useEffect, useMemo, useState } from "react";
import { tenantAuthHeaders } from "../lib/api";

type Summary = {
  bank_version: string;
  variants: number;
  sources: number;
  observations: number;
  energy_quarantine_count: number;
  source_prior_records: number;
  supporting_records: Record<string, number>;
  solver_eligible: false;
  production_eligible: false;
};
type Variant = {
  variant_id: string;
  ingredient_id: string;
  name_fa: string;
  name_en: string;
  processing_class: string;
  variant_definition: string;
  solver_eligible_default: false;
};
type Source = {
  source_id: string;
  title: string;
  source_type: string;
  url_or_doi: string;
  scope_used: string;
  limitations_and_use_rule: string;
  solver_eligible: false;
};
type Observation = {
  observation_id: string;
  source_id: string;
  ingredient_id: string;
  variant_id: string;
  analyte: string;
  value: string;
  unit: string;
  basis: string;
  energy_system: string;
  digestibility_system: string;
  geography: string;
  sample_n: string;
  replicate_n: string;
  sd: string;
  min: string;
  max: string;
  population: string;
  age_sex: string;
  method: string;
  source_locator: string;
  evidence_class: string;
  notes: string;
  solver_eligible: false;
};
type Props = { apiBaseUrl: string; accessToken?: string | null; tenantId?: string | null };

const apiUrl = (base: string, path: string) => `${base.endsWith("/") ? base.slice(0, -1) : base}${path}`;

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
    try {
      return tenantAuthHeaders(accessToken, tenantId);
    } catch {
      return null;
    }
  }, [accessToken, tenantId]);

  const ingredientOptions = useMemo(() => {
    const first = new Map<string, Variant>();
    variants.forEach((variant) => {
      if (!first.has(variant.ingredient_id)) first.set(variant.ingredient_id, variant);
    });
    return [...first.entries()].map(([id, variant]) => ({
      id,
      label: `${variant.name_fa} · ${id}`,
    }));
  }, [variants]);

  const visibleVariants = useMemo(
    () => variants.filter((variant) => variant.ingredient_id === ingredientId),
    [variants, ingredientId],
  );

  const sourceMap = useMemo(
    () => new Map<string, Source>(sources.map((source) => [source.source_id, source])),
    [sources],
  );

  useEffect(() => {
    if (!headers || !apiBaseUrl) {
      setSummary(null);
      setVariants([]);
      setSources([]);
      setObservations([]);
      setLoading(false);
      return;
    }
    let active = true;
    (async () => {
      setLoading(true);
      setError("");
      try {
        const [summaryResponse, variantsResponse, sourcesResponse] = await Promise.all([
          fetch(apiUrl(apiBaseUrl, "/v1/research/iran-ingredient-bank/summary"), { headers }),
          fetch(apiUrl(apiBaseUrl, "/v1/research/iran-ingredient-bank/variants"), { headers }),
          fetch(apiUrl(apiBaseUrl, "/v1/research/iran-ingredient-bank/sources"), { headers }),
        ]);
        const [summaryBody, variantsBody, sourcesBody] = await Promise.all([
          summaryResponse.json(),
          variantsResponse.json(),
          sourcesResponse.json(),
        ]);
        if (!summaryResponse.ok || !variantsResponse.ok || !sourcesResponse.ok) {
          throw new Error(String(
            summaryBody.detail ?? variantsBody.detail ?? sourcesBody.detail ?? "دریافت بانک پژوهشی ناموفق بود.",
          ));
        }
        if (!active) return;
        const nextVariants = Array.isArray(variantsBody.items) ? variantsBody.items as Variant[] : [];
        setSummary(summaryBody as Summary);
        setVariants(nextVariants);
        setSources(Array.isArray(sourcesBody.items) ? sourcesBody.items as Source[] : []);
        if (nextVariants.length) {
          setIngredientId((old) => old || nextVariants[0].ingredient_id);
          setVariantId((old) => old || nextVariants[0].variant_id);
        }
      } catch (cause) {
        if (active) setError(cause instanceof Error ? cause.message : "خطای دریافت بانک پژوهشی.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [apiBaseUrl, headers]);

  useEffect(() => {
    if (!headers || !apiBaseUrl || !ingredientId) {
      setObservations([]);
      setObservationError("");
      setObservationLoading(false);
      return;
    }
    let active = true;
    (async () => {
      setObservationLoading(true);
      setObservationError("");
      try {
        const query = new URLSearchParams({ ingredient_id: ingredientId, limit: "500" });
        if (variantId) query.set("variant_id", variantId);
        const response = await fetch(
          apiUrl(apiBaseUrl, `/v1/research/iran-ingredient-bank/observations?${query.toString()}`),
          { headers },
        );
        const body = await response.json();
        if (!response.ok) throw new Error(String(body.detail ?? "دریافت مشاهدات ناموفق بود."));
        if (active) setObservations(Array.isArray(body.items) ? body.items as Observation[] : []);
      } catch (cause) {
        if (active) {
          setObservations([]);
          setObservationError(cause instanceof Error ? cause.message : "دریافت مشاهدات ناموفق بود.");
        }
      } finally {
        if (active) setObservationLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [apiBaseUrl, headers, ingredientId, variantId]);

  const selectedVariant = visibleVariants.find((variant) => variant.variant_id === variantId);

  return (
    <details className="draft-section research-bank-panel">
      <summary className="draft-section-heading research-bank-summary">
        <strong>بانک پژوهشی ایران · واریانت‌ها و مشاهدات تغذیه‌ای</strong>
        <span>
          {summary
            ? `${summary.variants.toLocaleString("fa-IR")} واریانت · ${summary.observations.toLocaleString("fa-IR")} مشاهده`
            : "داده پژوهشی فقط‌خواندنی"}
        </span>
      </summary>

      <div className="notice-banner compact research-bank-notice">
        <strong>فقط پژوهشی · غیرعملیاتی</strong>
        <p>
          نسخه {summary?.bank_version ?? "۱٫۶٫۳"}؛ این داده‌ها مشاهدات پژوهشی/مقاله‌ای هستند، نه COA محموله واقعی.
          تمام رکوردها solver_eligible=false و production_eligible=false هستند و مستقیماً وارد حل‌گر عملیاتی نمی‌شوند. نمایش داده‌ها به معنی مجوز بازنشر یا استفاده تجاری از منبع نیست؛ وضعیت حقوقی هر منبع باید جداگانه تأیید شود.
        </p>
      </div>

      {!apiBaseUrl
        ? <div className="inline-message">بانک پژوهشی ایران فقط در حالت متصل به API در دسترس است؛ در حالت محلی، داده‌های پژوهشی از سرویس ابری دریافت نمی‌شوند.</div>
        : !headers
          ? <div className="inline-message">برای مشاهده بانک پژوهشی ایران، ابتدا با حساب کاربری و فضای کاری وارد سامانه شوید.</div>
          : loading
          ? <div className="inline-message">در حال بارگذاری بانک پژوهشی ایران…</div>
          : error
            ? <div className="field-error">{error}</div>
            : summary
              ? <>
                  <div className="research-bank-metrics">
                    <span><strong>{summary.sources.toLocaleString("fa-IR")}</strong> منبع</span>
                    <span><strong>{summary.energy_quarantine_count.toLocaleString("fa-IR")}</strong> انرژی قرنطینه</span>
                    <span><strong>{summary.source_prior_records.toLocaleString("fa-IR")}</strong> prior منبعی</span>
                    <span><strong>{(summary.supporting_records.study_diet_formulations ?? 0).toLocaleString("fa-IR")}</strong> ردیف جیره پژوهشی</span>
                  </div>

                  <div className="reference-filter-grid research-bank-filters">
                    <label className="reference-filter-label">ماده اولیه
                      <select
                        value={ingredientId}
                        onChange={(event) => {
                          const id = event.target.value;
                          setIngredientId(id);
                          setVariantId(variants.find((variant) => variant.ingredient_id === id)?.variant_id ?? "");
                        }}
                      >
                        {ingredientOptions.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
                      </select>
                    </label>
                    <label className="reference-filter-label">واریانت / شکل فرآوری
                      <select value={variantId} onChange={(event) => setVariantId(event.target.value)}>
                        {visibleVariants.map((variant) => (
                          <option key={variant.variant_id} value={variant.variant_id}>
                            {variant.name_fa} · {variant.name_en}
                          </option>
                        ))}
                      </select>
                    </label>
                  </div>

                  {selectedVariant && (
                    <p className="muted-note research-bank-variant-note">
                      {selectedVariant.processing_class} · {selectedVariant.variant_definition}
                    </p>
                  )}

                  {observationLoading
                    ? <div className="inline-message">در حال دریافت مشاهدات…</div>
                    : observationError
                      ? <div className="field-error">{observationError}</div>
                      : observations.length === 0
                        ? <div className="muted-note">برای این واریانت مشاهده‌ای ثبت نشده است.</div>
                        : <div className="table-wrap research-bank-table-wrap">
                            <table>
                              <thead>
                                <tr>
                                  <th>شاخص</th>
                                  <th>مقدار و پراکندگی</th>
                                  <th>واحد</th>
                                  <th>مبنا</th>
                                  <th>سیستم انرژی / هضم</th>
                                  <th>منبع و محدودیت</th>
                                  <th>نمونه / روش</th>
                                  <th>جمعیت / سن / جنس</th>
                                  <th>جغرافیا / محل منبع</th>
                                  <th>نوع شواهد / یادداشت</th>
                                </tr>
                              </thead>
                              <tbody>
                                {observations.map((observation) => {
                                  const source = sourceMap.get(observation.source_id);
                                  return (
                                    <tr key={observation.observation_id}>
                                      <td>{observation.analyte}</td>
                                      <td>
                                        {observation.value}
                                        {observation.sd ? ` ± ${observation.sd}` : ""}
                                        {observation.min || observation.max
                                          ? ` · ${observation.min || "—"}–${observation.max || "—"}`
                                          : ""}
                                      </td>
                                      <td>{observation.unit || "—"}</td>
                                      <td>{observation.basis || "نامشخص"}</td>
                                      <td>{[observation.energy_system, observation.digestibility_system].filter(Boolean).join(" · ") || "—"}</td>
                                      <td>
                                        <strong>{source?.title ?? observation.source_id}</strong>
                                        <small>{observation.source_id} · {source?.source_type ?? "نوع منبع نامشخص"}</small>
                                        {source?.scope_used && <small>دامنه: {source.scope_used}</small>}
                                        {source?.limitations_and_use_rule && <small>محدودیت: {source.limitations_and_use_rule}</small>}
                                        {source?.url_or_doi?.startsWith("https://") && (
                                          <a href={source.url_or_doi} target="_blank" rel="noreferrer">مشاهده منبع</a>
                                        )}
                                      </td>
                                      <td>{[observation.sample_n && `n=${observation.sample_n}`, observation.replicate_n && `تکرار=${observation.replicate_n}`, observation.method].filter(Boolean).join(" · ") || "—"}</td>
                                      <td>{[observation.population, observation.age_sex].filter(Boolean).join(" · ") || "—"}</td>
                                      <td>{[observation.geography, observation.source_locator].filter(Boolean).join(" · ") || "—"}</td>
                                      <td>{[observation.evidence_class, observation.notes].filter(Boolean).join(" · ") || "—"}</td>
                                    </tr>
                                  );
                                })}
                              </tbody>
                            </table>
                          </div>}

                  <p className="muted-note">
                    برای استفاده تولیدی، آنالیز معتبر همان محموله، مبنای واحد، قیمت و مجوز منبع باید جداگانه تأیید شوند.
                    این بانک فقط برای مشاهده و ارزیابی شواهد است.
                  </p>
                </>
              : null}
    </details>
  );
}
