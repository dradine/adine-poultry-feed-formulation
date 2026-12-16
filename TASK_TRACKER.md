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


## وضعیت ممیزی جامع 2026-12-11

### تکمیل‌شده
- [x] Root CI run 2181: backend 930، frontend 63، Playwright 2؛ npm audit، PWA/HiGHS WASM، OpenAPI، Compose، Docker build و hardened-container smoke همگی PASS.
- [x] Vendor v1.6.3 run 378: core engine 468، ingredient bank 5؛ canonical/overlay manifests، source manifest، ingredient bank، vendor SQL و Docker image PASS.
- [x] Supabase local migration reset/history/schema check در CI PASS؛ هیچ migration روی Supabase زنده اعمال نشده است.
- [x] 38 سناریوی synthetic source-derived برای فاز/کلاس‌های وزنی Ross، Arbor Acres، Cobb 500 و Cobb 700؛ حل LP و دو اعتبارسنج مستقل و post-rounding PASS.
- [x] آزمون fail-closed برای Hubbard per-1000-kcal، Arian as-reported و Cobb700 digestible-lysine ratio؛ تبدیل Hubbard فقط با ME انتخاب‌شده.
- [x] ممیزی read-only Supabase: RLS 36/36؛ 13 requirement profiles، 7 strain versions، 52 source versions و صفر approval؛ صفر policy، lot، assay، price، tenant، membership و Auth user.
- [x] ثبت وضعیت علمی بانک پژوهشی: 41 variant، 35 source، 445 observation؛ 84 انرژی قرنطینه؛ 10 source issue؛ همه داده‌های مطالعه‌ای solver-ineligible.
- [x] README و HANDOFF به‌روزرسانی شدند.

### مسدودکننده‌های انتشار — باز
- [ ] تأیید علمی/حقوقی نسخه‌دار برای source و requirement profiles.
- [ ] تدوین، بازبینی و approval سیاست مصرف مواد اولیه برای هر ingredient/variant/مرحله.
- [ ] reviewer مجاز و فرایند review؛ در Supabase فعلاً هیچ Auth user وجود ندارد.
- [ ] ایجاد tenant و عضویت owner/nutritionist؛ ثبت lot، COA، assay تأییدشده و قیمت واقعی.
- [ ] آزمون end-to-end با داده واقعی و حداقل دو tenant.
- [ ] آزمون آفلاین روی دستگاه واقعی و همگام‌سازی/تعارض چنددستگاهی.
- [ ] feed-mill feasibility، دقت توزین/میکس، pellet quality و backtest فارم.
- [ ] استقرار میزبانی‌شده، secrets/CORS و URL عمومی؛ فعلاً deployment manifest/host فعال وجود ندارد.
- [ ] بازبینی مستقل متخصص تغذیه و تأیید release.

**تصمیم:** Automated QA = PASS؛ synthetic strain/phase solver QA = PASS؛ production feeding = **NO-GO**. PR #4 Draft بماند؛ موتور قدیمی حذف نشود؛ branch fix بدون reconciliation ادغام نشود.


## Checkpoint اصلاح و ممیزی 2026-12-13 — آخرین وضعیت

### تکمیل‌شده روی revision آزمون‌شده
- [x] تست regression مرز سنی Cobb 800: روز 50 بدون منبع می‌ماند و phase از روی روزهای مجاور حدس زده نمی‌شود.
- [x] تست fail-closed برای Ross 308 AP، Hubbard REDBRO و Hubbard MINI؛ هیچ پروفایل نزدیک جایگزین نمی‌شود.
- [x] تست source/table و دامنه سنی اختصاصی Arian 1399؛ DIG_LYS بعد از روز 45 و TOTAL_LYS بعد از روز 42 رد می‌شوند.
- [x] گزارش ممیزی strain/connectivity با آخرین CI و محدودیت‌های واقعی به‌روزرسانی شد.
- [x] سند اتصال v1.6.3 اصلاح شد: اتصال route/UI و parity fixture مشخص است و از آزمون واقعی lot/tenant و آمادگی production تفکیک شده است.
- [x] Root CI روی commit `51dfc2b90a90ba58f9d99fa302aafe30dbde7e86`: Backend 947، Frontend 63، Playwright 2؛ archive integrity، HiGHS WASM smoke، PWA/offline، OpenAPI و Docker build/smoke موفق.
- [x] Vendor workflow روی همان commit: active backend 947، v1.6.3 core 472، Iran ingredient bank 5؛ bundle validators و Docker build موفق.
- [x] Supabase local migration reset/history check موفق؛ این نتیجه به معنی اعمال migration روی Supabase زنده نیست.

