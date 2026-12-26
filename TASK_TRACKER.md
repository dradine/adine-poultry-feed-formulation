# پیگیری توسعه — 2026-12-04 / v0.10

## وضعیت شش محور اصلی

### 1) Sync، تعارض و جداسازی tenant
- [x] Backend batch sync در مسیر `POST /v1/sync/batch` با operation ID، actor/tenant معتبر، role matrix، allow-list و idempotency.
- [x] Outbox محلی، وضعیت pending/sent/conflict و resolve conflict.
- [x] Sync عملیات lot، analysis و draft؛ قیمت با Supabase authenticated client و operation ID.
- [x] کنترل tenant قبل از ارسال عملیات وابسته به lot.
- [x] least-privilege grants؛ حذف TRUNCATE/MAINTAIN و دسترسی‌های اضافی client که RLS را دور می‌زنند.
- [x] کنترل workspace cache بر اساس user_id و tenant_id.
- [x] دکمه همگام‌سازی دستی و وضعیت sync در UI.
- [ ] آزمون واقعی دو حساب/دو tenant با read/write isolation و retry پس از قطع اینترنت.

### 2) بانک مواد اولیه، lot، COA و قیمت
- [x] Ingredient catalog پایه (27 قلم).
- [x] Lotهای مستقل از catalog، قیمت با بازه اعتبار و ارز، ثبت/بارگذاری COA.
- [x] ثبت آنالیز، بازبینی مسئول مجاز، supersession و audit.
- [x] Backend فقط آنالیز approved و lot verified و قیمت معتبر را می‌پذیرد.
- [x] اصلاح query قیمت: ستون صحیح `price_source`.
- [ ] ورود COA/آنالیز واقعی از آزمایشگاه و تأیید مسئول فنی.
- [ ] تست end-to-end با lot واقعی و قیمت منقضی/معتبر.

### 3) رجیستری منابع و نسخه‌بندی علمی
- [x] 6 سند منبع، 6 نسخه، 7 سویه، 13 پروفایل نیازمندی، 1,362 مقدار و 432 مشخصه مکمل ثبت شده‌اند.
- [x] hash نسخه extract، locator، evidence class، license status و approval status نگهداری می‌شود.
- [x] رابط نمایش منبع، نسخه، شواهد، محدوده، مجوز و وضعیت تأیید.
- [x] Migration و API بازبینی owner-only برای پروفایل منبع و license review.
- [x] صف بازبینی owner-only با metadata کامل؛ مقادیر خام عددی در این endpoint افشا نمی‌شوند.
- [x] مسیر بازبینی منبع با یادداشت مستند و کنترل owner.
- [ ] بازبینی محتوایی هر سند و تطبیق مقدار/واحد/صفحه با فایل اصلی.
- [ ] تعیین license status بر اساس شرایط واقعی استفاده و ثبت تصمیم مستند.
- [ ] coverage کامل و integration مشخصات ویتامین/مینرال/پرمیکس با مدل تغذیه‌ای؛ تا آن زمان profileها partial می‌مانند.

### 4) Resolver توصیه شرکت و NASEM
- [x] اولویت با توصیه تأییدشده شرکت برای strain/sex/age/target weight/market class و basis دقیق.
- [x] fallback فقط برای nutrient فاقد مقدار شرکت و فقط در scope مجاز NASEM.
- [x] NASEM 14-1 محدود به Cobb500 early-developing و scope جدول.
- [x] NASEM 14-3 محدود به male pooled Ross/Cobb و بازه live BW مندرج در منبع.
- [x] اولویت صریح NASEM 14-1 (priority 10) نسبت به NASEM 14-3 (priority 20) فقط هنگام انطباق هم‌زمان؛ تساوی priority/هم‌پوشانی به BLOCKED_AMBIGUOUS_SOURCE می‌رسد.
- [x] اعمال عددی باندهای market weight برای Ross 308 AP، Arbor Acres Plus و Hubbard.
- [x] آزمون اولویت breeder، fallback per-nutrient، مرز وزن و digestibility preference.
- [ ] بازبینی علمی مقادیر seed و approval توسط متخصص مسئول؛ هیچ پروفایل seed خودکار approved نیست.

### 5) موتور محاسباتی، persistence و گزارش
- [x] Backend LP candidate engine، validator مستقل، rounding gate و ratio constraints.
- [x] ذخیره engine run، source manifest و snapshot immutable از ورودی/خروجی.
- [x] API اجرای candidate و صفحه گزارش‌های cloud.
- [x] engine versions با وضعیت test_passed و hash گزارش CI ثبت شدند؛ این approval تغذیه‌ای نیست.
- [x] حل‌گر HiGHS WASM در Worker برای محاسبه آفلاین Candidate؛ نسبت SID amino acid به AMEn در solver و validator پشتیبانی و با fixture سمت Backend تطبیق داده شد.
- [x] Candidate آفلاین در IndexedDB ذخیره می‌شود؛ source snapshot فقط در صورت approved و license-cleared cache می‌شود و پس از 7 روز منقضی می‌شود.
- [ ] آزمون live persistence با tenant و lot واقعی.
- [ ] feed-mill constraints، batch feasibility و approval انسانی؛ فعلاً NOT_ASSESSED.

### 6) رابط کاربری، تقویم و تجربه استفاده
- [x] PWA فارسی RTL و ساختار صفحات ساده و دسته‌بندی‌شده.
- [x] Persian date input با تبدیل شمسی و تست.
- [x] فرم پیش‌نویس جیره، نمایش تصمیم منبع و مقادیر نیازمندی.
- [x] انتخاب lotهای قابل استفاده با کنترل وضعیت، COA، قیمت و آنالیز.
- [x] Candidate آنلاین و محاسبه آفلاین candidate-only.
- [x] نمایش خروجی و هشدارهای محدودیت؛ گزارش cloud برای engine runs.
- [ ] تست واقعی موبایل، Safari/iOS، دستگاه کم‌حافظه و PWA offline reload.
- [ ] بهبود گزارش نهایی پس از ورود داده واقعی و validation فارم.

## CI / build
- [x] Backend compileall، 189 pytest، و OpenAPI export در آخرین baseline سبز.
- [x] رفع ناسازگاری dependency FastAPI/OpenTelemetry که در CI جدید آشکار شد؛ OpenTelemetry API به بازه سازگار محدود شد.
- [x] CI آخرین commit `43ab000b52134a533ee3c26967165c06c5e9b0fe` سبز است: backend 196 تست، frontend 10 تست، typecheck/build و OpenAPI export موفق.
- [x] Frontend TypeScript، Vite PWA production build و 9 Vitest.
- [x] CI نهایی فعلی موفق در runهای `47394959551` و `47394948853` روی commit `43ab000b52134a533ee3c26967165c06c5e9b0fe`.
- [x] گزارش CI و SHA-256 آن در `docs/validation/CI_2026-12-04.md` و engine_versions ثبت شد.
- [ ] آزمون‌های واقعی دو tenant، lot/COA/analysis و اجرای زنده هنوز باز است.
- [ ] integration واقعی 432 added_supplement_specs با مشخصات premix و قیدهای LP؛ تا ثبت ترکیب محصول premix و مجوز منبع، ادغام مستقیم ممنوع است.

## موانع انتشار / NO-GO
- [ ] 13 requirement profile هنوز draft و partial هستند.
- [ ] license status اسناد هنوز unknown است.
- [ ] added supplement specs هنوز به‌عنوان قید مستقل premix در LP نهایی وارد نشده‌اند.
- [ ] داده واقعی lot/COA/analysis/price وجود ندارد.
- [ ] cross-tenant واقعی با دو حساب انجام نشده است.
- [ ] هیچ جیره‌ای نباید به‌عنوان توصیه تجاری/تولیدی یا نسخه نهایی عرضه شود.


## ممیزی تکمیلی 2026-12-04
- [x] رفع ناسازگاری FastAPI/OpenTelemetry که در CI آشکار شد.
- [x] Regression test برای source review queue owner-only و عدم بازگشت مقادیر عددی.
- [x] Regression test برای اولویت NASEM 14-1/14-3 و توقف در priority tie.
- [x] CI سبز روی آخرین commit با 196 backend tests و 10 frontend tests.
- [x] تست زنده default privileges برای جدول جدید تحت owner=postgres؛ client TRUNCATE/MAINTAIN اعطا نمی‌شود.
- [ ] تغییر default ACL پلتفرمی supabase_admin از نقش پروژه ممکن نیست؛ فعلاً هیچ جدول public پروژه با آن owner ساخته نشده و migrations با postgres owner هستند.


## ثبت موتور و اسکن امنیتی نهایی — 2026-12-04
- [x] نسخه backend/frontend/engine به 0.10.1 هم‌تراز شد.
- [x] engine_versions برای ration_analysis و ration_lp نسخه 0.10.1 با status=test_passed و hash گزارش CI ثبت شد.
- [x] pip-audit: no known vulnerabilities؛ npm audit: 0 vulnerabilities.
- [x] PWA بدون Workbox build می‌شود؛ sw.js و manifest و مسیرهای app shell/HiGHS بررسی می‌شوند.
- [ ] تست اجرای واقعی HiGHS WASM در مرورگر واقعی و نصب/به‌روزرسانی PWA روی iOS/Android باقی است.


## CI پس از migration engine registry
- [x] Run `47394959551` و `47394948853` موفق روی commit `43ab000b52134a533ee3c26967165c06c5e9b0fe`: Backend 196، Frontend 10.
- [x] 18 migration محلی و remote هم‌تراز.


## باقی‌مانده‌های مهندسی پیش از production
- [ ] Commit کردن lockfile قطعی برای frontend و backend؛ فعلاً direct dependencyهای frontend pin شده‌اند و CI audit را اجرا می‌کند، اما dependency resolution ترانزیتی هنوز کاملاً reproducible نیست.
- [ ] اجرای smoke test واقعی HiGHS WASM در مرورگر و PWA offline/update روی دستگاه.
- [ ] ساخت دو حساب/tenant واقعی برای آزمون cross-tenant و اجرای end-to-end با lot/COA/price واقعی.


## بازبینی تکمیلی و تطبیق زنده — 2026-12-04
- [x] هر دو archive ورودی و ZIPهای تو‌در‌تو از شاخه intake بررسی شدند؛ manifest: 227 OK، صفر FAIL/ERROR/MISSING.
- [x] تطبیق migration history: 34 فایل محلی و 33 نسخه remote با نام و version دقیق؛ هیچ migration pending یا remote-only باقی نمانده است.
- [x] NASEM 14-3: دامنه جدول چاپی 0–4,300 g از دامنه رگرسیون SID-Lys (108–4,306 g) جدا شده؛ رگرسیون فعال نیست.
- [x] آزمون صریح عدم تعمیم NASEM 14-3 به Ross 308 AP، Arbor Acres Plus، Hubbard Efficiency Plus و Arian افزوده شد.
- [x] پیش‌نمایش منبع از آمادگی کامل جیره تفکیک شد؛ API اکنون `source_gates_passed` را گزارش می‌کند و UI صریحاً lot، آنالیز، قیمت و اعتبارسنجی موتور را پیش‌نیاز اجرای واقعی می‌داند.
- [x] Supabase live: 26/26 RLS، 32 policy، 6 trigger؛ پروژه ACTIVE_HEALTHY؛ Security checks کامل و بدون finding امنیتی.
- [x] CI قبلی کامل: Backend 223، Vitest 12، Playwright 2؛ HiGHS WASM smoke و PWA offline reload موفق.
- [ ] CI نهایی روی آخرین commit بعد از تغییرات اخیر باید سبز شود.
- [ ] allowlist پلتفرمی source reviewer خالی است؛ تعیین هویت reviewer مجاز نیازمند تأیید مالک پروژه است.
- [ ] بازبینی علمی و حقوقی 13 پروفایل، کامل‌کردن coverage و license status.
- [ ] ادغام امن 432 added_supplement_specs پس از ثبت ترکیب واقعی premix، غلظت، واحد/basis و COA.
- [ ] ساخت دو حساب/tenant آزمایشی و تست زنده isolation، idempotency، retry و conflict پس از قطع اینترنت.
- [ ] ثبت lot/COA/analysis/price واقعی و تست end-to-end موتور.
- [ ] تست Safari/iOS و Android واقعی؛ lockfileهای frontend/backend هنوز باید به‌صورت reproducible تولید و commit شوند.


