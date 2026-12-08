# ممیزی یکپارچگی و آمادگی تولید — 2026-12-09

مخزن: `dradine/adine-poultry-feed-formulation`  
شاخه ممیزی اتصال v1.6.3: `integration/v1.6.3-engine`  
شاخه برنامه فعال: `feature/v0.10-foundation`  
وضعیت نهایی: **PRODUCTION NO-GO — اتصال موتور v1.6.3 و گیت‌های عملیاتی کامل نشده‌اند.**

## 1. شواهد GitHub و CI

- مخزن `dradine/adine-poultry-feed-formulation` در حال حاضر Public است.
- شاخه `main` و شاخه‌های توسعه بررسی‌شده Protected نیستند؛ Rulesets مخزن خالی است.
- PR #2 برای `v0.10.2` همچنان Draft و merge نشده است.
- PR #4 با عنوان تطبیق v1.6.3 همچنان Draft است؛ تغییرات آن تا این ممیزی فقط HANDOFF و گزارش ممیزی‌اند. هیچ source code از موتور v1.6.3 در Backend اصلی vendoring نشده است.
- آخرین اجرای موفق CI برنامه فعال: run `48124812576` روی commit `2f219832a472c4bfda9f56dfbde7c2181a8d6d90`.
  - Backend: 356 tests passed.
  - Frontend: 58 tests passed.
  - Playwright: 2 tests passed.
  - HiGHS WASM smoke: موفق؛ مثال x=2, y=2, objective=10.
  - npm audit: صفر آسیب‌پذیری شناخته‌شده.
  - pip-audit: بدون آسیب‌پذیری شناخته‌شده.
  - Build و smoke تست کانتینر API: موفق.
- این CI موفق، سلامت baseline برنامه v0.10.2 را نشان می‌دهد؛ **به معنی تست یکپارچه موتور v1.6.3 نیست**.
- تلاش قبلی workflow اتصال v1.6.3 با run `48124719942` شکست خورده و GitHub برای آن job قابل اجرا گزارش نکرده است. تا اجرای workflow اصلاح‌شده، CI اتصال v1.6.3 تأییدشده نیست.

## 2. ممیزی زنده Supabase

پروژه `dradinehvand feed` با شناسه `rizjpwmyvxvtbyzcnnvr` در منطقه `eu-central-2` و وضعیت `ACTIVE_HEALTHY` بررسی شد. این اتصال از حساب Supabase با نام اتصال Feed Dradinehvand$ قابل دسترسی است.

- PostgreSQL 17.12.
- 75 migration در دیتابیس اعمال شده‌اند.
- شاخه فعال GitHub دارای 78 migration فایل است؛ سه migration زیر هنوز در دیتابیس اعمال نشده‌اند:
  - `20261206110000_atomic_lot_price_recording.sql`
  - `20261206120000_assay_cohort_supersession.sql`
  - `20261206130000_serialize_assay_cohort_review.sql`
- 36 از 36 جدول public دارای RLS هستند.
- هیچ جدول public در snapshot فعلی FORCE ROW LEVEL SECURITY ندارد.
- Supabase Issues برای security/performance/health در سطح warning و critical موردی گزارش نکرد؛ 50 unused-index فقط INFO هستند و تا مشاهده workload واقعی نباید حذف شوند.
- Storage bucket مربوط به COA خصوصی است؛ محدودیت 10 MiB و MIMEهای PDF/JPEG/PNG دارد. policyهای INSERT و SELECT بر اساس عضویت Tenant و مسیر tenant/lot اعمال شده‌اند.
- هیچ Development Branch در Supabase برای این پروژه وجود ندارد؛ در نتیجه Staging مستقل هنوز ساخته نشده است.

### 2.1 شکست اتصال‌های دیتابیس که باید رفع شوند

