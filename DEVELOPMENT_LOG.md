# گزارش توسعه

## 2026-12-04 — پایه‌گذاری اسناد پروژه
- مخزن GitHub `dradine/adine-poultry-feed-formulation` بررسی شد.
- مخزن Public، شاخه پیش‌فرض main و در زمان بررسی بدون سورس (size=0) بود.
- نیازمندی‌های Offline-first، رابط فارسی/شمسی، API قابل اتصال به سامانه‌های دیگر و امنیت مخزن عمومی ثبت شد.
- معماری آفلاین به‌عنوان معماری هدف اولیه مستند شد: PWA/Service Worker، IndexedDB، Outbox/Inbox، عملیات idempotent، tombstone و مدیریت تعارض.
- فناوری نهایی عمداً تعیین نشد؛ باید پس از دریافت و بررسی ZIP انجام شود.
- Supabase پروژه مستقل هنوز انتخاب یا ایجاد نشده است.

## 2026-12-04 — ثبت معماری خانواده محصولات
- نیاز آینده برای محصولات مجزای پولت، مرغ تخم‌گذار، مرغ مادر و شترمرغ ثبت شد.
- سند ARCHITECTURE_PRODUCT_FAMILY.md ایجاد شد.
- جهت‌گیری: Modular Monolith در شروع، هسته مشترک نرم‌افزاری و Nutrition Domain Pack مستقل برای هر گونه/سیستم تولید.
- از ادغام استانداردهای علمی گونه‌ها یا ایجاد microservices زودهنگام اجتناب می‌شود.

## 2026-12-04 — اصلاح معماری بر اساس محدودیت ارسال و ترجیح کاربر
- کاربر ترجیح داد نرم‌افزارهای گروه‌های طیور جداگانه ساخته شوند، نه در یک برنامه واحد.
- تصمیم D-008 ثبت شد؛ معماری خانواده محصولات به مدل نرم‌افزارهای مستقل با ارتباط اختیاری تغییر کرد.
- قراردادهای تبادل سبک و نسخه‌دار، شناسه‌های پایدار و import/export آفلاین به‌عنوان مسیر اتصال آینده ثبت شدند.


## 2026-12-04 — بررسی بسته‌ها و شروع v0.10 foundation
- هر دو بسته از GitHub قابل دریافت بودند. بسته Handoff شامل Developer Handoff ZIP و Continuity Archive تو در تو بود؛ archive inspection انجام و فایل‌های متنی/کد/CSV و خروجی PDF/Excel قابل استفاده استخراج شدند.
- قرارداد توسعه و گیت‌های علمی بررسی شد. 114 آزمون مرجع v0.7 و تطبیق 616 مقدار Table 14-1 و 110 مقدار Table 14-3 گزارش شده‌اند؛ این‌ها اعتبار کل محصول یا مدل‌های research را تأیید نمی‌کنند.
- شاخه feature/v0.10-foundation ایجاد/توسعه یافت: PWA RTL، IndexedDB، outbox، HiGHS WASM، backend API، JWT/JWKS و tenant guard.
- چند شکست CI شناسایی و اصلاح شد: parser migration، parse خروجی HiGHS از Columns[].Primal، unused import تست، و مسیرهای migration tests.
- تست‌های CI نهایی در commit f217839bf9373632ca7e06233e2349d8c3d1fbe7: backend success، frontend typecheck/build/tests success.
- migration اولیه با نام initial_schema_v0_9_1 به Supabase مستقل rizjpwmyvxvtbyzcnnvr اعمال شد.
- بررسی live: 23/23 public tables دارای RLS، 31 policy، 4 trigger، 2 private helper function و 7 strain profile seed.
- اصلاح مهم آفلاین: رکوردهای IndexedDB و Outbox اکنون با tenantId جدا می‌شوند؛ داده‌های قدیمی فاقد tenant به فضای local-only مهاجرت می‌کنند.
- پیش‌نویس جیره اکنون به‌صورت محلی با tenant scope ذخیره و فهرست می‌شود؛ optimizer هنوز به‌درستی غیرفعال است.
- cache فضای کاری با شناسه کاربر namespace شد و در تغییر حساب، workspace قبلی پاک می‌شود تا نشت بین حساب‌ها رخ ندهد.
- CI سبز برای commit af2f563521b78e02ca7762355c5401d7ec2d4e2d در run 47365081729 تأیید شد.
- گیت باقی‌مانده: sync API، conflict resolution، آزمون cross-tenant با دو کاربر واقعی، داده‌های عددی کامل و اعتبارسنجی علمی/فارم. محصول برای انتشار تجاری آماده نیست.

## 2026-12-04 — تکمیل اتصال‌های v0.10 و کنترل‌های علمی
- Migrationهای محلی به versionهای واقعی Supabase rename شدند تا فایل‌ها و remote history یکسان باشند؛ 16/16 تطبیق شد.
- Migration افزایشی برای enforce کردن market weight bands روی Ross 308 AP، Arbor Acres Plus و Hubbard اجرا شد و چهار FK index اضافه شد.
- Advisor live: 26/26 جدول RLS، 35 policy، 6 trigger؛ Security Advisor بدون هشدار. Performance Advisor عمدتاً unused index را به دلیل نبود workload گزارش کرد.
- کشف و اصلاح bug در قیمت lot: query به ستون ناموجود source_note اشاره داشت؛ به price_source اصلاح شد و regression test اضافه شد.
- source resolver tests توسعه یافت: breeder-first در حضور NASEM قابل‌اعمال، NASEM fallback فقط برای nutrient فاقد مقدار شرکت، مرز وزن Ross/Aviagen/Hubbard و digestibility preference.
- digestibility_preference به FormulationRequest/RationAnalysisRequest اضافه شد و engine_guard همان preference را در resolver استفاده می‌کند.
- رابط نمایش source decision مقدار، lower/target/upper، unit، basis، digestibility, source version, license, coverage و approval status را نشان می‌دهد.
- UI review source اکنون یادداشت مستند اجباری می‌خواهد و مجوز unknown اجازه approval نمی‌دهد.
- manual sync button و tenant check برای lot-dependent sync operations اضافه شد.
- Candidate UI به API authenticated متصل شد و lot eligibility را از sync/verified/COA/analysis/price کنترل می‌کند.
- Offline Candidate از HiGHS WASM Worker متصل شد؛ source snapshot فقط approved+licensed cache می‌شود و 7 روز TTL دارد؛ خروجی محلی candidate-only است و قبل از تولید نیاز به revalidation آنلاین دارد.
- LP ratio support در frontend اضافه شد و fixture مشترک backend/frontend برای SID Lysine / AMEn با objective و inclusion parity افزوده شد.
- CI نهایی روی commit `c8b50bd9de4153a3cce72af0e73ecec39da4d509` موفق شد: 189 تست Backend، 9 تست Frontend، TypeScript، PWA build و OpenAPI export.
- engine_versions برای `ration_analysis` و `ration_lp` به `test_passed` با report hash `a1744543e5edd7a68a7c569ca0825ce76a795e90be609b6cd88cd4e152ccc9ba` به‌روزرسانی شد؛ این وضعیت فقط CI است و نه تأیید علمی/تولیدی.


