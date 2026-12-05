# معماری اجرایی آدینه — v0.10 foundation (بازبینی‌شده 2026-12-04)

## 1. اصل طراحی
رابط کاربری فارسی، RTL، ساده و کم‌مرحله است. پیچیدگی علمی و محاسباتی در سرویس‌های دامنه و موتور مستقل نگهداری می‌شود. هیچ خروجی حل‌گر، حتی اگر از نظر ریاضی feasible باشد، به‌تنهایی توصیه تولیدی نیست.

## 2. حافظه و ذخیره‌سازی

### IndexedDB / Dexie
- پیش‌نویس جیره، مواد اولیه محلی، lot، COA فایل محلی، آنالیز، تنظیمات و صف Outbox در IndexedDB نگهداری می‌شوند.
- رکوردهای محلی با tenant_id جدا و کلید workspace cache با user_id احراز‌شده namespace می‌شود.
- داده قدیمی فاقد tenant به فضای local-only منتقل می‌شود و خودکار به tenant جدید نسبت داده نمی‌شود.
- localStorage برای داده حجیم، COA یا ماتریس تغذیه‌ای استفاده نمی‌شود.

### Cache Storage / Service Worker
- فقط پوسته PWA، فایل‌های ثابت، فونت/آیکون و فایل HiGHS WASM cache می‌شوند.
- داده کاربر، توکن احراز هویت و پاسخ API وارد cache عمومی Service Worker نمی‌شود.
- source snapshot فقط در صورت approved بودن profile، source version و strain-profile version و نیز license clearance cache می‌شود؛ TTL حداکثر 7 روز است.

### Outbox و همگام‌سازی
- هر عملیات دارای UUID، entity، payload، base_version و زمان ثبت است.
- endpoint سرور `POST /v1/sync/batch` پیاده‌سازی شده و با operation ID، actor و tenant تأییدشده، نقش، payload allow-list، idempotency و optimistic version کنترل می‌شود.
- عملیات lot، analysis و ration draft از مسیر batch sync انجام می‌شود. قیمت lot با Supabase authenticated client و operation_id یکتا ثبت می‌شود.
- عملیات وابسته به lot تا synced شدن lot در صف می‌ماند؛ COA ابتدا در bucket خصوصی `ingredient-coa` بارگذاری و سپس metadata ثبت می‌شود.
- پاسخ conflict شامل snapshot و record_version سرور است؛ تصمیم keep-local با operation ID جدید و base_version سرور دوباره ارسال می‌شود. overwrite خاموش ممنوع است.
- وضعیت pending/conflict/failed/sent در UI نمایش داده می‌شود. پس از قطع اینترنت، عملیات محلی باقی می‌ماند و synced اعلام نمی‌شود.

### مرجع ابری
- Supabase PostgreSQL مرجع canonical داده‌های همگام‌شده است.
- Backend توکن Supabase Auth را اعتبارسنجی می‌کند، tenant membership و role را از دیتابیس می‌خواند و tenant_id را از ورودی قابل اعتماد کاربر نمی‌پذیرد.
- service_role فقط در Backend secret store است. Backend برای queryهای privileged، tenant_id و actor_user_id تأییدشده را صریحاً اعمال می‌کند.
- 26/26 جدول public دارای RLS هستند. دسترسی‌های اضافی TRUNCATE/MAINTAIN/REFERENCES/TRIGGER از anon و authenticated گرفته شده و فقط مجوزهای لازم دوباره اعطا شده‌اند.

