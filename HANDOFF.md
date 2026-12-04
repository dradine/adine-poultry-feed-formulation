# انتقال کار بین گفتگوها

در شروع هر گفتگوی جدید:
1. مخزن `dradine/adine-poultry-feed-formulation` را بررسی کن.
2. فایل‌های PROJECT_MASTER.md، HANDOFF.md، DEVELOPMENT_LOG.md، DATABASE_STATUS.md، TASK_TRACKER.md و DECISIONS.md را بخوان.
3. آخرین commit، branch، workflow/CI، migration و وضعیت واقعی Supabase را بررسی کن.
4. وضعیت واقعی را با اسناد تطبیق بده؛ سند قدیمی را حقیقت قطعی فرض نکن.
5. کارهای انجام‌شده را تکرار نکن؛ کار نیمه‌تمام را با حفظ تغییرات ادامه بده.
6. هر تغییر مهم را در DEVELOPMENT_LOG.md و TASK_TRACKER.md ثبت کن و تصمیم پایدار را در DECISIONS.md بیاور.
7. هیچ رمز، توکن یا داده حساس را در مخزن یا گزارش ننویس.

## وضعیت تحویل اولیه (تاریخی؛ با وضعیت اجرایی جدید در ادامه جایگزین شده است)
- مخزن: https://github.com/dradine/adine-poultry-feed-formulation
- شاخه پیش‌فرض: main
- مخزن در زمان ایجاد این اسناد Public و خالی بوده است.
- هنوز ZIP پروژه تحویل نشده؛ بنابراین سورس، وابستگی‌ها، معماری فعلی و صحت الگوریتم‌ها بررسی نشده‌اند.
- Supabase مستقل پروژه هنوز انتخاب/ایجاد نشده است.
- قدم بعدی: دریافت ZIP، بررسی کامل، سپس تعیین stack و طراحی اجرایی بر مبنای کد واقعی.


## ادامه کار — وضعیت واقعی 2026-12-04 (snapshot تاریخی؛ جزئیات جدیدتر در handoff تکمیلی)
- مخزن: dradine/adine-poultry-feed-formulation
- شاخه فعال: feature/v0.10-foundation
- بسته MVP v0.9 و Developer Handoff v0.8 هر دو از GitHub دریافت و archive inspection انجام شده است؛ شاخه intake/archive-inspection صرفاً آرشیو استخراج‌شده و مرجع بررسی است، نه شاخه انتشار.
- مرجع علمی/قراردادی: فایل‌های continuity v0.8، به‌ویژه Developer_Contract، IMPLEMENTATION_ROADMAP، ENGINE_STATUS، OPEN_GATES، DATA_DICTIONARY و SOURCE_REGISTER.
- Supabase مستقل: project id = rizjpwmyvxvtbyzcnnvr. migration اولیه با نام initial_schema_v0_9_1 اعمال شده است.
- راستی‌آزمایی live DB: 23/23 جدول RLS فعال، 31 policy، 4 trigger، 2 private tenant helper و 7 strain profile seed.
- آخرین commit شاخه: af2f563521b78e02ca7762355c5401d7ec2d4e2d؛ CI مربوط به run 47365081729 برای backend و frontend موفق است.
- پیش‌نویس جیره اکنون در IndexedDB ذخیره و در همان workspace فهرست می‌شود؛ حل‌گر عمداً تا تکمیل profile و matrix معتبر غیرفعال است.
- کلید cache فضای کاری با user_id احراز‌شده namespace شده و با تغییر حساب، workspace قبلی پیش از بارگذاری مجدد پاک می‌شود.
- هیچ service-role key، JWT secret یا credential در مخزن ثبت نشده است.
- ادامه مسیر: (1) تست احراز هویت واقعی و cross-tenant با حساب‌های آزمایشی، (2) sync endpoint idempotent + optimistic concurrency/conflict، (3) tenant-scoped local data، (4) ingestion منبع/نسخه و پروفایل‌های عددی با گیت‌های علمی، (5) persistence و گزارش candidate، (6) آزمون دستگاه و پذیرش کاربر.
- هرگز migration موجود را از نو اجرا نکن؛ تغییرات بعدی باید migration افزایشی جدید داشته باشند.