## گیت‌های تکمیل‌شده در آخرین بازبینی
- [x] migrationهای GitHub و Supabase به 34/34 دقیقاً هم‌تراز شدند؛ هیچ pending یا remote-only باقی نمانده است.
- [x] capability تشخیص platform source reviewer با RPC service_role-only پیاده شد؛ UI برای owner فاقد مجوز، کنترل‌های تأیید global را مخفی و توضیح می‌دهد.
- [x] تست‌های Backend به 230 رسید؛ CI run `47419943382` سبز، Frontend 12 و Playwright 2 موفق.
- [ ] تعیین platform reviewer واقعی فقط پس از تأیید صریح هویت و مجوز؛ allowlist فعلاً خالی است.

- [x] مستندات handoff و معماری اصلاح شدند تا دامنه جدول چاپی 14-3 (0–4,300 g) با دامنه رگرسیون (108–4,306 g؛ غیرفعال) اشتباه نشود.


## وضعیت نهایی بازبینی — 2026-12-05

### تکمیل‌شده
- [x] بررسی ZIP/7zهای اصلی با CRC و SHA-256؛ 192 ورودی manifest تأیید شد.
- [x] Backend independent validator و آزمون‌های مستقل آن.
- [x] پشتیبانی قید upper-only بدون ساختن حداقل فرضی.
- [x] اعتبارسنجی ورودی Offline HiGHS و اصلاح گردکردن mass balance با رعایت bounds.
- [x] redaction مقادیر عددی source preview تا approval/license؛ پیام UI مشخص.
- [x] RLS read policy برای requirement profiles/values و added supplements به approval و license تجاری/public-domain وابسته شد؛ migration زنده و role probe موفق.
- [x] engine registry برای 0.10.2 با status=test_passed و hash گزارش ثبت شد.
- [x] lockهای dev و production، frontend lock و Dockerfile hashed runtime تکمیل شدند.
- [x] CI نهایی run 47426024296: Backend 248، Vitest 19، Playwright 2؛ pip-audit و npm audit پاک؛ Docker smoke، HiGHS WASM و PWA offline موفق.
- [x] migrationهای GitHub/Supabase: 36/36 دقیقاً هم‌تراز.

### گیت‌های باز و مسدودکننده انتشار
- [ ] احراز هویت و افزودن platform reviewer واقعی با تأیید مالک؛ allowlist فعلاً خالی.
- [ ] بازبینی علمی/حقوقی و license status برای 6 source docs و 13 requirement profiles.
- [ ] تعیین semantics و تأیید 432 added-supplement specs؛ ثبت ترکیب واقعی premix و COA؛ عدم استفاده به‌عنوان total requirement.
- [ ] ثبت lot/COA/analysis/price واقعی برای مواد اولیه.
- [ ] دو حساب و tenant واقعی برای آزمون cross-tenant RLS، idempotency، retry و conflict.
- [ ] آزمون offline sync واقعی پس از قطع/وصل شبکه و پذیرش روی دستگاه.
- [ ] آزمون Safari/iOS و Android واقعی.
- [ ] feed-mill constraints، feasibility، pellet/mixer validation و validation زیستی مستقل.
- [ ] طراحی و پیاده‌سازی خانواده‌های layer/breeder/turkey/quail با داده و موتور مستقل.
- [ ] استقرار production، load test، observability و پذیرش نهایی مالک.

**وضعیت انتشار: NO-GO / Candidate-only.** سبز بودن CI به معنی تأیید علمی جیره یا آمادگی تولید نیست.


