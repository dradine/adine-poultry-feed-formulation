# ممیزی اتصال، پوشش سویه‌ها و گیت انتشار — 2026-12-13

## دامنه و commit بررسی‌شده
- Repository: `dradine/adine-poultry-feed-formulation`
- PR: #6 — Draft / Open / Unmerged
- Branch: `fix/precision-aware-batch-validation-2026-12-10`
- Commit مبنای ممیزی قبلی: `15ce9fb306a705abfa6c26b226c3077841abc182`؛ آخرین head بررسی‌شده PR در این checkpoint: `c61acf19624ec31499146d85a13fe4f7d9174362`. CI این head به‌صورت push و pull_request اجرا و با موفقیت بسته شده است.
- این گزارش ممیزی کد و محیط است؛ هیچ migration زنده، داده تغذیه‌ای، approval یا تنظیم عملیاتی تغییر داده نشده است.

## اتصال‌ها و وضعیت واقعی Supabase
- پروژه `rizjpwmyvxvtbyzcnnvr` با PostgreSQL 17.12 قابل دسترسی است.
- 36 جدول public مشاهده شد و هر 36 جدول RLS فعال دارند.
- هیچ Edge Function در پروژه مستقر نیست.
- آخرین migration ثبت‌شده در دیتابیس زنده `20261210005728_backend_only_lot_price_writes` است. migrationهای شاخه PR شامل ثبت نسخه‌های 0.10.3/v1.6.3 Preview، همگام‌سازی بانک v1.6.3 و اصلاحات Cobb800/Aviagen هنوز در دیتابیس زنده اعمال نشده‌اند.
- بررسی migration در CI روی Supabase محلی تازه موفق بوده است؛ این بررسی، اجرای migration روی پروژه زنده یا آزمون سازگاری با داده production محسوب نمی‌شود.
- جدول engine_versions فقط نسخه‌های 0.10.0، 0.10.1 و 0.10.2 را برای ration_analysis و ration_lp دارد؛ رکورد 0.10.3 یا v1.6.3 Preview در snapshot زنده مشاهده نشده است.
- داده عملیاتی زنده: tenants=0، tenant_memberships=0، ingredient_lots=0، ingredient_analyses=0، ingredient_lot_prices=0، ingredient_use_policies=0، engine_runs=0 و formula_candidates=0.
- requirement_profiles=13، strain_profile_versions=7 و source_versions=52؛ تعداد approved در هر سه مجموعه صفر است.
- Security Advisor و Health Advisor در snapshot قبلی یافته‌ای نداشتند. Performance Advisor تعداد 48 unused-index اطلاع‌رسانی کرده؛ بدون workload evidence حذف ایندکس‌ها توصیه نمی‌شود.

## پوشش سویه‌ها و محدودیت آزمون‌های solver
فایل `backend/tests/test_v163_all_strain_solver_scenarios.py` مسیرهای حل مصنوعی برای Ross generic 2022، Arbor Acres generic 2022، Cobb 500، Cobb 700 و Cobb 800 (نسخه 5-2026) را پوشش می‌دهد. سناریوهای Cobb 800 و مرز روز 50، عدم fallback برای Ross 308 AP/Hubbard REDBRO/Hubbard MINI و دامنه‌های سنی اختصاصی Arian 1399 نیز آزمون regression دارند.

این سناریوها آزمون واقعی فرمولاسیون با ماتریس مواد اولیه واقعی نیستند. assay و قیمت synthetic هستند؛ دو ماده QA ساختگی با nutrient supply یکسان ساخته می‌شوند و فقط قیمت متفاوت دارند. بنابراین این تست‌ها مسیر adapter، حل LP، provenance و validator مستقل را می‌سنجند، نه قابلیت ارائه جیره تجاری یا مقایسه واقعی جیره‌ها با کارخانه.

