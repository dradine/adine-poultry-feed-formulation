# وضعیت پایگاه داده — 2026-12-04 / v0.10

## پروژه فعال
- Provider: Supabase
- Project ID: `rizjpwmyvxvtbyzcnnvr`
- این پروژه مستقل از سامانه واکسیناسیون و سامانه سلامت/پرورش است.
- هیچ service-role key، JWT secret یا credential در GitHub ذخیره نشده است.

## Migration history
- 18 migration در مخزن و 18 migration در Supabase ثبت شده‌اند.
- نام فایل‌های `supabase/migrations` با versionهای ثبت‌شده در Supabase هم‌تراز شده‌اند؛ هیچ migration فایل‌محلیِ اجرا‌نشده یا migration ثبت‌شده فاقد فایل باقی نمانده است.
- آخرین migration: `20261204181029_register_engine_v0101.sql`
- migration قبلی `20261204162047_executable_market_weight_scopes_and_fk_indexes.sql` محدوده وزن هدف را به‌صورت عددی و چهار FK index را ثبت کرد؛ migration `20261204173925_least_privilege_table_grants.sql` privilegeها را سخت‌گیرانه می‌کند.
- migrationهای اعمال‌شده را ویرایش یا دوباره اجرا نکن؛ تغییرات بعدی افزایشی باشند.

## بررسی live ساختار و امنیت
- 26 جدول public؛ هر 26 جدول RLS فعال دارند.
- 35 policy در public.
- 6 trigger غیرسیستمی.
- Security Advisor: بدون هشدار امنیتی فعال در زمان بررسی.
- اصلاح امنیتی مهم: مجوزهای inherited شامل TRUNCATE/MAINTAIN/REFERENCES/TRIGGER از anon و authenticated روی تمام جداول public revoke شد؛ فقط SELECT/INSERT/UPDATE موردنیاز با RLS مجدداً اعطا شد. پس از Migration، audit زنده 0 جدول با client TRUNCATE، 0 جدول با client MAINTAIN و 26/26 جدول دارای RLS را تأیید کرد.
- service_role دسترسی کامل backend-only به جداول دارد؛ added_supplement_specs برای authenticated فقط SELECT و ingredient_lot_prices فقط SELECT/INSERT دارد.
- Performance Advisor: هشدارهای unused index دیده شد؛ با توجه به نبود workload واقعی و صفر بودن محموله‌ها، فعلاً index حذف نشود. هشدار missing-FK-index برای FKهای بررسی‌شده باقی نمانده است.
- دسترسی نوشتن به engine_runs و formula_candidates از مسیر backend کنترل می‌شود؛ browser نباید service-role داشته باشد.

## بانک علمی و رجیستری منابع — شمارش live
- 6 source document و 6 source version.
- 7 strain profile.
- 13 requirement profile.
- 1,362 requirement value.
- 432 added supplement specification.
- 27 ingredient catalog item.

### وضعیت تأیید علمی/حقوقی
- هر 13 requirement profile هنوز `draft` است.
- هر 13 پروفایل coverage `partial` دارند.
- مجوز استفاده منبع‌ها هنوز `unknown` است.
- هیچ پروفایل یا سندی به‌صورت خودکار approved نشده است.
- added supplement specifications هنوز به‌عنوان محدودیت مستقلِ premix در LP نهایی ادغام نشده‌اند؛ به همین دلیل coverage کامل اعلام نشده است.
- تا بررسی محتوای سند، نسخه، scope و license توسط مسئول علمی/حقوقی، تولید جیره از این داده‌ها مسدود می‌ماند.