### کارهای مسدودکننده که هنوز نباید به‌صورت انجام‌شده علامت بخورند
- [ ] E2E احراز هویت‌شده با دو tenant/دو حساب و داده lot/COA/assay/price واقعی.
- [ ] اتصال و اجرای migrationهای شاخه روی Supabase زنده پس از drift review و تأیید سازگاری؛ در حال حاضر اجرا نشده‌اند.
- [ ] ورود و تأیید علمی داده‌های lot و ingredient-use policy واقعی؛ شمار approved/operational در آخرین snapshot صفر است.
- [ ] تکمیل adapter مستقل Hubbard Efficiency Plus و Arian با حفظ ratio/energy/digestibility basis منبع؛ هیچ تبدیل یا relabeling ضمنی مجاز نیست.
- [ ] اتصال رسمی مسیر مستقل Indian River به workflow و تست‌های API/UI.
- [ ] پروفایل‌های مستقل و منبع‌دار برای Ross 308 AP، Ross 708، Hubbard EDGE، Hubbard REDBRO، Hubbard MINI و Arbor Acres Plus S؛ در نبود سند معتبر fail-closed باقی بمانند.
- [ ] مدل و آزمون مستقل premix، added vitamins/minerals، enzyme matrix و minimum weighable dose؛ تا آن زمان پروفایل دارای added-supplement spec قابل آزادسازی نیست.
- [ ] آزمون batch scale، mixer CV، micro-dosing، feed-mill constraints و validation واقعی فارم.
- [ ] آزمون iOS Safari/Android و offline multi-device acceptance.
- [ ] بازبینی مستقل و امضای release توسط متخصص تغذیه طیور.

**Release gate همچنان NO-GO.** Automated CI PASS به معنی تأیید علمی/میدانی یا مجوز تولید نیست. این checkpoint جایگزین یا بازنویسی تاریخچه قبلی نیست و فقط وضعیت آخرین revision را ثبت می‌کند.


## Checkpoint CI و head شاخه — 2026-12-13 (تکمیل شواهد)

- آخرین commit دارای اجرای کامل کد و آزمون: `834573d6c306aa8b070057f493c6e8008a2b1b9a`.
- Root CI run `49032950306`: Backend/API **948 passed**؛ Frontend Vitest **63 passed**؛ Playwright **2 passed**؛ archive integrity، OpenAPI، npm audit، Docker build و hardened-container smoke موفق.
- Vendor workflow run `49032950290`: core-engine **472 passed**؛ Iran ingredient bank **5 passed**؛ bundle validator و Docker image موفق؛ Supabase migration reset/history روی دیتابیس محلی تازه موفق.
- Jobهای هر دو workflow در GitHub با conclusion=success بسته شده‌اند.
- commit بعدی `7b466a11d54e88b0525a6f0c92ea0635964ba86f` فقط سند وضعیت اتصال را تغییر داده است؛ PR workflow run `49033318406` با conclusion=`action_required` بسته شده و برای این commit اجرای کامل مجدد CI قابل استناد نیست. بنابراین اعداد بالا به commit `834573d...` تعلق دارند، نه head فعلی.
- PR #6 همچنان Draft/Open/Unmerged است. وضعیت تولید همچنان NO-GO؛ هیچ ادعای اجرای migration روی Supabase زنده، E2E دو-tenant، تأیید سویه‌ها یا آمادگی کارخانه‌ای وجود ندارد.


## Checkpoint ممیزی مرحله پنجم — 2026-12-15

### اصلاحات فنی و رگرسیون‌های افزوده‌شده
- [x] تطبیق مستقل هزینه بازسازی‌شده جیره با objective_cost_per_kg و objective_value حل‌گر؛ تطبیق نام تابع هدف، ارز، سقف هزینه و مجموعه شناسه مواد اولیه.
- [x] اعتبارسنجی عددی ورودی‌های سقف هزینه با tolerance نسبی مقیاس‌پذیر و رد NaN/Inf/boolean.
- [x] ارسال phase_code انتخاب‌شده از UI به Requirement Resolver؛ جلوگیری از انتخاب requirement متعلق به فاز دیگر.
- [x] عدم تبدیل advisory target_value به کران سخت LP؛ نگاشت lower_value و upper_value به‌صورت مستقل.
- [x] اصلاح تشخیص infeasibility برای ratio-only constraints، اعمال صحیح ratio_scale، پشتیبانی از maximum_ratio و کنترل مقادیر/حدود نامعتبر.
- [x] افزودن regression test برای ratio-only feasible band، تعارض maximum-ratio و اعتبارسنج مستقل upper-bound.
- [x] ثبت اصلاح تشخیص ratio در Overlay نسخه‌دار Vendor و بازسازی هر دو لایه Manifest؛ آرشیو canonical اصلی دست‌نخورده باقی ماند.
- [x] اصلاح assertion آزمون API برای قرارداد واقعی candidate persistence (final_inclusions).