## 3. سلسله‌مراتب منبع نیازمندی
1. منبع اول، توصیه نسخه‌دار و تأییدشده شرکت اصلاح‌کننده برای strain/variant، جنسیت، سن، وزن هدف بازار، کلاس بازار، سیستم انرژی و digestibility basis دقیق است.
2. فقط برای nutrient فاقد مقدار شرکت، NASEM به‌صورت per-nutrient fallback مجاز است؛ مشروط به انطباق کامل scope.
3. NASEM 14-1 فقط lookup چاپ‌شده برای Cobb500 early-developing، روز 1 تا 56 و جنسیت منطبق است. معادله فاکتوریل به دلیل ابهام واحد feather protein فعال نیست.
4. NASEM 14-3 فقط داده pooled نرهای Ross/Cobb و lookup جدول چاپی 0 تا 4,300 g است؛ دامنه 108 تا 4,306 g مربوط به رگرسیون SID-lysine مجزاست و در موتور پیاده‌سازی نشده است. برای Ross 308 AP، ماده‌ها، Hubbard یا سایر سویه‌ها تعمیم خودکار ندارد.
5. در overlap معتبر برای یک nutrient، NASEM 14-1 با priority=10 بر NASEM 14-3 با priority=20 مقدم است؛ این اولویت فقط در صورت انطباق کامل scope اعمال می‌شود. تساوی priority یا row هم‌پوشان باعث BLOCKED_AMBIGUOUS_SOURCE می‌شود.
6. NASEM minimum و breeder recommendation دو کلاس شواهد جدا هستند؛ میانگین‌گیری یا جایگزینی خودکار ممنوع است.
7. اگر منبع منطبق نباشد، requirement missing/blocked می‌ماند؛ صفر، interpolation یا extrapolation ساخته نمی‌شود.
8. UI برای هر nutrient منبع، نسخه، locator، evidence class، مجوز، وضعیت تأیید و دلیل انتخاب/fallback را نشان می‌دهد. صف بازبینی draftها فقط از API owner-only خوانده می‌شود و مقادیر عددی خام را برنمی‌گرداند.

## 4. سویه و variant
- Ross 308، Ross 308 AP، Cobb500، Hubbard Efficiency Plus، Arbor Acres Plus و Arbor Acres Plus S شناسه‌های مستقل‌اند.
- Arian فقط با تأیید صریح کاربر می‌تواند از Ross 308 proxy استفاده کند؛ هشدار و منشأ proxy در خروجی حفظ می‌شود.
- Ross 308 پژوهشی به Ross 308 AP، Hubbard عمومی به Efficiency Plus و Arbor Acres Plus به Plus S نگاشت خودکار نمی‌شوند.

## 5. داده مواد اولیه، lot و COA
- catalog، lot، price، analysis و COA از هم جدا هستند.
- Backend فقط lot verified و حذف‌نشده، COA پذیرفته‌شده در صورت وجود، analysis دارای review_status=approved و بدون supersession، و price معتبر در بازه زمانی را می‌پذیرد.
- داده NULL ناشناخته است؛ هرگز صفر فرض نمی‌شود.
- واحد، basis، digestibility_system و energy_system برای هر nutrient کنترل می‌شود.
- قیمت‌ها currency و valid_from/valid_until دارند؛ قیمت منقضی یا ارز ناسازگار، موتور را متوقف می‌کند.
- داده ادبیات، prior است نه composition قطعی lot؛ COA/آزمایش lot باید جدا ثبت و تأیید شود.

## 6. مشخصات مکمل‌ها
- `added_supplement_specs` شامل مقادیر توصیه‌شده افزودنی شرکت به ازای هر کیلو خوراک است؛ این مقادیر «کل نیاز غذایی جیره» یا «ترکیب premix تجاری» نیستند.
- این 432 رکورد جدا از requirement_values نگهداری می‌شوند و در حال حاضر به‌عنوان قید مستقل premix در LP نهایی ادغام نشده‌اند.
- برای ادغام ایمن باید مشخصات واقعی محصول premix/مکمل، غلظت هر nutrient، واحد و basis، نرخ مصرف، COA و نگاشت دقیق به توصیه افزودنی وجود داشته باشد. تبدیل مستقیم مقدار added-per-kg به inclusion premix بدون ترکیب محصول ممنوع است.
- تا تکمیل این اتصال و coverage، profileها partial می‌مانند و اجرای LP تجاری مسدود است.

## 7. موتورهای محاسباتی

### تحلیل جیره
- عرضه nutrient از inclusion و composition محاسبه می‌شود.
- mismatch واحد/basis/digestibility/energy و missing nutrient موجب خطا یا وضعیت غیرقابل ارزیابی است.
- تحلیل، فرمول کاربر را خودکار اصلاح نمی‌کند.

### LP / Least-cost
- هدف فعلی کمینه‌سازی هزینه تحت mass balance، min/max inclusion و حدود nutrient است.
- Backend از SciPy linprog با HiGHS استفاده می‌کند.
- محاسبه آفلاین از HiGHS WASM در Web Worker استفاده می‌کند.
- نسبت SID amino acid به AMEn با linearization مناسب و اعتبارسنجی مستقل در هر دو مسیر پشتیبانی می‌شود.
- بعد از rounding، mass balance، bounds، nutrient supply و objective دوباره محاسبه می‌شوند.
- خروجی فقط candidate است؛ source snapshot، engine version، input/output hash و validation ذخیره می‌شود.