## سیاست انتخاب منبع
1. نخستین انتخاب، توصیه نسخه‌دار و تأییدشده شرکت اصلاح‌کننده برای سویه/لاین دقیق، جنسیت، سن، وزن هدف، کلاس بازار، سیستم انرژی و digestibility basis منطبق است.
2. اگر شرکت برای یک nutrient مشخص مقدار ندارد، NASEM فقط در دامنه دقیق مجاز برای همان nutrient و همان گله fallback می‌شود.
3. NASEM 14-1 فقط برای Cobb500 early-developing و با دامنه/جنسیت تعریف‌شده در جدول مجاز است.
4. NASEM 14-3 فقط برای گروه نر pooled Ross/Cobb و بازه وزن زنده مندرج در جدول مجاز است؛ عمومی برای همه سویه‌ها یا جنسیت‌ها نیست.
5. اگر هیچ منبع منطبق وجود نداشته باشد، نیازمندی missing/blocked می‌ماند؛ مقدار صفر یا تخمینی ساخته نمی‌شود.
6. رابط کاربری منبع، نسخه، نوع شواهد، locator، وضعیت مجوز و وضعیت تأیید را نشان می‌دهد.

## وزن هدف و انتخاب جدول شرکت
- Ross 308 AP و Arbor Acres Plus: جدول 1 تا 2,000 g؛ جدول 2 از 2,001 تا 3,500 g؛ جدول 3 از 3,501 g به بالا.
- Hubbard Efficiency Plus: باند 1,800–2,200 g و باند 2,201–3,000 g.
- این باندها target market weight هستند و با live weight فعلی پرنده یکی نیستند.
- محدوده‌ها در دیتابیس به‌صورت عددی ذخیره شده‌اند و در resolver اعمال می‌شوند؛ صرفاً توضیح متنی نیستند.

## مواد اولیه، محموله و COA
- Ingredient catalog پایه شامل 27 قلم است.
- جدول‌های lot، قیمت، آنالیز، COA و review workflow ایجاد شده‌اند.
- اصلاح مهم: خواندن قیمت از ستون واقعی `price_source` انجام می‌شود؛ query قبلی به ستون ناموجود `source_note` اشاره می‌کرد.
- مجوزهای لازم برای خواندن مشخصات افزودنی‌ها و sync قیمت lot در Migration least-privilege اضافه شد؛ پیش از آن، این جداول grantهای نامناسب/ناقص داشتند.
- Backend فقط lot تأییدشده، COA پذیرفته‌شده در صورت وجود، آنالیز approved و فعالِ بدون supersession، و قیمت معتبر را برای موتور می‌پذیرد.
- شمارش live در زمان این بررسی: صفر lot، صفر analysis، صفر price و صفر COA؛ بنابراین end-to-end روی داده واقعی فارم هنوز اجرا نشده است.

## موتور و persistence
- چهار engine version ثبت شده‌اند: ration_analysis و ration_lp هرکدام نسخه‌های 0.10.0 و 0.10.1 دارند؛ وضعیت 0.10.1 برابر `test_passed` است، نه approval تغذیه‌ای یا مجوز تولید.
- code commit نسخه 0.10.0: `c8b50bd9de4153a3cce72af0e73ecec39da4d509`؛ نسخه 0.10.1: `d170be0dd8ac210c206c59180e9c5004e0320811`.
- گزارش نسخه 0.10.1: `docs/validation/CI_2026-12-04_v0.10.1.md`؛ SHA-256: `3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402`.
- آخرین CI پس از migration registry: Backend 196 tests، Frontend 10 tests، typecheck/build/OpenAPI موفق در runهای `47394959551` و `47394948853` روی commit `43ab000b52134a533ee3c26967165c06c5e9b0fe`؛ pip-audit بدون vulnerability و npm audit صفر vulnerability.
- engine_runs و formula_candidates هنوز رکورد واقعی ندارند؛ هیچ tenant membership آزمایشی یا run واقعی وجود ندارد.
- تمام خروجی‌ها candidate-only هستند؛ plant feasibility و feed-mill validation انجام نشده‌اند.

