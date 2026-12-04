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