- تابع `public.adineh_record_lot_price(uuid,uuid,uuid,uuid,numeric,text)` در دیتابیس زنده وجود ندارد؛ در حالی که Backend مسیر ثبت قیمت از این RPC استفاده می‌کند. migration شماره 061100 آن را تعریف می‌کند. این یک نقص اتصال واقعی است و مسیر ثبت قیمت در محیط زنده تا اعمال migration و تست RPC کامل محسوب نمی‌شود.
- تابع زنده `public.adineh_review_ingredient_analysis` نسخه قدیمی‌تری دارد. migration 061200 منطق supersession کل cohort و کنترل sample-date/lab را اضافه می‌کند؛ migration 061300 با قفل ردیف lot، حالت رقابت هم‌زمان در cohort خالی را نیز serialize می‌کند.
- سه migration فوق هنوز روی Staging اجرا و تست نشده‌اند؛ روی دیتابیس زنده بدون آزمون staging اعمال نشوند.
- توابع SECURITY DEFINER بررسی‌شده search_path محدود دارند؛ توابع حساس public برای PUBLIC/anon/authenticated قابل اجرا نیستند و دسترسی service_role محدود شده است. این بررسی جایگزین تست واقعی دو کاربر و دو Tenant نیست.

### 2.2 وضعیت داده واقعی

- tenant memberships: صفر.
- ingredient lots: صفر.
- lot prices: صفر.
- laboratory analyses: صفر.
- formula candidates: صفر.
- engine runs: صفر.
- ingredient-use policies/reviews: صفر.

در نتیجه cross-tenant، COA retrieval روی دستگاه دوم و جریان واقعی ثبت lot/price/analysis هنوز اثبات نشده‌اند.

## 3. وضعیت منبع علمی و بانک مواد اولیه

- ingredient reference profiles: 133؛ شامل 91 partial، 40 missing، 2 ambiguous_variant و صفر complete.
- source versions: 52 و همگی Draft.
- requirement profiles: 13 و همگی Draft.
- مجوز استفاده از داده‌های NASEM 2026 در رکوردهای فعلی هنوز unknown/draft است؛ داده‌های عددی تأییدشده کاربر نباید دوباره استخراج یا تغییر داده شوند. فقط وضعیت مجوز/منبع و امکان استفاده عملیاتی باید حل شود.
- داده‌های واقعی lot/COA/assay/price هنوز وجود ندارند.
- هیچ‌یک از داده‌های ناقص، مبهم، Draft، unknown-license یا research-only نباید به‌صورت خودکار وارد Solver عملیاتی شوند.

## 4. تطبیق موتورهای محاسباتی

### 4.1 معماری فعال
- Backend فعال: FastAPI/Python.
- Frontend فعال: React/Vite/PWA و IndexedDB.
- Solver فعال: SciPy `linprog(method="highs")`.
- مسیرهای فعلی تحلیل و فرمولاسیون به Solver نسخه 0.10.2 متصل‌اند.
- Independent Validator مسیر محاسباتی مستقل دارد و mass balance، ingredient bounds، nutrient supply، energy-normalized ratios و cost را دوباره محاسبه می‌کند.
- گرد کردن inclusion پس از حل انجام می‌شود و خروجی گرد‌شده نیز مستقل validate می‌شود.
- نسبت‌های nutrient/1000 kcal ME با numerator و denominator و metadata جداگانه پشتیبانی می‌شوند.