سویه‌ها/پروفایل‌هایی که همچنان گیت عملیاتی یا adapter اختصاصی لازم دارند:
- Hubbard Efficiency Plus: مبنای lysine به ازای 1000 kcal ME است؛ adapter عمومی آن را بدون نسبت‌سازی صریح و انرژی انتخابی معتبر رد می‌کند.
- Arian 1399: منبع مستقل دارد؛ نگاشت basis و digestibility آن به قرارداد عمومی as-fed/SID تأیید نشده و adapter عمومی fail-closed است.
- Indian River: مسیر/موتور مستقل دارد و به adapter عمومی متصل نیست؛ باید در مسیر مستقل خودش آزمون شود.
- Ross 308 AP، Ross 708 و Hubbard EDGE: نباید با پروفایل سویه‌های نزدیک جایگزین شوند؛ resolver در نبود پروفایل معتبر باید رد کند.
- Arbor Acres Plus S: رکورد هویتی به‌تنهایی جایگزین نسخه کامل نیازمندی نیست.

## شواهد CI روی commit آزمون‌شده
- Root CI run `49032950306`: تمام jobها موفق؛ Backend **948 passed**؛ Frontend/Vitest **63 passed**؛ Playwright **2 passed**؛ npm audit **0 vulnerabilities**؛ build، PWA precache، HiGHS WASM smoke و Docker image موفق.
- Vendor workflow run `49032950290`: تمام jobها موفق؛ active-app/backend suite **472 passed**؛ core engine bundle **472 passed**؛ Iran ingredient bank **5 passed**؛ bundle integrity و Docker build موفق.
- migration-check در CI روی دیتابیس محلی تازه انجام شده است، نه پروژه زنده.
- لینک Root CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49032950306
- لینک Vendor CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49032950290
- لینک PR: https://github.com/dradine/adine-poultry-feed-formulation/pull/6

## گیت‌های لازم پیش از جیره‌سازی معتبر و استفاده تولیدی
1. تکمیل/تأیید پروفایل‌های strain × sex × age × market-weight با منبع، نسخه، صفحه، واحد، basis، digestibility system و energy system صریح؛ پروفایل‌های Draft نباید approved تلقی شوند.
2. ساخت ماتریس مواد اولیه واقعی و lot-specific شامل آنالیز معتبر، رطوبت، انرژی، CP، AA کل و SID/روش مربوط، Ca/P و کیفیت/فرآوری سویا؛ قیمت تاریخ‌دار و سیاست مصرف تأییدشده.
3. پیاده‌سازی و اعتبارسنجی premix/ویتامین/مینرال/آنزیم و حداقل دوزهای قابل توزین؛ داده added-supplement نباید با نیاز کل جیره مخلوط شود.
4. تکمیل solver و آزمون‌های مستقل Hubbard، Arian و Indian River با حفظ مبناهای اختصاصی؛ عدم fallback ضمنی برای سویه‌های فاقد داده معتبر.
5. آزمون E2E احراز هویت‌شده در staging، اتصال واقعی API/UI به نسخه موتور، دو tenant، outbox/offline sync، persistence و RLS؛ در حال حاضر هیچ tenant عملیاتی یا Edge Function وجود ندارد.
6. آزمون batch rounding با دقت باسکول واقعی، اختلاط/میکرودوزینگ و تأیید کارخانه خوراک؛ سپس holdout validation فارم و بازبینی مستقل متخصص تغذیه طیور.
7. بازبینی مستقل علمی و عملیاتی و بستن رسمی release gate؛ سبز بودن CI به‌تنهایی تأیید علمی یا مجوز استفاده تولیدی نیست.

## تصمیم
**NO-GO برای production و صدور جیره تجاری.** وضعیت فعلی: CI سبز و مسیر Preview/Scenario آزمون‌شده، اما داده و پروفایل‌های زنده approved نیستند، داده lot/COA/قیمت واقعی و tenant عملیاتی وجود ندارد، اتصال عملیاتی Supabase کامل نیست و پوشش solver برای تمام خانواده‌های سویه کامل نشده است. موتور قدیمی باید حفظ شود و نسخه v1.6.3 Preview تا بسته‌شدن گیت‌های بالا blocked بماند. اعلام «آماده استفاده» در این وضعیت از نظر علمی و عملیاتی قابل دفاع نیست.