## داده‌های واقعی tenant
- tenant memberships: صفر.
- ingredient lots / analyses / prices: صفر.
- engine runs / formula candidates: صفر.
- تست cross-tenant با دو حساب واقعی هنوز انجام نشده است.
- پیش از استفاده واقعی، باید دو حساب و دو workspace آزمایشی ساخته و read/write isolation عملاً بررسی شود.

## نتیجه
ساختار دیتابیس و امنیت پایه برقرار است؛ اما بانک علمی هنوز draft/partial و بدون license clearance است و هیچ lot واقعی وجود ندارد. این پروژه برای تست معماری و ورود داده کنترل‌شده آماده است، نه برای تولید جیره تجاری.


## بازبینی امنیت و migration — 2026-12-04
- Migration `20261204173925_least_privilege_table_grants.sql` روی پروژه زنده اعمال شد.
- local/remote migration history: 18/18.
- RLS: 26/26.
- client TRUNCATE: صفر؛ client MAINTAIN: صفر.
- دسترسی authenticated به added_supplement_specs: فقط SELECT؛ به ingredient_lot_prices: SELECT و INSERT، مطابق policy.
- bucket `ingredient-coa`: خصوصی، سقف 10 MiB، MIME مجاز PDF/JPEG/PNG؛ policy خواندن بر اساس عضویت tenant و نوشتن/به‌روزرسانی بر اساس role.
- Security Advisor: بدون finding؛ Performance Advisor فقط unused-indexهای INFO را گزارش می‌کند. با توجه به صفر بودن workload واقعی، indexها فعلاً حذف نشوند.


## بررسی آخرین CI و default privileges — 2026-12-04
- آخرین commit کد/migration تست‌شده: `43ab000b52134a533ee3c26967165c06c5e9b0fe`.
- دو اجرای CI روی همان commit موفق: backend compileall + 196 pytest + OpenAPI export؛ frontend TypeScript + Vite/PWA build + 10 تست؛ npm audit و pip-audit بدون vulnerability.
- dependency ناسازگار FastAPI telemetry با OpenTelemetry API 1.46 رفع شد؛ نسخه سازگار `opentelemetry-api>=1.44,<1.46` نصب می‌شود (در CI نسخه 1.45.3).
- default privileges مربوط به owner واقعی جداول پروژه (`postgres`) محدود شد؛ تمام 26 جدول public توسط postgres مالکیت دارند و هیچ‌کدام supabase_admin-owned نیستند.
- تست زنده ایجاد/حذف جدول موقت در schema public تأیید کرد جدول جدید ساخته‌شده با owner=postgres، هیچ privilege مربوط به TRUNCATE/MAINTAIN برای anon/authenticated نمی‌گیرد و service_role دسترسی لازم را دارد.
- default ACL پلتفرمی supabase_admin از نقش پروژه قابل تغییر نیست؛ اما هیچ جدول فعلی public متعلق به آن role نیست و migrations پروژه تحت owner=postgres اجرا می‌شوند. در صورت تغییر migration owner در آینده، این فرض باید دوباره بررسی شود.
- صف بازبینی منبع برای owner با API `GET /v1/requirements/profiles/review` اضافه شد؛ این مسیر فقط metadata را برمی‌گرداند و مقادیر عددی خام را حذف می‌کند. non-owner از RLS-approved list استفاده می‌کند.
- resolver منبع در صورت priority متفاوت، اولویت صریح کمتر را انتخاب می‌کند؛ در NASEM 14-1 priority=10 و 14-3 priority=20 است. تساوی priority یا چند row هم‌پوشان باعث BLOCKED_AMBIGUOUS_SOURCE می‌شود، نه انتخاب تصادفی.


## ثبت نسخه موتور 0.10.1 — 2026-12-04
- Migration `20261204181029_register_engine_v0101.sql` روی Supabase اجرا شد؛ local/remote history اکنون 18/18 است.
- `ration_analysis@0.10.1` و `ration_lp@0.10.1` در `engine_versions` ثبت شدند.
- هر دو فقط `test_passed` هستند، نه `approved` یا مجوز توصیه تجاری.
- code_commit: `d170be0dd8ac210c206c59180e9c5004e0320811`.
- test_report_hash: `3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402`.
- گزارش: `docs/validation/CI_2026-12-04_v0.10.1.md`.