### شواهد آزمون
- Root CI run 49582625334 روی revision 1bc99bdc7ad606ad10de83ee601ec73065da0e12: SUCCESS؛ Backend **1007 passed**، Frontend/Vitest **63 passed**، Playwright **2 passed**؛ OpenAPI، PWA، HiGHS WASM، Docker build/smoke و archive integrity موفق.
- Vendor workflow run 49582598096: SUCCESS؛ active backend **1007 passed**، isolated v1.6.3 core engine **486 passed**، Iran ingredient bank **7 passed**؛ overlay/root/core manifests، source/SQL validators و Docker image موفق.
- Supabase local migration workflow در همان Vendor run: SUCCESS؛ reset، اعمال migrationها و بررسی schema/history روی دیتابیس محلی تازه موفق.
- Vendor bot commit 80c543fda8fc6be1a987682c61b3796c67be0cad بسته runtime و Manifestهای به‌روزشده را ثبت کرد.
- Root CI برای bot commit با conclusion=action_required اجرا نشد؛ بنابراین شواهد Root CI فوق به revision 1bc99bd... مربوط است، نه commit bot. این تفاوت باید در handoff حفظ شود.

### تصمیم و محدودیت
- ممیزی خودکار موتور، API، ratio diagnostics، independent validation، rounding gate، فرانت‌اند و بسته مستقل v1.6.3 برای revision آزمون‌شده: **PASS**.
- این نتیجه به معنی تأیید جیره برای مصرف فارم یا release تولیدی نیست. تا تأیید علمی/حقوقی منبع و requirement، approval سیاست مصرف مواد اولیه، tenant/lot/COA/assay/price واقعی، E2E دو-tenant، آزمون آفلاین دستگاه واقعی، feed-mill validation و امضای مستقل متخصص تغذیه، **Production = NO-GO** باقی می‌ماند.


## شروع مرحله ششم — امنیت و یکپارچگی عملیاتی — 2026-12-15

### زیرمرحله 6-A: مرز Tenant، Lot و Persistence
- [x] اعتبارسنجی UUID مربوط به tenant و lot پیش از هر Service Role query؛ canonicalization و رد شناسه‌های تکراری پس از normalization.
- [x] Regression tests برای tenant نامعتبر، Lot ID تزریقی، شناسه‌های تکراری و اطمینان از عدم ساخت DB client پیش از validation.
- [x] آزمون query scope: lot، assay و price با tenant_id احراز‌شده و lot UUID استانداردشده فیلتر می‌شوند.
- [x] رد tenant_id ارسالی از payload کاربر در API؛ tenant و actor ذخیره‌سازی از TenantPrincipal گرفته می‌شوند.
- [x] Migration جدید persistence را به عضویت فعال actor در همان tenant مقید می‌کند؛ برای candidate_only نقش owner/nutritionist الزامی است و analysis برای سایر اعضای فعال مجاز می‌ماند.
- [x] در persistence هر خط candidate باید lot_id داشته باشد و lot با همان tenant و ingredient_id، وضعیت verified، عدم حذف و COA تأییدشده (در صورت وجود) تطبیق داشته باشد؛ حداقل یک assay تأییدشده و superseded‌نشده نیز الزامی است.
- [x] Trigger دیتابیس برای sync_operations، actor را به عضویت فعال در همان tenant مقید می‌کند.
- [x] آزمون‌های static SQL، parse migration و reset کامل Supabase محلی.

### شواهد آزمون زیرمرحله 6-A
- Root CI run 49586298083 روی revision 1f8be3341119cc7e222274da4861032acfdf26f4: SUCCESS؛ Backend **1014 passed**، Frontend/Vitest **63 passed**، Playwright **2 passed**؛ OpenAPI، PWA، HiGHS WASM، Docker build/smoke و archive integrity موفق.
- Vendor workflow run 49586283227: SUCCESS؛ isolated v1.6.3 core engine **486 passed**، Iran ingredient bank **7 passed**، source manifests، vendor SQL و Docker image موفق.
- Supabase local migration check در همان Vendor run: SUCCESS؛ تمام migrationها روی دیتابیس محلی تازه اعمال و migration history/schema بررسی شد.
- زیرمرحله 6-A برای کد و آزمون خودکار: **PASS**.