## Follow-up branch integration CI — 2026-12-05
- After the engine registry migration, report-hash test and documentation commit, branch head `c2eb067a97f6c0f7920d0dd06170cb32c84b7556` passed GitHub Actions run `47426688781`.
- This integration run includes the registry/report SHA-256 assertion: Backend **249 passed**, Frontend **19 passed**, Playwright **2 passed**; archive integrity 192 entries, pip-audit, npm audit, Docker build and hardened container health smoke all passed.
- The engine registry evidence remains anchored to engine source commit `1402b2316772ae3bd4147d16ada014417dc96125` and report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`; the later commit adds registry/report integration and documentation, not engine logic.


## Full audit follow-up — 2026-12-05

### Implemented; CI pending
- [x] Correct both stale UI version labels from 0.10.0 to 0.10.2.
- [x] Enforce declared ingredient min/max bounds in analysis calculations.
- [x] Add regression tests for below-minimum and above-maximum analysis inclusions.
- [x] Add CI comparison between the checked-in v0.9 SHA manifest and the manifest extracted from the original archive.

### Critical open work before any release
- [ ] Design and implement source-backed, approval/license-gated ingredient-use policies (species, production class, strain, sex, age, inclusion bounds, evidence and source provenance); enforce server-side and block absent/ambiguous policy.
- [ ] Add ingredient-use policy provenance to engine input snapshots and source manifests.
- [ ] Complete scientific/technical review of all 13 requirement profiles and 432 added-supplement rows; resolve source licenses and coverage. Do not activate draft data.
- [ ] Expand ingredient catalog beyond 27 entries and validate premix nutrient composition, inclusion rates, amino acid/mineral/vitamin matrices, anti-nutritional factors and local supplier variation.
- [ ] Build and verify a source-to-archive crosswalk for every file in both historical ZIP/7z packages. Current CI verifies archive CRC/SHA manifests and the v0.9 manifest copy, but does not prove semantic equivalence to current code.
- [ ] Benchmark LP behavior against WUFFDA/UffdAu on identical ingredient matrix, nutrient bounds, prices and known optimum cases; document model scope differences and nonlinear limitations.
- [ ] Add real two-account/two-tenant RLS integration tests, offline retry/conflict/network interruption acceptance, iOS Safari/Android device testing, feed-mill feasibility and biological validation.
- [ ] Wait for current GitHub Actions run to complete; only mark the code hardening and archive-manifest check verified after green CI.

### External scientific references for the benchmark
- NASEM 2026: https://doi.org/10.17226/25395
- Ross 308 nutrition specifications 2022: https://eu.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf
- Cobb500 2022 supplement: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf
- Hubbard Efficiency Plus guide: https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf
- WUFFDA (University of Georgia): https://fieldreport.caes.uga.edu/publications/RB438-EN/wuffda-english/
- UffdAu paper: https://doi.org/10.1016/j.psj.2024.103636
- UffdAu workbook: https://www.poultryhub.org/research/resources-for-researchers/uffdau

- [ ] Preserve the NASEM 2026 Table 14-1 male/female body-weight-by-age series in a separate reference-data structure; it is present in the checked-in CSV but absent from current `requirement_values` (which stores four other series per sex/day). Keep it reference-only, not an LP nutrient or hard weight filter.


## Reproducibility/data audit follow-up — 2026-12-05

- [x] Correct NASEM 14-3 first BW band to 0–600 g in both source JSON and SQL seed; profile table scope 0–4,300 g; preserve 108–4,306 g regression domain as research-only metadata.
- [x] Refresh NASEM14_3 normalized-extract hash; live NASEM seed dry-run returns zero new rows.
- [x] Add source-value tests for all 56 NASEM14_1 days (both sexes, four normalized series) and all 55 NASEM14_3 rows (165 normalized values).
- [x] Add reproducible breeder seed and configure seed order; align local Postgres 17 with live.
- [x] Make breeder seed idempotent by reconstructing profile/table scope and enforcing unique source-row identity; live dry-run returns zero inserted rows.
- [x] Apply and reconcile migrations; 39/39 GitHub/Supabase versions match.
- [ ] Store NASEM14_1 body-weight-by-age values as a separate reference series; do not make them LP constraints.
- [ ] Implement source-backed, approved, license-cleared ingredient-use limits and server-side enforcement; current client bounds 0..1 are not safety limits.
- [ ] Resolve all source licenses, scientific approvals, complete premix matrix, real lots/COAs/lab/prices, tenant and device/offline acceptance, feed-mill and biological validation.
- [ ] Complete semantic crosswalk of every historical ZIP/7z file to current modules.

Latest full CI: [47432724820](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47432724820) — backend 258, frontend 19, Playwright 2; 192 archive entries verified. PR #2 remains Draft/NO-GO.

- [x] Classify price idempotency mismatches and mismatched content-addressed COA objects as outbox conflicts rather than endless pending retries; add unit tests for conflict vs retryable classification.
- [ ] Complete full offline sync acceptance on actual devices: network interruption/reconnect, duplicate replay, server version conflict, conflict resolution, COA upload retries and tenant boundaries.

Latest CI: [47433489232](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47433489232) — backend 258, Vitest 21, Playwright 2; 192 archive entries verified.


## Ingredient inclusion policy safety guard — 2026-12-05
- [x] Add frontend parser requiring exactly one approved, license-cleared, scope-matched ingredient-use policy with source/version/evidence provenance and finite min/max bounds.
- [x] Block online and offline Candidate unless the preview explicitly asserts server enforcement and provides a valid policy for every selected ingredient.
- [x] Replace hard-coded 0..1 candidate bounds with the approved policy bounds in the UI request construction.
- [x] Add unit tests for accepted and rejected policy states, duplicate policies and missing per-ingredient coverage.
- [ ] Implement the authoritative versioned policy table and server-side resolver/enforcement in Backend + Supabase. Ignore/reject client-supplied bounds; resolve policy against tenant, species, production class, strain/variant, sex, age and ingredient. Missing/ambiguous policy must block.
- [ ] Add policy IDs/version/hash/scope/source provenance to immutable engine snapshots and source manifests.
- [ ] Add backend regression tests proving direct API calls cannot bypass the policy gate; do not rely on the frontend flag.
- [ ] Re-run CI and verify all workflows after this patch.
- [ ] Only enable server_enforced_inclusion_policy=true after the server-side enforcement is implemented and independently tested.

**Important:** this patch intentionally fails closed in the UI. It does not claim the backend gate exists. Production remains NO-GO.


## Authoritative inclusion-policy gate — implementation update 2026-12-05
- [x] Create versioned global ingredient-use policy table with source-version FK, scope, SHA-256 scope fingerprint, min/max fractions, evidence locator and supersession reference.
- [x] Enable RLS; deny anon/authenticated; grant service_role SELECT only; add FK indexes and verify live grants.
- [x] Implement backend fetch restricted to approved policy + approved source version + commercial_permitted/public_domain license.
- [x] Implement exact scope matching for chicken/broiler, strain, sex, age and optional market class/target market weight; reject missing/ambiguous/invalid policy.
- [x] Override client inclusion bounds with server-resolved bounds before LP and include policy manifest in immutable request snapshot.
- [x] Expose scope-matched policy preview and server-enforcement capability flag.
- [x] Frontend online/offline candidate gate now requires policy coverage and stores policy provenance with offline results.
- [x] Add backend and frontend regression tests for policy validity and fail-closed behavior.
- [ ] Obtain scientifically reviewed, license-cleared policies for each ingredient and exact poultry scope; do not infer generic safe maxima.
- [ ] Implement controlled platform-reviewer approval/rejection workflow for ingredient-use policies; current platform reviewer allowlist remains empty.
- [ ] Run fresh full GitHub CI on latest branch head; last run 47436668671 failed five preview tests because the new registry call was not mocked. The tests have been updated, but fresh CI is pending.
- [ ] Add two-tenant integration acceptance and test direct API bypass attempts against live service.

Registry currently contains zero approved policy rows; candidate generation correctly remains blocked.


## Reviewer workflow implementation — 2026-12-05
- [x] Add draft policy authoring RPC/API with server-generated scope fingerprint and rationale.
- [x] Add reviewer-only review queue and approve/block API; require verified platform reviewer plus active workspace-owner membership in API and database.
- [x] Add immutable review log and audit events; record creator, reviewer, approval timestamp and rationale.
- [x] Require exact ingredient + identical scope fingerprint when superseding an approved policy; supersession and approval occur atomically.
- [x] Add schema validation and workflow documentation.
- [ ] Bootstrap a real, verified platform reviewer only after identity and owner membership are confirmed; current allowlist is empty.
- [ ] Fresh full CI for authoring/reviewer workflow and final migrations.
- [ ] Populate policy registry only after source license clearance and poultry-specialist evidence review.


## Final verification correction — 2026-12-05
- Live database now has 46 migrations, 28/28 public tables RLS-enabled, 38 unused-index INFO notices, and no Security/Health Advisor findings.
- Policy and review tables are read-only to service_role via SELECT grants; RPC execute is service_role-only. anon/authenticated have no table grants or RPC execute.
- Reviewer allowlist, policy registry and review log all remain empty. Reviewer bootstrap and evidence-backed policy population remain external release gates.
- Fresh CI is required after the latest authoring/reviewer endpoint and test changes; CI 1052 predates these changes.


## Policy workflow final hardening — 2026-12-05
- [x] Constrain policy table to chicken/broiler and validate nonempty scope arrays, integer age intervals and market-weight bounds in PostgreSQL.
- [x] Add trigger enforcing same-ingredient, identical-scope supersession.
- [x] Paginate approved-policy and review-queue reads to avoid PostgREST 1000-row truncation.
- [x] Add regression coverage for invalid market-weight scope and reviewer-only API routes.
- [ ] Fresh full CI for latest branch head after the scope-constraint migration and review API changes.


## Audit metadata integrity — 2026-12-05
- [x] Require policy creator identity and creation rationale; enforce consistent reviewed/approved actor/timestamp/status combinations in PostgreSQL.
- [x] Add latest migration `20261204223256`; remote history now 48 versions.
- [ ] Wait for CI 1094 production image build and hardened container smoke test; then verify the final documentation-only commit.


## Canonical strain ID enforcement — 2026-12-05
- [x] Add database trigger to reject policy scopes containing strain_profile_ids absent from `public.strain_profiles`.
- [x] Verify canonical strain IDs directly against Supabase.
- [ ] Run fresh full CI including migration `20261204223551`.


## CI acceptance — 2026-12-05
- [x] Latest CI run 1102 passed all 3 jobs on the 49-migration code head; Backend 284 passed, frontend build passed, archive integrity passed, production Docker health smoke passed.
- [ ] Scientific/legal source clearance, policy population, verified reviewer bootstrap, real lot/COA/price data, device/offline acceptance and production deployment remain open.


## Latest CI and handoff — 2026-12-05
- [x] CI 1107 passed all three jobs on the final head; Backend 285 passed, frontend build and archive integrity passed, production Docker health smoke passed.
- [x] Close temporary QA PR #3; keep implementation PR #2 open as Draft.
- [ ] Scientific/legal source clearance, policy population, verified reviewer bootstrap, real lot/COA/price data, device/offline acceptance and production deployment remain open.


## Independent audit and branch reconciliation — 2026-12-05

### Completed in this pass
- [x] Re-identified the dedicated feed Supabase project; no vaccine/health project was used.
- [x] Re-queried live database counts, RLS coverage, policy counts, source-version approval states and advisor findings.
- [x] Copied the NASEM 2026 working PDF, v1.1 research-engine archive and R&D continuity archive from `main` into the active feature branch without changing their binary contents.
- [x] Corrected CI so the v1.1 archive is tested from the exact PR revision rather than checked out from `main`.
- [x] Added CI checks for the 701-page NASEM PDF and the direct continuity archive.

### Blocking work — do not bypass
- [ ] Reconcile 24 migration timestamp/version mismatches between the 74 local files and 74 remote migration records; compare exact SQL content and history before renaming or pushing anything.
- [ ] Repair the v1.1 engine lockfile hash for SciPy 1.17.0 and independently run its locked runtime test suite.
- [ ] Repair the malformed Evonik CSV (50 rows currently parse to 17 fields against a 16-field header) and strengthen archive CSV schema validation.
- [ ] Build a typed, provenance-preserving v1.1-to-database adapter for nutrient IDs, units, energy/digestibility systems, basis, ingredient aliases and evidence states.
- [ ] Keep `as_reported`, unknown, research-only, draft, ambiguous and non-lot reference observations out of operational solver inputs.
- [ ] Complete source/profile scientific review and populate ingredient-use policies only from evidence-backed scope; current policy and review tables are empty.
- [ ] Verify missing active ingredient composition (premix, synthetic amino acids, vegetable oil and other uncovered items) from product specifications or lot COAs; do not insert generic assumed values.
- [ ] Restore/test tenant membership with two independent users, then exercise RLS, API bypass, sync idempotency, conflicts and offline recovery.
- [ ] Test iOS/Safari and Android devices, feed-mill constraints, biological performance and load/monitoring before release.

### Current gate
- [ ] PR #2 remains Draft. Research/candidate-only. No commercial or production feed instruction is authorized.


### Final verification tasks after audit fixes
- [x] Correct the PWA service-worker cache key to retain the stable HiGHS WASM URL and add an offline fetch assertion.
- [x] Repair the CI workflow's malformed PDF page-count check and make the active feature branch eligible for push CI.
- [ ] Obtain a fresh full CI result on the corrected workflow head; confirm the PDF page-count check, v1.1 ZIP integrity/validator, backend, frontend and offline Playwright test all pass.
- [ ] If CI reports any further issue, fix it and rerun before considering the implementation branch stable.


### Exact asset-path and workflow execution
- [x] Confirmed canonical NASEM PDF, engine ZIP and continuity 7z paths exist on the active feature branch; removed temporary misspelled archive paths.
- [ ] Investigate why GitHub Actions records instant failed push runs with zero jobs on the corrected head; obtain a real workflow execution before marking the CI gate passed.


## Implementation continuation — 2026-12-05 (live reconciliation and CI repair)

- [x] Rebuilt `.github/workflows/ci.yml` to remove duplicate `backend` and `frontend` job mappings; retained separate archive-integrity, backend and frontend jobs with explicit dependencies.
- [x] Added a regression test that rejects duplicate YAML mapping keys and verifies the required CI jobs and branch triggers.
- [x] Reconciled all 74 local migration filenames against the 74 live Supabase migration records. Version and migration-name matching are now 74/74; three historical NASEM migration versions with identical SQL blobs were preserved as separate applied history entries.
- [x] Rechecked live project state: 36/36 public tables have RLS; security and health advisors have no findings; 50 unused-index INFO notices remain non-blocking.
- [ ] Wait for full CI on the corrected branch head, including archive integrity, backend, frontend and offline browser checks.
- [ ] Repair and independently test the v1.1 archive's locked dependencies and malformed CSV before integration.
- [ ] Implement and test the versioned engine adapter; keep draft/reference values and non-lot priors out of operational optimization.
- [ ] Complete scientific source/profile review, real supplier/COA/price inputs, reviewer bootstrap, two-user tenant isolation, and device/feed-mill acceptance.
- [ ] Keep PR #2 Draft and production NO-GO until all release gates are independently verified.


## 2026-12-05 — اجرای واقعی کد و اتصال موتور مرجع

### تکمیل‌شده و آزمون‌شده
- [x] موتور تحقیقاتی v1.1 از ZIP استخراج و با محیط hash-locked مستقل اجرا شد؛ 279 آزمون موفق.
- [x] خطای 24 ردیف CSV توضیحات Evonik در نسخه اصلاح‌شده برطرف شد؛ مقادیر عددی دست‌نخورده ماندند.
- [x] بسته اصلاح‌شده در `backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip` ثبت شد؛ ZIP اصلی کاربر بدون تغییر باقی ماند.
- [x] Docker backend بسته v1.1 را با SHA-256 بررسی و موتور NASEM را در build بارگذاری می‌کند.
- [x] APIهای preview برای NASEM Table 14-1/14-2/14-3/14-5 اضافه شدند؛ فقط owner/nutritionist، فقط preview، بدون اتصال به optimizer.
- [x] رابط صفحه منابع، پیش‌نمایش Table 14-1 را برای Cobb 500 early-developing نشان می‌دهد و آن را از مسیر حل‌گر جدا نگه می‌دارد.
- [x] همه APIهای احراز هویت‌شده فرانت‌اند هدر `X-Tenant-ID` را با helper مشترک و fail-closed ارسال می‌کنند.
- [x] PWA برای فایل 3,985,864 بایتی HiGHS از IndexedDB استفاده می‌کند؛ آزمون قطع شبکه و reload موفق است.
- [x] قید قیمت مثبت در DB و backend/frontend/engine اعمال شد؛ قیمت صفر یا منفی قابل استفاده نیست.
- [x] تطبیق migrationها: 75 فایل محلی و 75 نسخه remote، تطبیق دقیق 75/75؛ RLS برای 36/36 جدول public فعال است.
- [x] CI روی push و PR موفق: Backend 305، Frontend 36، Playwright 2، موتور v1.1 تعداد 279 تست؛ Docker/Compose/OpenAPI/smoke نیز موفق.

### باقی‌مانده‌های مسدودکننده انتشار
- [ ] تکمیل علمی 133 پروفایل مواد اولیه؛ اکنون 91 partial، 40 missing، 2 ambiguous و صفر complete.
- [ ] تأیید محتوایی و مجوز استفاده از 52 نسخه منبع؛ همه draft هستند.
- [ ] ورود lot، قیمت، COA و نتایج آزمایشگاهی واقعی؛ جداول اجرایی هنوز خالی‌اند.
- [ ] تکمیل adapter کامل بانک داده به موتور v1.1 و اتصال کنترل‌شده به optimizer؛ فعلاً preview جدا از solver است.
- [ ] تست واقعی دو tenant/دو حساب، Safari/iOS، مزرعه واقعی، محدودیت‌های کارخانه خوراک و بازبینی مستقل متخصص تغذیه.
- [ ] تأیید مقررات ایران و امضای انسانی قبل از هر توصیه تولیدی.

**وضعیت فعلی: Research / Candidate-only — NO-GO برای تولید.** PR #2 همچنان Draft بماند.


## 2026-12-05 22:25 UTC — اصلاح policy و بازبینی workflow

### انجام‌شده
- [x] حذف شرط اشتباه license از گیت فرانت‌اند برای سیاست مصرف مواد اولیه؛ license همچنان به‌عنوان provenance نگهداری می‌شود.
- [x] افزودن regression test برای وضعیت‌های unknown، research_only، non_commercial، commercial_permitted و public_domain.
- [x] اجرای مستقل بسته کامل v1.1 در CI با hash-lock و pip --require-hashes: 279 passed.
- [x] بازیابی کامل درخت مخزن پس از overwrite ناشی از bootstrap قدیمی؛ تمام backend، frontend، migrations و docs حفظ شده‌اند.
- [x] حذف workflow قدیمی bootstrap که می‌توانست شاخه فعال را از snapshot قدیمی v0.9 بازنویسی کند.

### باقی‌مانده
- [ ] تکمیل adapter v1.1 با crosswalk صریح nutrient ID، unit، basis، digestibility/energy system و provenance؛ بدون حدس یا تبدیل ضمنی.
- [ ] افزودن golden tests برای same-lot COA، approval actor/time، source locator، duplicate analytes، mixed lot/date/lab، price validity و unsupported analyte.
- [ ] اتصال v1.1 به مسیر research/candidate جداگانه؛ مسیر production تا داده واقعی و تأیید علمی بسته بماند.
- [ ] تکمیل profileهای مواد اولیه و نیازها، ورود COA/قیمت/آزمایش واقعی و بازبینی متخصص.
- [ ] اجرای CI کامل روی head فعلی، tenant-isolation دو حساب، iOS Safari/offline، backtest فارم و آزمون کارخانه خوراک.


## 2026-12-05 22:45 UTC — v1.1 matrix preview end-to-end

### Done
- [x] Strict database-to-v1.1 assay crosswalk aligned to the live nutrient ontology.
- [x] Explicit normalization for supported as-fed percentage and energy units; unsupported units/bases are blocked.
- [x] Preserve analysis_id, source_version_id and row SHA-256 in the provenance sidecar.
- [x] Run the actual v1.1 LotMatrixBuilder as a non-production preview.
- [x] Add tenant-scoped read-only API for lot matrix preview; owner/nutritionist only.
- [x] Add Persian ingredient-workspace UI for profile selection, per-lot preview, normalized nutrient table, missing/excluded analytes and non-production warning.
- [x] Full CI passed: backend 335, frontend 42, Playwright 2, v1.1 engine 279; Docker/smoke/OpenAPI/Compose/PWA/audits all passed.

### Still open / release blockers
- [ ] Add actual tenant lot data, reviewed COA documents, active laboratory analyses and positive current prices. Current live counts are all zero.
- [ ] Complete and independently approve 133 ingredient reference profiles and 13 requirement profiles; currently 0 ingredient profiles complete and all requirement profiles draft.
- [ ] Complete strain-specific requirement/optimizer adapter. v1.1 matrix preview is not connected to the active solver and policy evaluation is intentionally NOT_PERFORMED.
- [ ] Validate same-lot assay data against actual supplier COAs and laboratory records.
- [ ] Two-tenant isolation, iOS Safari/offline sync/conflict tests, feed-mill constraints, Iranian regulations and farm backtesting.
- [ ] Independent poultry nutritionist sign-off and human approval.


## 2026-12-06 — source rights and composition-data availability

- [x] Register official NANP Feed Composition Database in source_documents with license_status=non_commercial; do not import NANP data.
- [x] Verify source_documents allows non_commercial and record the official terms URL.
- [x] Confirm NASEM 2026 Table 20-2 is an ingredient list, not the full numeric composition database.
- [ ] Obtain explicit commercial permission or a suitable license for NANP data before importing its values.
- [ ] Obtain and hash-verify the 2026 curated dataset package (DOI 10.57760/sciencedb.46393) before considering ingestion; its article describes CC BY 4.0, but the actual package has not been inspected.
- [ ] Keep NASEM source versions draft until working-copy and redistribution rights are resolved.
- [ ] Build source-attributed ingredient profiles from verified sources only; no inferred or fabricated nutrient values.


## 2026-12-06 — optimizer integration architecture

- [x] Review v1.1 solver RatioConstraint contract against backend NutrientRequirement energy-ratio contract.
- [x] Confirm backend ratio solver and independent validator tests cover weighted nutrient/weighted energy (g/1000kcal_ME).
- [x] Record decision: retain backend v0.10.2 optimizer for candidate solving; use v1.1 LotMatrixBuilder for strict matrix preview/validation.
- [ ] Add an explicit EnergyRatioConstraint to v1.1 and golden tests before replacing the active backend optimizer.
- [ ] Integrate v1.1 matrix validation into the approved formulation path without blocking valid systems that v1.1 currently cannot represent (e.g. ME_UNSPECIFIED vs ME_WPSA).


## 2026-12-06 — shared assay cohort validation

- [x] Use the v1.1 cohort validator in the active solver's fetch_approved_lot_inputs path, not only in the preview API.
- [x] Require verified non-deleted lot, approved/accepted COA, tenant/lot identity, active approved non-superseded rows, reviewer/time, method, sample date and lab.
- [x] Block mixed sample dates and mixed labs across all rows, including analytes outside the v1.1 crosswalk.
- [x] Select superseded_at explicitly and revalidate it in application code.
- [x] CI head 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7: backend 337, frontend 42, Playwright 2; production Docker image/smoke, OpenAPI, Compose, PWA/offline and audits passed.


## 2026-12-06 — user decision: manual lot analyses and prices

- [x] Record user decision: ingredient lot analyses/compositions and prices are variable operational inputs and must be entered/maintained manually by the user in the application.
- [ ] Implement complete Persian manual-entry workflows for supplier, ingredient, lot, sample/analysis metadata, nutrient values with explicit units/basis/method, COA attachment/reference, price per kg, effective date and validity.
- [ ] Support multiple lots per ingredient, editing with audit history, superseding prior values without destructive overwrite, and immutable formulation snapshots tied to exact lot/analysis/price versions.
- [ ] Validate required fields, positive prices, supported nutrient/unit/basis combinations, same-lot/date/lab cohort rules and approval state before solver use; do not fabricate missing composition values.
- [ ] Keep reference ingredient profiles distinct from user-entered lot-specific assay data; manual lot data must not silently overwrite NASEM/reference values.
- [x] Record user direction that no separate commercial-license approval workflow should block manual data entry for the user's Iran-based workflow. Preserve source/provenance metadata for traceability; do not treat this direction as blanket legal clearance for redistribution of third-party datasets.
- [ ] Reassess external-source ingestion only if the user later requests importing a third-party dataset; manual entry is the default and does not depend on such imports.


## ممیزی عمیق کد، قرارداد علمی و پایگاه داده — 2026-12-06

### اصلاحات ثبت‌شده در branch
- [x] اعتبارسنجی محلی lot و assay پیش از ورود به outbox: شناسه‌های الزامی، قیمت مثبت، کسر ماده خشک معتبر، مقدار/عدم‌قطعیت متناهی و غیرمنفی، و تاریخ ISO واقعی.
- [x] تفکیک شناسه‌های canonical آنالیز کل (مانند `AA_LYS_TOTAL`) از شناسه‌های legacy موتور فعال برای amino acid با سیستم SID/digestible؛ انتخاب nutrient اکنون سیستم digestibility و energy سازگار را پیش‌فرض می‌گذارد و واحد مناسب هر nutrient (kcal/kg برای انرژی، mg/kg برای عناصر کم‌مقدار، % برای بقیه) را پیش‌فرض می‌کند.
- [x] جلوگیری از تبدیل خاموش total amino acid به SID. شناسه‌های total-AA در preview موتور v1.1 تا زمان اثبات قرارداد runtime به‌صورت صریح excluded می‌مانند.
- [x] تطبیق crosswalk با خروجی واقعی `LotMatrixBuilder`: شناسه‌های runtime برای کلسیم، فسفر قابل‌استفاده، سدیم و کلر به‌ترتیب `TOTAL_CA`, `AVAILABLE_P`, `NA`, `CL` هستند؛ نام‌های ظاهری/مستندات به‌تنهایی برای تعیین کلید runtime کافی نیستند.
- [x] آزمون واقعی LotMatrixBuilder نشان داد برخی analyteها با وجود پذیرش adapter در ماتریس نهایی نادیده گرفته می‌شوند؛ EE، CF، NDF، فسفر کل، Mg و amino acid total از crosswalk فعال حذف و به‌صورت صریح excluded شدند. K و linoleic acid فقط پس از باقی‌ماندن در خروجی builder نگه داشته شدند.
- [x] اصلاح race condition تأیید هم‌زمان assay cohort: تابع review ابتدا ردیف lot را `FOR UPDATE` قفل می‌کند تا دو تأیید هم‌زمان در حالت cohort خالی نتوانند دو cohort فعال ناسازگار بسازند؛ رد کردن رکورد ناقص همچنان مجاز است.
- [x] مهاجرت جدید: `20261206130000_serialize_assay_cohort_review.sql`. این migration در branch ثبت شده، اما به دلیل نبود اتصال فعال Supabase هنوز روی پروژه زنده اعمال نشده است.

### نتیجه آزمون آخرین revision
- [x] CI کامل موفق: run [47592401165](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47592401165)، commit `c338e45df376115b1b1283dfc0b157aaafa064d7`.
- [x] Backend: 356 تست؛ frontend: 58 تست Vitest؛ Playwright: 2 تست.
- [x] Archive/scientific asset integrity، compile، dependency audit، OpenAPI، Compose، Docker production image، container smoke، PWA build و HiGHS WASM smoke همگی موفق.
- [x] pip-audit: no known vulnerabilities.

### دستور قطعی علمی/داده‌ای کاربر
- مقادیر NASEM 2026 که قبلاً استخراج و علمی اعتبارسنجی شده‌اند باید بدون تغییر حفظ شوند؛ استخراج یا اعتبارسنجی علمی مجدد آن مقادیر انجام نشود. فقط مصرف فنی آن‌ها در کد، شناسه nutrient، واحد، basis، scope و مسیر resolver بررسی شود.
- وضعیت draft در metadata دیتابیس به‌تنهایی مجوز تغییر عدد علمی یا درخواست re-review از کاربر نیست؛ علت وضعیت و workflow metadata جداگانه بررسی شود.
- ورود دستی آنالیز، COA و قیمت lot-specific توسط کاربر نباید به‌دلیل license metadata منبع مرجع مسدود شود. داده دستی محموله از reference values جدا بماند و هرگز به‌صورت خودکار منبع مرجع را overwrite نکند.
- مقادیر فرضی فقط در fixtureهای تست و با برچسب synthetic مجازند؛ وارد دیتابیس عملیاتی نشوند.

### شکاف‌های واقعی باقی‌مانده؛ هنوز تکمیل نهایی نیست
- [x] مسیر pull/snapshot سرور به IndexedDB اضافه شد: محموله‌ها، قیمت‌ها، تاریخچه assay (شامل superseded) و ration drafts با tenant فیلترشده دریافت می‌شوند؛ endpoint دارای Cache-Control no-store است. merge در یک Dexie transaction همراه outbox انجام می‌شود و pending/conflict، نسخه محلی جدیدتر و lotهای دارای assay pending را حفظ می‌کند. قیمت‌های active مبهم یا currency ناشناخته fail-closed می‌شوند.
- [ ] پذیرش واقعی pull روی دو دستگاه و دو tenant و آزمون شبکه ناپایدار هنوز لازم است؛ sync فعلی در startup، manual sync و پس از push اجرا می‌شود، نه به‌صورت real-time.
- [x] snapshot همه assayها، از جمله rejected و superseded، را hydrate می‌کند و UI موجود آن‌ها را در فهرست رکوردهای آنالیز نمایش می‌دهد؛ آزمون real-device برای نمایش تاریخچه باقی است.
- [ ] چند candidate مستقل با objectiveهای واقعاً متفاوت و مقایسه هزینه/حاشیه مواد مغذی/ریسک هنوز قابلیت نهایی‌شده نیست؛ کپی‌کردن یک جواب با نام متفاوت قابل قبول نیست.
- [x] طرح فنی چندسناریویی پس از ممیزی ثبت شد: `docs/architecture/MULTI_CANDIDATE_OPTIMIZATION_DESIGN.md`؛ پیاده‌سازی تا رفع policy/source gates و تعریف objectiveهای قابل ردیابی عمداً باز مانده است.
- [ ] مهاجرت `20261206130000` باید پس از اتصال مجاز Supabase روی پروژه زنده اعمال و migration history دوباره تطبیق داده شود.
- [x] دانلود COA خصوصی از Storage در UI اضافه شد؛ مسیر object باید با tenant و lot فعال تطبیق داشته باشد، نام فایل اصلی از مسیر content-addressed بازیابی می‌شود و تست Storage/RLS + تست واحد اضافه شد.
- [ ] آزمون واقعی دو tenant، دستگاه واقعی iOS/Safari، بازکردن COA در دستگاه دوم، COA/assay/price واقعی و اعتبارسنجی فارم باقی است.
- [ ] PR #2 همچنان Draft است؛ production NO-GO تا بسته‌شدن release gates.



### گیت‌های علمی/سیاست مصرف که عمداً باز مانده‌اند
- [ ] موتور فعال پیش از LP برای هر ماده به یک `ingredient_use_policy` تأییدشده با scope دقیق strain/sex/age/market و حداقل/حداکثر مصرف نیاز دارد. جدول policy در آخرین ممیزی خالی بود؛ allowlist بازبین پلتفرم نیز خالی گزارش شده و UI ساخت/بازبینی policy در frontend هنوز وجود ندارد. بنابراین endpoint جیره‌سازی به‌درستی fail-closed می‌ماند.
- [ ] 13 requirement profile و source versionهای ثبت‌شده در آخرین ممیزی همگی draft بودند. مقادیر NASEM 2026 را دوباره استخراج یا اعتبارسنجی نکن؛ مسئله باقی‌مانده وضعیت workflow/مجوز بازبینی در metadata است. تا تأیید منبع/پروفایل توسط مسیر مجاز، solver نباید از آن‌ها به‌عنوان نیاز قطعی استفاده کند.
- [ ] فرم مدیریت policy باید با فیلدهای منبع دقیق، scope، inclusion bounds، دلیل علمی، supersession و audit trail ساخته شود؛ هیچ بازه مصرف 0–1 یا حد عمومی نباید به‌صورت پیش‌فرض به‌عنوان حد ایمن ثبت شود.



## وضعیت پس از ممیزی رایگان 2026-12-10

### انجام‌شده
- [x] اجرای چهار migration سخت‌سازی lot price، assay cohort، serialization و finite numeric روی پروژه Free موجود.
- [x] تطبیق 79 migration remote با نسخه/نام canonical در مخزن.
- [x] تأیید 4 constraint عددی به‌صورت VALIDATED و smoke test رد قیمت صفر و Infinity.
- [x] RLS روی 36/36 جدول public؛ Security/Health Advisor بدون finding.
- [x] Root CI و workflow اختصاصی v1.6.3 روی commit a280f7e38759205228369132a96fb850e6daba71 موفق.

### مسدودکننده‌های قطعی انتشار
- [ ] اتصال واقعی UI به endpoint v1.6.3 و آزمون parity درخواست/پاسخ؛ UI هنوز مسیر قبلی/HiGHS محلی را دارد.
- [ ] ایجاد tenant و membership واقعی و ثبت داده واقعی lot/COA/assay/price؛ تعداد همه این موارد فعلاً صفر است.
- [ ] ثبت و تأیید علمی/حقوقی source_version و requirement_profile؛ مورد approved فعلاً صفر است.
- [ ] ثبت inclusion policyهای دقیق و تأییدشده؛ تعداد policyهای عملیاتی صفر است.
- [ ] آزمون واقعی دو tenant، دسترسی Storage/COA، هم‌زمانی و offline sync روی دو دستگاه.
- [ ] تکمیل Pre-Starter، Compensatory Growth، Manual Workbench، Multi-Scenario، Robust/Multi-Blend، economics و feed-mill integration و golden tests مستقل.
- [ ] اعتبارسنجی مستقل علمی، کارخانه خوراک، backtest فارم و پذیرش متخصص تغذیه طیور.

Release status: NO-GO / Candidate-only.


## اصلاح امنیت قیمت و اتصال preview — 2026-12-10

- [x] رفع bypass ثبت قیمت: revoke INSERT مستقیم از anon/authenticated و حذف policy مستقیم جدول ingredient_lot_prices.
- [x] تأیید زنده مجوزها: authenticated فقط SELECT؛ INSERT/UPDATE ندارد؛ anon INSERT ندارد؛ policy مستقیم INSERT صفر.
- [x] تست قراردادی Backend برای مسیر API → service-role RPC و تست UI برای انتخاب endpoint legacy/v1.6.3.
- [x] افزودن دکمه Preview موتور v1.6.3 در UI؛ مسیر legacy پیش‌فرض باقی مانده است.
- [x] تاریخچه migration زنده: 80 نسخه.
- [ ] CI روی head `96ec8fc9723edf0dc8092665a85d1b41a01f2c30` باید SUCCESS شود.
- [ ] end-to-end با tenant و داده واقعی، parity کامل و field validation.

Release status: NO-GO / Candidate-only.


## Final automated verification — 2026-12-10

- Root CI run 1691 on code commit `3ee760bea9b25b1c9dfcc583e2da32ca488db385`: SUCCESS. Backend 815 passed; frontend/Vitest 60 passed; Playwright 2 passed; archive/scientific asset integrity, production Docker build, hardened-container smoke, PWA verification and HiGHS WASM smoke all passed.
- Isolated v1.6.3 workflow run 48: SUCCESS. Package verification, vendoring, compile/runtime tests, manifests, ingredient-bank/vendor SQL validation and Docker build all passed.
- This confirms automated software/build validation for the tested commit only. It does not replace operational tenant/lot data, approved source/requirement/policy records, real-device offline acceptance, feed-mill validation or independent scientific/farm sign-off. Production remains NO-GO.


## Manual ration scenario rehearsal — 2026-12-10

- Added `backend/tests/test_manual_ration_scenarios.py` with synthetic starter/grower/finisher scenarios. It exercises CP bounds, AMEn, SID amino-acid ratios, Ca, available P, Na, positive IRR/kg prices, mass balance, independent validation, and 5-decimal post-rounding validation.
- Added `docs/validation/MANUAL_RATION_SCENARIOS_2026-12-10.md` with price basis, source links, independent numerical output, sensitivity checks, and explicit limitations.
- Market price inputs are QA-only: maize ~59,500 Toman/kg; soybean meal ~86,600; methionine ~1,840,000; lysine ~915,000; threonine ~1,775,000; phosphate ~305,200; limestone ~1,075. Vegetable oil 140,000, salt 15,000 and premix 250,000 are manually estimated placeholders. All are converted to IRR/kg for engine fixtures.
- A separate SciPy/HiGHS reproduction returned balanced 5-decimal starter/grower/finisher candidates at approximately 78,328 / 77,767 / 77,050 Toman/kg under synthetic nutrient matrices and QA guard bands. These are not official nutrition specs or feeding recommendations.
- Price stress tests: corn+soy +10%, soy +15%, and oil +20% all increased calculated feed cost as expected.
- No estimated price or synthetic nutrient data was written to live Supabase tables.
- GitHub Actions has not produced a run/status for the newly added test commit via the connected integration; repository tests remain pending CI execution. Do not mark the new regression file as passed.
- No deployment manifest or frontend environment configuration exists in the checked branch; no verified live application URL can be supplied. The UI needs VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, VITE_API_BASE_URL; backend secrets must be set only on a server host.


## Deployment readiness — 2026-12-10

- No public URL is configured or verified on this branch. `vercel.json`, `frontend/vercel.json`, `render.yaml`, `fly.toml`, and `frontend/.env.production` are absent.
- Frontend build-time configuration required: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`. Backend secrets must be set only on the host: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, optional JWT secret, and exact `CORS_ORIGINS`.
- Free-tier deployment proposal and release checks: `docs/DEPLOYMENT_STATUS_2026-12-10.md`. No hosting service has been provisioned and no cost incurred.
- The unrelated poultry-health app domain must not be presented as the ration app URL.


