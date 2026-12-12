# ممیزی اتصال، پوشش سویه‌ها و گیت انتشار — 2026-12-13

## دامنه و commit بررسی‌شده
- Repository: `dradine/adine-poultry-feed-formulation`
- PR: #6 — Draft / Open / Unmerged
- Branch: `fix/precision-aware-batch-validation-2026-12-10`
- Commit: `aca835ff5640d4408caa3971bd7fc316c62dde87`
- این گزارش صرفاً ثبت ممیزی read-only است؛ هیچ migration زنده، داده تغذیه‌ای، approval یا تنظیم عملیاتی تغییر داده نشده است.

## اتصال‌ها و وضعیت واقعی Supabase
- پروژه `rizjpwmyvxvtbyzcnnvr` با وضعیت `ACTIVE_HEALTHY` و PostgreSQL 17.12 قابل دسترسی است.
- 36 جدول public مشاهده شد و هر 36 جدول RLS فعال دارند.
- هیچ Edge Function در پروژه مستقر نیست.
- آخرین migration ثبت‌شده در دیتابیس زنده `20261210005728_backend_only_lot_price_writes` است. migrationهای شاخه PR شامل ثبت نسخه‌های 0.10.3/v1.6.3 Preview، همگام‌سازی بانک v1.6.3 و اصلاحات Cobb800/Aviagen هنوز در دیتابیس زنده اعمال نشده‌اند؛ CI فقط آن‌ها را روی Supabase محلی تازه اجرا کرده است.
- جدول engine_versions فقط نسخه‌های 0.10.0، 0.10.1 و 0.10.2 را برای ration_analysis و ration_lp دارد؛ هیچ رکورد ثبت‌شده‌ای برای 0.10.3 یا v1.6.3 Preview در دیتابیس زنده دیده نشد.
- داده عملیاتی زنده: tenants=0، tenant_memberships=0، ingredient_lots=0، ingredient_analyses=0، ingredient_lot_prices=0، ingredient_use_policies=0، engine_runs=0 و formula_candidates=0.
- requirement_profiles=13، strain_profile_versions=7 و source_versions=52؛ تعداد approved در هر سه مجموعه صفر است.
- Security Advisor و Health Advisor در snapshot فعلی یافته‌ای نداشتند. Performance Advisor تعداد 48 unused-index اطلاع‌رسانی کرده؛ بدون workload evidence حذف ایندکس‌ها توصیه نمی‌شود.

## پوشش سویه‌ها و محدودیت آزمون‌های solver
فایل `backend/tests/test_v163_all_strain_solver_scenarios.py` در commit بررسی‌شده 43 سناریوی parameterized حل جیره دارد:
- Ross generic 2022 و Arbor Acres generic 2022: سه کلاس وزنی و فازهای متناظر؛
- Cobb 500: دو کلاس/گروه بازار و فازهای تعریف‌شده در کاتالوگ؛
- Cobb 700: پنج فاز؛
- Cobb 800 (نسخه 5-2026): پنج فاز.

این 43 سناریو آزمون واقعی فرمولاسیون با ماتریس مواد اولیه واقعی نیستند. در خود تست تصریح شده که assay و قیمت synthetic هستند؛ دو ماده QA ساختگی با nutrient supply یکسان ساخته می‌شوند و فقط قیمت متفاوت دارند. بنابراین این تست‌ها مسیر adapter، حل LP، provenance و validator مستقل را می‌سنجند، نه قابلیت ارائه جیره تجاری یا مقایسه واقعی جیره‌ها با کارخانه.