## handoff تکمیلی — 2026-12-04
- شاخه فعال: `feature/v0.10-foundation`؛ PR #2 همچنان Draft و merge نشده است.
- migrationهای فایل و Supabase با 16 نسخه remote هم‌تراز شدند؛ آخرین migration `20261204162047_executable_market_weight_scopes_and_fk_indexes.sql`.
- DB live: 26/26 public tables دارای RLS، 35 policy، 6 trigger؛ Security Advisor بدون هشدار.
- source registry: 6 source docs، 6 versions، 7 strain profiles، 13 requirement profiles، 1,362 requirement values و 432 supplement specs.
- تمام 13 requirement profiles هنوز draft/partial و license status اسناد unknown است. این یک گیت واقعی است و نباید با دستکاری status دور زده شود.
- resolver اکنون breeder-first است و NASEM فقط per-nutrient fallback با scope محدود است. باندهای market weight شرکت در DB enforce می‌شوند.
- اصلاح query قیمت: `price_source` به جای ستون ناموجود `source_note`.
- FormulationRequest و RationAnalysisRequest digestibility preference را حفظ می‌کنند؛ Backend و HiGHS WASM نسبت nutrient/energy را با LP linearization پشتیبانی می‌کنند.
- Offline Candidate فقط با source preview تأییدشده cache شده، lot synced/verified، COA پذیرفته‌شده، آنالیز approved و قیمت محلی اجرا می‌شود؛ cache منبع 7 روز اعتبار دارد. Offline run فقط در IndexedDB ذخیره می‌شود و باید آنلاین revalidate شود.
- engine_versions در `test_passed` برای commit `c8b50bd9de4153a3cce72af0e73ecec39da4d509` ثبت شده‌اند؛ report hash برابر `a1744543e5edd7a68a7c569ca0825ce76a795e90be609b6cd88cd4e152ccc9ba` است. این به معنی approval علمی/تولیدی نیست.
- CI نهایی run `47379280227` موفق: Backend 189 تست، Frontend 9 تست، TypeScript، PWA build و OpenAPI export موفق.
- هیچ tenant membership، lot، COA، analysis، price، engine_run یا formula_candidate واقعی وجود ندارد؛ تست دو حساب و داده فارم واقعی باز است.
- قبل از merge/release: CI آخرین commit کد `c8b50bd` سبز است؛ برای commitهای مستندات جدید نیز workflow جداگانه بررسی شود. سپس source/coverage/license review انجام شود، مکمل‌ها به مدل LP وصل شوند و end-to-end با دو tenant و lot واقعی تست شود.


## handoff نهایی ممیزی 2026-12-04 — وضعیت برتر از snapshotهای قبلی
- آخرین شاخه: `feature/v0.10-foundation`.
- آخرین commit: `43ab000b52134a533ee3c26967165c06c5e9b0fe`.
- PR #2 همچنان Draft است و merge نشده؛ main عمداً تغییر نکرده است.
- CI روی همین commit در runهای `47394959551` و `47394948853` موفق: backend compileall، 196 pytest، OpenAPI export، frontend typecheck، Vite/PWA build و 10 frontend tests.
- dependency fix: `opentelemetry-api>=1.44,<1.46` برای جلوگیری از ناسازگاری FastAPI 0.165.1 و OpenTelemetry 1.46.
- دو archive ورودی در GitHub موجود و استخراج/بازرسی شدند: Developer Handoff v0.8 (7z، ZIP داخلی و Continuity archive) و MVP Engineering v0.9. گزارش manifest شامل 227 مورد OK و بدون FAIL/ERROR/MISSING است. شاخه `intake/archive-inspection` فقط snapshot استخراج‌شده و مرجع بررسی است.
- Supabase project `rizjpwmyvxvtbyzcnnvr`: 18 migration remote/local، 26/26 public table RLS، 35 policy، 6 trigger؛ Security Advisor بدون finding.
- مجوزهای client قبلی شامل TRUNCATE/MAINTAIN حذف شدند؛ audit زنده 0 جدول با client TRUNCATE و 0 جدول با client MAINTAIN. مجوزهای لازم برای added_supplement_specs و ingredient_lot_prices اصلاح شدند.
- default ACL برای owner واقعی `postgres` محدود شده و با ساخت/حذف جدول probe در public تأیید شد. همه 26 جدول فعلی owner=postgres هستند؛ supabase_admin default ACL platform-level از role پروژه قابل تغییر نیست، اما هیچ جدول public فعلی supabase_admin-owned نیست.
- صف بازبینی منابع برای owner با `GET /v1/requirements/profiles/review` اضافه شد؛ endpoint فقط metadata را برمی‌گرداند و values عددی را حذف می‌کند.
- NASEM 14-1 فقط Cobb500 early-developing و day 1–56؛ priority=10. NASEM 14-3 فقط male pooled Ross/Cobb و lookup جدول چاپی 0–4,300 g؛ دامنه 108–4,306 g مربوط به رگرسیون مجزاست و پیاده‌سازی نشده؛ priority=20. اگر اولویت برابر یا row overlap باشد، resolver `BLOCKED_AMBIGUOUS_SOURCE` می‌دهد. هیچ‌کدام universal نیستند.
- منبع breeder همچنان اولویت اول است؛ NASEM فقط per-nutrient fallback در scope دقیق است.
- 13/13 requirement profile هنوز draft/partial و license status همه منابع unknown است. 432 added supplement specs جدا هستند و هنوز با composition واقعی premix به LP وصل نشده‌اند. این گیت‌ها نباید با approve ساختگی دور زده شوند.
- tenant membership، lot، COA، analysis، price، engine run و formula candidate واقعی صفرند؛ cross-tenant واقعی و end-to-end با داده فارم هنوز باز است.
- نتیجه: کد و CI فعلی سبز و امنیت پایه سخت‌گیرانه‌تر شده؛ محصول برای تست معماری و ورود داده کنترل‌شده آماده است، اما برای توصیه جیره تجاری/تولیدی production-ready نیست.