## Correction from manual-ration CI — 2026-12-10

The first live workflow run for the four synthetic phase cases returned 4 assertion failures and 816 other tests passed. This was not an optimizer crash: all four unrounded LP candidates passed the independent validator, but 5-decimal rounding crossed at least one tightened synthetic requirement. The engine correctly set `CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION` and withheld a releasable candidate. The test originally expected `CANDIDATE_NOT_APPROVED`, which was an incorrect test expectation. It has been changed to assert raw validation PASS + rounded validation FAIL + safe withheld status. Corrected test commit: `08b7ba8a8754c4893204c36143205d849609e06e`. Fresh workflow run 66 and Root CI run 1722 are pending. Do not describe the four rounded formulas as validated or ready for feeding.


## Final CI status — 2026-12-10

- Root CI run 1729 on head `34bca290025e703ea4b6a30d6c4d41b180e1cc59`: **SUCCESS** — Backend 820 passed; Frontend/Vitest 60 passed; Playwright 2 passed; archive/scientific asset integrity, PWA/HiGHS WASM, production Docker build and hardened-container smoke test all passed.
- v1.6.3 integration/vendor workflow run 70: **SUCCESS** — active-app tests 820 passed; isolated/vendor tests 5 passed; runtime compile, manifests, ingredient bank/vendor SQL validation and Docker build passed.
- The four synthetic ration tests now verify that raw LP solutions pass, while 5-decimal rounded solutions that cross constraints are safely withheld. This is a validated fail-closed behavior, not a released feeding formula.
- CI green confirms automated software checks for this tested head only. Production remains NO-GO pending approved source/requirement/policy data, real lot/COA/assays/prices, operational tenant records, UI/API end-to-end, multi-tenant/offline/device tests, feed-mill validation and scientific/farm review.