## 2026-12-04 — ممیزی امنیت مجوزهای Supabase و CI
- در بررسی مستقیم `has_table_privilege` مشخص شد RLS فعال به‌تنهایی کافی نیست: مجوزهای inherited `TRUNCATE` و `MAINTAIN` برای نقش‌های client در ACL برخی/تمام جداول وجود داشت؛ این مجوزها RLS را دور می‌زنند.
- Migration افزایشی `20261204173925_least_privilege_table_grants.sql` ایجاد و روی Supabase اجرا شد. تمام privileges فعلی anon/authenticated revoke و فقط SELECT/INSERT/UPDATEهای لازم مطابق policy دوباره اعطا شدند؛ default privileges نیز برای جداول آینده محدود شد.
- پس از اجرا، audit زنده 26/26 RLS، صفر client TRUNCATE، صفر client MAINTAIN را تأیید کرد. added_supplement_specs فقط SELECT برای authenticated و ingredient_lot_prices فقط SELECT/INSERT دارد. service_role دسترسی backend-only دریافت کرد.
- Security Advisor بدون finding؛ Performance Advisor فقط unused-indexهای INFO به علت نبود workload واقعی دارد. bucket COA خصوصی و محدود به 10 MiB و PDF/JPEG/PNG است.
- CI پس از انتشار FastAPI 0.165.1 و OpenTelemetry API 1.46.0 شکست خورد؛ علت ناسازگاری امضای get_logger در FastAPI telemetry بود. وابستگی opentelemetry-api به `>=1.44,<1.46` محدود شد و regression test برای مجوزهای دیتابیس افزوده شد.
- وضعیت نهایی CI باید روی آخرین commit پس از این اصلاحات دوباره تأیید شود.


## 2026-12-04 — تکمیل صف بازبینی منبع و اولویت NASEM
- کشف شد UI منبع‌ها را مستقیماً از RLS می‌خواند، درحالی‌که policy فقط approved profiles را برمی‌گرداند؛ در نتیجه owner نمی‌توانست draftها را ببیند و review کند.
- API owner-only `GET /v1/requirements/profiles/review` اضافه شد؛ داده‌ها با service role و tenant/role تأییدشده خوانده می‌شوند و values عددی خام در response حذف شده‌اند. UI برای owner از این مسیر استفاده می‌کند و برای سایر نقش‌ها فهرست approved با RLS باقی می‌ماند.
- resolver برای چند منبع هم‌اولویت یا row هم‌پوشان به‌جای ValueError/500 یا انتخاب دلخواه، وضعیت `BLOCKED_AMBIGUOUS_SOURCE` می‌دهد و nutrient مبهم را مشخص می‌کند.
- اولویت profileهای NASEM در DB بررسی شد: 14-1 priority=10 و 14-3 priority=20. بنابراین در Cobb500 early-developing و انطباق هم‌زمان، 14-1 برگزیده می‌شود؛ در غیر این scope فقط 14-3 در دامنه خودش قابل استفاده است. این اولویت به‌صورت per-nutrient و قابل مشاهده در provenance است.
- تست‌های واحد برای اولویت 14-1/14-3، ambiguity tie و owner-only review queue افزوده شد.
- CI آخرین commit `6a508b9e5b944c80ef6bdea049c2eea74e33ccce` سبز: backend 195 تست، frontend 9 تست، compileall، OpenAPI export و PWA production build.
- Archive manifest دوباره شمرده شد: 227 فایل OK، هیچ FAIL/ERROR/MISSING؛ هر دو آرشیو و nested continuity archive در شاخه intake بررسی شدند.
- تست زنده default ACL برای جداول جدید تحت owner=postgres با probe موقت موفق شد؛ probe در همان بلوک ایجاد و حذف شد. default privileges مربوط به supabase_admin پلتفرمی است و role پروژه مجوز تغییر آن را ندارد؛ هیچ جدول public فعلی با owner=supabase_admin وجود ندارد.


## 2026-12-04 — نسخه 0.10.1، اسکن dependency و PWA مستقل
- Vitest به 5.1.2 ارتقا یافت؛ pytest به 9.0.3+ و setuptools به 84.1.0+ ارتقا یافت؛ OpenTelemetry API به بازه سازگار محدود شد.
- زنجیره Workbox/vite-plugin-pwa به دلیل advisories زنجیره glob/minimatch حذف شد. یک Vite plugin کوچک، `sw.js` اختصاصی تولید می‌کند؛ فقط app shell، manifest، آیکون‌ها، فایل‌های ثابت و HiGHS WASM precache می‌شوند. مسیرهای API/Auth/Storage و originهای خارجی از cache خارج‌اند.
- CI جدید دو ممیزی dependency را اجرا می‌کند: pip-audit بدون vulnerability و npm audit با 0 vulnerability. Direct frontend dependencies به نسخه‌های بررسی‌شده pin شدند.
- آخرین اجرای موفق روی code commit d170be0: backend 195 تست، frontend 10 تست، TypeScript/Vite/PWA checks و OpenAPI export.
- گزارش CI با SHA-256 `3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402` ثبت شد.
- engine_versions برای `ration_analysis@0.10.1` و `ration_lp@0.10.1` ثبت شد؛ وضعیت فقط test_passed است.
- هشدارهای غیرمسدودکننده: Vite externalized node:module از highs و Starlette TestClient deprecation. اجرای واقعی WASM در مرورگر و PWA offline/device هنوز باز است.


## 2026-12-04 — CI پس از ثبت engine registry
- Migration `20261204181029_register_engine_v0101.sql` با Supabase اجرا شد؛ 18/18 migration محلی و remote.
- engine_versions دو رکورد 0.10.1 برای `ration_analysis` و `ration_lp` دارد؛ هر دو `test_passed` و به report hash ثبت‌شده متصل‌اند، نه approved.
- Regression test migration registry افزوده شد؛ CI روی commit `43ab000b52134a533ee3c26967165c06c5e9b0fe` سبز: Backend 196 tests، Frontend 10 tests.
- npm audit صفر vulnerability و pip-audit بدون vulnerability شناخته‌شده.