## handoff تکمیلی v0.10.1 — 2026-12-04
- آخرین ثبت کد تست‌شده: `d170be0dd8ac210c206c59180e9c5004e0320811`; CI runهای `47394642791` و `47394632839` هر دو سبز.
- Backend: 195 تست؛ Frontend: 10 تست؛ compileall، TypeScript، Vite build و OpenAPI export موفق.
- pip-audit: بدون vulnerability؛ npm audit: صفر vulnerability.
- نسخه‌های مستقیم frontend در package.json دقیق و pinned شده‌اند؛ Vitest 5.1.2 و HiGHS 1.16.0.
- زنجیره Workbox آسیب‌پذیر حذف شد؛ PWA از service worker کوچک و اختصاصی استفاده می‌کند که فقط app shell و فایل‌های ثابت/HiGHS را precache می‌کند و API/Auth/Storage را cache نمی‌کند.
- migration جدید `20261204181029_register_engine_v0101.sql` اجرا شد؛ 18/18 migration محلی و remote.
- `ration_analysis@0.10.1` و `ration_lp@0.10.1` با وضعیت `test_passed` و report hash ثبت شدند؛ این وضعیت به معنی production approval نیست.
- گزارش CI: `docs/validation/CI_2026-12-04_v0.10.1.md`.
- هشدارهای غیرمسدودکننده: Vite درباره externalized شدن `node:module` در package highs؛ Starlette درباره deprecation استفاده httpx در TestClient. اجرای واقعی WASM و offline PWA در browser/device هنوز تست نشده.
- گیت‌های علمی/حقوقی همچنان باز: 13 profile draft/partial، license unknown، 432 supplement spec بدون composition واقعی premix برای LP؛ tenant و lot واقعی صفر.


## آخرین CI پس از engine registry — 2026-12-04
- Commit کد/مهاجرت: `43ab000b52134a533ee3c26967165c06c5e9b0fe`.
- Runهای `47394959551` و `47394948853` هر دو سبز: backend 196 tests، frontend 10 tests.
- npm audit: 0 vulnerabilities؛ pip-audit: no known vulnerabilities.
- 18 migration محلی و Supabase با هم تطبیق دارند.
- engine_versions شامل 0.10.1 برای ration_analysis و ration_lp است؛ test_passed، نه production-approved.


- گزارش CI پس از migration registry و تست 196تایی: `docs/validation/CI_2026-12-04_post_registry.md`; SHA-256: `ff7ad3657b4eb86b09fea891af86d8befabf90e6c72e2cd689c7a9015063663b`.


- Remaining reproducibility gate: frontend/backend lockfiles are not yet committed. Direct frontend dependencies are pinned and CI audits dependencies, but transitive resolution is not fully deterministic until lockfiles are added.


## handoff زنده — 2026-12-04 / snapshot جدید
- مرجع: `feature/v0.10-foundation`؛ PR #2 Draft و merge نشده؛ main تغییر داده نشده است.
- بسته‌های ورودی هر دو بررسی شده‌اند؛ manifest شاخه `intake/archive-inspection`: 227 OK و بدون FAIL/ERROR/MISSING.
- Supabase project `rizjpwmyvxvtbyzcnnvr` در وضعیت ACTIVE_HEALTHY است. 34 migration در GitHub و Supabase با نام/نسخه دقیق تطبیق دارند؛ آخرین version `20261204203138`.
- DB زنده: 26/26 public tables با RLS، 32 policy و 6 public triggers. Supabase Issues checks کامل؛ security finding وجود ندارد؛ 28 unused-index در سطح INFO هستند.
- تمام 13 requirement profile هنوز draft/partial و license status اسناد unknown است. platform_source_reviewers خالی است؛ تأیید منبع جهانی تا تعیین reviewer مجاز نیست.
- سیاست NASEM: 14-1 فقط Cobb500 early-developing؛ 14-3 فقط male pooled Ross/Cobb، جدول چاپی 0–4,300 g؛ regression domain 108–4,306 g research-only و اجرا نشده. هیچ تعمیم به Ross 308 AP، Arbor Acres، Hubbard یا سایر سویه‌ها مجاز نیست مگر منبع breeder منطبق وجود داشته باشد.
- آخرین CI کامل پیش از آخرین اصلاحات: Backend 230 passed، Frontend 12 passed، Playwright 2 passed، HiGHS WASM smoke و offline PWA موفق؛ CI روی آخرین commit‌های تغییر یافته باید تا نتیجه نهایی بررسی شود.
- گیت‌های باقی‌مانده: بازبینی محتوایی/مجوز هر منبع، کامل‌کردن coverage و premix، دو حساب tenant واقعی، lot/COA/analysis/price واقعی، آزمون iOS/Safari و lockfileهای reproducible.
- هیچ tenant membership، lot، analysis، price، engine run یا formula candidate واقعی وجود ندارد؛ بنابراین توصیه تجاری/تولیدی مجاز نیست.