### ادامه مرحله ششم — موارد باز
- [ ] E2E با دو tenant واقعی و دو کاربر JWT واقعی؛ اثبات عدم خواندن/نوشتن بین tenantها در API و Service Role مسیرها.
- [ ] آزمون واقعی Storage RLS برای COA: upload/read/update با نقش‌های مجاز و رد tenant/role نامجاز.
- [ ] آزمون idempotency و revoked-membership replay در sync؛ آزمون conflict و tombstone روی Supabase واقعی/محلی.
- [ ] آزمون race بین تغییر assay cohort، قیمت و اجرای formulation؛ اطمینان از رد snapshot کهنه.
- [ ] آزمون offline/outbox روی دستگاه و reconnect واقعی؛ بررسی retry، duplicate، conflict و tombstone.
- [ ] تأیید واقعی feed-mill و امضای مستقل علمی/عملیاتی قبل از هر release.

Production همچنان **NO-GO** است تا داده واقعی tenant/lot/COA/assay/price، آزمون‌های دو-tenant و offline واقعی، و تأیید علمی/حقوقی و feed-mill تکمیل شوند.


### زیرمرحله 6-B: اصلاح replay همگام‌سازی و ایمنی ذخیره کاندیدا — 2026-12-15
- [x] ایراد یافت‌شده در ممیزی عمیق: trigger روی `sync_operations` فقط هنگام INSERT اجرا می‌شد؛ بنابراین replay یک operation_id قدیمی پس از لغو عضویت می‌توانست قبل از trigger به idempotency lookup برسد.
- [x] افزودن RPC محافظ `adineh_apply_sync_batch_guarded` که عضویت فعال actor در همان tenant را **پیش از فراخوانی RPC قدیمی و پیش از idempotency lookup** دوباره بررسی می‌کند.
- [x] تغییر Backend برای فراخوانی RPC محافظ؛ مسیر API دیگر RPC قدیمی را مستقیم صدا نمی‌زند.
- [x] افزودن آزمون ترتیب guard-before-delegation و آزمون واحد انتخاب RPC محافظ.
- [x] افزودن کنترل دیتابیسی برای inclusion fraction هر خط candidate: مقدار باید finite و در بازه (0,1] باشد؛ سپس mass balance کل کنترل می‌شود.
- [x] رفع ناسازگاری lot اختیاری در API: اگر فرمول محاسباتی معتبر باشد ولی ingredient lot tenant-scoped ارائه نشده باشد، run و snapshot ذخیره می‌شوند اما candidate عملیاتی ساخته نمی‌شود؛ API به‌جای خطای 503، علت عدم ذخیره candidate را صریح برمی‌گرداند.
- [x] افزودن regression test برای مسیر بدون lot و آزمون‌های Storage COA: bucket خصوصی، دسترسی tenant-scoped، نقش‌های مجاز upload و create-only بودن object.
- [x] افزودن آزمون اینکه جایگزینی COA، وضعیت review و verification قبلی محموله را باطل و review جدید را pending می‌کند.

### وضعیت CI پس از اصلاحات 6-B
- Revision فعلی: `f65c702553b8a4783b0427dfb6ba479958688a9b`.
- Root CI run: `49594413842` — در حال اجرا هنگام ثبت این checkpoint.
- Vendor CI run: `49594391784` — در صف/در انتظار اجرا هنگام ثبت این checkpoint.
- تا دریافت conclusion نهایی این revision، اصلاحات 6-B از نظر کد انجام‌شده‌اند اما از نظر CI هنوز PASS اعلام نمی‌شوند.

### موارد باز برای بستن مرحله ششم
- [ ] اجرای CI نهایی روی آخرین revision و رفع هر failure تا سبز شدن تمام workflowها.
- [ ] E2E با دو tenant واقعی و دو JWT واقعی؛ اثبات جداسازی خواندن/نوشتن در مسیرهای API و Service Role.
- [ ] آزمون واقعی Storage RLS با دو tenant و نقش‌های owner/nutritionist/lab_technician/viewer.
- [ ] اجرای integration test واقعی برای replay پس از revoked membership، idempotency، conflict و tombstone.
- [ ] آزمون race بین assay cohort، قیمت و اجرای formulation و رد snapshot منقضی.
- [ ] آزمون offline/outbox روی دستگاه واقعی و reconnect.
- [ ] feed-mill validation و تأیید مستقل علمی/عملیاتی.