### موتورهای زیستی/پژوهشی
- Gompertz فقط potential-growth و با exact profile/source است؛ realized growth یا compensatory growth نیست.
- NASEM 14-1 فقط lookup محدود است؛ معادله فاکتوریل فعال نیست.
- Sakomura Model 1/2 و Allometry تا رفع گیت‌های علمی/واحد/golden example به requirement production متصل نمی‌شوند.
- robust optimization، MILP کارخانه، economics و feed-mill feasibility بدون داده معتبر فعال نمی‌شوند.

## 8. امنیت و Supabase
- 18 migration محلی و remote هم‌ترازند.
- 26/26 جدول public دارای RLS و 35 policy هستند.
- Security Advisor بدون finding است.
- default privileges مربوط به owner واقعی پروژه postgres محدود شده و با ساخت/حذف جدول probe تأیید شده است؛ همه 26 جدول فعلی owner=postgres هستند.
- مجوزهای anon/authenticated به least privilege محدود شده‌اند؛ هیچ‌کدام روی جداول public بررسی‌شده TRUNCATE یا MAINTAIN ندارند.
- bucket فایل COA خصوصی است، سقف 10 MiB و MIME محدود PDF/JPEG/PNG دارد؛ policyها با tenant membership و role محدود شده‌اند.
- RPCهای حساس public از anon/authenticated revoke شده و فقط service_role مجاز است؛ توابع privileged از actor/tenant تأییدشده استفاده می‌کنند.

## 9. وضعیت واقعی و گیت‌های باز
- Backend sync، source resolver، lot/COA/analysis/price validation، engine persistence و reports پیاده‌سازی شده‌اند.
- PWA فارسی RTL، IndexedDB، outbox، Persian date input و HiGHS WASM worker در شاخه فعال‌اند؛ Workbox حذف و service worker اختصاصی برای cache پوسته و فایل‌های ثابت استفاده می‌شود.
- CI آخرین commit کد `43ab000b52134a533ee3c26967165c06c5e9b0fe` موفق است: Backend 196 تست، Frontend 10 تست، TypeScript، PWA build و OpenAPI export.
- 6 source document/version، 7 strain profile، 13 requirement profile، 1,362 requirement value، 432 supplement spec و 27 ingredient catalog item ثبت شده‌اند.
- همه 13 requirement profile هنوز draft/partial و license status همه منابع unknown است؛ اجرای تجاری عمداً مسدود است.
- داده واقعی tenant هنوز وجود ندارد: membership، lot، analysis، price، engine run و formula candidate صفر هستند.
- آزمون زنده دو tenant، retry پس از قطع اینترنت، lot/COA واقعی، موبایل/iOS و parity واقعی مرورگر/سرور هنوز انجام نشده است.
- محصول برای توسعه و ورود کنترل‌شده داده آماده است؛ برای توصیه تغذیه‌ای تجاری یا انتشار عمومی production-ready نیست.


## 10. ممیزی نهایی
- آخرین commit مستندات بعد از CI روی شاخه feature/v0.10-foundation قرار دارد؛ هر تغییر کد جدید باید دوباره CI شود.
- صف بازبینی source برای owner از endpoint جداگانه استفاده می‌کند؛ non-owner فقط approved profiles را از RLS می‌بیند.
- در resolver، source priority صریح اعمال می‌شود؛ tie/overlap مبهم است و موتور را block می‌کند.
- 13/13 profile هنوز draft/partial و license unknown؛ این داده‌ها به هیچ عنوان به‌صورت خودکار approved نمی‌شوند.