## آخرین CI سبز و اصلاحات دسترسی — 2026-12-04
- commit `4e23adc5d97f364be57ae8336378724d4505287b`، run `47419943382`: Backend 230، Vitest 12 و Playwright 2 همگی موفق؛ Docker image و Compose validation موفق؛ pip-audit و npm audit بدون vulnerability.
- Migration history دقیقاً 34/34 local/remote است؛ آخرین version `20261204203138`.
- API صف review اکنون `can_review` را از RPC محدود به service_role دریافت می‌کند. UI فقط به platform reviewer دکمه تأیید/مسدودکردن نشان می‌دهد؛ owner عادی فقط metadata صف را می‌بیند.
- allowlist platform reviewer صفر است و نباید بدون احراز هویت/تأیید صریح پر شود.


## وضعیت مرجع جدید — 2026-12-05 (این بخش بر یادداشت‌های قدیمی‌تر مقدم است)

### کد و CI
- مخزن: `dradine/adine-poultry-feed-formulation`
- شاخه فعال: `feature/v0.10-foundation`
- commit کد تأییدشده: `1402b2316772ae3bd4147d16ada014417dc96125`
- نسخه نرم‌افزار: `0.10.2`
- PR شماره 2 همچنان Open/Draft است؛ هیچ Merge به main انجام نشده است.
- CI نهایی: run `47426024296`، موفق؛ گزارش و SHA-256: `docs/validation/CI_2026-12-05_v0.10.2.md`، hash برابر `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`.
- Backend: 248 تست؛ Frontend: 19 تست؛ Playwright: 2 تست؛ pip-audit بدون vulnerability؛ npm audit صفر؛ HiGHS WASM و PWA offline موفق؛ Docker image و container health smoke موفق.
- دو آرشیو اصلی از فایل‌های باینری اصلی بررسی شدند: 55 ورودی manifest برای MVP v0.9 و 137 ورودی برای continuity v0.8؛ مجموع 192 hash تأییدشده.

### اصلاحات فنی جدید
- اعتبارسنج مستقل در `backend/src/adineh/validation.py` قرار دارد و محاسبات mass balance، bounds، nutrient/ratio supply و objective را دوباره بررسی می‌کند.
- گردکردن کسر مصرف در Backend و Offline Worker اکنون residual تراز جرمی را فقط در محدوده مجاز مواد اولیه و به‌صورت deterministic توزیع می‌کند؛ اگر اصلاح بدون نقض bounds ممکن نباشد، Candidate نامعتبر می‌ماند و precision/reformulation لازم است.
- وابستگی‌ها با سه lock تثبیت شده‌اند: frontend package-lock، backend development requirements.lock و backend production requirements-prod.lock. Docker از Python 3.11 و نصب hashed runtime استفاده می‌کند.
- Migration `20261204210243_license_gated_numeric_source_reads` روی Supabase اجرا شد. Preview API اعداد منابع draft/unlicensed را redacted می‌کند و RLS خواندن مستقیم آن‌ها را می‌بندد.
- Migration `20261204211310_register_engine_v0102` روی Supabase اجرا شد؛ `ration_analysis@0.10.2` و `ration_lp@0.10.2` با status=`test_passed` ثبت شده‌اند، نه approved.

### Supabase زنده
- Migration history: 36/36 local/remote دقیقاً هم‌تراز؛ آخرین version: `20261204211310`.
- 26/26 جدول public دارای RLS؛ 32 policy؛ 6 trigger؛ Security Advisor بدون finding.
- 6 source docs، 13 requirement profiles، 1,362 requirement values و 432 added-supplement specs؛ تمام پروفایل‌ها/مشخصات هنوز draft و licenseها unknown هستند.
- 27 ingredient catalog item و فقط یک premix entry؛ lot، COA، analysis، price، tenant membership، engine run و formula candidate واقعی صفر.
- COA Storage خصوصی است، سقف 10 MiB و MIMEهای PDF/JPEG/PNG دارد.
- تست role=authenticated پس از migration: صفر numeric rows برای profile/value/supplement draft و 6 ردیف metadata منبع قابل مشاهده.

### گیت‌های باز — NO-GO برای تولید
1. تأیید علمی و حقوقی هر منبع، license تجاری/public-domain و coverage کامل 13 پروفایل.
2. هویت platform reviewer؛ allowlist فعلاً خالی است و نباید بدون تأیید صریح پر شود.
3. ثبت ترکیب واقعی premix، نرخ inclusion، غلظت و COA برای 432 added-supplement specs؛ این مقادیر فعلاً قید LP نیستند.
4. ثبت lot، COA، آنالیز آزمایشگاهی و قیمت معتبر مواد اولیه.
5. ساخت دو tenant واقعی و آزمون live cross-tenant isolation، idempotency، retry و conflict در قطع/وصل اینترنت.
6. آزمون Safari/iOS و Android واقعی، پذیرش sync آفلاین و validation کارخانه خوراک.
7. خانواده‌های تخم‌گذار، مادر، بوقلمون و سایر طیور هنوز پیاده‌سازی/اعتبارسنجی نشده‌اند؛ scope فعلی broiler است.
8. استقرار production و پایش بار/پایداری انجام نشده است.