### نتیجه نهایی آزمون‌های خودکار مرحله ششم — revision `cbda037653f67eecf0e67b3cda8628af7491ba2f`
- Root CI run `49599015772`: **SUCCESS**.
  - Backend: **1020 passed**.
  - Frontend/Vitest: **63 passed**.
  - Playwright: **2 passed**.
  - OpenAPI export/validation، Compose validation، production API Docker build و hardened-container smoke test: موفق.
  - PWA build، service-worker/manifest validation، HiGHS WASM smoke test: موفق.
  - Archive/scientific asset integrity و compilation: موفق.
- Vendor run `49599015766`: **SUCCESS**.
  - Active backend suite: **1020 passed**.
  - Isolated v1.6.3 core engine: **486 passed**.
  - Iran ingredient bank: **7 passed**.
  - Source manifests، vendor SQL validation، runtime packaging و production Docker image: موفق.
- Supabase local migration run `49599015766`: **SUCCESS**.
  - اجرای همه Migrationها و Seedها روی دیتابیس تازه: موفق.
  - Migration history/schema verification: موفق.
  - pgTAP: **8 tests passed** در دو فایل `stage6_rls_isolation.test.sql` و `stage6_tenant_guards.test.sql`.
  - آزمون‌های دو Tenant در RLS خواندن، عضویت فعال، نقش candidate persistence، رد عضو غیرفعال و guard همگام‌سازی: موفق.
- زیرمرحله‌های 6-A، 6-B و 6-C برای آزمون خودکار و دیتابیس محلی: **PASS**.

### مرز تأیید و تصمیم انتشار
- [ ] دو کاربر Supabase واقعی با JWT واقعی در دو tenant مستقل؛ آزمون end-to-end روی پروژه متصل و واقعی.
- [ ] Storage RLS واقعی برای upload/read با tenantهای جدا و نقش‌های مجاز/غیرمجاز؛ آزمون محلی فعلی سیاست‌های Storage را از نظر ساختار بررسی کرده ولی upload/read واقعی Storage را اجرا نکرده است.
- [ ] replay و conflict/tombstone با دو دستگاه واقعی و revoked membership روی پروژه عملیاتی.
- [ ] race واقعی بین assay cohort، قیمت و اجرای formulation؛ رد snapshot کهنه با داده زنده.
- [ ] offline/outbox و reconnect روی دستگاه واقعی.
- [ ] تأیید feed-mill، کنترل تطبیق جیره‌های استاندارد breeder در سناریوهای همه سویه‌ها/جنس‌ها و امضای مستقل علمی/عملیاتی.

**تصمیم:** کد و آزمون‌های خودکار Root/Vendor/Supabase در revision بالا PASS هستند؛ اما انتشار production همچنان **NO-GO** باقی می‌ماند تا آزمون‌های متصل/واقعی، feed-mill و تأیید مستقل تکمیل شوند.


### اتصال به Supabase عملیاتی — بررسی 2026-12-15
- پروژه متناظر با اپلیکیشن در حساب متصل Supabase شناسایی شد: `dradinehvand feed`، ref `rizjpwmyvxvtbyzcnnvr`، region `eu-central-2`، وضعیت `ACTIVE_HEALTHY`.
- دریافت metadata پروژه موفق بود؛ اما ابزارهای read-only دیتابیس برای `list_migrations` با خطای PostgreSQL `28P01 password authentication failed` برای نقش‌های اتصال read-only/postgres مواجه شدند.
- هیچ SQL یا migration روی پروژه عملیاتی اجرا یا تغییری اعمال نشد.
- برای تکمیل 6-D باید اتصال Supabase دوباره authorize/repair شود؛ پس از آن ابتدا فقط فهرست migrationها، schema، RLS/Storage policies و advisors به‌صورت read-only بررسی می‌شوند، سپس آزمون کنترل‌شده دو-tenant اجرا خواهد شد.


## Checkpoint بازآزمایی staging مرحله ششم — 2026-12-16