## Stage 8 continuation audit — 2026-12-16 (verified against PR #4 head 1820cc0b6cd215fd35ab52dfea13bd226c9c2e58)

### Automated verification on this exact head
- [x] PR CI run 2918: SUCCESS. Archive/scientific asset integrity, backend tests + OpenAPI + Compose + production API image + hardened-container smoke, and frontend/PWA build all completed successfully.
- [x] Stage 8 database workflow run 115: SUCCESS. A clean local Supabase instance applied the repository migrations and seeds, then ran pgTAP.
- [x] v1.6.3 vendor workflow run 780: SUCCESS. Canonical package verification, isolated runtime/tests, manifest and ingredient-bank/vendor SQL validation, and production API image build completed.
- [ ] Push CI run 2917 was still IN_PROGRESS at audit time; do not mark push CI complete until its final conclusion is available.
- [ ] The database workflow is a clean local migration-chain test, not a deployment to the linked live Supabase project.

### Stage 8 code present on branch
- [x] Tenant-scoped ingredient variant registry schema with mandatory provenance and approval-state fields; existing lots are deliberately not guessed/backfilled to variants.
- [x] Lot-to-variant composite tenant/ingredient FK and FEFO allocator that requires an active approved variant.
- [x] Multi-lot FEFO allocation uses row locks and a tenant-operation advisory lock.
- [x] Atomic batch release/consume RPC, tenant-scoped idempotency event ledger, service-role-only execution, backend adapter and tenant-role-protected API route.
- [x] Structural pgTAP assertions and Python SQL/API contract tests for the above.

### Stage 8 NOT PASS — remaining blockers
- [ ] Variant registry has no complete backend/API workflow for create, edit, reviewer assignment, review/approve/block/supersede, and evidence-backed lot binding. Table presence is not an operational workflow.
- [ ] Batch lifecycle pgTAP tests are currently primarily structural/function-definition assertions. Add behavioral PostgreSQL tests with fixture tenants, roles, approved variants, verified COA lots and multiple allocations; prove all-or-nothing rollback, replay, key collision, expired lot, insufficient stock and cross-tenant denial.
- [ ] The branch migration chain is ahead of the linked live project. Live migration history currently ends at 20261215233049 (stage8_inventory_fk_indexes); it does not include 20261216120000, 20261216170000 or 20261216190000. No live DDL was run. Reconcile and review the complete chain before any deployment.
- [ ] Confirm batch consumption ledger movement type, immutable-ledger trigger compatibility, stock reconciliation and reservation state transitions against executable PostgreSQL fixtures, not only SQL text assertions.
- [ ] Multi-Blend and Robust production API paths still need verified immutable stock/price/requirement snapshots, tenant authorization, stale-snapshot rejection and integration tests. Scenario/dev endpoints do not satisfy this.
- [ ] Procurement remains incomplete: approved supplier constraints, pack sizes, lead times, safety stock, inbound quantities and purchase-order reconciliation.
- [ ] Inventory UI and complete mixing-sheet workflow (actual weighed quantities, variance, operator sign-off, batch/lot traceability) remain incomplete.
- [ ] Real PostgreSQL race/concurrency tests and two-tenant isolation tests remain required.

### Gate
Stage 8 remains IN PROGRESS / NOT PASS. Stage 9 must not start. Keep production_eligible=false and PR #4 Draft / Production NO-GO. Do not apply pending migrations to the live Supabase project until schema/history drift and migration safety are independently reconciled.



## Stage 8 focused correction — 2026-12-16
- [x] Removed unreachable stock-projection code after an unconditional fail-closed return. The dead code previously referenced undefined snapshot/result variables and could never execute.
- [x] Updated the projection gate to accurately distinguish the branch's new variant-registry schema from the still-unverified lot bindings and unapplied live migrations.
- [x] Updated the regression contract to require explicit fail-closed reasons: LOT_VARIANT_BINDING_NOT_VERIFIED and LIVE_DATABASE_VARIANT_MIGRATIONS_NOT_APPLIED. No stock or procurement quantity is fabricated.
- [ ] CI for correction head 682ced973f576a7f5619edc303fe93f3fc941536 is pending (Push vendor run 784; Push root run 2924). No result is claimed until completion.
- Gate unchanged: Stage 8 NOT PASS; do not start Stage 9 or apply pending DDL to live Supabase.


## Stage 8 continuation — variant registry, atomic inventory and CI verification (2026-12-16)

### Implemented and committed on `integration/v1.6.3-engine`
- [x] Tenant-scoped ingredient-variant registry workflow: create, independent review/approve/block/supersede, list, and evidence-backed lot binding.
- [x] Variant author cannot review their own variant; privileged writes use service-role RPCs and re-check the human actor's tenant role.
- [x] Lot-to-variant binding is evidence-backed and immutable; database constraints require variant_id and provenance to be paired, validate COA/laboratory evidence fields, and reject re-binding.
- [x] Variant audit events reject UPDATE/DELETE. Existing lots are not backfilled or guessed into variants.
- [x] Multi-lot FEFO batch reservation with tenant-operation idempotency lock, plus atomic batch release/consume lifecycle and backend/API adapters.
- [x] Stock projection no longer contains unreachable code or undefined references; it explicitly fails closed while live migrations and verified lot bindings are absent.
- [x] pgTAP tests cover schema, RLS/grants, variant workflow, evidence integrity, FEFO reservation, batch lifecycle, rollback/replay and tenant isolation.

### Verified CI — exact head `75ede75c4ba1a88b1927c84f253f22d435b53cc0`
- [x] Stage 8 local Supabase workflow run 179: clean local database reset; full migration chain applied; all 4 pgTAP files passed, **101 assertions/tests total**.
- [x] Adineh CI run 2997: **917 backend tests passed**; frontend production build and HiGHS WASM smoke test passed; **60 Vitest tests passed**; Playwright job completed successfully.
- [x] Vendor v1.6.3 workflow run 822: **917 backend tests passed**, **5 isolated vendor tests passed**, production API Docker image built successfully.
- [x] All three workflows completed with conclusion SUCCESS. This evidence applies to commit `75ede75`, not to later untested changes.

### Remaining Stage 8 blockers — do not mark PASS yet
- [ ] Concurrency/race testing under simultaneous PostgreSQL sessions for FEFO reservations, idempotency-key collisions across sites, and concurrent batch release/consume is not yet demonstrated by the current sequential pgTAP suite.
- [ ] Multi-Blend and Robust Formulation need operational API paths connected to validated snapshots, tenant authorization, stale-snapshot rejection, and real optimization/reconciliation—not development-only scenario endpoints.
- [ ] Procurement projection needs validated lead time, safety stock, pack size, inbound delivery and supplier-cap inputs; stockout and purchase quantities must remain disabled until evidence is complete.
- [ ] Mixing-sheet workflow needs issue/print/acknowledgment and actual-weight reconciliation against reserved/consumed inventory.
- [ ] Persian inventory UI and complete end-to-end inventory workflow are incomplete.
- [ ] Live Supabase schema/history drift reconciliation and an explicit deployment approval are still required. No live DDL has been applied.
- [ ] Final cross-module Stage 8 regression and operational acceptance are outstanding.