سویه‌ها/پروفایل‌هایی که در این تست solver عمومی پوشش حل‌شده ندارند:
- Hubbard Efficiency Plus: در کاتالوگ وجود دارد، اما مبنای lysine آن به ازای 1000 kcal ME است و تست فعلی این مبنا را در adapter عمومی fail-closed می‌کند؛ تبدیل نیازمند انرژی انتخابی معتبر و سیاست علمی صریح است.
- Arian 1399: داده منبع مستقل دارد، اما basis اسیدآمینه/داده‌های فازی آن به‌صورت عمومی قابل نگاشت به as-fed/SID نیست؛ تست فعلی آن را fail-closed می‌کند. نباید به‌عنوان Ross proxy حل یا معرفی شود.
- Indian River: پروفایل/موتور مستقل دارد؛ به adapter عمومی متصل نیست و باید در مسیر مستقل خودش آزمون شود.
- Ross 308 AP: نباید با Ross generic 2022 یکی فرض شود.
- Ross 708 و Hubbard EDGE: پروفایل عددی مستقل در adapter عمومی ندارند و resolver عمداً آن‌ها را رد می‌کند.
- Arbor Acres Plus S: رکورد هویتی در DB وجود دارد ولی نسخه/پروفایل نیازمندی کامل ندارد.

## شواهد CI روی commit بررسی‌شده
- Root CI run 2240: Backend 942 passed؛ Frontend/Vitest 63 passed؛ Playwright 2 passed؛ Docker image و health smoke موفق.
- Vendor v1.6.3 run 416: active-app/backend suite 942 passed؛ core engine 472 passed روی Python 3.13؛ Iran ingredient bank 5 passed؛ bundle/manifest/ingredient-bank validators و Docker build موفق.
- Supabase migration-check در همان vendor workflow موفق بوده، اما فقط روی Supabase محلی تازه؛ این موفقیت به معنی migration روی پروژه زنده نیست.
- لینک Root CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/48666251816
- لینک Vendor CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/48666251822
- لینک PR: https://github.com/dradine/adine-poultry-feed-formulation/pull/6

## گیت‌های لازم پیش از جیره‌سازی معتبر برای همه سویه‌ها
1. تکمیل/تأیید پروفایل‌های strain × sex × age × market-weight با منبع، نسخه، صفحه، واحد، basis، digestibility system و energy system صریح؛ پروفایل‌های Draft نباید به approved ارتقا داده شوند.
2. ساخت ماتریس مواد اولیه واقعی و lot-specific شامل آنالیز معتبر، رطوبت، انرژی، CP، AA کل و SID/روش مربوط، Ca/P و کیفیت/فرآوری سویا؛ قیمت تاریخ‌دار و سیاست مصرف تأییدشده.
3. پیاده‌سازی و اعتبارسنجی premix/ویتامین/مینرال/آنزیم و حداقل دوزهای قابل توزین؛ داده added-supplement نباید با نیاز کل جیره مخلوط شود.
4. تکمیل solver و آزمون‌های جداگانه Hubbard، Arian و Indian River با حفظ مبناهای اختصاصی؛ عدم fallback ضمنی برای Ross 308 AP/708 و Hubbard EDGE.
5. آزمون E2E احراز هویت‌شده در staging، اتصال واقعی API/UI به نسخه موتور، دو tenant، outbox/offline sync، persistence و RLS؛ در حال حاضر هیچ tenant عملیاتی یا Edge Function وجود ندارد.
6. آزمون batch rounding با دقت باسکول واقعی، اختلاط/میکرودوزینگ و تأیید کارخانه خوراک؛ سپس holdout validation فارم و بازبینی مستقل متخصص تغذیه طیور.

## تصمیم
**NO-GO برای production و صدور جیره تجاری.** وضعیت فعلی نرم‌افزار: CI سبز و مسیر Preview/Scenario آزمون‌شده، اما داده و پروفایل‌های زنده تأیید نشده، اتصال عملیاتی Supabase کامل نیست و پوشش solver برای تمام خانواده‌های سویه کامل نیست. موتور قدیمی باید حفظ شود و نسخه v1.6.3 Preview تا بسته‌شدن گیت‌های بالا blocked بماند.
