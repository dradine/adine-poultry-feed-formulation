import { useCallback, useEffect, useState, type FormEvent } from "react";
import { AlertTriangle, Boxes, Database, RefreshCw, ShieldCheck } from "lucide-react";
import { tenantAuthHeaders } from "../lib/api";

type InventorySite = {
  site_id: string;
  site_code: string;
  site_name: string;
  timezone: string;
  status: string;
  record_version: number;
};

type IngredientVariant = {
  variant_id: string;
  ingredient_id: string;
  variant_code: string;
  variant_name: string;
  approval_status: string;
  is_active: boolean;
  specification?: Record<string, unknown>;
};

type Props = {
  apiBaseUrl: string;
  tenantId: string;
  accessToken: string;
};

function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object" && "message" in detail) {
      return String((detail as { message?: unknown }).message ?? fallback);
    }
  }
  return fallback;
}

export function InventoryWorkspace({ apiBaseUrl, tenantId, accessToken }: Props) {
  const [sites, setSites] = useState<InventorySite[]>([]);
  const [variants, setVariants] = useState<IngredientVariant[]>([]);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [siteCode, setSiteCode] = useState("");
  const [siteName, setSiteName] = useState("");
  const [siteTimezone, setSiteTimezone] = useState("Asia/Tehran");
  const [savingSite, setSavingSite] = useState(false);
  const [siteOperationId, setSiteOperationId] = useState("");

  const load = useCallback(async () => {
    if (!apiBaseUrl.trim() || !tenantId.trim() || !accessToken.trim()) {
      setError("برای مشاهده اطلاعات انبار، ورود به فضای کاری و پیکربندی API لازم است.");
      return;
    }
    setLoading(true);
    setError("");
    let base = apiBaseUrl;
    while (base.endsWith("/")) base = base.slice(0, -1);
    try {
      const headers = tenantAuthHeaders(accessToken, tenantId);
      const [siteResponse, variantResponse] = await Promise.all([
        fetch(`${base}/v1/inventory/sites`, { headers }),
        fetch(`${base}/v1/inventory/variants`, { headers })
      ]);
      const [siteBody, variantBody] = await Promise.all([
        siteResponse.json().catch(() => ({})),
        variantResponse.json().catch(() => ({}))
      ]);
      if (!siteResponse.ok) throw new Error(errorMessage(siteBody, "بارگذاری محل‌های انبار ناموفق بود."));
      if (!variantResponse.ok) throw new Error(errorMessage(variantBody, "بارگذاری واریانت‌های مواد اولیه ناموفق بود."));
      const nextSites = (siteBody as { sites?: unknown }).sites;
      const nextVariants = (variantBody as { variants?: unknown }).variants;
      if (!Array.isArray(nextSites) || !Array.isArray(nextVariants)) {
        throw new Error("ساختار پاسخ سرویس انبار معتبر نیست؛ داده‌ای نمایش داده نشد.");
      }
      setSites(nextSites as InventorySite[]);
      setVariants(nextVariants as IngredientVariant[]);
      setLoaded(true);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "خطای نامشخص در دریافت اطلاعات انبار.");
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiBaseUrl, tenantId]);

  const createSite = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!apiBaseUrl.trim() || !tenantId.trim() || !accessToken.trim()) {
      setError("برای ثبت محل انبار، ورود و اتصال API لازم است.");
      return;
    }
    const normalizedCode = siteCode.trim().toUpperCase();
    const normalizedName = siteName.trim();
    if (!/^[A-Z0-9_-]{1,32}$/.test(normalizedCode) || normalizedName.length < 2 || normalizedName.length > 120) {
      setError("کد باید ۱ تا ۳۲ نویسه انگلیسی/عدد/خط تیره باشد و نام محل ۲ تا ۱۲۰ نویسه داشته باشد.");
      return;
    }
    setSavingSite(true);
    setError("");
    const operationId = siteOperationId || crypto.randomUUID();
    if (!siteOperationId) setSiteOperationId(operationId);
    let base = apiBaseUrl;
    while (base.endsWith("/")) base = base.slice(0, -1);
    try {
      const response = await fetch(`${base}/v1/inventory/sites`, {
        method: "POST",
        headers: tenantAuthHeaders(accessToken, tenantId, { json: true }),
        body: JSON.stringify({
          site_code: normalizedCode,
          site_name: normalizedName,
          timezone: siteTimezone,
          operation_id: operationId
        })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(errorMessage(body, "ثبت محل انبار انجام نشد."));
      if (!body || typeof body !== "object" || !("site_id" in body)) {
        throw new Error("پاسخ ثبت محل انبار معتبر نیست؛ وضعیت را از سرور بررسی کنید.");
      }
      setSiteCode("");
      setSiteName("");
      setSiteOperationId("");
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "خطای نامشخص هنگام ثبت محل انبار.");
    } finally {
      setSavingSite(false);
    }
  }, [accessToken, apiBaseUrl, load, siteCode, siteName, siteOperationId, siteTimezone, tenantId]);

  useEffect(() => {
    setLoaded(false);
    setSites([]);
    setVariants([]);
    setError("");
    setSiteCode("");
    setSiteName("");
    setSiteOperationId("");
  }, [tenantId]);

  return (
    <section className="panel workspace-panel">
      <div className="panel-heading">
        <div><h3>انبار، محل‌های نگهداری و واریانت مواد اولیه</h3><p>نمایش اطلاعات tenant جاری از API؛ بدون تغییر در موجودی یا سوابق انبار.</p></div>
        <span className="panel-icon"><Boxes size={18} /></span>
      </div>
      <form className="inventory-site-form" onSubmit={(event) => void createSite(event)}>
        <div className="draft-section-heading"><strong>ثبت محل انبار جدید</strong><span>فقط با اقدام صریح کاربر</span></div>
        <div className="form-grid">
          <label>کد محل<input value={siteCode} onChange={(event) => setSiteCode(event.target.value)} maxLength={32} pattern="[A-Za-z0-9_-]{1,32}" required placeholder="MAIN_01" /></label>
          <label>نام محل<input value={siteName} onChange={(event) => setSiteName(event.target.value)} minLength={2} maxLength={120} required placeholder="انبار اصلی خوراک" /></label>
          <label>منطقه زمانی<select value={siteTimezone} onChange={(event) => setSiteTimezone(event.target.value)}><option value="Asia/Tehran">Asia/Tehran</option><option value="Europe/Berlin">Europe/Berlin</option><option value="UTC">UTC</option></select></label>
          <button className="primary-button" type="submit" disabled={savingSite || !apiBaseUrl || !tenantId || !accessToken}>{savingSite ? "در حال ثبت..." : "ثبت محل انبار"}</button>
        </div>
      </form>
      <div className="panel-actions">
        <button className="primary-button" type="button" onClick={() => void load()} disabled={loading || !apiBaseUrl || !tenantId || !accessToken}>
          <RefreshCw size={15} />{loading ? "در حال دریافت..." : "دریافت اطلاعات از سرور"}
        </button>
        <span className="muted-note">اطلاعات فقط برای فضای کاری انتخاب‌شده دریافت می‌شود.</span>
      </div>
      {error && <div className="blocked-state" role="alert"><span className="blocked-icon"><AlertTriangle size={18} /></span><div><strong>دریافت اطلاعات انجام نشد</strong><p>{error}</p></div></div>}
      {!loaded && !error && <div className="empty-state"><span className="empty-icon"><Database size={25} /></span><strong>هنوز اطلاعاتی بارگذاری نشده است</strong><p>برای مشاهده محل‌های انبار و واریانت‌های ثبت‌شده، دریافت اطلاعات از سرور را انتخاب کنید.</p></div>}
      {loaded && (
        <>
          <div className="content-grid">
            <section className="panel nested-panel">
              <div className="panel-heading"><div><h3>محل‌های انبار فعال</h3><p>{sites.length.toLocaleString("fa-IR")} محل</p></div></div>
              {sites.length === 0 ? <p className="muted-note">محل انبار فعالی برای این فضای کاری ثبت نشده است.</p> : <div className="table-wrap"><table><thead><tr><th>کد</th><th>نام محل</th><th>منطقه زمانی</th></tr></thead><tbody>{sites.map((site) => <tr key={site.site_id}><td dir="ltr">{site.site_code}</td><td>{site.site_name}</td><td dir="ltr">{site.timezone}</td></tr>)}</tbody></table></div>}
            </section>
            <section className="panel nested-panel">
              <div className="panel-heading"><div><h3>واریانت‌های مواد اولیه</h3><p>{variants.length.toLocaleString("fa-IR")} رکورد</p></div></div>
              {variants.length === 0 ? <p className="muted-note">واریانتی برای این فضای کاری ثبت نشده است.</p> : <div className="table-wrap"><table><thead><tr><th>شناسه ماده</th><th>کد واریانت</th><th>نام واریانت</th><th>وضعیت</th></tr></thead><tbody>{variants.map((variant) => <tr key={variant.variant_id}><td dir="ltr">{variant.ingredient_id}</td><td dir="ltr">{variant.variant_code}</td><td>{variant.variant_name}</td><td>{variant.approval_status === "approved" && variant.is_active ? "تأییدشده و فعال" : variant.approval_status === "approved" ? "تأییدشده؛ غیرفعال" : variant.approval_status === "draft" ? "پیش‌نویس" : variant.approval_status}</td></tr>)}</tbody></table></div>}
            </section>
          </div>
          <div className="inline-message"><ShieldCheck size={17} />این صفحه فعلاً فقط‌خواندنی است. تا تأیید مهاجرت دیتابیس زنده، اتصال lot به واریانت و تطبیق مانده‌های دفترکل، ثبت رزرو، مصرف و پیشنهاد خرید از رابط کاربری فعال نشده است.</div>
        </>
      )}
    </section>
  );
}