**Stage 8 status: IN PROGRESS / NOT PASS. Stage 9 remains blocked. `production_eligible=false` and procurement eligibility remain fail-closed.**



## Stage 8 head re-verification — 2026-12-16 (PR head 00ce88b4581a349e1c10375555c9dcd059ed33ca)

The latest PR-head workflows have now completed; this supersedes the earlier note that CI for the documentation head was pending.

- PR Adineh CI run 49870043405: SUCCESS on exact PR head 00ce88b4581a349e1c10375555c9dcd059ed33ca. Backend **917 passed**; frontend **60 Vitest passed**; Playwright **2 passed**; HiGHS WASM smoke, OpenAPI export, Compose validation, production API image and hardened-container smoke all succeeded.
- Stage 8 local database run 49870043533: SUCCESS on the same PR head. A clean local Supabase reset applied the full migration/seed chain and pgTAP completed with “All tests successful.”
- Vendor workflow push run 49870030045: SUCCESS. Canonical v1.6.3 package verification, isolated runtime compile/tests, source manifests, ingredient bank/vendor SQL validation and production API image build succeeded.
- PR #4 remains open, Draft, unmerged; head is still 00ce88b4581a349e1c10375555c9dcd059ed33ca.

This is automated software/database CI evidence only. It does **not** close the outstanding Stage 8 operational gates: PostgreSQL multi-session race proof; operational Multi-Blend/Robust APIs with immutable validated snapshots and stale-snapshot rejection; procurement evidence/logic; complete mixing-sheet actual-weight workflow; inventory UI E2E; and live-database migration reconciliation/approval. The CI's local clean reset is not a live Supabase deployment.

**Decision unchanged: Stage 8 IN PROGRESS / NOT PASS. Stage 9 blocked. production_eligible=false.**


---

## ممیزی سراسری و برنامهٔ تکمیل انتشار — ۲۰۲۶-۱۲-۱۷

**منبع حقیقت جدید:** `backend/docs/STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md`، الحاقیهٔ ۱۳:۳۱ UTC. وضعیت‌های قدیمی‌تر همین فایل که با الحاقیه تعارض دارند، تاریخی‌اند و ملاک ادامه نیستند.

### گیت‌های خودکار روی HEAD کد `3aa6454831e77b3857db17e94f469bb0ca925c31`
- [x] Root CI push و PR: SUCCESS؛ Backend 946، Vitest 64، Playwright 2.
- [x] Vendor v1.6.3: SUCCESS؛ 946 runtime + 5 isolated tests؛ manifest 275 root / 199 core.
- [x] Clean local Supabase migration replay و pgTAP: 122/122 PASS.
- [x] دو session مستقل PostgreSQL برای FEFO reservation و batch consumption: PASS.
- [x] Local application-schema backup/restore round-trip: PASS؛ data counts، migration history و atomic stock snapshot RPC تطبیق شدند.
- [x] چهار FK covering index به migration شاخه اضافه و برایشان pgTAP assertion اضافه شد.
- [ ] اجرای migration index روی Supabase زنده، فقط بعد از live backup/restore proof.

### یافته‌های زنده که انتشار را مسدود می‌کنند
- [ ] اجرای backup/export واقعی پروژه Free و restore مستقل روی PostgreSQL 17؛ local CI جایگزین این مدرک نیست.
- [ ] اعمال کنترل‌شده migration `20261217131000_stage8_fk_covering_indexes` روی live پس از گیت backup و بازبینی Performance Advisor.
- [ ] ۶۵ مادهٔ کاتالوگ: ۹۱ partial، ۴۰ missing، ۲ ambiguous و صفر complete.
- [ ] ۵۵ source version و ۱۴ requirement profile همگی Draft؛ هیچ مورد approved وجود ندارد.
- [ ] صفر ingredient-use policy، tenant، membership، variant، lot، site، movement، reservation، batch، approved assay و lot price واقعی.
- [ ] دو tenant واقعی و آزمون cross-tenant، RLS، API، Storage، idempotency و offline conflict.
- [ ] operational procurement و Multi-Blend/Robust بر پایهٔ دادهٔ server-side تأییدشده؛ preview synthetic فعلی مجوز تولید نیست.
- [ ] actual weighing، operator sign-off، variance و reconciliation اتمیک تولید با inventory ledger.
- [ ] تست میدانی iOS/Safari و Android روی دو دستگاه و شبکه ناپایدار.
- [ ] پیکربندی و استقرار frontend/backend با secrets امن؛ public URL واقعی هنوز وجود ندارد.
- [ ] بازبینی علمی، کارخانه خوراک، مقررات ایران و امضای متخصص قبل از release.

### ترتیب اجرا
1. live backup و restore proof؛
2. live FK index migration و Advisor recheck؛
3. دو tenant و security acceptance؛
4. source/requirement/profile/use-policy approval؛
5. lot/COA/assay/price واقعی؛
6. operational procurement + Multi-Blend + Robust؛
7. mixing/actual-weight reconciliation؛
8. device/offline E2E؛
9. deployment و sign-off علمی/میدانی.

**Gate:** `production_eligible=false`؛ PR #4 Draft؛ Stage 9 شروع نشود تا گیت‌های بالا بسته شوند.


### به‌روزرسانی قطعی پس از بازبینی ۲۰۲۶-۱۲-۱۷، ۱۳:۴۰ UTC
- HEAD: `e6c6b5cf7afa6940b7fd012910bbf48f49038661`؛ آخرین مستندات ممیزی در commit بعدی `f331068fd0e9f6141fbb8587121b80b21f6a5a49`.
- Root push/PR و Vendor push روی HEAD فوق SUCCESS؛ Backend 946، Frontend 64، Playwright 2، Vendor runtime 946 + isolated 5.
- Stage 8 DB push قبلی و PR جدید SUCCESS؛ pgTAP 122/122، race test و local restore PASS.
- بررسی کد امنیت: production JWT validation و active tenant membership check وجود دارد؛ بااین‌حال دو-tenant E2E هنوز به علت صفر بودن tenant/member واقعی اجرا نشده است.
- UI gap: ingredient-use-policy author/review UI، Multi-Blend/Robust production workflow، procurement واقعی، mixing-sheet/actual weighing/operator sign-off کامل نیستند.
- سناریوی جیرهٔ Ross 308 مقاله‌ای فقط cost/mass-balance/weighing را بررسی می‌کند؛ AME و Total AA مقاله را نباید با ME-WPSA و SID مشخصات Ross مقایسه کرد. قیمت‌ها pending و solver-ineligible هستند.
- هشدارهای نگهداری: Node 20 deprecation، `punycode`/`url.parse()` و pip root warning.
- PR #4 هنوز Draft و ۶۶۰ commit/۴۶۵ فایل است؛ ادغام یک‌مرحله‌ای توصیه نمی‌شود.
- همچنان `production_eligible=false`؛ live backup/restore، live FK index rollout، evidence approvals، tenant E2E، UI/procurement/manufacturing، دستگاه واقعی و deployment gates بازند.
- جزئیات و شواهد: `backend/docs/STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md`.


### Final CI closeout — ۲۰۲۶-۱۲-۱۷، ۱۳:۴۹ UTC
- Documentation HEAD آزموده‌شده: `865e5ac20580c63b84b001691d0eca9b3c72016d`.
- Root CI push `50067468871`: SUCCESS؛ Backend **946 passed**؛ Vitest **64 passed** در ۸ فایل؛ Playwright **2 passed**؛ PWA precache هشت asset و HiGHS WASM smoke PASS؛ OpenAPI export، Compose validation و production API image build موفق.
- Vendor CI push `50067468824`: SUCCESS؛ runtime **946 passed**، isolated bank **5 passed**، هفت migration vendored static validation، ۲۷۵-file manifest و transfer package PASS.
- Stage 8 DB آخرین PR run `50065450205`: SUCCESS؛ pgTAP **122/122**، دو-session race و local application-schema restore PASS. آخرین DB push run `50064137823` نیز SUCCESS.
- PR #4 همچنان Draft/open/mergeable/unmerged؛ اکنون ۶۶۲ commit و ۴۶۵ فایل. merge نشود تا scope/review و انتشار مستقل برنامه‌ریزی شود.
- این CI نهایی مستندات را تأیید می‌کند، نه گیت‌های عملیاتی live. production remains NO-GO و `production_eligible=false`.


---

## مسیر جدید Preview، ثبت‌نام و تحویل به چت بعدی — ۲۰۲۶-۱۲-۱۷

**سند مرجع الزامی برای ادامه:** `docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md`.

### وضعیت فعلی
- [x] فرم ورود و ثبت‌نام فارسی از قبل در `frontend/src/AuthGate.tsx` پیاده‌سازی شده است.
- [x] `frontend/src/lib/auth.tsx` شامل `signInWithPassword` و `signUp` و مدیریت Session است.
- [x] صفحه ساخت/انتخاب Workspace وجود دارد؛ ایجاد Workspace به `POST /v1/workspaces` و Backend نیاز دارد.
- [x] Supabase Local config برای signup و redirectهای localhost:5173 فعال شد؛ این تغییر Hosted Supabase Auth را تغییر نمی‌دهد.
- [x] Dockerfile برای PORT پویا در Render اصلاح شد.
- [x] `render.yaml` دو سرویس Preview تعریف می‌کند: FastAPI backend و static Vite/PWA frontend، هر دو Free و Frankfurt؛ auto deploy خاموش است.
- [x] CI parse کردن Render YAML و Supabase TOML را انجام می‌دهد.
- [ ] **ساخت واقعی سرویس‌ها و دریافت URL**؛ Render/GitHub provider connection و secretها هنوز از سوی مالک متصل/وارد نشده‌اند.
- [ ] Hosted Supabase Auth: Site URL، redirect allow-list، Email provider و signup enablement پس از دریافت URL واقعی تنظیم و تأیید شود.
- [ ] CORS دقیق Backend با origin واقعی frontend تنظیم شود.
- [ ] signup، email confirmation، sign-in، workspace creation و session restore روی URL واقعی E2E شود.