## 2026-12-04 — بازبینی تکمیلی آرشیو، NASEM و تطبیق migration
- دو بسته ورودی و آرشیوهای تو‌در‌تو از شاخه `intake/archive-inspection` بازبینی شدند؛ 227 مورد manifest با وضعیت OK و بدون FAIL/ERROR/MISSING.
- کشف شد تاریخچه Supabase سه migration NASEM را با timestamp اجرای واقعی ذخیره کرده بود، درحالی‌که نام فایل‌های محلی timestamp متفاوت داشت. فایل‌ها با نسخه‌های remote mirror شدند و فایل‌های نامنطبق حذف شدند؛ سپس سه اصلاح idempotent دوباره اجرا شد. اکنون 34/34 فایل و migration remote دقیقاً با هم منطبق‌اند. نسخه‌های تکراری در تاریخچه حفظ شده‌اند و حذف/بازنویسی migration اعمال‌شده انجام نشد.
- سیاست NASEM 14-3 به‌طور صریح جدول چاپی 0–4,300 g را از دامنه رگرسیون 108–4,306 g جدا می‌کند؛ رگرسیون هنوز research-only/not implemented است.
- تست عدم تعمیم NASEM 14-3 به Ross 308 AP، Arbor Acres Plus، Hubbard Efficiency Plus و Arian افزوده شد.
- توضیح resolver اصلاح شد: preview می‌تواند draftها را برای نمایش منبع انتخاب کند، اما approval/license/coverage فقط در مسیر اجرای candidate gate می‌شوند.
- API و UI از نام مبهم `can_run` به `source_gates_passed` تغییر کردند تا عبور گیت منبع با آمادگی کامل جیره اشتباه نشود.
- آخرین CI کامل قبل از اصلاحات اخیر: Backend 230 passed، Vitest 12 passed، Playwright 2 passed، HiGHS WASM smoke و PWA offline موفق. اجرای CI آخرین commit‌ها در زمان ثبت این یادداشت هنوز باید نهایی شود.
- Supabase live: 26/26 RLS، 32 policy، 6 trigger؛ no security finding؛ 28 unused-index INFO؛ reviewer allowlist و داده‌های tenant هنوز خالی‌اند.


## 2026-12-04 — تکمیل capability reviewer و CI نهایی
- Migration service-role-only برای بررسی capability نقش platform source reviewer افزوده و روی Supabase اجرا شد؛ نام فایل با version واقعی `20261204203138` تطبیق داده شد.
- API صف review فیلد `can_review` را فقط از RPC service-role دریافت می‌کند؛ UI دکمه‌های global review را برای owner عادی مخفی می‌کند و علت محدودیت را نمایش می‌دهد.
- تست route با reviewer=false و تست واحد helper اضافه شد؛ تست NASEM 14-3 نیز برای جلوگیری از تعمیم به variantهای خارج از scope گسترش یافت.
- CI commit `4e23adc5d97f364be57ae8336378724d4505287b` / run `47419943382` موفق: Backend 230 passed، Frontend 12 passed، Playwright 2 passed، Docker/Compose build، OpenAPI، HiGHS WASM smoke و offline PWA موفق؛ pip-audit بدون vulnerability و npm audit صفر.


## 2026-12-05 — v0.10.2 implementation and live hardening

- Verified original v0.9 ZIP and nested v0.8 7z/ZIP archives in CI; all 192 SHA-256 manifest entries and archive CRC checks passed.
- Added separate backend independent validator and tests; fixed upper-only requirement resolution; strengthened offline input validation.
- Added deterministic bound-aware rounding in Python and the HiGHS Web Worker. Residual mass is assigned only within ingredient min/max bounds; if impossible, the candidate remains invalid rather than violating bounds.
- Redacted numeric requirement preview values unless profile, source version, strain profile and commercial/public-domain license gates all pass. Updated UI messaging.
- Applied Supabase migration `20261204210243_license_gated_numeric_source_reads`; live authenticated-role probe confirmed draft numeric rows are hidden while source metadata remains readable.
- Generated and committed dev/runtime Python locks and frontend lock; production Docker image now uses Python 3.11 and `requirements-prod.lock` with `--require-hashes`. Added hardened container health smoke test.
- Applied `20261204211310_register_engine_v0102`; registered both engine IDs as `test_passed`, linked to CI report hash. This is not scientific/production approval.
- CI run `47426024296` on commit `1402b2316772ae3bd4147d16ada014417dc96125` passed: Backend 248, Vitest 19, Playwright 2, pip-audit clean, npm audit 0, HiGHS WASM/PWA offline and Docker container smoke passed.
- Supabase migration history is 36/36 exact. Security Advisor has no findings. Production gate remains closed because source licensing, real COA/lot/price data, tenant isolation acceptance, device testing and feed-mill/biological validation are open.