### گیت مستقیم دیتابیس — PASS
- اتصال مستقیم PostgreSQL برقرار شد؛ علت اختلاف staging با CI، عقب‌بودن migration history بود: ۸۰ migration در staging در برابر ۸۵ migration در زنجیره فعلی.
- پنج migration از 2026-12-10 تا 2026-12-15 به‌ترتیب از همان branch اعمال شدند؛ migration history اکنون ۸۵ است.
- RLS: ۳۶/۳۶ جدول public و ۳۲/۳۲ جدول مورد انتظار مرحله ۶.
- Policy: هر ۲۱ جدول حساس دارای policy.
- RPCهای engine persistence و guarded sync: SECURITY INVOKER، بدون EXECUTE برای anon/authenticated و مجاز فقط برای service_role.
- Trigger `sync_operations_actor_membership_guard` فعال.
- Security Advisor و Health Advisor: بدون finding.
- Root CI run `49623175840`: چهار job اصلی SUCCESS؛ سه فایل pgTAP و ۷۱/۷۱ تست موفق.

### آزمون رفتاری مستقیم staging — PASS در محدوده SQL
- جداسازی خواندن lot بین دو tenant با role/claim شبیه‌سازی‌شده.
- رد non-member و inactive-member در sync و engine persistence.
- same-actor idempotent replay موفق؛ cross-actor replay رد شد.
- trigger درج sync برای actor غیرعضو را رد کرد.
- lab technician مجاز به analysis و غیرمجاز برای candidate است.
- candidate با lot متعلق به tenant دیگر یا lot فاقد assay تأییدشده رد شد.
- analysis موفق audit event ایجاد کرد؛ UPDATE/DELETE روی engine run رد شد.
- همه fixtureها rollback شدند؛ post-check: صفر tenant، membership، lot، assay، sync operation، engine run، candidate و audit event آزمایشی.

### موارد باز واقعی — مانع بستن کامل Stage 6
- [ ] دو کاربر و دو JWT واقعی در دو tenant مستقل؛ آزمون E2E API و Service Role.
- [ ] upload/read واقعی COA از Storage API با tenant و نقش‌های مجاز/غیرمجاز؛ بررسی فعلی فقط policy و bucket metadata بود.
- [ ] conflict، tombstone و revoked-membership replay با دو دستگاه/کلاینت واقعی.
- [ ] race واقعی assay cohort / price / formulation و رد snapshot کهنه.
- [ ] offline/outbox و reconnect روی iOS/Safari و Android واقعی.
- [ ] feed-mill validation و تأیید مستقل علمی/عملیاتی.

**نتیجه:** زیرگیت SQL/security روی staging بسته شد؛ کل Stage 6 هنوز IN PROGRESS است تا موارد بالا پاس شوند. Production همچنان NO-GO. Stage 7 هنوز شروع نشده و در tracker فعلی تعریف/معیار پذیرش مستقل برای آن ثبت نشده است؛ از ساختن دامنه حدسی برای Stage 7 خودداری شود.


### تکمیل آزمون‌های تراکنشی تکمیلی staging — 2026-12-16
- [x] Sync conflict با base_version کهنه؛ ثبت status=conflict.
- [x] Tombstone منطقی lot با base_version صحیح؛ deleted_at و record_version بررسی شد.
- [x] Idempotent replay tombstone برای همان actor؛ بدون تغییر دوم روی lot.
- [x] رد replay پس از revoked membership، قبل از idempotency lookup.
- [x] Storage RLS در سطح storage.objects با claim شبیه‌سازی‌شده: owner insert، رد viewer insert، رد cross-tenant path، جداسازی read، نبود update policy و محافظت trigger در برابر delete مستقیم SQL.
- [x] هم‌زمانی دو ثبت قیمت و یک assay review روی lot واحد؛ هر سه موفق، ترتیب قیمت‌ها بدون overlap، یک قیمت active و audit event assay ثبت شد.
- [x] Post-check پس از cleanup: هیچ fixture آزمایشی در auth.users، tenant، membership، lot، assay، price، sync، storage، engine_run یا audit باقی نماند.

**مرز:** این‌ها آزمون SQL/RLS با claim شبیه‌سازی‌شده‌اند، نه JWT واقعی یا Storage HTTP API. Race اجرای formulation هم‌زمان با تغییر assay/price هنوز آزمون نشده است. موارد واقعی JWT، Storage API، دو دستگاه، offline/reconnect، formulation stale-snapshot و feed-mill/scientific sign-off همچنان مانع بستن کل Stage 6 هستند.


### افزودن E2E مبتنی بر JWT واقعی و Storage HTTP — 2026-12-16
- [x] اسکریپت `supabase/tests/stage6_http_e2e.py` اضافه شد: ساخت سه کاربر disposable از Auth Admin، ورود با password و دریافت JWT واقعی محلی، ساخت دو tenant، آزمون PostgREST RLS و Storage API upload/download با roleهای owner/viewer و دو tenant، سپس cleanup.
- [x] Job مرحله ششم در `.github/workflows/ci.yml` پس از `supabase test db` اجرای این اسکریپت را فراخوانی می‌کند.
- [ ] اجرای این workflow روی commit `4be05cdd89f703664c6a3753d7401b4e1de0111c` هنوز در GitHub Actions قابل مشاهده نیست؛ این E2E تا دریافت نتیجه run، **PENDING / NOT PASS** است. نتیجه SQL role/claim simulation جایگزین این تست HTTP نمی‌شود.


