import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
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

type InventoryLot = {
  lot_id: string;
  ingredient_id: string;
  lot_code: string;
  status: string;
  coa_review_status: string;
  received_date: string | null;
  expiry_date: string | null;
  variant_id: string | null;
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
  const tenantIdentityRef = useRef(tenantId);
  const tenantEpochRef = useRef(0);
  if (tenantIdentityRef.current !== tenantId) {
    tenantIdentityRef.current = tenantId;
    tenantEpochRef.current += 1;
  }
  const [sites, setSites] = useState<InventorySite[]>([]);
  const [variants, setVariants] = useState<IngredientVariant[]>([]);
  const [lots, setLots] = useState<InventoryLot[]>([]);
  const [inventoryWarnings, setInventoryWarnings] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [siteCode, setSiteCode] = useState("");
  const [siteName, setSiteName] = useState("");
  const [siteTimezone, setSiteTimezone] = useState("Asia/Tehran");
  const [savingSite, setSavingSite] = useState(false);
  const [siteOperationId, setSiteOperationId] = useState("");
  const [variantIngredientId, setVariantIngredientId] = useState("");
  const [variantCode, setVariantCode] = useState("");
  const [variantName, setVariantName] = useState("");
  const [variantSourceId, setVariantSourceId] = useState("");
  const [variantSourceVersion, setVariantSourceVersion] = useState("");
  const [variantSourceHash, setVariantSourceHash] = useState("");
  const [variantSourceLocator, setVariantSourceLocator] = useState("");
  const [variantEvidenceClass, setVariantEvidenceClass] = useState("laboratory");
  const [variantLicenseStatus, setVariantLicenseStatus] = useState("unknown");
  const [variantOperationId, setVariantOperationId] = useState("");
  const [savingVariant, setSavingVariant] = useState(false);
  const [reviewerVariantId, setReviewerVariantId] = useState("");
  const [reviewerUserId, setReviewerUserId] = useState("");
  const [reviewerNote, setReviewerNote] = useState("");
  const [reviewerOperationId, setReviewerOperationId] = useState("");
  const [reviewVariantId, setReviewVariantId] = useState("");
  const [reviewDecision, setReviewDecision] = useState<"approve" | "block" | "supersede">("approve");
  const [reviewNote, setReviewNote] = useState("");
  const [reviewOperationId, setReviewOperationId] = useState("");
  const [bindingLotId, setBindingLotId] = useState("");
  const [bindingVariantId, setBindingVariantId] = useState("");
  const [bindingSourceId, setBindingSourceId] = useState("");
  const [bindingSourceVersion, setBindingSourceVersion] = useState("");
  const [bindingSourceHash, setBindingSourceHash] = useState("");
  const [bindingLocator, setBindingLocator] = useState("");
  const [bindingEvidenceClass, setBindingEvidenceClass] = useState("COA");
  const [bindingLicenseStatus, setBindingLicenseStatus] = useState("unknown");
  const [bindingOperationId, setBindingOperationId] = useState("");
  const [savingLifecycle, setSavingLifecycle] = useState(false);

  const load = useCallback(async () => {
    if (!apiBaseUrl.trim() || !tenantId.trim() || !accessToken.trim()) {
      setError("برای مشاهده اطلاعات انبار، ورود به فضای کاری و پیکربندی API لازم است.");
      return;
    }
    const requestEpoch = tenantEpochRef.current;
    setLoading(true);
    setError("");
    let base = apiBaseUrl;
    while (base.endsWith("/")) base = base.slice(0, -1);
    try {
      const headers = tenantAuthHeaders(accessToken, tenantId);
      const [siteResponse, variantResponse, lotResponse] = await Promise.all([
        fetch(`${base}/v1/inventory/sites`, { headers }),
        fetch(`${base}/v1/inventory/variants`, { headers }),
        fetch(`${base}/v1/inventory/lots?limit=200`, { headers })
      ]);
      const [siteBody, variantBody, lotBody] = await Promise.all([
        siteResponse.json().catch(() => ({})),
        variantResponse.json().catch(() => ({})),
        lotResponse.json().catch(() => ({}))
      ]);
      if (requestEpoch !== tenantEpochRef.current) return;
      if (!siteResponse.ok) throw new Error(errorMessage(siteBody, "بارگذاری محل‌های انبار ناموفق بود."));
      const nextSites = (siteBody as { sites?: unknown }).sites;
      if (!Array.isArray(nextSites)) throw new Error("ساختار پاسخ محل‌های انبار معتبر نیست.");
      setSites(nextSites as InventorySite[]);
      const warnings: string[] = [];
      const nextVariants = (variantBody as { variants?: unknown }).variants;
      if (variantResponse.ok && Array.isArray(nextVariants)) setVariants(nextVariants as IngredientVariant[]);
      else { setVariants([]); warnings.push(errorMessage(variantBody, "فهرست واریانت‌ها در دسترس نیست؛ مهاجرت registry ممکن است هنوز اعمال نشده باشد.")); }
      const nextLots = (lotBody as { lots?: unknown }).lots;
      if (lotResponse.ok && Array.isArray(nextLots)) setLots(nextLots as InventoryLot[]);
      else { setLots([]); warnings.push(errorMessage(lotBody, "فهرست محموله‌ها در دسترس نیست؛ هویت واریانت باید در پایگاه داده تأیید شود.")); }
      setInventoryWarnings(warnings);
      setLoaded(true);
    } catch (cause) {
      if (requestEpoch === tenantEpochRef.current) {
        setError(cause instanceof Error ? cause.message : "خطای نامشخص در دریافت اطلاعات انبار.");
      }
    } finally {
      if (requestEpoch === tenantEpochRef.current) setLoading(false);
    }
  }, [accessToken, apiBaseUrl, tenantId]);

  const createSite = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const actionEpoch = tenantEpochRef.current;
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
      if (actionEpoch !== tenantEpochRef.current) return;
      if (!response.ok) throw new Error(errorMessage(body, "ثبت محل انبار انجام نشد."));
      if (!body || typeof body !== "object" || !("site_id" in body)) {
        throw new Error("پاسخ ثبت محل انبار معتبر نیست؛ وضعیت را از سرور بررسی کنید.");
      }
      setSiteCode("");
      setSiteName("");
      setSiteOperationId("");
      await load();
    } catch (cause) {
      if (actionEpoch === tenantEpochRef.current) setError(cause instanceof Error ? cause.message : "خطای نامشخص هنگام ثبت محل انبار.");
    } finally {
      if (actionEpoch === tenantEpochRef.current) setSavingSite(false);
    }
  }, [accessToken, apiBaseUrl, load, siteCode, siteName, siteOperationId, siteTimezone, tenantId]);

  const createVariant = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const actionEpoch = tenantEpochRef.current;
    if (!apiBaseUrl.trim() || !tenantId.trim() || !accessToken.trim()) {
      setError("برای ثبت واریانت، ورود و اتصال API لازم است.");
      return;
    }
    const normalizedIngredientId = variantIngredientId.trim().toUpperCase();
    const normalizedCode = variantCode.trim().toUpperCase();
    const normalizedName = variantName.trim();
    const sourceId = variantSourceId.trim();
    const sourceVersion = variantSourceVersion.trim();
    const sourceHash = variantSourceHash.trim().toLowerCase();
    const locator = variantSourceLocator.trim();
    if (!/^[A-Z0-9][A-Z0-9_]{0,99}$/.test(normalizedIngredientId)
      || !/^[A-Z0-9][A-Z0-9._-]{0,63}$/.test(normalizedCode)
      || normalizedName.length < 2 || normalizedName.length > 160
      || !sourceId || sourceId.length > 160 || !sourceVersion || sourceVersion.length > 80
      || !/^[0-9a-f]{64}$/.test(sourceHash) || !locator || locator.length > 240) {
      setError("شناسه ماده، کد واریانت، نام و مشخصات منبع معتبر نیستند؛ هش منبع باید دقیقاً ۶۴ رقم هگزادسیمال باشد.");
      return;
    }
    setSavingVariant(true);
    setError("");
    const operationId = variantOperationId || crypto.randomUUID();
    if (!variantOperationId) setVariantOperationId(operationId);
    let base = apiBaseUrl;
    while (base.endsWith("/")) base = base.slice(0, -1);
    try {
      const response = await fetch(`${base}/v1/inventory/variants`, {
        method: "POST",
        headers: tenantAuthHeaders(accessToken, tenantId, { json: true }),
        body: JSON.stringify({
          operation_id: operationId,
          ingredient_id: normalizedIngredientId,
          variant_code: normalizedCode,
          variant_name: normalizedName,
          specification: {},
          source_provenance: {
            source_id: sourceId,
            source_version: sourceVersion,
            source_hash: sourceHash,
            locator,
            evidence_class: variantEvidenceClass,
            license_status: variantLicenseStatus
          }
        })
      });
      const body = await response.json().catch(() => ({}));
      if (actionEpoch !== tenantEpochRef.current) return;
      if (!response.ok) throw new Error(errorMessage(body, "ثبت پیش‌نویس واریانت انجام نشد."));
      if (!body || typeof body !== "object" || !("variant" in body)) {
        throw new Error("پاسخ ثبت واریانت معتبر نیست؛ وضعیت را از سرور بررسی کنید.");
      }
      setVariantIngredientId("");
      setVariantCode("");
      setVariantName("");
      setVariantSourceId("");
      setVariantSourceVersion("");
      setVariantSourceHash("");
      setVariantSourceLocator("");
      setVariantOperationId("");
      await load();
    } catch (cause) {
      if (actionEpoch === tenantEpochRef.current) setError(cause instanceof Error ? cause.message : "خطای نامشخص هنگام ثبت واریانت.");
    } finally {
      if (actionEpoch === tenantEpochRef.current) setSavingVariant(false);
    }
  }, [accessToken, apiBaseUrl, load, tenantId, variantCode, variantEvidenceClass, variantIngredientId, variantLicenseStatus, variantName, variantOperationId, variantSourceHash, variantSourceId, variantSourceLocator, variantSourceVersion]);

  const postInventoryAction = useCallback(async (path: string, payload: Record<string, unknown>, fallback: string) => {
    const requestEpoch = tenantEpochRef.current;
    if (!apiBaseUrl.trim() || !tenantId.trim() || !accessToken.trim()) throw new Error("ورود و اتصال API لازم است.");
    let base = apiBaseUrl;
    while (base.endsWith("/")) base = base.slice(0, -1);
    const response = await fetch(`${base}${path}`, {
      method: "POST",
      headers: tenantAuthHeaders(accessToken, tenantId, { json: true }),
      body: JSON.stringify(payload)
    });
    const body = await response.json().catch(() => ({}));
    if (requestEpoch !== tenantEpochRef.current) return { __stale: true };
    if (!response.ok) throw new Error(errorMessage(body, fallback));
    return body as Record<string, unknown>;
  }, [accessToken, apiBaseUrl, tenantId]);

  const assignVariantReviewer = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const actionEpoch = tenantEpochRef.current;
    if (reviewerNote.trim().length < 8) { setError("توضیح تخصیص بازبین باید حداقل ۸ نویسه باشد."); return; }
    setSavingLifecycle(true); setError("");
    try {
      const operationId = reviewerOperationId || crypto.randomUUID();
      if (!reviewerOperationId) setReviewerOperationId(operationId);
      const result = await postInventoryAction("/v1/inventory/variants/assign-reviewer", {
        variant_id: reviewerVariantId, reviewer_user_id: reviewerUserId.trim(),
        operation_id: operationId, assignment_note: reviewerNote.trim()
      }, "تخصیص بازبین انجام نشد.");
      if (result.__stale === true) return;
      if (!result.variant || typeof result.variant !== "object") throw new Error("پاسخ تخصیص بازبین معتبر نیست؛ همان شناسه عملیات را برای بررسی وضعیت حفظ کنید.");
      setReviewerNote(""); setReviewerOperationId(""); await load();
    } catch (cause) { if (actionEpoch === tenantEpochRef.current) setError(cause instanceof Error ? cause.message : "تخصیص بازبین انجام نشد."); }
    finally { if (actionEpoch === tenantEpochRef.current) setSavingLifecycle(false); }
  }, [load, postInventoryAction, reviewerNote, reviewerOperationId, reviewerUserId, reviewerVariantId]);

  const reviewVariant = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const actionEpoch = tenantEpochRef.current;
    if (reviewNote.trim().length < 8) { setError("یادداشت بازبینی باید حداقل ۸ نویسه باشد."); return; }
    setSavingLifecycle(true); setError("");
    try {
      const operationId = reviewOperationId || crypto.randomUUID();
      if (!reviewOperationId) setReviewOperationId(operationId);
      const result = await postInventoryAction("/v1/inventory/variants/review", {
        variant_id: reviewVariantId, operation_id: operationId,
        decision: reviewDecision, review_note: reviewNote.trim()
      }, "بازبینی واریانت انجام نشد.");
      if (result.__stale === true) return;
      if (!result.variant || typeof result.variant !== "object") throw new Error("پاسخ بازبینی معتبر نیست؛ همان شناسه عملیات را برای بررسی وضعیت حفظ کنید.");
      setReviewNote(""); setReviewOperationId(""); await load();
    } catch (cause) { if (actionEpoch === tenantEpochRef.current) setError(cause instanceof Error ? cause.message : "بازبینی واریانت انجام نشد."); }
    finally { if (actionEpoch === tenantEpochRef.current) setSavingLifecycle(false); }
  }, [load, postInventoryAction, reviewDecision, reviewNote, reviewOperationId, reviewVariantId]);

  const bindLotVariant = useCallback(async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const actionEpoch = tenantEpochRef.current;
    const sourceHash = bindingSourceHash.trim().toLowerCase();
    if (!bindingLotId || !bindingVariantId || !bindingSourceId.trim() || !bindingSourceVersion.trim()
      || !/^[0-9a-f]{64}$/.test(sourceHash) || !bindingLocator.trim()) {
      setError("برای اتصال محموله، انتخاب lot و واریانت و provenance کامل با SHA-256 معتبر الزامی است."); return;
    }
    setSavingLifecycle(true); setError("");
    try {
      const operationId = bindingOperationId || crypto.randomUUID();
      if (!bindingOperationId) setBindingOperationId(operationId);
      const result = await postInventoryAction("/v1/inventory/lots/bind-variant", {
        lot_id: bindingLotId, variant_id: bindingVariantId, operation_id: operationId,
        binding_provenance: {
          source_id: bindingSourceId.trim(), source_version: bindingSourceVersion.trim(),
          source_hash: sourceHash, locator: bindingLocator.trim(),
          evidence_class: bindingEvidenceClass, license_status: bindingLicenseStatus
        }
      }, "اتصال محموله به واریانت انجام نشد.");
      if (result.__stale === true) return;
      if (result.lot_id !== bindingLotId || result.variant_id !== bindingVariantId) throw new Error("پاسخ اتصال lot با درخواست منطبق نیست؛ شناسه عملیات حفظ شد.");
      setBindingLotId(""); setBindingVariantId(""); setBindingSourceId("");
      setBindingSourceVersion(""); setBindingSourceHash(""); setBindingLocator(""); setBindingOperationId("");
      await load();
    } catch (cause) { if (actionEpoch === tenantEpochRef.current) setError(cause instanceof Error ? cause.message : "اتصال محموله انجام نشد."); }
    finally { if (actionEpoch === tenantEpochRef.current) setSavingLifecycle(false); }
  }, [bindingEvidenceClass, bindingLicenseStatus, bindingLocator, bindingLotId, bindingOperationId, bindingSourceHash, bindingSourceId, bindingSourceVersion, bindingVariantId, load, postInventoryAction]);

  useEffect(() => {
    tenantEpochRef.current += 1;
    setLoading(false);
    setSavingSite(false);
    setSavingVariant(false);
    setSavingLifecycle(false);
    setLoaded(false);
    setSites([]);
    setVariants([]);
    setLots([]);
    setInventoryWarnings([]);
    setError("");
    setSiteCode("");
    setSiteName("");
    setSiteOperationId("");
    setVariantIngredientId("");
    setVariantCode("");
    setVariantName("");
    setVariantSourceId("");
    setVariantSourceVersion("");
    setVariantSourceHash("");
    setVariantSourceLocator("");
    setVariantOperationId("");
    setReviewerVariantId("");
    setReviewerUserId("");
    setReviewerNote("");
    setReviewerOperationId("");
    setReviewVariantId("");
    setReviewDecision("approve");
    setReviewNote("");
    setReviewOperationId("");
    setBindingLotId("");
    setBindingVariantId("");
    setBindingSourceId("");
    setBindingSourceVersion("");
    setBindingSourceHash("");
    setBindingLocator("");
    setBindingEvidenceClass("COA");
    setBindingLicenseStatus("unknown");
    setBindingOperationId("");
  }, [tenantId]);

  return (
    <section className="panel workspace-panel">
      <div className="panel-heading">
        <div><h3>انبار، محل‌های نگهداری و واریانت مواد اولیه</h3><p>نمایش اطلاعات tenant جاری؛ عملیات ثبت، بازبینی و اتصال فقط با اقدام صریح و مدرک قابل‌ردیابی انجام می‌شود.</p></div>
        <span className="panel-icon"><Boxes size={18} /></span>
      </div>
      <form className="inventory-site-form" onSubmit={(event) => void createVariant(event)}>
        <div className="draft-section-heading"><strong>ثبت پیش‌نویس واریانت ماده اولیه</strong><span>نیازمند بازبینی مستقل؛ ثبت به معنی تأیید نیست</span></div>
        <div className="form-grid">
          <label>شناسه ماده اولیه<input value={variantIngredientId} onChange={(event) => setVariantIngredientId(event.target.value)} maxLength={100} required placeholder="MAIZE_GRAIN" /></label>
          <label>کد واریانت<input value={variantCode} onChange={(event) => setVariantCode(event.target.value)} maxLength={64} required placeholder="MAIZE_STD_01" /></label>
          <label>نام واریانت<input value={variantName} onChange={(event) => setVariantName(event.target.value)} minLength={2} maxLength={160} required placeholder="ذرت استاندارد تأمین‌کننده الف" /></label>
          <label>شناسه منبع<input value={variantSourceId} onChange={(event) => setVariantSourceId(event.target.value)} maxLength={160} required placeholder="COA-2026-001" /></label>
          <label>نسخه منبع<input value={variantSourceVersion} onChange={(event) => setVariantSourceVersion(event.target.value)} maxLength={80} required placeholder="1" /></label>
          <label>هش SHA-256 منبع<input value={variantSourceHash} onChange={(event) => setVariantSourceHash(event.target.value)} minLength={64} maxLength={64} pattern="[A-Fa-f0-9]{64}" required placeholder="64 رقم هگزادسیمال" dir="ltr" /></label>
          <label>نشانی/صفحه مدرک<input value={variantSourceLocator} onChange={(event) => setVariantSourceLocator(event.target.value)} maxLength={240} required placeholder="COA/page-1" /></label>
          <label>نوع مدرک<select value={variantEvidenceClass} onChange={(event) => setVariantEvidenceClass(event.target.value)}><option value="laboratory">آزمایشگاه</option><option value="COA">گواهی آنالیز (COA)</option><option value="literature_prior">منبع علمی</option><option value="breeder_recommendation">توصیه شرکت سویه</option><option value="user_entered">ورودی کاربر</option></select></label>
          <label>وضعیت مجوز منبع<select value={variantLicenseStatus} onChange={(event) => setVariantLicenseStatus(event.target.value)}><option value="unknown">نامشخص</option><option value="research_only">صرفاً پژوهشی</option><option value="non_commercial">غیرتجاری</option><option value="commercial_permitted">استفاده تجاری مجاز</option><option value="public_domain">مالکیت عمومی</option></select></label>
          <button className="primary-button" type="submit" disabled={savingVariant || !apiBaseUrl || !tenantId || !accessToken}>{savingVariant ? "در حال ثبت..." : "ثبت پیش‌نویس واریانت"}</button>
        </div>
        <p className="muted-note">واریانت جدید با وضعیت پیش‌نویس ایجاد می‌شود. تأیید فقط پس از تخصیص بازبین مستقل و بررسی مستندات مجاز است؛ این فرم هیچ محموله‌ای را به واریانت متصل نمی‌کند.</p>
      </form>
      <form className="inventory-site-form" onSubmit={(event) => void assignVariantReviewer(event)}>
        <div className="draft-section-heading"><strong>تخصیص بازبین مستقل واریانت</strong><span>فقط مالک فضای کاری</span></div>
        <div className="form-grid">
          <label>واریانت<select value={reviewerVariantId} onChange={(event) => setReviewerVariantId(event.target.value)} required><option value="">انتخاب واریانت</option>{variants.filter((item) => item.approval_status === "draft").map((item) => <option key={item.variant_id} value={item.variant_id}>{item.ingredient_id} · {item.variant_code}</option>)}</select></label>
          <label>شناسه کاربر بازبین<input value={reviewerUserId} onChange={(event) => setReviewerUserId(event.target.value)} required minLength={36} maxLength={36} dir="ltr" placeholder="UUID کاربر بازبین" /></label>
          <label>دلیل تخصیص<input value={reviewerNote} onChange={(event) => setReviewerNote(event.target.value)} required minLength={8} maxLength={2000} /></label>
          <button className="primary-button" type="submit" disabled={savingLifecycle || !reviewerVariantId || !reviewerUserId.trim()}>تخصیص بازبین</button>
        </div>
      </form>
      <form className="inventory-site-form" onSubmit={(event) => void reviewVariant(event)}>
        <div className="draft-section-heading"><strong>بازبینی و تصمیم درباره واریانت</strong><span>فقط بازبین تخصیص‌یافته</span></div>
        <div className="form-grid">
          <label>واریانت<select value={reviewVariantId} onChange={(event) => setReviewVariantId(event.target.value)} required><option value="">انتخاب واریانت</option>{variants.filter((item) => item.approval_status === "draft" || item.approval_status === "reviewed").map((item) => <option key={item.variant_id} value={item.variant_id}>{item.ingredient_id} · {item.variant_code}</option>)}</select></label>
          <label>تصمیم<select value={reviewDecision} onChange={(event) => setReviewDecision(event.target.value as "approve" | "block" | "supersede")}><option value="approve">تأیید</option><option value="block">مسدودسازی</option><option value="supersede">جایگزینی</option></select></label>
          <label>یادداشت بازبینی<input value={reviewNote} onChange={(event) => setReviewNote(event.target.value)} required minLength={8} maxLength={2000} /></label>
          <button className="primary-button" type="submit" disabled={savingLifecycle || !reviewVariantId}>ثبت تصمیم بازبینی</button>
        </div>
      </form>
      <form className="inventory-site-form" onSubmit={(event) => void bindLotVariant(event)}>
        <div className="draft-section-heading"><strong>اتصال محموله به واریانت تأییدشده</strong><span>بدون حدس هویت؛ نیازمند provenance</span></div>
        <div className="form-grid">
          <label>محموله تأییدشده با COA معتبر<select value={bindingLotId} onChange={(event) => setBindingLotId(event.target.value)} required><option value="">انتخاب محموله</option>{lots.filter((item) => !item.variant_id && item.status === "verified" && item.coa_review_status === "approved").map((item) => <option key={item.lot_id} value={item.lot_id}>{item.lot_code} · {item.ingredient_id}</option>)}</select></label>
          <label>واریانت تأییدشده<select value={bindingVariantId} onChange={(event) => setBindingVariantId(event.target.value)} required><option value="">انتخاب واریانت</option>{variants.filter((item) => item.approval_status === "approved" && item.is_active).map((item) => <option key={item.variant_id} value={item.variant_id}>{item.ingredient_id} · {item.variant_code}</option>)}</select></label>
          <label>شناسه مدرک<input value={bindingSourceId} onChange={(event) => setBindingSourceId(event.target.value)} required maxLength={160} /></label>
          <label>نسخه مدرک<input value={bindingSourceVersion} onChange={(event) => setBindingSourceVersion(event.target.value)} required maxLength={80} /></label>
          <label>هش SHA-256 مدرک<input value={bindingSourceHash} onChange={(event) => setBindingSourceHash(event.target.value)} required minLength={64} maxLength={64} pattern="[A-Fa-f0-9]{64}" dir="ltr" /></label>
          <label>نشانی مدرک<input value={bindingLocator} onChange={(event) => setBindingLocator(event.target.value)} required maxLength={240} /></label>
          <label>نوع مدرک<select value={bindingEvidenceClass} onChange={(event) => setBindingEvidenceClass(event.target.value)}><option value="COA">گواهی آنالیز (COA)</option><option value="laboratory">آزمایشگاه</option><option value="farm_observation">مشاهده فارم</option><option value="user_entered">ورودی کاربر</option></select></label>
          <label>مجوز مدرک<select value={bindingLicenseStatus} onChange={(event) => setBindingLicenseStatus(event.target.value)}><option value="unknown">نامشخص</option><option value="research_only">صرفاً پژوهشی</option><option value="non_commercial">غیرتجاری</option><option value="commercial_permitted">استفاده تجاری مجاز</option><option value="public_domain">مالکیت عمومی</option></select></label>
          <button className="primary-button" type="submit" disabled={savingLifecycle || !bindingLotId || !bindingVariantId}>اتصال lot با مدرک</button>
        </div>
        <p className="muted-note">اتصال فقط وقتی پذیرفته می‌شود که API، وضعیت تأیید واریانت، تطابق ماده اولیه و مجوز actor را مستقلاً تأیید کند.</p>
      </form>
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
              <div className="panel-heading"><div><h3>محموله‌های مواد اولیه</h3><p>{lots.length.toLocaleString("fa-IR")} محموله</p></div></div>
              {lots.length === 0 ? <p className="muted-note">محموله‌ای دریافت نشد یا مهاجرت هویت واریانت هنوز فعال نیست.</p> : <div className="table-wrap"><table><thead><tr><th>کد محموله</th><th>ماده اولیه</th><th>وضعیت</th><th>COA</th><th>تاریخ دریافت</th><th>انقضا</th><th>واریانت</th></tr></thead><tbody>{lots.map((lot) => <tr key={lot.lot_id}><td dir="ltr">{lot.lot_code}</td><td dir="ltr">{lot.ingredient_id}</td><td>{lot.status}</td><td>{lot.coa_review_status}</td><td dir="ltr">{lot.received_date ?? "—"}</td><td dir="ltr">{lot.expiry_date ?? "—"}</td><td dir="ltr">{lot.variant_id ?? "تخصیص‌نیافته"}</td></tr>)}</tbody></table></div>}
            </section>
            <section className="panel nested-panel">
              <div className="panel-heading"><div><h3>واریانت‌های مواد اولیه</h3><p>{variants.length.toLocaleString("fa-IR")} رکورد</p></div></div>
              {variants.length === 0 ? <p className="muted-note">واریانتی برای این فضای کاری ثبت نشده است.</p> : <div className="table-wrap"><table><thead><tr><th>شناسه ماده</th><th>کد واریانت</th><th>نام واریانت</th><th>وضعیت</th></tr></thead><tbody>{variants.map((variant) => <tr key={variant.variant_id}><td dir="ltr">{variant.ingredient_id}</td><td dir="ltr">{variant.variant_code}</td><td>{variant.variant_name}</td><td>{variant.approval_status === "approved" && variant.is_active ? "تأییدشده و فعال" : variant.approval_status === "approved" ? "تأییدشده؛ غیرفعال" : variant.approval_status === "draft" ? "پیش‌نویس" : variant.approval_status}</td></tr>)}</tbody></table></div>}
            </section>
          </div>
          {inventoryWarnings.length > 0 && <div className="blocked-state" role="status"><span className="blocked-icon"><AlertTriangle size={18} /></span><div><strong>بخشی از اطلاعات انبار در دسترس نیست</strong>{inventoryWarnings.map((warning) => <p key={warning}>{warning}</p>)}</div></div>}
          <div className="inline-message"><ShieldCheck size={17} />رزرو، مصرف و پیشنهاد خرید تا تأیید مهاجرت دیتابیس زنده، تطبیق دفترکل و آزمون عملیاتی همچنان غیرفعال‌اند. ثبت واریانت، بازبینی و اتصال lot فقط از مسیرهای کنترل‌شده API انجام می‌شود.</div>
        </>
      )}
    </section>
  );
}