## Follow-up branch integration CI — 2026-12-05
- After the engine registry migration, report-hash test and documentation commit, branch head `c2eb067a97f6c0f7920d0dd06170cb32c84b7556` passed GitHub Actions run `47426688781`.
- This integration run includes the registry/report SHA-256 assertion: Backend **249 passed**, Frontend **19 passed**, Playwright **2 passed**; archive integrity 192 entries, pip-audit, npm audit, Docker build and hardened container health smoke all passed.
- The engine registry evidence remains anchored to engine source commit `1402b2316772ae3bd4147d16ada014417dc96125` and report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`; the later commit adds registry/report integration and documentation, not engine logic.


## Independent audit follow-up — 2026-12-05

- Code hardening: UI labels now show 0.10.2; backend ration analysis enforces declared ingredient min/max bounds and has below/above-bound regression tests.
- GitHub Actions run 47430406985 on commit 63bddc46e448b95ea0bb0838dcff5525f436b127 passed: Backend 251, Vitest 19, Playwright 2; npm audit 0 vulnerabilities; pip-audit no known vulnerabilities; HiGHS WASM smoke passed; PWA offline test passed; Docker build/hardened health smoke passed.
- The same CI run verified the checked-in v0.9 SHA manifest is byte-identical to the manifest inside the original ZIP and all 55 entries pass SHA-256; original 7z/nested ZIP and 137 continuity entries also pass. This is archive integrity and manifest-copy verification, not a complete semantic crosswalk of every historical file to current source modules.
- Live Supabase audit: 36 migrations aligned at audit start; 26/26 public tables RLS; 32 policies; six non-internal public triggers; no public SECURITY DEFINER functions. All six source licenses unknown; 13 requirement profiles and 432 supplement specs remain draft/partial; 27 catalog ingredients with one premix; no real tenant/lot/COA/analysis/price/run/candidate records.
- Critical unresolved product-safety gate: UI currently supplies 0..1 bounds for every ingredient and server code accepts these client-declared bounds. A source-backed, approved, license-cleared ingredient-use policy model is required before production optimization. Current analysis validation only checks declared bounds, not scientific legitimacy.
- NASEM 2026 Table 14-1 CSV includes daily body-weight values; the live normalized requirement table currently stores four other series per sex/day and omits the body-weight reference series. Preserve it separately as reference data; do not make it an LP nutrient or hard weight filter.
- Official scientific benchmark references: NASEM 10th edition (2026), official Ross 2022 and Cobb 2022 specifications, Hubbard Efficiency Plus 2022, UGA WUFFDA RB 438 (reviewed 2024), and Pesti et al. UffdAu (Poultry Science 103, 103636, 2024; DOI 10.1016/j.psj.2024.103636). Energy/digestibility systems remain distinct; no implicit conversion.

**Release decision remains NO-GO.** CI verifies software behavior, not source licensing, biological/nutritional validity, feed-mill feasibility, real-lot data quality, tenant isolation acceptance or production readiness.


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


## Frontend inclusion-policy fail-closed guard — 2026-12-05
- Added getApprovedIngredientUsePolicy and hasApprovedIngredientUsePolicies to the frontend solver module. Policy acceptance requires unique ingredient mapping, approved status, cleared license, server-confirmed scope match, valid 0..1 bounds, source version, evidence locator and stable scope fingerprint.
- Candidate availability now additionally requires server_enforced_inclusion_policy=true and a valid policy for every selected ingredient. Missing policies disable lot selection and show an explicit blocking explanation.
- Offline solver bounds and online request bounds now come from policy data instead of fixed 0..1 values.
- Added unit tests for the positive case and 10+ fail-closed cases.
- This is a client-side guard only. No Supabase migration was applied. A server-side policy table, resolver, validation and immutable provenance are still required; UI flags cannot be treated as authorization.


## Ingredient-use policy server enforcement and live migration — 2026-12-05
- Applied three Supabase migrations and checked them into GitHub with exact remote version names. Live migration history is now 42 entries.
- Added `public.ingredient_use_policies` with versioning, source provenance, scope JSON/fingerprint, bounds, evidence locator and supersession relation.
- Live security check: RLS enabled; anon/authenticated have no grants; service_role has SELECT only. A first advisor pass identified missing FK indexes and inherited service-role DML grants; both were corrected with follow-up migrations. The final grant probe returned only service_role SELECT. Security Advisor has no findings.
- Backend now fetches only approved policies tied to approved source versions and cleared licenses, matches the request scope, validates fingerprint/provenance/bounds, overrides client min/max, and snapshots the policy manifest. Preview exposes matching policy rows and the server enforcement flag.
- Frontend candidate path is blocked without one valid policy per ingredient; offline result snapshots now retain the policy manifest.
- No policy rows were seeded because all six current source licenses are unknown and no ingredient-use limit has completed scientific/legal review. Zero rows is intentional; no generic limits were fabricated.
- CI run 47436668671 caught five requirement-preview test failures caused by the new preview dependency. The test fixture was patched to mock the policy preview; latest branch head still needs a fresh CI run.


## Reviewer authoring workflow — 2026-12-05
- Added migrations `20261204222336`, `20261204222352`, `20261204222509`, `20261204222630` for reviewer metadata, immutable review log, authoring/approval RPCs, FK indexes and same-scope supersession guard.
- Added reviewer-only API endpoints: POST policy draft, GET review queue, POST approve/block. API and SECURITY DEFINER RPC both check tenant owner membership and platform reviewer allowlist.
- Approval requires source version approved, normalized-extract hash pinned, and source license commercial_permitted/public_domain. Review notes are mandatory.
- Superseding a policy requires identical scope fingerprint; approval transaction marks the old policy superseded and the new policy approved, with audit events.
- Registry and reviewer allowlist remain empty. No policy values or reviewer identities were fabricated. Latest code changes require a fresh CI run.


## Final policy workflow privilege audit — 2026-12-05
- Live remote migrations: 46. Public base tables: 28/28 RLS enabled.
- Policy registry and review log have SELECT-only service_role grants; anon/authenticated have no table privileges. Create/review RPCs are executable by service_role only; anon/authenticated cannot execute them.
- Policy rows, review rows and platform reviewer allowlist are all zero. Security Advisor and Health Advisor clear; 38 unused-index INFO notices remain because this project has no meaningful production workload yet.
- Latest reviewer API and schema/test changes are newer than CI 1052; fresh full CI remains required.


## Final policy scope hardening — 2026-12-05
- Added live PostgreSQL checks for chicken/broiler only, nonempty strain/sex scope arrays, integer age range and finite positive optional market-weight bounds.
- Added a trigger to prevent superseding a policy unless ingredient and scope fingerprint are identical. This prevents a new narrow policy from silently removing coverage from a broader approved policy.
- Added pagination for the approved policy registry and reviewer queue. Added tests for market-weight scope validation and reviewer-only API denial.
- Remote migration history is now 47 versions; final CI for this exact head remains pending.


## Policy audit metadata integrity — 2026-12-05
- Added migration `20261204223256` (48th remote migration) requiring creator and creation rationale and enforcing consistency of approval/review metadata with policy state.
- CI 1094 has passed archive integrity, frontend, backend compile/tests, OpenAPI export and Compose validation; Docker image build and hardened API container smoke test remain in progress.


## Canonical strain policy-scope validation — 2026-12-05
- Applied migration `20261204223551` to validate every policy strain ID against `public.strain_profiles` in the database trigger. This closes the gap where a syntactically valid but nonexistent strain could otherwise be approved and remain unusable.
- Verified seven canonical strain IDs in Supabase; registry remains empty. Fresh CI for the new migration is pending.


## CI 1102 acceptance — 2026-12-05
- Full CI run 1102 passed: archive integrity, frontend, backend. Backend: 284 tests passed; OpenAPI, Compose, production image and hardened container health smoke test passed.
- This is the latest full code/migration verification. No policy rows or reviewer identities were seeded; production remains blocked by scientific/legal/data gates.


## Final-head CI 1107 — 2026-12-05
- CI 1107 passed all three jobs on the final branch head: 285 backend tests passed; frontend build, archive integrity, OpenAPI, Compose, production image and hardened container smoke test passed.
- This closes the software/CI verification phase. It does not close scientific/legal data gates; no policy or reviewer rows were fabricated.


## 2026-12-05 — live project audit and reference-asset reconciliation

- Rechecked the dedicated Supabase project directly. Current live state: 74 migration records, 36 public tables with RLS, 42 policies, 48 ingredient catalogue rows, 133 ingredient reference profiles, 483 nutrient reference values, 704 AA digestibility observations, 46 source documents and 52 source versions.
- Verified 91 partial, 40 missing, 2 ambiguous and zero complete ingredient reference profiles. All 52 source versions remain draft. The ingredient-use-policy registry/review log are empty, as are tenant/membership/lot/analysis/price/engine-run/formula-candidate records.
- Security and Health Advisors returned no findings; Performance Advisor returned 50 unused-index INFO notices. No database writes were made during this audit.
- Found migration history is not version-exact: 74 local migration files vs 74 remote records, with 24 version/timestamp mismatches despite matching migration names. This is now a hard stop for any migration push until exact SQL/history reconciliation.
- Added the NASEM 2026 working PDF, internal v1.1 research engine ZIP and R&D continuity archive to the active feature branch by reusing the exact Git blobs already on main.
- Updated the GitHub Actions archive job to test the v1.1 engine archive and NASEM PDF from the PR revision itself, avoiding an untested-main-asset dependency. Runtime v1.1 pytest remains deferred until the missing SciPy lock hash and malformed CSV are repaired.
- Product status remains research/candidate-only; no tenant or real-lot data exists and no source versions have been approved.


## 2026-12-05 — PWA offline cache regression found and corrected

- A fresh Playwright run exposed a real cache-key mismatch: the generated service worker precache list included `/solver-assets/highs.wasm`, but the browser Cache API held the redirected, fingerprinted `/assets/highs-*.wasm` URL and not the stable URL requested by the solver worker.
- Kept the stable request URL as an explicit cache key and also cached the final redirected URL. Extended the offline browser test to fetch the stable WASM URL after network disconnection and verify a non-empty response before reload.
- The first rerun was on the previous workflow definition; the feature branch was not included in the push trigger. Added `feature/v0.10-foundation` to CI push branches so subsequent branch updates execute the current workflow.
- This is a functional offline fix, not merely a test relaxation. Awaiting the new workflow result on the corrected commit.


## 2026-12-05 — CI follow-up and verification boundary

- Full PR run `47559104097` on `5a4f3b84f1b23be306ed6947b1097e6f2f5da823`: archive-integrity and backend jobs passed; frontend job failed only in the PWA offline test because `/solver-assets/highs.wasm` was not present under its stable cache key.
- Added a service-worker change to cache the explicit absolute request URL and the final response URL, and extended Playwright to fetch the stable WASM URL after going offline.
- The first CI workflow rewrite had a malformed grep line caused by replacement-string quoting; this was corrected by reconstructing the full YAML step in commit `5ba4832120fe8c015cdeefdfd54bf122d29f4457`.
- The corrected workflow has not yet produced a completed run. The previous zero-job/instant-failure push runs are not valid test evidence. Keep the PWA and exact-branch archive checks pending until a new full run completes.


## 2026-12-05 — canonical archive path correction

- Rechecked the actual feature-branch tree after CI wiring. The first asset-tree commit had omitted the letter `h` in the two archive paths; CI correctly referenced the canonical `Adineh_...` names, so the mismatch would have caused missing-file failures.
- Removed the two temporary misspelled paths and added the exact Git blobs under `Adineh_Internal_Research_Engine_v1_1_Final.zip` and `Adineh_RnD_Continuity_v0_8_DOWNLOAD_2.7z`. Confirmed both canonical paths and the NASEM PDF exist in the active branch tree.
- The latest push run for this revision was recorded as failed with zero jobs and no logs. It is not evidence that archive or application tests passed; a valid full CI execution remains open.


## 2026-12-05 — CI workflow repair and migration-history reconciliation

- Re-inspected the active feature head and the live dedicated feed Supabase project rather than relying on earlier handoff counts.
- Found duplicate `backend` and `frontend` job keys in the GitHub Actions workflow. Replaced the workflow with three explicit jobs: archive/scientific asset integrity, backend tests/API image, and frontend/PWA/offline browser tests. The feature branch remains a push trigger; pull requests to main/develop remain enabled.
- Added `backend/tests/test_ci_workflow_contract.py`, which uses a duplicate-key-rejecting YAML loader and checks job uniqueness, dependencies, and branch triggers.
- Matched local migration files to live Supabase history by both version and migration name. Final verification: 74 local files, 74 remote records, 74 exact version/name matches. Preserved all six NASEM Table 14-3 migration entries across the two historical version sets; duplicate SQL blobs are byte-identical. No database migration was pushed or applied.
- Live verification: 36/36 public tables RLS-enabled; 48 catalogue ingredients; 133 ingredient reference profiles (91 partial, 40 missing, 2 ambiguous, none complete); 46 source documents; 52 source versions, all draft; 13 requirement profiles, all draft; no lots, lab analyses, tenant memberships, ingredient-use policies, policy reviews, engine runs or formula candidates.
- Security and Health Advisors returned no findings; Performance Advisor returned 50 unused-index INFO notices. No indexes were removed.
- New full CI execution is in progress on the repaired workflow. Software, scientific, licensing, supplier-data and field validation remain separate release gates.


## 2026-12-05 — v1.1 engine, NASEM preview, tenant headers and offline WASM

- Independently repaired and executed the v1.1 research engine bundle: corrected 24 malformed Evonik notes cells, generated a SHA-256 dependency lock, validated the internal manifest, and ran 279 tests successfully.
- Published a patched review ZIP under `backend/vendor/`; the original user-provided ZIP remains unchanged. Docker extracts the bundle, verifies the pinned SHA-256, creates the namespaced runtime package, and self-checks NASEM Table 14-1 at image build.
- Added authenticated owner/nutritionist-only NASEM research preview routes for Tables 14-1, 14-2, 14-3, and 14-5. Responses are marked draft, preview-only, license-unknown, and forbidden for optimizer use. Added a Table 14-1 preview panel in the Persian profiles page.
- Fixed missing tenant context headers across authenticated frontend API requests using a shared fail-closed helper and tests.
- Enforced positive-only ingredient lot prices in Supabase, backend schemas, frontend readiness gates, and v1.1 formulation matrix tests.
- Reworked offline WASM persistence: shell assets use Cache API; the 3,985,864-byte HiGHS binary is stored in IndexedDB by the page bootstrap and served offline by the service worker. Playwright offline reload now passes.
- Full CI on code baseline `aa863ba0024d6698d0ebd95c0d339bbca8a6ce4e`: Backend 305 passed, Frontend 36 passed, Playwright 2 passed, v1.1 engine 279 passed; Docker build/smoke, Compose, OpenAPI, archive integrity and dependency audits passed.
- Live Supabase verified: 75/75 local/remote migration versions match; 36/36 public tables have RLS; positive price CHECK validated; 50 unused-index INFO notices; no security/health lints.
- Release remains NO-GO: 0 complete ingredient profiles, all 52 source versions and 13 requirement profiles draft, no live lots/prices/analyses/candidates/engine runs, and v1.1 is not yet wired into the optimizer.


## 2026-12-05 22:25 UTC — Frontend provenance alignment and CI safety

- Found a frontend/backend policy mismatch: backend treated source license as provenance only, while frontend blocked policies unless license was commercial-permitted or public-domain.
- Removed the frontend license execution gate; the licenseStatus field is preserved in the returned policy snapshot. Approval status, scope match, policy identity/version, source-version identity, evidence locator, scope fingerprint, and finite inclusion bounds remain mandatory.
- Added regression coverage for all five license classifications; the frontend test suite is part of the CI run on the current branch.
- Downloaded and inspected the complete v1.1 review artifact produced by CI. The recorded test output is 279 passed in 1.04s; installation used the generated hash lock and pip --require-hashes.
- A stale bootstrap workflow unexpectedly rewrote the branch from a v0.9 snapshot. Restored the complete audited tree from the preceding commit and removed the obsolete bootstrap workflow to prevent recurrence. Verified that backend, Supabase migrations, docs, vendor bundle and frontend patch are all present.
- No Supabase schema/data changes were made in this patch. Live database snapshot remains 75/75 migration versions, 36/36 RLS-enabled public tables, 0 lots/prices/analyses, 52 draft source versions and 13 draft requirement profiles.
- The v1.1 database-to-engine adapter remains unimplemented; production use remains blocked. The next coding stage is the explicit, fail-closed crosswalk and its golden tests.


## 2026-12-05 22:45 UTC — v1.1 matrix preview and Persian UI

- Implemented strict Supabase snapshot reader for one tenant-scoped lot, active approved non-superseded analyses and a unique currently valid positive price.
- Implemented explicit v1.1 assay crosswalk against the live nutrient catalog; no inferred total-to-SID or ME-to-ME_WPSA substitutions. Supported conversions are exact: g/kg to %, Mcal/kg to kcal/kg, and as_fed to as-fed.
- Preserved analysis ID, source_version ID and canonical row SHA-256 in an audit sidecar; engine LotAssay payload remains restricted to its declared schema.
- Connected adapter to the real LotMatrixBuilder and tested a synthetic full Arian profile. Ross 308 mismatch is blocked; zero price is blocked. Output is always preview_only, optimizer_connected=false, production_eligible=false.
- Added GET /v1/research/v1-1/lot-matrix-preview, restricted to owner/nutritionist and tenant-scoped at each service-role query. The endpoint does not run the optimizer, policy evaluation or requirement resolver.
- Added frontend API helper and Persian UI in ingredient workspace; users can select the matrix profile, request preview for synced lots, inspect nutrients/missing analytes/excluded IDs, and see a non-production notice.
- CI run 47578429688: backend 335 passed, frontend 42 passed, Playwright 2 passed, v1.1 package 279 passed; Docker build/smoke, OpenAPI, Compose, PWA/offline and dependency audits succeeded.
- No live Supabase writes. Live state still has zero lot/price/analysis records; all source versions and requirement profiles remain draft. Production NO-GO.


## 2026-12-06 — source rights audit

- Read official NANP Feed Composition Database terms; current live database use is non-commercial. Registered metadata-only source record with license_status=non_commercial; no nutrient values and no source version imported.
- Confirmed source_documents constraint already supports non_commercial; no migration required.
- Confirmed 3 NASEM 2026 source records remain unknown-license and all 52 source versions remain draft; zero approved source versions.
- Reviewed a separate 2026 curated feed dataset described as CC BY 4.0, but its actual package/version/hash has not been downloaded and verified. It remains a candidate only.
- NASEM Table 20-2 source CSV is an ingredient list, not the complete numeric ingredient-composition matrix. No numeric profiles were fabricated or populated from ingredient names.


## 2026-12-06 — v1.1 optimizer parity review

Reviewed the v1.1 package solver against the active backend optimizer. The v1.1 RatioConstraint contract currently requires matching numerator/denominator units and systems; it does not represent energy-normalized constraints such as g/1000kcal_ME. The backend v0.10.2 solver supports this with explicit ratio_energy_nutrient_id and numerator/denominator units; test_ratio_requirements.py validates the weighted nutrient/energy calculation and independent-validator agreement. Decision: retain the active backend solver for candidate least-cost formulation, use v1.1 LotMatrixBuilder for strict lot-matrix preview/validation, and do not replace the solver until v1.1 EnergyRatioConstraint parity is implemented and golden-tested. No fixed g/kg approximation is allowed.


## 2026-12-06 — operational solver cohort validation

The same strict lot assay cohort validator now protects both the v1.1 matrix preview and the active backend optimizer. Operational lot inputs require a verified lot, approved/accepted COA, tenant/lot identity, active approved non-superseded assays, reviewer/time, method, sample date and lab. Mixed sample dates/labs are blocked across all analytes, including analytes outside the v1.1 crosswalk. The query now selects superseded_at explicitly. This closes a data-integrity gap where separate dates/labs could otherwise be combined into one lot matrix. Latest CI 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7 passed 337 backend, 42 frontend, 2 Playwright and production image/smoke/OpenAPI/Compose/PWA/audits.


## ممیزی و اعمال اصلاحات رایگان — 2026-12-10

- پروژه Supabase موجود 'rizjpwmyvxvtbyzcnnvr' فعال و روی سازمان Free باقی ماند؛ هیچ پروژه/Branch پولی یا سرویس جانبی ساخته نشد.
- چهار migration سخت‌سازی دیتابیس (atomic_lot_price_recording، assay_cohort_supersession، serialize_assay_cohort_review و reject_nonfinite_numeric_inputs) پس از بازبینی SQL روی همان پروژه اعمال شدند. چهار constraint عددی با وضعیت VALIDATED ثبت شده‌اند.
- Migration history پس از تطبیق دقیق نام و محتوای migrationهای اعمال‌شده با فایل‌های مخزن، از نظر version/name با چهار شناسه canonical فایل‌های Git هم‌تراز شد؛ هیچ داده عملیاتی تغییر نکرد.
- Smoke test بدون نوشتن داده نشان داد RPC قیمت، مقدار صفر و Infinity را با SQLSTATE مورد انتظار رد می‌کند.
- وضعیت زنده: 79 migration، 36/36 جدول public دارای RLS، صفر جدول public بدون RLS؛ Security Advisor و Health Advisor بدون finding؛ Performance Advisor فقط 50 هشدار INFO از نوع unused_index دارد. هیچ indexی حذف نشد.
- داده عملیاتی: صفر tenant membership، lot، assay، price، ingredient-use policy؛ صفر source_version و requirement_profile تأییدشده. این موارد مانع اجرای فرمولاسیون عملیاتی هستند.
- GitHub Actions روی commit a280f7e38759205228369132a96fb850e6daba71: Root CI run 48179421258 و workflow اختصاصی v1.6.3 run 48179421125 هر دو SUCCESS.
- محدودیت اصلی همچنان برقرار است: UI هنوز endpoint /v1/rations/formulate/v1.6.3-preview را فراخوانی نمی‌کند و مسیر فعال UI از حل‌گر محلی HiGHS/مسیر قبلی استفاده می‌کند. API v1.6.3 فقط در حالت isolated preview است.
- تصمیم انتشار: PR #4 Draft و Production NO-GO باقی می‌ماند. حذف موتور قدیمی، merge یا اعلام آمادگی تولید تا تکمیل parity UI/API، policy و source approval، داده واقعی lot/COA/price، آزمون دو tenant و دستگاه واقعی، و validation علمی/میدانی مجاز نیست.


## رفع مسیر نوشتن مستقیم قیمت و اتصال UI Preview — 2026-12-10

- ممیزی مجوزها نشان داد authenticated هنوز INSERT مستقیم روی ingredient_lot_prices داشت؛ این مجوز می‌توانست RPC اتمیک را دور بزند.
- migration جدید `20261210005728_backend_only_lot_price_writes.sql` اعمال شد: INSERT از anon/authenticated revoke و policy نوشتن مستقیم حذف شد. پس از اعمال، auth_select=true و auth_insert=false و anon_insert=false؛ policy مستقیم INSERT نیز صفر است.
- مسیر رسمی ثبت قیمت در Backend از POST /v1/ingredients/lots/{lot_id}/price به RPC adineh_record_lot_price می‌رسد؛ تست قراردادی Backend برای این invariant اضافه شد.
- رابط کاربری دکمه جداگانه «پیش‌نمایش موتور v1.6.3» دارد؛ انتخاب legacy همچنان پیش‌فرض است و موتور قبلی حذف نشده. تست واحد انتخاب endpoint برای legacy/v1.6.3 افزوده شد.
- تاریخچه Supabase اکنون 80 migration است. 36/36 جدول public دارای RLS؛ Security/Health Advisor بدون finding؛ 50 unused-index فقط INFO.
- CI commit نهایی `96ec8fc9723edf0dc8092665a85d1b41a01f2c30` در زمان ثبت این یادداشت در حال اجراست؛ تا نتیجه نهایی، تغییر UI جدید تأییدشده تلقی نمی‌شود.
- Release همچنان NO-GO به دلیل نبود tenant/lot/COA/assay/price/policy و approved source/requirement data، و نبود آزمون میدانی/دو دستگاه.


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


## رابط اجرای تحلیل و ساخت جیره — ۲۰۲۶-۱۲-۱۸
- Commit `2310bbb2cb8cf73f0f6095cea4aa14a51805dbe1` در شاخه `integration/v1.6.3-engine`.
- دکمه اصلی «اجرای تحلیل جیره موجود» / «تولید جیره با حل‌گر پژوهشی» دیگر به‌دلیل آماده‌نبودن داده‌ها مخفی/غیرفعال نمی‌شود؛ فقط هنگام اجرای همان عملیات غیرفعال است.
- کنترل‌های علمی و داده‌ای در handler و API حفظ شده‌اند. فشردن دکمه با داده ناقص باید پیام علت توقف را نشان دهد؛ این تغییر هیچ مقدار تغذیه‌ای، قیمت، منبع یا وضعیت تأیید را جعل یا دور نمی‌زند.
- توضیح کنار دکمه با پیش‌نیازهای هر عملیات بازنویسی شد.
- این commit فقط اصلاح رابط کاربری است؛ هنوز CI و deploy روی این SHA تأیید نشده‌اند. تولید عملیاتی همچنان منوط به عبور داده‌ها و منابع از گیت‌های علمی/امنیتی است.


## Scientific/operational final audit — 2026-12-18

- UI: separate operational multi-scenario generation from explicitly research-only preview; always-visible action buttons; detailed blockers and API messages rendered in the main panel even before requirement resolution.
- Scientific mapping: canonical `COBB_800`; SID defaults for Ross 308/Ross 308 AP/Arbor Acres Plus/Indian River; digestible defaults for Cobb 500/Cobb 800/Hubbard Efficiency Plus; Arian remains unspecified and blocked in the formulation flow.
- Test evidence on `5817a7777fe0c871a8402b9dc35d76e5602d5a3a`: root CI 50188229316 SUCCESS (999 backend, 64 frontend, 2 Playwright); vendor CI 50188219748 SUCCESS (475 active v1.6.3 core engine, 5 Iran bank); Stage 8 DB 50188229283 SUCCESS (clean migrations, pgTAP, race, local backup/restore).
- Live Supabase is currently empty of operational ration data: 0 lots/assays/prices/candidates/engine runs/inventory records and 0 ingredient-use policies. 60 source versions and 19 requirement profiles are draft; 15 strains are registered but 7 have no versioned strain profile. 133 ingredient reference profiles are 91 partial, 40 missing and 2 ambiguous.
- Live security review: 43/43 public tables have RLS; 4 FORCE RLS; 48 policies; 15 SECURITY DEFINER functions have pinned search_path and service_role-only execution. Supabase Advisor warns about four unindexed FKs, 39 unused indexes and leaked-password protection disabled. The additive FK-index migration is not applied until live backup/restore proof. No paid plan upgrade or live DDL was performed.
- Governance: current owner is not a platform source reviewer; source and inclusion-policy creation/approval are restricted by database functions. The API/UI management workflow for ingredient-use policies is still missing.
- Release status remains NO-GO. Do not create operational output from draft sources, unknown licenses, absent lot data or absent inclusion policies.
- Full report: `backend/docs/SCIENTIFIC_OPERATIONAL_FINAL_AUDIT_2026-12-18_FA.md`.


## 2026-12-19 — Source-scoped broiler strain coverage regression gate
- Added `test_strain_coverage_matrix.py` to the reviewed v1.6.3 overlay and runtime test suite.
- The tests lock the generic numeric breeder dataset to six explicitly integrated product IDs; prevent silent aliases for Ross 308/AP/708, Arbor Acres Plus/Plus S, Cobb800/MVx500 and Hubbard EDGE/REDBRO/MINI; pin Cobb700 to `undated` and Arian to 1399; and verify Indian River's four separate native profiles, phase boundaries, 37 nutrient rows per profile-phase and the standard day-52 ratio gap versus All-Plant.
- First CI attempt on `99b6fa6b2d17472c64672da573137d8fe89f68da` exposed a test-only type mismatch (CSV age fields are strings). Corrected the assertion and open-ended phase expectations in `7a21d138811c7b8020afaa50d42c02d366b5749a`; no production code or nutrient values were changed.
- Vendor run 1383 / 50406077058 SUCCESS: Backend 1,048; core 486; Iranian ingredient bank 5; manifests 278/202; API image build successful.
- Root CI run 4164 / 50406083235 SUCCESS: Backend 1,038; Frontend 64; Playwright 4; PWA and hardened API smoke successful.
- Stage 8 run 878 / 50406083245 SUCCESS: clean migration/seed replay, pgTAP, independent-session race and local backup/restore round-trip.
- Vendor workflow generated commit `e9210da27f2ed8ac93cdcd61d70aa6bf6dc42599`; package manifest now 278 files and core manifest 202 files.
- Full scientific scope and remaining blockers recorded in `docs/audit/STRAIN_SOURCE_COVERAGE_MATRIX_2026-12-19_FA.md`.
- No live Supabase mutation, approval, role change, Railway deploy, paid-plan change or PR merge. `production_eligible=false` retained.


## 2026-12-19 — Close pending-profile/NASEM fallback gate bypass
- Code review found that pending product mappings were only rejected with HTTP 409 when research preview values were disabled. Because the frontend explicitly requests research preview values, the warning could coexist with a successful `source_gates_passed` result when the resolver returned approved-looking NASEM rows.
- Fixed `resolve_requirement_set`: pending product/source mapping is now an independent hard gate, regardless of research-preview mode. READY fallback responses for pending products report `SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION`; `source_gates_passed` and `production_eligible` remain false. Preview numbers remain visible only under the explicit research-preview flag.
- Added `ARBOR_ACRES_PLUS_S` to pending product profiles and a 12-ID parameterized regression test. It simulates an otherwise fully approved READY resolver response to prove that product/source scope still blocks execution.
- Initial run 1385 had 3 assertion-only failures because the test assumed every warning contained the English word “profile”; the pending warnings were correct but used wording such as “no exact product mapping”. The assertion was corrected to check the presence of the pending-product and research-preview warnings without coupling to their prose. Final run 1386 passed.
- Vendor 1386 / 50406941542 SUCCESS: 1,060 backend tests, 486 isolated core tests, 5 ingredient-bank tests, 278/202 manifests, API image build.
- Root CI 4171 / 50406947701 SUCCESS: 1,060 backend tests, frontend/PWA/browser tests, API image and hardened smoke.
- Stage 8 883 / 50406947656 SUCCESS: clean migrations, pgTAP, concurrency/race tests and backup/restore.
- No source nutrient values or live data were altered; no deployment/approval/PR merge.

 
## Continuation checkpoint — 2026-12-19: solver-boundary strain allowlist and selector parity
- A second independent bypass was found below the requirements-preview endpoint: `engine_guard.resolve_request_requirements` trusted profile approval/provenance but did not independently verify the product identity-to-source mapping. If a generic/variant profile were later approved accidentally, the operational LP boundary could accept a strain whose exact mapping was still pending.
- Added a fail-closed operational allowlist at the shared solver guard. Only the current operational resolver identities `COBB500` and `HUBBARD_EFFICIENCY_PLUS` pass this product-identity gate. Every other known registry variant, the legacy `ARIAN` → Ross 308 proxy (even with explicit acknowledgement), and unknown future IDs are rejected before lot lookup or solver work.
- The allowlist is not a production approval: the two allowlisted source profiles still carry partial coverage and remain subject to profile/source approvals, complete mandatory nutrient coverage, same-tenant lot assays, active prices, ingredient-use policy, and independent validation. `production_eligible=false` remains.
- Closed product-ID coverage gaps: both UI alias `COBB700` and canonical registry ID `COBB_700` are handled; added pending records for `HUBBARD_REDBRO`, `HUBBARD_MINI`, and `COBB_MVx500`. The latter remains research-only and does not inherit Cobb500 nutrition targets.
- Added the three unavailable variants to the Persian selector with explicit non-operational labels. Cross-check confirms every non-operational UI option maps to the backend pending registry; the two operational options are the only exceptions.
- Regression coverage includes every non-operational product ID from `strain_product_registry.csv`, the legacy Arian proxy, and an unknown future strain. The product preview route separately returns HTTP 409 for every unavailable catalogue product.
- Successful validation on commit `5a8934418f8d3d61fd501c7d49e8d587b6188a9f`:
  - Vendor run 1398 / 50412638918 SUCCESS: backend 1,084 passed; isolated v1.6.3 core 486 passed; Iranian ingredient bank 5 passed; manifest 278 files PASS / core manifest 202 files PASS; API image build PASS.
  - Root CI run 4191 / 50412638979 SUCCESS: backend 1,084 passed; frontend 64 passed; Playwright 4 passed; PWA build/verify, API image and hardened-container smoke PASS.
  - Stage 8 run 895 / 50412482276 SUCCESS: clean migrations/seeds, pgTAP, independent-session race tests, and local backup/restore round-trip.
  - PR validation: Root CI run 4192 / 50412646831 SUCCESS; Stage 8 run 896 / 50412646820 SUCCESS.
- No nutrient values, breeder source rows, database migrations, live approvals, Supabase production records, Railway deployment, plan/cost settings, or PR merge were changed.
- PR #4 remains Draft/open/unmerged. Continue with scientific completion of source coverage and resolver-to-LP golden diets; do not promote the two allowlisted profiles to production until all gates pass.