---

## تثبیت نقشه راه رسمی ۱۲ مرحله‌ای و اصلاح شماره‌گذاری — 2026-12-16

نقشه راه زیر، مرجع رسمی شماره مراحل است و بر هر عنوان موقت/قدیمی داخل checkpointها اولویت دارد:

1. ساختار پروژه، بسته‌ها، نسخه‌ها، وابستگی‌ها و یکپارچگی فایل‌ها
2. داده‌های علمی، نیازهای سویه‌ها، جنس‌ها، سن‌ها و واحدهای تغذیه‌ای
3. Resolver، پروفایل‌ها، نگاشت مواد مغذی و Adapter
4. بانک مواد اولیه ایران، کیفیت داده، آنالیزها و قابلیت اعتماد منابع
5. موتور ریاضی و حل‌کننده LP، قیود، تابع هدف و پایداری عددی
6. اعتبارسنج مستقل، تراز مواد مغذی و اثر گردکردن
7. کارگاه جیره‌نویسی دستی، تحلیل فرمول و بهینه‌سازی مجدد
8. چندجیره‌ای، چندمخلوطی، Robust Formulation و مدیریت موجودی
9. پیش‌استارتر، رشد جبرانی، مکمل‌ها و پیش‌مخلوط‌ها
10. API، پایگاه داده، مهاجرت‌ها، امنیت، RLS و جداسازی مشتریان
11. رابط فارسی، تقویم، PWA، آفلاین، همگام‌سازی و تجربه کاربری
12. آزمون سرتاسری، سناریوهای واقعی فارم، آزمون فشار، ممیزی نهایی و بسته انتشار

### اصلاح وضعیت Stage 6 رسمی
- [x] اعتبارسنج مستقل در Backend و آزمون‌های مستقل؛
- [x] بررسی mass balance و قیدهای inclusion/nutrient؛
- [x] اعتبارسنجی مجدد پس از rounding و جلوگیری از پذیرش خروجی نقض‌کننده قید؛
- [x] آزمون‌های regression برای نسبت‌ها، upper-only/lower-only، خطاهای عددی و rounding repair؛
- [x] شواهد CI روی revision آزمون‌شده: Root run 49599015772، Backend 1020 passed، Frontend 63 passed، Playwright 2 passed؛ Vendor core engine 486 passed و بانک مواد اولیه 7 passed.
- [x] Stage 6 رسمی از نظر پیاده‌سازی و آزمون خودکار کد: **PASS** در revisionهای دارای شواهد بالا. این PASS به معنای تأیید علمی/میدانی یا Production approval نیست.