## آخرین CI پس از ثبت migration موتور — 2026-12-04
- Commit: `43ab000b52134a533ee3c26967165c06c5e9b0fe`.
- Runهای `47394959551` و `47394948853` هر دو موفق؛ Backend 196 تست، Frontend 10 تست.
- npm audit: صفر vulnerability؛ pip-audit: بدون vulnerability شناخته‌شده.
- Migration history: 18/18 و نام/نسخه local/remote تطبیق دارد.


- گزارش CI پس از migration registry و تست 196تایی: `docs/validation/CI_2026-12-04_post_registry.md`; SHA-256: `ff7ad3657b4eb86b09fea891af86d8befabf90e6c72e2cd689c7a9015063663b`.


## snapshot زنده Supabase — 2026-12-04 (جدیدترین بررسی)
- Project ID: `rizjpwmyvxvtbyzcnnvr`؛ وضعیت `ACTIVE_HEALTHY`؛ PostgreSQL 17.12.0.002؛ region `eu-central-2`.
- Migration history: 34/34 نسخه در Supabase و فایل‌های GitHub دقیقاً هم‌تراز؛ آخرین version `20261204203138`. هیچ migration محلی pending یا remote-only نیست.
- ساختار public: 26 جدول، 26/26 RLS فعال، 32 policy و 6 trigger غیرسیستمی در schema public.
- Supabase Issues: security/performance/health checks کامل. Finding امنیتی گزارش نشد. 28 unused-index در سطح INFO عملکردی دیده شد؛ با نبود workload واقعی فعلاً حذف نشوند.
- Storage bucket `ingredient-coa`: خصوصی، سقف 10 MiB، MIME مجاز PDF/JPEG/PNG.
- رکوردهای واقعی: tenant memberships=0، ingredient lots=0، analyses=0، prices=0، engine_runs=0، formula_candidates=0.
- `private.platform_source_reviewers` فعلاً صفر رکورد دارد. تأیید منبع global علاوه بر owner فعال workspace به reviewer پلتفرمی نیاز دارد؛ این نقش نباید بدون تأیید هویت و مجوز صریح اعطا شود.
- داده علمی: 6 source docs، 6 source versions، 7 strain profiles، 13 requirement profiles، 1,362 requirement values، 432 added supplement specs و 27 ingredient catalog item. همه 13 profile هنوز draft/partial و همه license statusها unknown هستند.
- NASEM 14-1 فقط Cobb500 early-developing و دامنه/جنسیت تعریف‌شده در جدول. NASEM 14-3 فقط male pooled Ross/Cobb و lookup چاپی 0–4,300 g؛ دامنه 108–4,306 g فقط برای رگرسیون مجزا است و در موتور فعال نیست. تعمیم به variant یا سویه دیگر ممنوع است.
- سه اصلاح NASEM با نام‌های تاریخی اصلی و سه اجرای idempotent بعدی در history ثبت شده‌اند؛ هر شش نسخه در فایل‌های migration محلی mirror شده‌اند تا تاریخچه واقعی remote دقیقاً بازسازی‌پذیر باشد. نسخه‌های تکراری SQL تغییری در نتیجه نهایی schema/data ایجاد نمی‌کنند.
- نتیجه: ساختار و امنیت پایه قابل‌قبول است، اما داده واقعی و مجوز علمی/حقوقی وجود ندارد؛ اجرای توصیه تجاری مسدود است.