## تکمیل راستی‌آزمایی CI و وضعیت شاخه — 2026-12-15

- Head بررسی‌شده: `c61acf19624ec31499146d85a13fe4f7d9174362`.
- Root CI push run `49035899989` و PR run `49035904053`: هر سه job اصلی موفق؛ Backend **948 passed**، Frontend/Vitest **63 passed**، Playwright **2 passed**؛ کنترل integrity آرشیو و دارایی‌های علمی، compile، OpenAPI، dependency audit، PWA/offline و Docker image/smoke نیز موفق.
- Vendor workflow push run `49035899986`: همه jobها موفق؛ backend **948 passed**، core engine v1.6.3 **472 passed**، بانک مواد اولیه ایران **5 passed**، validatorهای bundle/manifest و Docker build موفق؛ migration reset/history فقط روی Supabase محلی تازه انجام شده است.
- لینک Root CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49035899989
- لینک PR CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49035904053
- لینک Vendor CI: https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49035899986
- مقایسه شاخه PR با `integration/v1.6.3-engine`: شاخه PR دارای **218 commit جلوتر** و **3 commit عقب‌تر** است؛ وضعیت `diverged`. ادغام/تغییر base بدون بازبینی سه commit عقب‌افتاده و اجرای CI مجدد ایمن نیست.
- این CIها فقط صحت آزمون‌های خودکار روی head مذکور را ثابت می‌کنند. آن‌ها گیت‌های علمی/داده‌ای/میدانی، اتصال live، مجوز استفاده از منابع، داده lot/COA/قیمت واقعی، دو tenant، اعتبارسنجی premix و تأیید متخصص تغذیه را نمی‌بندند.

**تصمیم نهایی این checkpoint: نرم‌افزار از نظر آزمون خودکار روی head فوق PASS است؛ از نظر محصول کامل و آماده استفاده تولیدی نیست (NO-GO).** هیچ داده علمی یا قیمت واقعی از روی fixture ساخته نشده، هیچ migration زنده اجرا نشده، موتور قدیمی حذف نشده و PR #6 ادغام نشده است.


## اصلاح ممیزی‌شده سیستم مبنا/هضم‌پذیری Indian River — 2026-12-15

### ایراد کشف‌شده
ستون `basis` در فایل منبع Indian River، در هفت عبارت منتشرشده، هم «مبنای فیزیکی خوراک» و هم «سیستم ماده مغذی» را در یک رشته متنی ترکیب می‌کرد؛ adapter قبلی همان رشته را هم به‌عنوان `basis` و هم `system_id` به `NutrientConstraint` می‌داد. بنابراین fixtureهای synthetic که metadata را از همان قید کپی می‌کردند، می‌توانستند این خطای معنایی را پنهان کنند.

### اصلاح
- هفت عبارت منبع به‌صورت exact و fail-closed نگاشت شدند؛ basis فیزیکی به `as-fed` نرمال می‌شود و system_id جداگانه برای SID، AMEn و classical available P تعیین می‌شود.
- مواد مغذی بدون سیستم هضم‌پذیری، با `not_applicable` ثبت می‌شوند؛ total calcium به‌اشتباه به‌عنوان total amino-acid system تفسیر نمی‌شود.
- متن اصلی منبع برای provenance حفظ می‌شود و metadata نرمال‌شده نیز جداگانه در گزارش ثبت می‌شود.
- اصلاح در adapter فعال و overlay نسخه vendor اعمال شد؛ آزمون رگرسیون هم در مسیر فعال و هم در بسته مستقل اضافه شد. عبارت منبع ناشناخته باید خطا بدهد و هرگز حدس زده نمی‌شود.