### بازشماری اصلاحات امنیتی قبلی
بخش‌هایی که در checkpointهای 2026-12-15/16 با عنوان «مرحله ششم — امنیت و یکپارچگی عملیاتی» ثبت شده‌اند، از نظر نقشه راه رسمی متعلق به **Stage 10** هستند، نه Stage 6. هیچ سابقه‌ای حذف نمی‌شود؛ عنوان‌های قدیمی صرفاً از این تاریخ به‌عنوان برچسب موقت/اشتباه شماره‌گذاری شناخته می‌شوند.
- Stage 10: SQL/RLS و آزمون‌های staging انجام‌شده‌اند؛ JWT واقعی staging، Storage HTTP واقعی staging، دو دستگاه واقعی، offline/reconnect، race formulation در برابر تغییر assay/price و feed-mill/scientific acceptance هنوز باز هستند.
- CI run 49654276773 (run #2601): archive، backend و frontend موفق؛ job دیتابیس به علت شکست setup Supabase CLI متوقف شد و migration reset/pgTAP/HTTP E2E اجرا نشد. این run، Stage 10 را PASS نمی‌کند.

### آغاز رسمی Stage 7 — کارگاه دستی
- [x] ممیزی اولیه frontend/src/App.tsx، backend/src/adineh/main.py، backend/src/adineh/engine.py و قراردادهای schemas.py انجام شد.
- [x] مشخص شد API و موتور Analyze Exact Formula در Backend موجودند، اما UI فعلی فقط مشخصات پیش‌نویس و مسیر Candidate/LP را ارائه می‌کند؛ بردار inclusion دستی و گردش‌کار مستقل تحلیل فرمول در UI کامل نیست.
- [x] اصلاح شد: target_value مشورتی دیگر در مسیر offline به lower/upper سخت LP تبدیل نمی‌شود؛ helper مستقل و regression tests اضافه شدند.
- [ ] افزودن editor واقعی درصدهای مواد اولیه به پیش‌نویس، با کنترل mass balance و عدم normalize خاموش.
- [ ] اتصال UI به POST /v1/rations/analyze و نمایش نتایج بدون تغییر inclusion یا فراخوانی solver.
- [ ] افزودن اقدام مستقل Re-optimize که Candidate جدید بسازد و فرمول دستی/version والد را دست‌نخورده نگه دارد.
- [ ] نسخه‌بندی فرمول دستی، snapshot و ارتباط تحلیل/Candidate با نسخه دقیق فرمول.
- [ ] آزمون‌های unit/API/non-mutation/separation/persistence و تست مرورگر RTL.
- [ ] اجرای CI روی helper و regression tests تازه افزوده‌شده.

سند جزئیات و معیار پذیرش: docs/validation/STAGE7_MANUAL_WORKBENCH_AUDIT_2026-12-16_FA.md

**وضعیت:** Stage 7 = IN PROGRESS / NOT PASS. Stage 8 و 9 هنوز شروع نشده‌اند. Production همچنان NO-GO / Candidate-only.


---

## 2026-12-16 — Stage 7 closeout and Stage 8 start (official 12-stage roadmap)

### Stage 7 — PASS (software implementation and automated verification)
- Manual formula editor supports exact percent entry, strict 100% mass balance and no silent normalization.
- Manual formula revisions persist inclusion fractions, exact lot IDs, parent revision and sync state.
- Analyze Exact Formula uses the independent `/v1/rations/analyze` path and does not invoke LP.
- Server re-resolves approved lot assays, prices and inclusion policies; client cannot widen approved ingredient bounds.
- Re-optimize is a separate LP Candidate action. Server verifies the synced parent draft by tenant, draft ID, revision, formula mass balance, ingredient set, exact lot IDs and flock context.
- Backend route tests prove analysis/optimization separation and parent-linked Candidate behavior.
- Supabase migration `20261215223727_stage7_manual_workbench_engine_test_passed.sql` applied to the connected project. `ration_analysis 0.10.3` and `ration_lp 0.10.3` are `test_passed`; `ration_lp_v163_preview 1.6.3+adapter.1` remains `blocked`.
- Final CI run #2642 / ID `49665164184`: SUCCESS. Backend 1032 passed; Frontend 71 passed; Playwright 2 passed; migrations, pgTAP, JWT/PostgREST/Storage HTTP E2E, archive integrity and API image smoke test passed.
- Evidence: `docs/validation/STAGE7_AUTOMATED_TEST_EVIDENCE_2026-12-16_FA.md` and `docs/validation/STAGE7_MANUAL_WORKBENCH_AUDIT_2026-12-16_FA.md`.
- Release remains Research/Beta / NO-GO; test_passed is not scientific or production approval.

### Stage 8 — IN PROGRESS (initial audit complete; implementation not yet passed)
- Official scope: multi-ration, multi-blend, Robust Formulation and inventory management.
- Initial audit found no active API routes or request schemas for multi-ration, multi-blend, robust formulation, stock projection or mixing sheets.
- Current UI has no inventory or multi-ration page.
- Existing `ingredient_lots` has no on-hand quantity, reserved quantity, warehouse/site or expiry fields.
- Connected database has no inventory ledger, reservation, transfer or feed-batch table.
- `feed_mill_constraints`, `formula_candidates`, `formula_lines`, lot/price/assay tables and tenant RLS are available as foundations, not completed Stage 8 features.
- Current offline outbox supports only ingredient_lot, ingredient_lot_price, ingredient_analysis and ration_draft; inventory movements and reservations need idempotent sync and conflict semantics.
- Audit/design document: `docs/validation/STAGE8_MULTI_BLEND_ROBUST_INVENTORY_AUDIT_2026-12-16_FA.md`.
- First implementation sequence: inventory ledger + tenant/site RLS + idempotency + concurrency tests; then offline sync; then multi-ration/multi-blend; then robust scenarios; then stock allocation/projection and mixing sheets.
- Stage 8 has no PASS substage yet. Do not release or claim feed-mill validation before all gates and field tests pass.