## 11. ممیزی زنده و گیت‌های اجرایی — 2026-12-04
- GitHub branch `feature/v0.10-foundation` و Supabase اکنون 34/34 migration دقیقاً هم‌تراز دارند.
- DB: 26/26 public tables دارای RLS، 32 policy و 6 public triggers. Supabase project ACTIVE_HEALTHY؛ Security checks بدون finding؛ 28 unused index در سطح INFO و تا زمان workload واقعی حفظ می‌شوند.
- Source approval به platform reviewer خصوصی نیاز دارد؛ tenant owner به‌تنهایی مجوز تأیید منبع global ندارد. allowlist فعلاً خالی است.
- `source_gates_passed` فقط نشان‌دهنده عبور از گیت انتخاب منبع/مجوز/coverage است؛ آمادگی کامل اجرای candidate نیست. اجرای واقعی همچنان lot verified، COA پذیرفته‌شده، آنالیز approved، قیمت معتبر، تطبیق ارز و validation پس از rounding را لازم دارد.
- NASEM 14-1 و 14-3 universal نیستند؛ 14-1 فقط Cobb500 early-developing، 14-3 فقط male pooled Ross/Cobb و جدول چاپی 0–4,300 g. رگرسیون 14-3 در دامنه 108–4,306 g research-only/not implemented است.
- همه 13 پروفایل هنوز draft/partial و license unknown؛ tenant و lot واقعی صفر؛ product برای توصیه تجاری/تولیدی NO-GO است.


## 12. قابلیت reviewer و آخرین CI
- migration history: 34/34 دقیقاً هم‌تراز GitHub/Supabase؛ آخرین migration `20261204203138`.
- public capability RPC فقط برای service_role مجاز است؛ anon/authenticated نه آن را اجرا می‌کنند و نه جدول private reviewer را می‌خوانند.
- صف metadata برای owner workspace باقی است؛ اقدام تأیید global فقط با platform reviewer مجاز است. UI این قابلیت را از API می‌گیرد و برای کاربر فاقد آن، دکمه‌ها را مخفی می‌کند.
- آخرین CI سبز روی commit `4e23adc5d97f364be57ae8336378724d4505287b`: Backend 230، Vitest 12، Playwright 2، build/Compose/OpenAPI، HiGHS smoke و offline PWA موفق.


## 13. Verified implementation snapshot — 2026-12-05

### Implemented and CI-verified
- Backend independent validator: `backend/src/adineh/validation.py`; recomputes mass balance, ingredient bounds, nutrient/ratio supply and objective independently from optimizer internals.
- Bound-aware deterministic rounding: `backend/src/adineh/rounding.py` and `frontend/src/lib/solver.ts`; the residual is corrected only within min/max inclusion bounds. An infeasible rounded vector remains blocked.
- Numeric source disclosure: API preview redacts values unless all scientific/source/license gates pass. RLS on requirement profiles, values and added supplements requires approved profile/version and `commercial_permitted` or `public_domain` license.
- Dependency reproducibility: frontend package lock, backend dev lock and runtime-only production lock with hashes. Docker uses Python 3.11 and pinned pip 26.3; CI builds and starts the hardened container.
- Archive provenance: original MVP v0.9 ZIP and nested v0.8 handoff/continuity archives verified in CI; 192 SHA-256 manifest entries passed.
- Latest CI run 47426024296 on source commit 1402b2316772ae3bd4147d16ada014417dc96125: Backend 248, Vitest 19, Playwright 2; audits clear; HiGHS WASM, PWA offline and Docker health smoke passed.
- Supabase migration history 36/36 exact; 26/26 public tables RLS, 32 policies, 6 triggers; no Security Advisor findings.

### Current source and engine registry
- Both `ration_analysis@0.10.2` and `ration_lp@0.10.2` are registered as `test_passed`, linked to the CI report hash. They are not approved for production/scientific use.
- Six source documents, 13 requirement profiles, 1,362 requirement values and 432 added-supplement specs remain unapproved; license statuses are unknown.
- The 432 added-supplement specs are separate from total dietary requirements and are not LP constraints until their semantics and product-specific premix composition/COA are verified.

### Remaining release gates
- Platform reviewer identity and explicit allowlist bootstrap.
- Scientific/legal review and commercial/public-domain license clearance for every active source.
- Real ingredient lots, COAs, lab analyses, current prices and feed-mill constraints.
- Two real tenant accounts for live cross-tenant RLS and offline-sync acceptance.
- iOS/Safari and Android device testing; network interruption/retry/conflict tests.
- Feed-mill feasibility, biological validation and additional poultry product families.
- Production deployment, monitoring, load test and owner acceptance.

**Release state: NO-GO / candidate-only.** Automated software verification does not establish nutritional correctness or production readiness.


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