### شواهد CI روی commit کد `0cc238e65a58985205342dbfb171dd6dab655aaa`
- Root CI run `49412956414`: **SUCCESS**؛ Backend **949 passed**، Frontend/Vitest **63 passed**، Playwright **2 passed**؛ archive/scientific asset integrity، PWA، OpenAPI، Compose، production API image و hardened-container smoke موفق.
- Vendor workflow run `49412947267`: **SUCCESS**؛ active isolated runtime **956 passed**، core engine **480 passed**، Iran ingredient bank **5 passed**؛ overlay و merged manifests، SQL static validation، ingredient bank validation، Docker build و Supabase local migration reset/history موفق.
- در workflow مستقل vendor، ZIP مرجع با SHA-256 مورد انتظار و CRC بررسی شد؛ overlay به‌صورت version-controlled اعمال شد و manifestهای package از نو تولید و اعتبارسنجی شدند. بسته اصلی دست‌کاری نشد.
- Vendor workflow، فایل‌های runtime و آزمون‌های تولیدشده را در commit `a36bd01df3fb8aaed5934a01df91110fba432e69` ثبت کرد. Root workflow روی این commitِ ساخته‌شده توسط GitHub Actions با وضعیت `action_required` متوقف شد و job اجرا نکرد؛ بنابراین موفقیت Root CI مربوط به parent کد `0cc238e...` است، نه این commit bot. این وضعیت در checkpoint بعدی باید با CI روی commit نگهدارنده دوباره تأیید شود.

### مرز آزادسازی
این اصلاح خطای metadata در اتصال Indian River را برطرف می‌کند؛ اما به‌تنهایی پروفایل Indian River را به جیره تولیدی تأییدشده تبدیل نمی‌کند. داده‌های COA/lot واقعی، قیمت‌های تاریخ‌دار، سیاست علمی تأییدشده برای قیود مرجع، آزمون کارخانه/باسکول/اختلاط، آزمون فارم و تأیید متخصص تغذیه هنوز الزامی‌اند. هیچ migration به Supabase زنده اجرا نشده و `production_eligible=false` و **Production NO-GO** حفظ می‌شوند.


## راستی‌آزمایی نهایی پس از همگام‌سازی شاخه — 2026-12-15

- Merge commit شاخه ممیزی: `df4eb0dc4251f229ebbf256487a0cc90fef3d8fc`. شاخه با `integration/v1.6.3-engine` همگام شد؛ `behind_by=0` و `ahead_by=231`.
- PR #6 همچنان Draft و باز است؛ merge نشده است.
- Root CI روی merge commit: run `49413803882`، **SUCCESS**؛ Backend **956 passed**، Frontend/Vitest **63 passed**، Playwright **2 passed**؛ integrity آرشیو، PWA، OpenAPI، Compose، Docker build و hardened-container smoke موفق.
- Vendor workflow روی همان merge commit: run `49413794059`، **SUCCESS**؛ active isolated runtime **956 passed**، core engine **480 passed**، بانک مواد اولیه ایران **5 passed**؛ overlay/merged manifests، validatorها، SQL static validation و Docker build موفق.
- Supabase local verification در run `49413794059`: stack با موفقیت بالا آمد؛ تمام migrationها و seedها روی دیتابیس محلی تازه اعمال شدند؛ migration history/schema تأیید و stack پاک‌سازی شد. این آزمون محلی است و به معنی اجرای migration روی پروژه زنده نیست.
- هیچ release منتشر نشده، PR ادغام نشده، موتور قدیمی حذف نشده و هیچ migration زنده‌ای اجرا نشده است.

**وضعیت نهایی مهندسی این checkpoint: CI و vendor integration = PASS؛ وضعیت محصول = Research/Beta، Production = NO-GO.** آزادسازی تولیدی همچنان منوط به COA/lot و assay واقعی، PriceBook تاریخ‌دار، تأیید مستقل پروفایل‌ها و قیود علمی، آزمون کارخانه/میکسر و اعتبارسنجی میدانی فارم است.