### 4.2 v1.1 و v1.6.3
- موتور v1.1 برای LotMatrixBuilder در حالت Preview/read-only استفاده می‌شود؛ جایگزین Solver فعال نیست.
- Builder فعلی بعضی analyteها را حذف می‌کند؛ از جمله EE، CF، NDF، total phosphorus، Mg و total amino acids. این داده‌ها باید در adapter به‌صورت excluded گزارش شوند، نه اینکه silently به Solver ارسال شوند.
- Solver نسخه v1.1 و قرارداد RatioConstraint نسخه v1.6.3 parity کامل با نسبت‌های انرژی‌نرمال‌شده g/1000kcal_ME در Solver فعال ندارند.
- بسته v1.6.3 با SHA-256 ثبت‌شده در ممیزی قبلی `e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743` شامل 301 ورودی ZIP و 269 فایل استخراج‌شده است؛ 439 تست Core Engine و 5 تست Ingredient Bank در اجرای مستقل قبلی پاس شده‌اند.
- lockfile خود بسته v1.6.3 فاقد hashهای SHA-256 است و نصب با `--require-hashes` شکست می‌خورد؛ این کنترل نباید دور زده شود.
- هفت Migration داخل بسته v1.6.3 با قرارداد جداول دیتابیس فعلی ناسازگارند و نباید روی Supabase فعلی اجرا شوند.
- نام namespace هدف برای ادغام ایزوله `adineh_v163` است؛ تا این لحظه source code آن در شاخه integration قرار نگرفته است.
- Solver قدیمی تا پایان parity، golden tests، API integration و independent validation حذف یا جایگزین نشود.

## 5. گیت‌های الزامی پیش از تأیید تولید

1. ایجاد Staging مستقل و اعمال migrationهای برنامه فعال به ترتیب؛ رفع سه migration pending و تست RPC ثبت قیمت و review cohort.
2. تست واقعی دو حساب/دو Tenant با تلاش برای خواندن، نوشتن، حذف و بازیابی داده Tenant دیگر.
3. تست Storage خصوصی COA با دو کاربر و دو دستگاه، شامل بازیابی فایل در دستگاه دوم.
4. تکمیل و تأیید علمی/حقوقی source versions و requirement profiles و ingredient-use policies؛ رفع ابهام و کمبود profileها.
5. ورود چند lot واقعی ایرانی با COA، assay معتبر، sample date/lab سازگار و قیمت معتبر.
6. vendoring ایزوله v1.6.3 در `adineh_v163`، رفع تست‌های import/path و CI مستقل؛ عدم اجرای migrationهای ناسازگار آن.
7. ساخت DTO/adapter نسخه‌دار برای ingredient ID، nutrient ID، unit، basis، digestibility system، energy system، source/version/license، uncertainty و lot identity.
8. Golden parity tests برای تحلیل، LP، ratios، infeasible cases، sensitivity، shadow price، rounding و validator.
9. اتصال API برای Manual Workbench؛ دو عملیات Analyze Exact Formula و Re-optimize باید کاملاً مستقل بمانند.
10. اتصال و تست API/UI برای PriceBook، Multi-Blend، Robust Formulation، mixing sheet، finished-feed costing، stock projection، pellet-mill screening، empirical risk و گزارش‌های چندگزینه‌ای.
11. مدل Compensatory Growth فقط با پارامترهای کالیبره و داده واقعی؛ پارامترهای cmax، tau_on، BPD_cap و Physiology_cap نباید حدس زده شوند. BP_actual از وزن زنده به‌تنهایی استنتاج نشود.
12. Pre-Starter فقط با پروفایل دارای منبع، دامنه سویه/جنس/سن و سیستم انرژی/AA/P تأییدشده فعال شود. Indian River Starter و override روز 11–14 مطابق سند علمی حفظ شود.
13. تست آفلاین واقعی روی iOS Safari و دستگاه دوم؛ قطع و وصل شبکه، outbox idempotency، tombstone، conflict resolution و recovery.
14. تست ظرفیت، latency، concurrency، backup/restore، observability، rollback و dependency/security scanning.
15. تأیید مستقل متخصص تغذیه طیور، اعتبارسنجی با داده فارم و تأیید انسانی پیش از انتشار.

## 6. تصمیم اجرایی

- هیچ migration روی پروژه اصلی در این مرحله اعمال نشده است.
- هیچ branch یا PR merge نشده است.
- هیچ کلید یا secret در این گزارش ثبت نشده است.
- وضعیت تولید: **NO-GO**.
- گام بعدی: Staging branch، اجرای migrationهای pending و آزمون‌های واقعی؛ سپس ادغام ایزوله source v1.6.3 و adapterها.