## آخرین تغییر امنیتی — 2026-12-04
- Migration `20261204203138_platform_reviewer_capability_rpc` اجرا و در GitHub ثبت شد؛ تاریخچه 34/34 دقیقاً هم‌تراز است.
- RPC عمومی `adineh_is_platform_source_reviewer(uuid)` فقط برای service_role قابل اجرا است؛ anon/authenticated هر دو false در privilege check دارند. جدول private reviewer نیز RLS فعال دارد و برای anon/authenticated قابل خواندن نیست.
- allowlist platform reviewer فعلاً خالی است؛ review منبع global عمداً غیرفعال می‌ماند تا هویت reviewer مجاز تأیید شود.


## Live snapshot — 2026-12-05 (supersedes older counts)

- Project: `rizjpwmyvxvtbyzcnnvr`, status ACTIVE_HEALTHY.
- Migration history: **36/36** local and remote versions exactly match; latest `20261204211310_register_engine_v0102`.
- Public schema: **26/26** tables have RLS; **32** policies; **6** triggers.
- Security Advisor: no findings. Performance Advisor: 28 unused-index INFO notices; retain until real workload and query plans exist.
- Numeric-source RLS migration `20261204210243_license_gated_numeric_source_reads` is live. Authenticated-role probe returned 0 rows for draft requirement_profiles, requirement_values and added_supplement_specs; source-document metadata remained readable (6 rows).
- Source data: 6 source documents, 6 source versions, 7 strain profiles, 13 requirement profiles, 1,362 requirement values, 432 added-supplement specs, 27 ingredient catalog entries. All 13 profiles/specifications remain draft/partial and all source license statuses remain unknown.
- Ingredient lots, COAs, analyses, prices, tenants, tenant memberships, engine runs and formula candidates: zero live records.
- Engine registry: both `ration_analysis@0.10.2` and `ration_lp@0.10.2` are registered as `test_passed` with code commit `1402b2316772ae3bd4147d16ada014417dc96125` and report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`. This is not scientific or production approval.
- Storage bucket `ingredient-coa`: private, 10 MiB limit, PDF/JPEG/PNG only.
- Candidate/production gate remains closed until scientific source approval, license clearance, real COA/lot/price data, live tenant isolation and farm/feed-mill validation.


## Live audit supplement — 2026-12-05

- Rechecked live project `rizjpwmyvxvtbyzcnnvr` using its connected Supabase account. Migration history remained 36/36 aligned at audit start.
- Direct catalog/RLS inspection: 26 public tables, all 26 RLS-enabled; 32 policies; six non-internal public triggers. No public SECURITY DEFINER functions. Private tenant-membership and role helper functions are SECURITY DEFINER with fixed `search_path=pg_catalog`; platform-reviewer helper is service-role-only. Public RPCs are invoker functions with service-role-only execute grants.
- Storage `ingredient-coa` has authenticated insert/read policies scoped to tenant folder membership/roles; no client update/delete policy. Bucket remains private.
- Data counts: 6 source documents and 6 versions; 7 strain profiles and versions; 13 requirement profiles, 1,362 requirement values, 432 added-supplement specs; 27 catalog ingredients. All source licenses remain unknown; requirement profiles and added-supplement specs remain draft/partial.
- No tenant, membership, lot, analysis, price, engine-run or candidate records exist, so live tenant isolation and real lot-to-candidate workflows cannot yet be acceptance-tested.
- Critical missing data model identified: no versioned/source-backed ingredient-use inclusion policy table exists. Current API preserves client-supplied min/max inclusion bounds. This must be corrected before any production candidate is possible; see HANDOFF.md and TASK_TRACKER.md.

- NASEM 14-1 database fidelity: each sex has 56 rows for four stored series (feed intake, SID Lys %, SID Lys mg/bird/day, ME intake); the source CSV also has the daily BW series, which is not yet normalized into Supabase. Preserve it separately as reference data; do not activate it as an LP constraint.


## Live DB and seed reproducibility — 2026-12-05

- Supabase migrations: **39/39** local/GitHub/remote exact match; latest applied versions include breeder supplement seed idempotency, breeder profile-scope idempotency, and NASEM14_3 normalized hash refresh.
- Local config now targets PostgreSQL 17 and explicitly loads breeder and NASEM seed SQL files in deterministic order.
- Breeder seed is idempotent: unique identity index on profile version, nutrient, age bounds, value, unit, source locator and normalized scope; seed function reconstructs profile key/table number/strain/market-weight scope. Live transaction probe returned zero inserted profiles, values or supplement specs.
- NASEM14_3 seed data and live normalized extract now agree on 0–600 g first band, 0–4,300 g printed table scope, and separate 108–4,306 g research-only regression domain. Normalized-extract SHA refreshed; live seed probe returned zero inserted rows.
- NASEM14_1 source values were cross-checked for 56 days and both sexes across ME, feed intake, SID Lys % and SID Lys mg/day. BW reference values are present in source CSV but not normalized into Supabase.
- Data counts remain 13 requirement profiles, 1,362 requirement values and 432 added-supplement rows; all source licenses unknown and profiles/specs draft/partial. 27 catalog ingredients, one premix; no real lots, COAs, analyses, prices, tenants or engine runs.
- Security Advisor: no findings. Performance Advisor: 28 unused-index INFO notices; retain pending production query plans.

- No database changes in the final sync-conflict patch. Supabase remains 39/39 migration-aligned, Security Advisor has no findings, and breeder/NASEM seed probes return zero inserts on already-seeded data.


### Offline sync hardening follow-up — 2026-12-05
- A code review found that a duplicate price operation ID with a different payload (or a mismatched content-addressed COA object) was treated as a retryable pending failure, causing repeated retries instead of a visible conflict.
- Added `SyncConflictError` and a classifier: permanent idempotency/content conflicts now move the outbox operation to `conflict`; transport/permission failures remain pending/retryable. Added two Vitest tests for classification.
- This fixes error classification only. End-to-end acceptance under real network interruption, retry, duplicate payload, server conflict resolution and device storage remains open.
- Latest CI [47433489232](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47433489232), commit `0232083cae27dd7482b60bc7e97055beb216f793`: Backend **258 passed**, Vitest **21 passed**, Playwright **2 passed**; archive 192/192; npm audit 0; pip-audit clean; HiGHS WASM/PWA offline/Docker health smoke passed.
- Non-fatal warnings remain: Vite reports `node:module` externalized from the HiGHS package; PWA and WASM browser tests pass. Node also emits a `punycode` deprecation warning.


## Live inclusion-policy registry — 2026-12-05
- Migration history: 42/42 remote migrations, including `20261204221534`, `20261204221708`, `20261204221732`; GitHub migration filenames have been aligned to these exact UTC versions.
- `public.ingredient_use_policies`: present, RLS enabled, one service-role SELECT policy, **0 rows**.
- Privileges verified: service_role SELECT only; anon/authenticated have no table privileges. A previous inherited service_role DML grant was explicitly revoked. Source-version and supersession foreign keys both have indexes.
- Security Advisor: no findings. Health Advisor: no findings. Performance Advisor: no unindexed-FK warning for the new table; 31 unused-index INFO notices remain across the database pending real workload/query-plan evidence.
- Total public tables: 27; all 27 RLS-enabled. The registry remains empty until a policy is source-backed, license-cleared and scientifically approved. The API therefore rejects every real formulation Candidate until required ingredient policies exist.
- No tenant, membership, lot, COA, analysis, price, engine-run or candidate records were created by this change.


## Reviewer workflow tables/functions — 2026-12-05
- New migrations bring remote history to 46 entries: `20261204222336`, `20261204222352`, `20261204222509`, `20261204222630`.
- Added `public.ingredient_use_policy_reviews` with RLS and service_role SELECT-only access; added reviewer/approval/creator metadata to policy table. All new FK columns have supporting indexes.
- Added restricted SECURITY DEFINER RPCs for draft creation and approval/block decisions; execution is service_role-only. API requires an authenticated platform reviewer with active owner membership; RPC repeats both checks.
- Approval checks source version approval, normalized-extract SHA-256 pin and cleared source license. Supersession requires identical ingredient and scope fingerprint and is atomic.
- Policy registry: 0 rows. Review log: 0 rows. Platform reviewer allowlist: 0 rows. No policy data or reviewer identity was seeded.


## Final live status after reviewer workflow migrations — 2026-12-05
- Remote migration history: **46** versions; all four reviewer workflow migrations are present in GitHub with matching UTC version filenames.
- Public tables: **28/28 RLS-enabled**.
- `ingredient_use_policies`: 0 rows; `ingredient_use_policy_reviews`: 0 rows; `private.platform_source_reviewers`: 0 rows.
- Both policy tables: service_role SELECT only; anon/authenticated no privileges. Create/review RPCs: service_role EXECUTE only; anon/authenticated denied.
- Security Advisor: no findings. Health Advisor: no findings. Performance Advisor: 38 unused-index INFO notices; no policy workflow FK warnings.
- Latest reviewer API and schema/test changes are not covered by CI 1052; fresh CI is pending.


## Scope-constraint migration — 2026-12-05
- Remote migration history is now **47** versions, including `20261204222900_ingredient_use_policy_scope_constraints`.
- PostgreSQL now constrains registry rows to chicken/broiler, non-empty strain/sex arrays, integer age ranges and valid optional market-weight ranges. A trigger enforces same-ingredient and identical-scope supersession.
- Public tables remain 28/28 RLS-enabled. Policy rows, review rows and platform reviewer allowlist remain zero. Service-role read-only grants and RPC execute restrictions remain unchanged.
- Security/Health Advisors clear; Performance Advisor has 38 unused-index INFO notices and no new unindexed-FK warning. Fresh CI for the latest scope-constraint and reviewer API changes is pending.


## Final policy metadata constraints — 2026-12-05
- Remote migration history: **48** versions; latest `20261204223256_ingredient_use_policy_audit_metadata_constraints`.
- Policy table now requires `created_by` and `creation_note`; review actor/timestamp and approval actor/timestamp state consistency are database-enforced. Review notes are required for any completed decision.
- Public tables remain 28/28 RLS-enabled. Policy rows, review rows and platform reviewer allowlist remain 0. Service-role read-only grants and RPC execute restrictions remain unchanged.
- Security/Health Advisors clear; Performance Advisor has 38 unused-index INFO notices and no new unindexed-FK warning.


## Canonical strain registry guard — 2026-12-05
- Remote migration history: **49** versions; latest `20261204223551_ingredient_use_policy_strain_registry_guard`.
- Policy insert trigger now requires every `scope.strain_profile_ids` entry to exist in `public.strain_profiles`, in addition to the same-ingredient/same-scope supersession guard.
- Public tables remain 28/28 RLS-enabled. Policy rows, review rows and platform reviewer allowlist remain 0. Security/Health Advisors clear; Performance Advisor has 38 unused-index INFO notices.


## CI verification reference — 2026-12-05
- CI run **1102** passed all three jobs on the 49-migration head. Backend: 284 tests passed; production container health smoke test passed.
- Live database remains 28/28 public tables RLS-enabled, 49 migrations, service_role SELECT-only on policy/review tables, and service_role-only execution for authoring/review RPCs. Policy/review/reviewer rows remain zero.


## Final acceptance snapshot — CI 1107
- Final CI 1107 passed all three jobs; backend 285 passed, frontend build and production container health smoke passed.
- Live DB remains at 49 migrations and 28/28 RLS-enabled public tables. Security/Health Advisors have no findings; 38 unused-index INFO notices remain. Policy registry, review log and platform reviewer allowlist are empty by design.
- Service role has SELECT-only table access and EXECUTE-only access to the authoring/review RPCs; anon/authenticated have no policy-table grants or RPC execute.