**قاعده ادامه:** PR شماره 2 Draft باقی بماند و هیچ خروجی Candidate به‌عنوان جیره قطعی یا توصیه تجاری/تولیدی معرفی نشود تا گیت‌های علمی، مجوز، داده و فارم بسته شوند.


## Follow-up branch integration CI — 2026-12-05
- After the engine registry migration, report-hash test and documentation commit, branch head `c2eb067a97f6c0f7920d0dd06170cb32c84b7556` passed GitHub Actions run `47426688781`.
- This integration run includes the registry/report SHA-256 assertion: Backend **249 passed**, Frontend **19 passed**, Playwright **2 passed**; archive integrity 192 entries, pip-audit, npm audit, Docker build and hardened container health smoke all passed.
- The engine registry evidence remains anchored to engine source commit `1402b2316772ae3bd4147d16ada014417dc96125` and report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`; the later commit adds registry/report integration and documentation, not engine logic.


## Independent full-scope audit — 2026-12-05

### Verified against live GitHub and Supabase
- Active branch remains `feature/v0.10-foundation`; PR #2 remains Draft and must not be merged as a production release.
- Current live Supabase project `rizjpwmyvxvtbyzcnnvr`: 36/36 migrations matched at audit start; 26/26 public tables have RLS; 32 policies; six non-internal public triggers; no public SECURITY DEFINER functions; private tenant/reviewer helpers use `search_path=pg_catalog` and are permission-gated.
- Source inventory: 6 source documents, 6 source versions, 7 strain profiles, 13 requirement profiles, 1,362 requirement-value rows and 432 added-supplement rows. All six source licenses remain `unknown`; all 13 requirement profiles and all 432 added-supplement rows remain draft/partial.
- Ingredient catalog has 27 entries, including only one premix. Live tenant, membership, ingredient lot, COA, lab analysis, price, engine run and formula candidate counts are all zero.
- Engine registry still marks v0.10.2 as `test_passed`, not `approved`; its code/report linkage is intentionally pinned to source commit `1402b2316772ae3bd4147d16ada014417dc96125`.

### New code hardening in this audit
- Frontend's two visible version labels were stale at 0.10.0 despite package/API 0.10.2; both now display 0.10.2.
- Ration analysis previously checked 0..1 and mass balance but did not check each ingredient's declared min/max. It now rejects below-minimum and above-maximum inclusions; two regression tests were added.
- Archive CI now additionally compares the checked-in `backend/MANIFEST_SHA256.txt` against the manifest extracted from the original v0.9 archive before verifying all 55 entries. This closes the manifest-copy consistency gap, but is not a full semantic mapping of every archived source file to the current architecture.
- CI for the new code and archive-manifest comparison is pending at the time of this note; do not describe these changes as green until the new run completes.

### Critical scientific/product safety gap discovered
- The UI currently sends `min_inclusion=0` and `max_inclusion=1` for every ingredient. The API replaces ingredient nutrient/cost values from verified lots, but carries those client-supplied inclusion bounds through unchanged. Therefore the optimizer has no authoritative, source-reviewed ingredient-specific inclusion ceilings/floors (e.g. antinutritional/toxicological, processing, species/age and market constraints). The new analysis check validates the declared bounds only; it does not make those bounds scientifically authoritative.
- Before any online candidate can be considered release-ready, implement a versioned, source-backed, approval/license-gated ingredient-use policy table, resolve it server-side by species/production class/strain/sex/age, intersect user/mill bounds with approved policy bounds, include policy provenance in the immutable source manifest, and block when no unique approved policy exists. Do not invent inclusion limits or populate them from generic internet tables without source and scope review.
- The 27-entry ingredient catalog and single premix entry are not a complete commercial formulation matrix. Premix composition, guaranteed analysis, inclusion rates, nutrient contributions, mineral/vitamin coverage, enzyme matrix effects, antinutritional factors, and Iranian supplier-lot variability still require structured data and review.

### Scientific benchmark update
- Official National Academies Press confirms the 10th Revised Edition of *Nutrient Requirements of Poultry* was published in 2026; Table 14-1, 14-2 and 14-3 are in Chapter 14. The source register already identifies the edition and its table-specific limitations. The supplied working PDF is watermarked; keep license status unknown until commercial rights are confirmed.
- Official Ross 2022 nutrition specifications explicitly use SID digestible amino acids and classical available phosphorus definitions, while Cobb 2022 uses AMEn and its own digestible-AA terminology, and Hubbard Efficiency Plus expresses nutrient recommendations per 1,000 kcal ME. Keep these systems separate; no implicit conversions.
- WUFFDA is a University of Georgia least-cost Excel formulation workbook; UffdAu (Pesti et al., Poultry Science 2024, DOI 10.1016/j.psj.2024.103636) combines ingredient matrix, ingredient minimum/maximum bounds, nutrient bounds and prices, with additional worksheets for raw data, energy measures, result visualization and step-function handling of nonlinear responses. Adineh's LP foundation is comparable at the basic linear-programming level, but does not yet implement the broader nonlinear, robust, multi-blend, multi-period and ingredient-policy workflows.

### Release status
- Software verification remains distinct from nutritional validation. No commercial feed recommendation or production release until source licenses/reviews, complete nutrient coverage, ingredient-use policies, real lot/COA/lab/price data, two-tenant RLS tests, offline conflict/retry acceptance, device tests and feed-mill/biological validation are complete.


### Additional NASEM 14-1 data-fidelity finding
- The checked-in `backend/reference/v0_7/data/NASEM_14-1_Lys_lookup.csv` contains 56 daily rows and five numeric series per sex: BW, ME intake, feed intake, SID Lys % diet and SID Lys mg/bird/day.
- Live `requirement_values` stores four series per sex/day (feed intake, SID Lys %, SID Lys mg/day, ME intake) and does not store the BW reference series; BW scope columns are null for these 14-1 rows. This does not alter the current age-based Lys constraint, but it means the complete 14-1 table is not represented in the live normalized requirement table. Preserve BW as a separate non-constraint reference series (or equivalent provenance-backed reference data) before claiming full table-to-database transcription. Do not misuse BW as an LP nutrient or as a hard live-weight filter.


## Reproducibility and scientific data audit — 2026-12-05

### Data/seed corrections completed
- NASEM 2026 Table 14-3: corrected all 33 first-band normalized rows to the printed 0–600 g interval; corrected profile table scope to 0–4,300 g; retained the separate 108–4,306 g SID-lysine regression midpoint domain as research-only/not implemented. The source JSON and SQL seed now match the applied migrations, including the regression-domain metadata and selection notes.
- Refreshed the draft NASEM14_3 normalized-extract SHA-256 from the prior value to `24ab91d2ddb0526df0930f997f815c8de19291dfe8cb164ebcb185d2bada7bb4`; NASEM14_1 hash remained unchanged. A live seed dry-run returned zero new profiles/values, confirming the seed hash now matches live normalized data.
- Added source-data regression tests: all 56 daily NASEM14_1 rows for both sexes are checked against the four normalized series; all 55 NASEM14_3 source rows are checked against 165 normalized values, including nutrient roles and BW bands. The NASEM14_1 BW reference series is still absent from the normalized DB and remains a tracked non-constraint data-fidelity task.
- Added the missing reproducible breeder seed from `data/requirements/breeder_profiles_v1.json` (10 profiles, 749 requirement values, 432 added-supplement rows) and configured both seed files in `supabase/config.toml`; local PostgreSQL major version now matches live PostgreSQL 17.
- Fixed breeder seed idempotency: a unique source-row identity index plus profile-derived scope reconstruction now matches existing normalized rows. A live transaction/rollback seed probe returned 0 inserted profiles, 0 requirement values and 0 supplement rows; the existing 432 rows were not duplicated.
- Live migrations now **39/39 exact match** between GitHub and Supabase. Security Advisor still has no findings; 28 unused-index notices remain informational pending real workload measurements.

### Latest full CI
- Run [47432724820](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47432724820), commit `332028bca8d4687d5bce0b5ea77bca948379258b`: Backend **258 passed**; Vitest **19 passed**; Playwright **2 passed**.
- Archive integrity: 55 original v0.9 entries and 137 v0.8 continuity entries (192 total) passed SHA-256/CRC; checked-in v0.9 manifest matches original ZIP manifest byte-for-byte.
- npm audit: 0 vulnerabilities; pip-audit: no known vulnerabilities; HiGHS WASM smoke, PWA offline reload, Docker build and hardened container health smoke passed.

### Remaining release blockers
- The app currently sends `min_inclusion=0` and `max_inclusion=1` for every ingredient. Server-side optimization still lacks a source-backed, license-cleared, approved ingredient-use policy per species/production class/strain/sex/age. Declared client bounds are not scientific safety limits. Implement and enforce this policy before any production Candidate.
- All six source licenses remain unknown; all 13 requirement profiles and 432 added-supplement rows remain draft/partial. Do not activate numeric values until source review/licensing and complete coverage.
- Ingredient catalog remains 27 entries with one premix. Real ingredient lots, COAs, lab analyses, prices, tenants, memberships, engine runs and formula candidates are still zero.
- Full semantic crosswalk of every historical ZIP/7z file to current source modules remains open; current CI verifies archive integrity, manifests and v0.9 manifest-copy equality.
- Two-tenant RLS acceptance, real offline retry/conflict/network interruption, iOS/Android device testing, feed-mill feasibility, biological validation and production load testing remain open.

**Release decision remains NO-GO; PR #2 stays Draft and unmerged.** Software CI success is not scientific, licensing or production approval.


### Offline sync hardening follow-up — 2026-12-05
- A code review found that a duplicate price operation ID with a different payload (or a mismatched content-addressed COA object) was treated as a retryable pending failure, causing repeated retries instead of a visible conflict.
- Added `SyncConflictError` and a classifier: permanent idempotency/content conflicts now move the outbox operation to `conflict`; transport/permission failures remain pending/retryable. Added two Vitest tests for classification.
- This fixes error classification only. End-to-end acceptance under real network interruption, retry, duplicate payload, server conflict resolution and device storage remains open.
- Latest CI [47433489232](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47433489232), commit `0232083cae27dd7482b60bc7e97055beb216f793`: Backend **258 passed**, Vitest **21 passed**, Playwright **2 passed**; archive 192/192; npm audit 0; pip-audit clean; HiGHS WASM/PWA offline/Docker health smoke passed.
- Non-fatal warnings remain: Vite reports `node:module` externalized from the HiGHS package; PWA and WASM browser tests pass. Node also emits a `punycode` deprecation warning.


## Frontend fail-closed inclusion-policy guard — 2026-12-05
- Added a strict frontend policy parser for ingredient inclusion bounds. It accepts exactly one policy per ingredient only when approval is approved, license is commercial_permitted or public_domain, scope is explicitly matched, bounds are finite and within 0..1, and source version, evidence locator, policy version and scope fingerprint are present.
- Candidate execution is now blocked unless the requirement preview explicitly reports server_enforced_inclusion_policy=true and includes a valid approved policy for every selected ingredient.
- Offline HiGHS bounds and online request bounds are sourced from the approved policy record; the previous hard-coded 0..1 bounds were removed from the candidate request path.
- Missing, draft, unlicensed, ambiguous, out-of-range or scope-mismatched policies fail closed. UI displays a blocking warning.
- This is a frontend safety guard, NOT the complete server-side implementation. Live Supabase inspection confirms no ingredient-use inclusion-policy table or server enforcement currently exists. A modified client could bypass a UI-only gate; therefore production remains NO-GO. Backend/API must independently resolve policy by tenant, species/class, strain/variant, sex, age and ingredient, reject client-authoritative bounds, snapshot policy provenance and add backend/DB regression tests before enabling the response flag.
- Supabase was not modified by this patch. Live DB remains 39/39 migration-aligned; 26/26 public tables RLS-enabled; Security Advisor and Health Advisor clear; Performance Advisor reports 28 informational unused indexes.
- Added frontend unit tests for approved policy acceptance and fail-closed cases: missing, draft, unknown license, scope mismatch, missing provenance, invalid bounds, inverted bounds and duplicate policies. CI verification is pending.


## Backend + Supabase authoritative inclusion-policy enforcement — 2026-12-05
- Added live migrations `20261204221534_ingredient_use_policies`, `20261204221708_ingredient_use_policy_fk_indexes` and `20261204221732_ingredient_use_policy_service_read_only`.
- The new global registry stores ingredient, versioned policy, source-version FK, approval status, scope JSON, SHA-256 scope fingerprint, min/max fraction, evidence locator and supersession link. Scope requires species, production class, strain IDs, sex basis and age range.
- Live table has RLS enabled, one service-role SELECT policy, and service_role has SELECT only (no INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER). anon/authenticated have no table grants. Foreign-key indexes are present. Security Advisor remains clear; no unindexed-FK warning remains for this table.
- Backend loads only approved policies whose source version is approved and whose source-document license is commercial_permitted/public_domain. It verifies the scope fingerprint and exact context match (chicken/broiler, strain, sex, age, optional market class/weight); missing, ambiguous, malformed, unlicensed or out-of-scope policies block the formulation API with HTTP 422.
- Backend ignores client min/max as authority and replaces them with server-resolved bounds before optimization. The server-generated policy manifest is embedded in the FormulationRequest snapshot and returned in requirement resolution. The preview endpoint returns scope-matched policies and a server-enforcement capability flag.
- Frontend now uses only the approved policy bounds, blocks both online/offline candidate execution without policy coverage, and stores the policy manifest with offline candidates.
- Regression tests cover scope, provenance fingerprint, approval/license, ambiguous policies, bounds and missing-policy API guard. Existing requirement-preview tests were updated to mock the new registry dependency.
- Live registry intentionally has **0 policy rows**. No scientifically reviewed/licensed policy values were invented or seeded; therefore no current ingredient is eligible for a real candidate. The safety gate is implemented, but policy population and formal reviewer workflow remain open.
- Latest observed CI run 47436668671 failed only because five pre-existing preview-redaction tests did not yet mock the newly added preview registry call (266 passed, 5 failed). Those mocks were corrected afterward; the latest branch head has not yet received a fresh CI run. Do not mark the new tests green until a fresh run passes.


## Policy authoring/reviewer workflow — 2026-12-05
- Added reviewer-only policy authoring, review queue and approve/block endpoints. Creation always inserts draft; only the platform reviewer workflow can approve or block.
- Added `created_by`, `creation_note`, reviewer/approval metadata, immutable review log, audit events and SECURITY DEFINER RPCs with fixed search_path. Both the API and RPC verify active workspace-owner membership and platform reviewer allowlist membership.
- New policies can supersede an approved policy only when the ingredient and exact scope fingerprint are identical. Approval atomically supersedes the old policy and approves the new one; audit history records both.
- Added policy creation schema validation for exact chicken/broiler scope, strain IDs, sex categories, integer age range, finite market-weight bounds and nonblank evidence/rationale.
- Added docs/data/INGREDIENT_USE_POLICY_SCHEMA.md describing scope, canonical fingerprint, API flow and release gate.
- Current reviewer allowlist and policy registry are empty. No one can author/approve until an authenticated reviewer UUID is verified and bootstrapped by an administrator. No actual numerical policy values have been inserted.
- New migrations: `20261204222336`, `20261204222352`, `20261204222509`, `20261204222630`. Fresh CI for this latest review workflow is pending.


## Final live DB and reviewer API verification — 2026-12-05
- Current live remote migration history: 46 versions; GitHub contains matching versioned migration files.
- Public base tables: 28; RLS enabled on all 28. New policy and review-log tables each have one service_role SELECT policy and no anon/authenticated grants.
- Verified service_role table privileges: SELECT only on both policy tables. Verified RPC privileges: service_role EXECUTE=true; anon/authenticated EXECUTE=false for create/review RPCs.
- Live rows: policy registry 0, review log 0, platform reviewer allowlist 0. No user identity or policy values were seeded.
- Security Advisor and Health Advisor: no findings. Performance Advisor: 38 unused-index INFO notices (expected on an empty/new database); no new unindexed-FK warning for the policy workflow.
- Reviewer API now includes draft creation, review queue and approve/block. Approval checks source approval, normalized-extract hash and license; supersession is exact-scope only and atomic.
- Latest code changes after CI 1052 (reviewer authoring/API and latest schema/tests) require a new CI execution. Do not merge based on CI 1052 alone.


## Policy workflow final hardening — 2026-12-05
- Added DB constraints that restrict the current registry to chicken/broiler, non-empty exact strain/sex arrays, integer inclusive age intervals and finite positive market-weight scope bounds.
- Added a trigger that permits supersession only for an already-approved policy of the same ingredient and identical scope fingerprint.
- Added reviewer-only draft authoring endpoint and paginated review queue; policy creation computes the canonical scope fingerprint server-side. Creation/approval RPCs are service-role executable only and require platform reviewer + active tenant owner membership.
- Latest remote migration history is now 47 versions; all 28 public tables have RLS. Policy/review rows and reviewer allowlist remain empty.
- Fresh CI is still required for these latest constraints, endpoints and tests.


## Final audit metadata integrity migration — 2026-12-05
- Remote migration history is now **48** versions; latest is `20261204223256_ingredient_use_policy_audit_metadata_constraints`.
- Draft policies must have a creator UUID and a nonblank 5–2000 character creation rationale. Review timestamps/actors must be paired; approved/superseded statuses must retain approval actor/time; reviewed/blocked/draft states cannot retain approval metadata. A completed review requires a reviewer note.
- Latest CI run 1094 has passed archive integrity, frontend, backend compile/tests, OpenAPI and Compose checks; production image build and container smoke test are still in progress at this snapshot.


## Canonical strain registry guard — 2026-12-05
- Added migration `20261204223551` (49th remote migration). Every new policy scope must reference existing IDs in `public.strain_profiles`; the database trigger enforces this even if a policy is inserted outside the API.
- Canonical IDs verified live include `ARBOR_ACRES_PLUS`, `ARBOR_ACRES_PLUS_S`, `ARIAN`, `COBB500`, `HUBBARD_EFFICIENCY_PLUS`, `ROSS_308`, and `ROSS_308_AP`.
- Policy registry remains empty; no rows or reviewer identities were inserted. Fresh CI is required for the new trigger migration.


## Final CI acceptance — 2026-12-05
- CI run **1102** on the 49-migration code head passed all three jobs: archive integrity, frontend typecheck/build, and backend. Backend reports **284 passed**; OpenAPI export, production Compose validation, Docker image build and hardened read-only container health smoke test all passed.
- This confirms repository/CI correctness, not scientific approval or production release readiness. Policy registry and reviewer allowlist remain empty; no real ingredient lots/COAs/lab analyses/prices are loaded.


## Latest final-head verification — CI 1107 (2026-12-05)
- CI 1107 passed all three jobs on the final documentation head: archive integrity, frontend typecheck/build, backend. Backend: **285 passed**; OpenAPI export, production Compose validation, Docker image build and hardened container health smoke test passed.
- Final code head before this handoff note: `f44534741f897076c2289ac36c4999e7ea60cfe1`. PR #2 remains Draft/open; temporary QA PR #3 is closed.
- Live Supabase: 49 migrations, 28/28 public tables RLS-enabled, no Security/Health Advisor findings, 38 unused-index INFO notices. Policy rows/review rows/platform reviewer allowlist all remain zero.
- Production NO-GO remains intentional until source license clearance, evidence-backed policy population, verified reviewer bootstrap, real lot/COA/lab/price data and field/offline acceptance.
