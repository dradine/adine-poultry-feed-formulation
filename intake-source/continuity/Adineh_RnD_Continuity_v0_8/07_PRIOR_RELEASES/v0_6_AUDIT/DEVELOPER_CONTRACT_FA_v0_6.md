# قرارداد توسعه‌دهنده آدینه — v0.6.0

## 1. وضعیت و حدود اختیار
این سند قرارداد پیاده‌سازی زیرساخت و معماری است، نه مجوز تولید موتورهای علمی. وضعیت کامل موتورهای تحلیل و فرمولاسیون: NO-GO تا بسته‌شدن گیت‌های علمی و آزمون‌های golden. توسعه foundation مجاز است.

## 2. تصمیم‌های تثبیت‌شده کاربر
- قوانین اختصاصی ایران وابستگی اجباری نسخه اول نیستند؛ ادعای انطباق حقوقی نیز نباید مطرح شود.
- Arian در نبود راهنمای رسمی جاری: Ross 308 proxy صریح، `is_proxy=true`، warning دائمی، منبع/نسخه Ross حفظ شود؛ هیچ ادعای هم‌ارزی ژنتیکی.
- اطلاعات کارخانه خوراک در نسخه اول قابل ورود دستی/بعدی است و مانع زیرساخت نیست. بدون داده کارخانه، feasibility اختصاصی کارخانه تأیید نمی‌شود.
- Ration Analysis و Formulation دو قابلیت مستقل‌اند.
- Independent Validator باید هر دو خروجی را مستقل بررسی کند.

## 3. دامنه مجاز فاز foundation
1. Auth، tenant/membership/role model و RLS؛
2. source registry و immutable source versions؛
3. nutrient ontology و unit registry؛
4. strain/product registry و profile versioning؛
5. requirement policy/value tables با source, unit, basis, domain, sex, confidence, status؛
6. ingredient catalog، lot, COA, lab method, analytical result و uncertainty؛
7. farm/house/flock و append-only observations؛
8. immutable engine-run snapshots و audit trail؛
9. asynchronous job/worker shell و solver adapter interface؛
10. CI و test runner.

## 4. ممنوعیت‌های صریح
- هیچ nutrient requirement، coefficient، safety margin یا strain target حدس زده نشود.
- مقادیر NASEM minimum با breeder target یا farm target ادغام نشوند.
- هیچ واحد/energy system/digestibility basis ضمنی تبدیل نشود.
- Arian با Ross برابر معرفی نشود؛ proxy باید در UI و خروجی قابل مشاهده باشد.
- Model 1/2، Allometry ambiguous, MsChick, Ca/P inverse model, compensatory growth و farm predictor تا بسته‌شدن gate فعال نشوند.
- Solver success به‌تنهایی نتیجه معتبر نیست.
- هیچ جیره بعد از rounding بدون validation مجدد ذخیره یا export نشود.
- مقادیر missing برابر صفر فرض نشوند؛ unknown = NULL و status مشخص.

## 5. موتورهای اصلی و قرارداد رفتاری
### C08 — Ration Analyzer
ورودی: ingredient/lot snapshot، formula lines، requirement policy/profile version، sex/age/BW، energy system، nutrient basis.
خروجی: nutrient supply, target comparison, shortfall/excess, unit/basis trace, source provenance, warnings, out-of-domain flags.
نباید optimizer را اجرا کند یا جیره را خودکار تغییر دهد.

### C09 — Formulation Optimizer
هدف: least-cost LP/MILP با ingredient inclusion bounds, nutrient constraints, price snapshot, batch/mill constraints when supplied.
باید solver status, objective, dual/shadow prices where available, infeasibility diagnostics, slack, solver/version/tolerances را ثبت کند.
هیچ قید کارخانه‌ای از داده حدسی ساخته نشود؛ قیدهای عمومی باید config-driven باشند.

### C10 — Independent Validator
باید جیره نهایی را از داده snapshot و فرمول‌های مستقل بازحساب کند؛ از همان code path و همان constraint builder optimizer استفاده نکند.
موارد لازم: mass balance, bounds, nutrient minima/maxima, ratios, energy basis, digestibility, rounding, safety ceilings, proxy warnings, source scope, lot snapshot integrity.
هر fail => result status INVALID/BLOCKED، نه PASS با warning.

## 6. معماری داده
حداقل entityها:
- tenants, memberships, roles
- source_documents, source_versions, source_conflicts
- nutrient_definitions, units, energy_systems, digestibility_systems
- strain_profiles, strain_profile_versions, requirement_policies, requirement_values
- ingredient_catalog, ingredient_lots, ingredient_analyses, ingredient_prices
- farms, houses, flocks, flock_observations, flock_feed_lots
- formulas, formula_versions, formula_lines, formulation_constraints
- engine_runs, engine_run_inputs, engine_run_results, validation_results
- audit_events, jobs, solver_diagnostics

همه رکوردهای target/nutrient باید source version، page/table, unit, basis, digestibility/energy system, domain, confidence, approval status داشته باشند.
مقادیر تاریخی immutable باشند؛ اصلاح = version جدید.
Tenant isolation باید با RLS، FK و cross-tenant negative tests enforce شود.

## 7. API/worker
- API async job lifecycle: accepted → queued → running → completed/failed/blocked.
- Idempotency key، retry policy، timeout، cancellation و error schema مشخص شود.
- JWT/Bearer auth و tenant context از token/server مشتق شود؛ tenant_id از payload client اعتماد نشود.
- `is_proxy` از strain profile version server-side مشتق شود، نه از client.
- request/response schema برای analysis, formulation, validation و job status کامل باشد.
- placeholder server URL باید قبل deploy با URL واقعی جایگزین شود.

## 8. Solver
Pyomo + HiGHS گزینه پیشنهادی برای LP/MILP است؛ نسخه‌ها، tolerances، random seed/determinism و solver log pin شوند. SciPy/HiGHS در harness فقط برای fixture مصنوعی استفاده شده است. Nonlinear enzyme/interaction features در فاز بعد و با مدل مستقل بررسی شوند.

## 9. آزمون‌های لازم
- published-source golden tests (هر cell با page/image/source hash)
- unit/basis conversion tests
- source domain / population / sex rejection
- Model derivative finite-difference and initial condition residual
- LP feasible/infeasible/unbounded cases
- shadow price / sensitivity tests
- independent validator tests
- post-rounding revalidation
- ingredient lot missing/uncertainty cases
- RLS cross-tenant negative tests
- deterministic replay from immutable snapshot
- CI blocks merge on failure.

## 10. تحویل‌های فنی قبل از تولید
- reviewed SQL migrations + ERD + rollback
- RLS policies and security matrix
- complete OpenAPI schemas + auth + error model
- pinned dependencies and reproducible environment
- executable CI and test reports
- golden fixtures with primary-source provenance
- independent validator code and mutation tests
- feed mill configuration interface (manual input allowed)
- expert nutritionist/veterinarian sign-off and farm holdout validation

## 11. دامنه پیشنهادی پروفایل‌های v1 (هنوز نیازمند تأیید نهایی خطوط)
Ross 308; Cobb 500; Hubbard Efficiency Plus; Arbor Acres Plus; Arian (Ross 308 proxy). Variants such as Ross 308 FF/AP/708, Cobb 700/800, Arbor Acres Plus S and other Hubbard products must remain separate profiles where source documents differ.