### متغیرهای محیطی و امنیت
- Frontend: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (مجاز به publishable key)، `VITE_API_BASE_URL`.
- Backend: `APP_ENV=production`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` فقط در سرور، `CORS_ORIGINS`.
- `SUPABASE_JWT_SECRET` فقط در صورت نیاز توکن HS256؛ برای signing keyهای asymmetric لازم نیست.
- هیچ secret در Git، frontend build، Issue، PR یا چت قرار نگیرد.

### نکته هزینه/استفاده
- Render Free backend فقط Preview است: بعد از ۱۵ دقیقه inactivity می‌خوابد و cold start دارد؛ Render آن را برای production توصیه نمی‌کند.
- برای کار تجاری، Vercel Hobby به‌دلیل شرط non-commercial انتخاب نشد. هیچ پلن پولی بدون تأیید صریح مالک انتخاب نشود.
- پس از deploy اولیه، URL واقعی frontend و backend را در handoff و deployment status ثبت کنید؛ URL حدسی ممنوع.

### ادامه مراحل کلی
پس از بسته‌شدن Preview/Auth:
1. دو حساب واقعی و دو Tenant، RLS/API/Storage cross-tenant و offline conflict.
2. Live backup/restore proof و rollout ایندکس FK.
3. approval منابع و نیازمندی‌ها و تکمیل پروفایل مواد.
4. COA/assay/lot/price واقعی.
5. Procurement و Multi-Blend/Robust عملیاتی.
6. Mixing/actual weighing/operator sign-off/reconciliation.
7. iOS/Android field E2E.
8. deployment production-grade و تأیید علمی/کارخانه/مقررات.

**Release gate:** `production_eligible=false`؛ PR #4 Draft بماند؛ Stage 9/release انجام نشود تا گیت‌های واقعی بسته شوند.


### اجرای نهایی Preview/Auth و CI — ۲۰۲۶-۱۲-۱۷، ۱۴:۲۵ UTC
- [x] فرم ورود/ثبت‌نام قبلاً موجود بود؛ اکنون پیام تأیید ایمیل در حالت موفقیت اطلاع‌رسانی نمایش داده می‌شود و به‌اشتباه خطا نمایش داده نمی‌شود.
- [x] Supabase Local signup enabled و redirectهای localhost:5173 در CI/Supabase CLI اعتبارسنجی شدند.
- [x] Render Blueprint (Backend Docker + Frontend static) در CI از نظر YAML parse معتبر است.
- [x] Dockerfile پورت متغیر میزبان را می‌پذیرد؛ production API image build موفق.
- [x] Root CI push `50074483906` و PR `50074496315`: SUCCESS؛ Backend 946، Frontend 64/8 files، Playwright 2، PWA precache 8 assets، HiGHS WASM smoke PASS.
- [x] Vendor push `50074670662`: SUCCESS.
- [x] Stage 8 DB PR `50074496280`: SUCCESS؛ local migration replay، race test و backup/restore local PASS.
- [x] Runnerها به Ubuntu 24.04 pin شدند تا خطای نامرتبط Microsoft apt repository در ubuntu-latest تکرار نشود.
- [ ] **ساخت واقعی Render Preview و ثبت URL**؛ Render account/GitHub connection هنوز نیازمند اقدام مالک است.
- [ ] Hosted Supabase Auth URL config و Email signup provider پس از دریافت URL واقعی تنظیم شود.
- [ ] signup/confirmation/sign-in/workspace creation و two-tenant E2E روی URL عمومی اجرا شود.

آخرین شواهد و دستورالعمل کامل: `docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md`.


## Render connected deployment check — 2026-12-17
- [x] Render workspace connection verified; no existing services found.
- [x] Blueprint created for branch integration/v1.6.3-engine (ID: exs-dchvjmetlv9c7394m490); remote render.yaml was read successfully.
- [ ] Initial plan blocked by Render error need_payment_info on both free services. No services/deploys/URLs created; no paid resources approved.
- [ ] Owner to inspect Render Billing/account verification and any spend-limit controls before deciding whether to add payment details. Do not incur charges or upgrade without explicit approval.
- [x] Latest CI on docs HEAD 0122d6ad176a526c724569acb91488f89ca7b31b: root push, root PR, vendor push, Stage 8 DB PR all SUCCESS (runs 50075236697, 50075252594, 50075236429, 50075252677).
- [ ] After account verification blocker is resolved: rerun plan, review proposed resources, obtain approval, set secrets directly in Render, deploy, and execute URL/Auth/tenant E2E checks.
- Deployment handoff: docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md.


## Live Supabase read-only audit — 2026-12-17
- [x] Correct connected project confirmed: rizjpwmyvxvtbyzcnnvr, ACTIVE_HEALTHY, PostgreSQL 17.12.0.002.
- [x] Live migration history now includes Stage 8 FEFO, variant registry, atomic batch lifecycle and stock snapshot migrations through 20261217114708.
- [ ] Branch migration 20261217131000_stage8_fk_covering_indexes is not yet applied live.
- [x] Supabase checks completed; no security findings returned. All 42 listed public tables have RLS enabled.
- [ ] Advisor reports 4 unindexed foreign keys matching the pending 20261217131000 migration. Do not apply until real backup/export + independent restore proof is complete; then apply and rerun Advisor.
- [ ] Advisor reports 42 unused indexes; do not drop them on a fresh/low-traffic database without workload evidence.
- [ ] Live database still has zero tenants, memberships, lots, assays, lot prices, sites, inventory movements/reservations, ingredient variants and ingredient-use policies. Reference data remains limited: 3 source documents/versions, 1 requirement profile, 78 requirement values, 17 ingredients, 489 supplement specs, 1 strain profile.
- [ ] Two-tenant/Auth E2E and real operational ingredient/COA/price workflows remain blocked until real tenant and farm data are safely created.
- No live SQL/DDL or row data was modified in this audit. Detailed results in docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md.


## Zero-cost hosting migration — 2026-12-17
- [x] Enforced owner constraint: no paid provider, card, auto-upgrade, or unbounded overage.
- [x] Confirmed Supabase organization plan is Free; project rizjpwmyvxvtbyzcnnvr is ACTIVE_HEALTHY.
- [x] Render Blueprint has no resources; abandon Render due need_payment_info; do not add payment details.
- [x] GitHub Pages rejected for this professional SaaS use due official usage restrictions.
- [x] Added Cloudflare Pages Free configuration: frontend/wrangler.toml and frontend/public/_headers.
- [x] Deployed Supabase Edge Function create-workspace (ACTIVE, verify_jwt=true); validates Supabase Auth user and calls existing adineh_create_tenant RPC with server-side service role.
- [x] Frontend workspace onboarding now falls back to create-workspace Edge Function when full API_BASE_URL is absent.
- [x] supabase/config.toml enforces verify_jwt=true; CI adds Deno type-check and Cloudflare TOML validation.
- [ ] Cloudflare Pages account is not connected to available ChatGPT tools; owner must connect GitHub repository through Cloudflare dashboard on Free plan, no payment method.
- [ ] After pages.dev URL exists, configure exact Supabase Auth Site URL/redirect allow-list and verify signup/confirmation/sign-in/workspace E2E.
- [ ] Full FastAPI migration is not complete. Python/SciPy v1.6.3 engine, requirement resolver, provenance, sync, inventory, and related routes must be ported with parity tests before online formulation can be enabled.
- [ ] Until full API parity, do not claim online sync/formulation/inventory production readiness; Candidate generation requires verified requirement preview and eligible real ingredient lots.
- Detailed architecture and deployment steps: docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md.


## Current-state reconciliation — 2026-12-17 (supersedes stale deployment snapshots)

- [x] Latest audited commit `9d1151a5a9fa39fef563ab35174f52113b4d3faa`: Root push `50112411309`, Root PR `50112426138`, Vendor `50112411413`, Stage 8 DB PR `50112426089` all SUCCESS.
- [x] Current live infrastructure snapshot is recorded in `backend/docs/STAGE8_RUNTIME_RECHECK_2026-12-17_FA.md`: Railway API/Frontend deployments online; Supabase 95 migrations, 43/43 public tables with RLS, 0 operational tenant/lot/COA/assay/price/policy/formula records.
- [x] Railway is the currently deployed host. The earlier Render/Cloudflare sections above are historical attempts and do not describe the current deployment. Do not follow the older line that says the owner must connect Cloudflare before any frontend URL exists.
- [x] Full conformance review added: `backend/docs/FINAL_PROJECT_CONFORMANCE_AUDIT_2026-12-17_FA.md`.
- [ ] Live backup/export plus independent restore proof remains open; local CI restore is not a live-project restore.
- [ ] Apply `20261217131000_stage8_fk_covering_indexes.sql` only after the live backup/restore gate; four FK index findings remain.
- [ ] Two real/authorized tenant accounts and end-to-end cross-tenant/auth/sync tests remain open.
- [ ] Scientific source/requirement approval and ingredient-use-policy authoring/review remain open; preserve validated NASEM values and do not activate draft/partial profiles.
- [ ] The normal UI action still uses the legacy formulation route; v1.6.3 is exposed as a separate Preview action. Do not switch the default until golden-fixture parity is demonstrated.
- [ ] Multi-Blend/Robust remain synthetic development previews; operational procurement and actual-weighing/mixing reconciliation UI are incomplete.
- **Decision:** Stage 8 operational acceptance NOT PASS; keep PR #4 Draft, `production_eligible=false`, and Stage 9 blocked.


## Final roadmap parity findings — 2026-12-17

- [ ] Manual Workbench کامل به محصول فعال متصل نیست: `POST /v1/rations/analyze` در Backend وجود دارد اما UI آن را فراخوانی نمی‌کند؛ APIهای عملیاتی add/remove/replace/lock/forced inclusion/override و re-optimize و صفحه Workbench کامل احراز نشدند. قرارداد vendor باید بدون تغییر حفظ شود.
- [ ] رشد جبرانی و Pre-Starter در بسته v1.6.3 و تست‌های موتور موجودند، اما flow مستقل و قابل پذیرش در UI/API محصول فعلی احراز نشد؛ اتصال محصولی، نه بازنویسی معادلات، لازم است.
- [ ] Indian River registry/phase adapter موجود است؛ ماتریس معتبر کامل LP و برخی تعارض‌های انرژی/AA هنوز حل نشده‌اند. روز ۰–۱۰ Starter، تمدید فقط با override تا ۱۴، بدون Pre-Starter استاندارد و بدون growth proxy باید حفظ شود.
- [ ] cmax/tau/BPD caps تا دریافت داده واقعی BP/BPD و holdout مستقل کالیبره نشوند؛ مدل Solka فقط در دامنه Ross 308 نر و پروتکل همان مطالعه قابل استفاده پژوهشی است.
- [ ] ۸۴ رکورد انرژی قرنطینه‌شده بانک v1.6.3 نباید وارد solver عملیاتی شوند.
- [ ] نسخه برنامه 0.10.2 با نسخه موتور 1.6.3 دو شناسه جدا هستند؛ این تفاوت در handoff حفظ شود.
- گزارش کامل و معیارهای پذیرش: `backend/docs/FINAL_PROJECT_CONFORMANCE_AUDIT_2026-12-17_FA.md`.


## اتصال مرجع بومی آرین و Indian River — ۲۰۲۶-۱۲-۱۷

### تکمیل‌شده در شاخه integration/v1.6.3-engine
- [x] API پیش‌نمایش بومی `POST /v1/strain-catalogue/preview` با کنترل tenant و نقش owner/nutritionist.
- [x] آرین ۱۳۹۹: خواندن مستقل جداول ۱۵ تا ۱۸ و مسیر جداگانه جدول ۱۹؛ عدم ادغام جدول ۱۹ با پرمیکس مرحله‌ای.
- [x] آرین: حفظ `ME_UNSPECIFIED` و `digestible_unspecified`؛ عدم تبدیل به AME/AMEn/SID و عدم برون‌یابی جدول ۱۷ پس از دامنه منبع.
- [x] Indian River: سه کلاس وزنی استاندارد و پروفایل تماماً گیاهی مستقل.
- [x] جداسازی نسبت‌های ایده‌آل اسیدآمینه استاندارد از برنامه تماماً گیاهی؛ ۴۵ ردیف در پنج فاز و ۹ نسبت در هر فاز.
- [x] حفظ blocker تعارض انرژی Finisher 2 و شکاف روز ۵۲ پروفایل استاندارد.
- [x] رابط پیش‌نمایش در صفحه استانداردها و منابع.
- [x] مهاجرت رجیستری و داده‌های مرجع: ۶۳۵ requirement value (۱۳۲ آرین + ۵۰۳ Indian River)، ۴۰۱ added supplement spec و ۱۸۰ ردیف نسبت SID-to-lysine؛ تمام مقادیر `reference_only` و تمام پروفایل‌ها `draft`.
- [x] افزودن شناسه‌های مواد مغذی و نسبت‌های اختصاصی آرین و Indian River؛ افزودن مبنای `as_reported` و سیستم‌های نامشخص بدون فعال‌کردن solver.
- [x] افزودن `requirement_values.source_version_id` برای provenance ردیفی و ثبت نسخه مستقل `AA_Ratios.csv`؛ ردیف‌های نسبت با منبع دقیق خود لینک شده‌اند.
- [x] اجباری‌کردن `source_version_id` با trigger ارث‌بری از پروفایل برای درج‌های آینده؛ حفظ نسخه صریح ردیف‌های دارای extract مستقل و آزمون درج trigger.
- [x] آزمون migration روی Supabase محلی تمیز، pgTAP، race test و backup/restore.

### شواهد CI
- Backend: 973 PASS.
- Iranian Ingredient Bank: 5 PASS.
- Frontend/PWA و browser tests: PASS.
- Production API image و smoke test: PASS.
- Vendor v1.6.3 compile/test/manifest/build: PASS.
- Local Supabase migrations + pgTAP + race + backup/restore: PASS.

### گیت‌های باز — عمداً عملیاتی نشده
- [ ] تأیید حقوق استفاده/مجوز منابع و اصالت نسخه‌ها؛ وضعیت فعلی license=unknown.
- [ ] بازبینی مستقل مقدارها و صفحات منبع، به‌ویژه راهنمای ارائه‌شده آرین.
- [ ] تکمیل COA و آنالیز آزمایشگاهی lotهای واقعی.
- [ ] اعتبارسنجی مستقل با جیره‌های مرجع، داده فارم و امکان‌سنجی کارخانه خوراک.
- [ ] تأیید متخصص مسئول و سپس طراحی adapter عملیاتی با validator مستقل.
- [ ] تا پیش از عبور از موارد بالا، وضعیت پروفایل‌ها draft/reference_only و `production_eligible=false` باقی بماند.


## اصلاح دسترسی به عملیات فرمولاسیون — ۲۰۲۶-۱۲-۱۸
- [x] علت غیرفعال‌بودن ظاهری دکمه‌ها: شرط disabled به readiness gateهای منبع/محموله/قیمت متصل بود و دکمه پیش از امکان نمایش خطای دقیق قابل کلیک نبود.
- [x] دکمه تحلیل و ساخت جیره همیشه قابل مشاهده و قابل کلیک است؛ فقط هنگام اجرای درخواست غیرفعال می‌شود.
- [x] اعتبارسنجی‌های علمی و backend guardها بدون تغییر باقی ماندند؛ داده ناقص به candidate معتبر تبدیل نمی‌شود.
- [ ] اجرای CI روی commit `2310bbb2cb8cf73f0f6095cea4aa14a51805dbe1` و آزمون browser برای مشاهده پیام‌های readiness.
- [ ] بررسی پیام‌های واقعی handler و اصلاح اتصال end-to-end در صورت وجود blocker بعد از کلیک.
- [ ] deploy رایگان فقط پس از build و smoke test تأییدشده.


## ممیزی نهایی علمی و عملیاتی — ۲۰۲۶-۱۲-۱۸ (checkpoint 5817a777)
- [x] دکمه عملیاتی ساخت جیره و دکمه جداگانه پیش‌نمایش پژوهشی همیشه قابل مشاهده‌اند؛ دکمه تحلیل هم مستقل و قابل کلیک است.
- [x] خطاها و موانع handler در پنل اصلی نمایش داده می‌شوند، حتی پیش از resolve شدن نیازمندی‌ها.
- [x] گیت‌های علمی و backend حفظ شدند؛ هیچ داده ناقص یا مقدار صفر ساختگی به solver وارد نمی‌شود.
- [x] نگاشت canonical Cobb 800 و پیش‌فرض digestibility به تفکیک سویه اصلاح و آزمون شد.
- [x] CI: Backend 999 PASS؛ Core Engine runtime 475 PASS؛ Iranian Ingredient Bank 5 PASS؛ Frontend 64 PASS؛ Playwright 2 PASS.
- [x] Stage 8 local DB: migration replay، pgTAP، race test و backup/restore round-trip موفق.
- [x] Supabase live فقط خواندنی ممیزی شد: 43/43 RLS، 48 policy، 15 SECURITY DEFINER با search_path محدود و service_role-only.
- [ ] منبع و requirement profileها: 60 source version و 19 requirement profile هنوز draft؛ مجوز سه رکورد NASEM unknown.
- [ ] هفت سویه از 15 سویه هنوز strain_profile_version مستقل ندارند؛ پروفایل ثبت‌شده بدون نسخه منبع، قابل استفاده عددی نیست.
- [ ] ingredient_use_policies=0؛ 39 ردیف inclusion guidance draft هستند و خودکار به حد مصرف تبدیل نمی‌شوند.
- [ ] داده عملیاتی زنده: 0 lot، 0 assay، 0 price، 0 candidate، 0 engine run و 0 inventory record.
- [ ] کاربر مالک فعلی platform source reviewer نیست؛ ایجاد/تأیید source و inclusion policy نیازمند reviewer مجاز است.
- [ ] API route/RPC ایجاد، صف و بازبینی inclusion policy وجود دارد؛ رابط کاربری مدیریت سیاست‌ها هنوز ساخته نشده است. کاربر مالک فعلی نیز platform source reviewer نیست.
- [ ] migration چهار ایندکس FK تا اثبات backup/restore زنده اعمال نشود؛ هیچ DDL زنده‌ای در این checkpoint اجرا نشده است.
- [ ] Railway هنوز باید روی commit نهایی deploy و با verifier مرورگر/API تأیید شود.
- [ ] Production release همچنان NO-GO؛ پیش‌نمایش پژوهشی با جیره قابل مصرف یکی نیست.
- گزارش کامل: `backend/docs/SCIENTIFIC_OPERATIONAL_FINAL_AUDIT_2026-12-18_FA.md`.


## به‌روزرسانی ۲۰۲۶-۱۲-۱۹ — گیت پوشش سویه‌ها
- [x] ایجاد آزمون regression برای جلوگیری از alias عددی خاموش بین product variantها.
- [x] قفل نسخه Cobb700 به undated و Arian به 1399.
- [x] آزمون جدایی چهار پروفایل native Indian River و scheduleهای Standard/All-Plant.
- [x] آزمون پوشش فازهای روز 0–56 و 37 nutrient rows در هر profile/phase.
- [x] Vendor CI، Root CI و Stage 8 DB workflow روی SHA آزموده‌شده 7a21d138 موفق شدند؛ جزئیات و run IDها در HANDOFF و گزارش ممیزی 2026-12-19 ثبت شده‌اند.
- [ ] اتصال Indian River native adapter به requirement resolver و LP؛ فقط پس از حل تعارض‌های منبع با evidence، بدون رفع حدسی.
- [ ] تکمیل source-scope mapping برای Ross 308/708، Ross 308 AP، Arbor Acres Plus/Plus S و سایر variantهای ثبت‌شده؛ ثبت نام در selector کافی نیست.
- [ ] تعیین تکلیف revision/locator و مجوز PDFها و تأیید مستقل reviewer برای source/profileها.
- [ ] تکمیل resolver-to-engine provenance round-trip و independent validator/golden diets برای هر دامنه پشتیبانی‌شده.
- [ ] دریافت داده عملیاتی واقعی lot/COA/assay/price و ingredient-use policy تأییدشده.
- [ ] حفظ PR #4 به‌صورت Draft و `production_eligible=false` تا عبور از تمام گیت‌های علمی/داده‌ای/امنیتی/عملیاتی.


## به‌روزرسانی ۲۰۲۶-۱۲-۱۹ — بستن bypass گیت سویه‌ها
- [x] اصلاح bypass مسیر NASEM fallback: پروفایل‌های pending حتی در حالت نمایش research preview نمی‌توانند `source_gates_passed=true` بگیرند.
- [x] وضعیت صریح `SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION` برای نتیجه READY روی محصولی که mapping عملیاتی آن pending است.
- [x] افزودن Arbor Acres Plus S به pending profiles؛ regression test پارامتری برای ۱۲ product ID غیرقابل‌اجرا.
- [x] Vendor 1386، Root CI 4171 و Stage 8 run 883 موفق؛ جزئیات و شمار آزمون‌ها در HANDOFF و گزارش ماتریس پوشش ثبت شد.
- [ ] تکمیل source-scope mapping دقیق و approval برای variantها؛ تا آن زمان generic/related guide نباید به محصول اختصاصی alias شود.
- [ ] اتصال native Indian River به operational requirement resolver و LP پس از حل تعارض‌های منبع.
- [ ] تکمیل independent validator و golden diets برای هر product × market class × sex basis × age/phase.
- [ ] تعیین تکلیف hash/revision/license/reviewer برای اسناد breeder و تأیید پروفایل‌ها.
- [ ] دریافت COA/assay lot واقعی، قیمت معتبر و ingredient-use policy تأییدشده.
- [ ] PR #4 Draft/open بماند و `production_eligible=false` تا عبور همه گیت‌ها.

 
## به‌روزرسانی ۲۰۲۶-۱۲-۱۹ — گیت مستقل در مرز حل‌گر و تطبیق selector
- [x] افزودن allowlist مستقل در `engine_guard.resolve_request_requirements`؛ فقط شناسه‌های عملیاتی فعلی `COBB500` و `HUBBARD_EFFICIENCY_PLUS` از گیت هویت محصول عبور می‌کنند.
- [x] جلوگیری از ورود همه variantهای دیگر به LP حتی در صورت approve اشتباه پروفایل؛ proxy قدیمی `ARIAN` حتی با acknowledgement نیز عملیاتی نمی‌شود.
- [x] پوشش شناسه canonical `COBB_700` در کنار alias رابط کاربری `COBB700`.
- [x] ثبت و مسدودکردن `HUBBARD_REDBRO`، `HUBBARD_MINI` و `COBB_MVx500`؛ عدم ارث‌بری نیازهای Cobb500 برای MVx500.
- [x] افزودن این سه واریانت به selector فارسی با برچسب صریح غیرعملیاتی؛ تطبیق تمام گزینه‌های غیرعملیاتی UI با گیت backend.
- [x] آزمون تمام ۱۵ محصول غیرعملیاتی رجیستری، proxy قدیمی آرین و شناسه ناشناخته آینده.
- [x] Vendor 1398، Root CI 4191 و Stage 8 run 895 موفق؛ Root PR CI 4192 و Stage 8 PR run 896 نیز موفق.
- [ ] تکمیل پوشش کامل مواد مغذی برای دو پروفایل فعلی allowlist؛ وضعیت coverage آن‌ها هنوز partial است و مسیر FormulationRequest باید مسدود بماند.
- [ ] اتصال native Indian River و Arian به Resolver/LP فقط پس از تطبیق منبع و رفع تعارض‌ها با شواهد.
- [ ] golden diets و independent validator برای هر product × market class × sex × age/phase boundary.
- [ ] حفظ PR #4 به‌صورت Draft و عدم فعال‌سازی تولید تا عبور همه گیت‌ها.


## به‌روزرسانی ۲۰۲۶-۱۲-۱۹ — قرارداد mandatory nutrients و مکمل‌های افزوده
- [x] استخراج مجموعه nutrient IDهای قابل‌اعمال از source rows سمت سرور با همان scope predicates موتور Resolver؛ reference-only و ردیف خارج از فاز حذف می‌شود.
- [x] الزام exact-set equality در FormulationRequest؛ nutrient حذف‌شده یا ناسازگار با خطای `BLOCKED_INCOMPLETE_REQUIREMENT_SET` و HTTP 422 رد می‌شود.
- [x] مسیر analysis-only برای بررسی انتخابی فرمول موجود تغییر نکرد.
- [x] کنترل سیستم قابلیت هضم: Cobb500 breeder/auto فقط digestible، Cobb500 با policy صریح NASEM minimum فقط SID؛ Hubbard EP فقط total یا digestible با انتخاب صریح.
- [x] regression tests برای source contract، مرز وزن Hubbard 2200/2201g، حذف reference-only، phase scope و انتخاب مستقل ستون total/digestible.
- [x] Vendor 1415 روی commit کد `6f841ddc4ce730b4d1e715a85244a0eb689f7859`: 1093 backend، 486 core engine و 5 ingredient-bank tests PASS.
- [x] Root PR CI 4225: 64 frontend، 4 Playwright، PWA build، OpenAPI، API image و hardened container smoke PASS.
- [x] Stage 8 DB run 912: migrations/seeds، pgTAP، independent-session race و backup/restore PASS.
- [x] ممیزی رسمی Cobb 2022: 20 افزوده ویتامین/trace element per tonne در PDF page 11 وجود دارد اما در supplements seed فعلی Cobb وارد نشده؛ Issue #24 ثبت شد.
- [x] ممیزی رسمی Hubbard: guide می‌گوید جدیدترین توصیه‌های vitamin/mineral در صورت درخواست دریافت شود؛ از Cobb یا NASEM به‌عنوان پروکسی استفاده نشود.
- [x] ثبت محدودیت runtime: fetch_requirement_profiles فقط requirement_values را می‌خواند و engine_guard هنوز added_supplement_specs را resolve/validate نمی‌کند؛ seed به‌تنهایی solver را تغییر نمی‌دهد.
- [ ] range-aware added-supplement schema برای Vitamin A starter range و حفظ cereal scope بیوتین.
- [ ] version-aware immutable seed برای نسخه اصلاح‌شده Cobb؛ hash source version فعلی نباید overwrite شود.
- [ ] طراحی API/validator end-to-end برای added amounts، label/COA پرمیکس، قیمت، legal limits و نسبت‌دادن دوز به محصول واقعی.
- [ ] دریافت توصیه رسمی به‌روز Hubbard از نماینده/شرکت؛ تا آن زمان مقادیر ویتامین/مینرال Hubbard خالی باقی بماند.
- [ ] تکمیل کامل mandatory nutrient matrix و تأیید علمی دو پروفایل Cobb/Hubbard؛ هر چهار پروفایل همچنان partial هستند و FormulationRequest در coverage gate مسدود می‌ماند.
- [ ] PR #4 باز، Draft و unmerged؛ بدون deploy و بدون تغییر Supabase live.
- اسناد: `docs/audit/SERVER_OWNED_NUTRIENT_CONTRACT_IMPLEMENTATION_2026-12-19_FA.md` و `docs/audit/COBB500_HUBBARD_ADDED_MICRONUTRIENT_SOURCE_AUDIT_2026-12-19_FA.md`.
