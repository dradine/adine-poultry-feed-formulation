# checkpoint مرحله ۸ — ۲۰۲۶-۱۲-۱۶

وضعیت: **IN PROGRESS — NOT PASS — مرحله ۹ شروع نشود**

## شواهد آزمون موفق روی commit 380fd8669f8011736ee371f4730da9e8bf65c91e

- Root CI:
  - Backend: **873 passed**؛ compileall موفق.
  - Frontend/Vitest: **60 passed در ۷ فایل**.
  - Playwright: **۲ آزمون E2E موفق**؛ بارگذاری HiGHS WASM و حل LP در مرورگر.
  - Supabase local reset: همه migrationها و seedهای موجود اعمال شدند.
  - pgTAP: **۱۲ آزمون موفق** در stage8_inventory_schema.test.sql.
- Vendor validation:
  - ZIP integrity موفق.
  - تطبیق manifest: ۲۷۵ فایل root، ۱۹۹ فایل core؛ ۵۴ ماژول runtime.
  - Runtime compileall و **۸۷۳ آزمون موفق**.
  - بانک مواد اولیه ایران: **۵ آزمون موفق**.
- این شواهد فقط برای SHA فوق معتبرند؛ هر commit جدید باید مجدداً CI کامل را طی کند.

## اصلاحات ثبت‌شده در مرحله ۸

- مهاجرت NASEM hash با ترتیب اجرای migration پیش از seed سازگار شد.
- گردش موجودی شامل feed-mill site، ledger تغییرناپذیر، reservation، FEFO، release و consume اتمیک در migration اضافه شد.
- تاریخ رزرو FEFO آینده رد می‌شود و lotهایی که هنوز دریافت نشده‌اند وارد تخصیص نمی‌شوند.
- idempotency مصرف و تطبیق دقیق site/lot/reservation تقویت شد.
- snapshot موجودی تاریخچه reservationهای RELEASED/CONSUMED را نگه می‌دارد ولی فقط ACTIVE را از موجودی قابل‌دسترس کم می‌کند.
- وضعیت صفر موجودی تأییدشده از UNKNOWN تفکیک شد.
- CI جدید برای schema موجودی ۱۲ آزمون pgTAP اجرا می‌کند.

## یافته مسدودکننده جدید و اصلاح fail-closed

ممیزی اتصال عملیاتی نشان داد جدول ingredient_lots در حال حاضر ingredient_id دارد اما variant_id مرجع و قابل‌تأیید ندارد. کد snapshot قبلی به‌اشتباه variant_id=ingredient_id می‌ساخت؛ این نگاشت از نظر داده‌ای اثبات‌شده نبود و می‌توانست انطباق واریانت را به‌صورت کاذب تأیید کند.

اصلاح شد:
- در backend/src/adineh/database.py دیگر variant_id ساختگی تولید نمی‌شود.
- در backend/src/adineh/main.py مسیر operational stock projection تا ایجاد registry و FK معتبر واریانت، صریحاً STOCK_PROJECTION_BLOCKED برمی‌گرداند و هیچ stockout date یا purchase quantity ارائه نمی‌کند.
- این اصلاح عمداً fail-closed است؛ نباید برای دور زدن آن از ingredient_id به‌عنوان variant_id استفاده کرد.

## گیت‌های باز و معیار عبور

1. **Multi-Blend API:** solver و تست‌های سطح موتور وجود دارند؛ DTOهای API، endpoint نسخه‌دار، adapter داده معتبر و گردش‌کار UI هنوز کامل نیست.
2. **Robust Formulation API:** موتور interval-robust و آزمون‌های adverse-bound وجود دارند؛ اتصال به COA/lot در سطح API و UI و snapshotهای تأییدشده هنوز کامل نیست.
3. **Variant registry:** ایجاد مرجع canonical برای ingredient variant و FK معتبر lot-to-variant، مهاجرت داده و کنترل تعارض‌ها الزامی است.
4. **Stock projection/procurement:** snapshot باید tenant/site/variant/lot-bound و تازه باشد؛ lead time، safety stock، حد خرید، pack size و inbound delivery باید از داده تأییدشده بیاید، نه صفرهای پیش‌فرض یا فرض‌های نامحدود.
5. **UI فارسی RTL:** صفحه‌های چندجیره‌ای، Robust، موجودی، رزرو، FEFO و برآورد خرید هنوز به APIها متصل نشده‌اند.
6. **Concurrency و امنیت:** آزمون واقعی دو تراکنش هم‌زمان برای reserve/adjust/consume، idempotency تحت race، جداسازی دو tenant و stale snapshot هنوز باید افزوده شود.
7. **Mixing sheets:** تولید و کنترل برگه اختلاط با batch size، ترتیب توزین، تلورانس و reconciliation واقعی هنوز به گردش‌کار کامل متصل نیست.
8. پس از اصلاح موارد بالا، Root CI، Vendor CI، pgTAP، API integration و E2E باید روی آخرین SHA همگی سبز باشند.

## وضعیت آخرین commitها و CI

- آخرین اصلاح fail-closed variant در commit 3201cc7e1b3ab4909d39ddd8a85e859a0f368c91 ثبت شده است.
- CI سبز مستندشده مربوط به commit قبلی 380fd8669f8011736ee371f4730da9e8bf65c91e است.
- workflowهای pull_request روی SHA جدید action_required گزارش داده‌اند و job evidence قابل‌خواندن در دسترس نیست؛ بنابراین این اصلاحات هنوز CI-verified نیستند.

## تصمیم

**مرحله ۸ تکمیل نشده است.** بخش موتور و بخش‌هایی از ledger/FEFO و تست‌های پایه پیشرفت کرده‌اند، اما APIهای Multi-Blend/Robust، اتصال UI، variant registry، procurement/mixing sheet و آزمون‌های concurrency و E2E عملیاتی باز هستند. هیچ خروجی این مرحله مجوز تولید خوراک نیست؛ production_eligible=false حفظ شود. تا بسته‌شدن تمام گیت‌ها و سبز شدن CI روی آخرین commit، مرحله ۹ آغاز نشود.

## تکمیل ممیزی اتصال و API — 2026-12-16 (وضعیت همچنان IN PROGRESS)

### تغییرات ثبت‌شده
- دو endpoint نسخه‌دار و tenant-scoped برای پیش‌نمایش سناریویی اضافه شد:
  - `POST /v1/multi-blend/scenario`
  - `POST /v1/robust-formulation/scenario`
- ورودی‌ها typed و محدود به fixtureهای synthetic در محیط توسعه‌اند؛ نقش‌های مجاز owner/nutritionist هستند. در APP_ENV=production هر دو endpoint با 403 مسدودند و خروجی همواره `preview_only=true` و `production_eligible=false` دارد.
- شناسه‌های تکراری فرمول، تعارض داده یک ingredient_id بین فرمول‌ها، بازه معکوس، کلیدهای تکراری interval و تاریخ آینده رد می‌شوند.
- تست‌های API برای tenant scope، role guard، OpenAPI registration و پاسخ سناریویی افزوده شدند.
- CI/vendor run روی commit `deebae517a8ec4b3e200444bbde7482fa15e3df5`: runtime compile موفق؛ active-app **878 passed**؛ isolated/vendor **5 passed**؛ ساخت API image موفق.
- اولین اجرای جدید تست یک assertion نادرست در انتظار status داشت؛ خروجی واقعی موتور `ROBUST_SCENARIO_VALIDATED` بود. assertion اصلاح شد و اجرای vendor بعدی سبز شد.

### اصلاح زیرساخت CI دیتابیس
- به‌دلیل GitHub API rate limit، نصب `supabase/setup-cli@v1 version: latest` قابل اتکا نبود؛ workflow به `supabase/setup-cli@v3` با CLI ثابت `2.108.0` تغییر کرد.
- اجرای بعدی migrationها و seedها روی دیتابیس تمیز تا مرحله شروع containerها پیش رفت و migration `20261216120000_stage8_inventory_ledger_fefo.sql` بدون خطای SQL اعمال شد؛ اجرای اول فقط به اشغال پورت اختیاری Inbucket برخورد کرد.
- Inbucket که در تست‌های دیتابیس استفاده نمی‌شود از stack محلی مستثنا شد. اجرای مجدد پس از این اصلاح در حال بررسی است؛ تا دریافت نتیجه pgTAP، PASS دیتابیس اعلام نمی‌شود.

### یافته بحرانی در پروژه Supabase متصل
- پروژه `dradinehvand feed` با ref `rizjpwmyvxvtbyzcnnvr` فعال است.
- تاریخچه migration زنده شامل دو migration مرحله ۸ با نام‌های `20261215230402_stage8_inventory_ledger` و `20261215233049_stage8_inventory_fk_indexes` است که در پوشه migration شاخه فعلی و شاخه مبنای PR وجود ندارند.
- schema زنده از `inventory_sites` و ستون‌های `received_date/expiry_date` استفاده می‌کند؛ migration جدید شاخه از `feed_mill_sites` و `received_on/expires_on` استفاده می‌کند. قرارداد ستون‌ها و RPCهای موجود نیز با نسخه جدید یکسان نیست.
- در دیتابیس زنده `ingredient_variants` و `feed_mill_sites` وجود ندارند. جدول‌های inventory و lots در شمارش فعلی خالی‌اند، اما این موضوع مجوز نادیده‌گرفتن migration drift نیست.
- هیچ migration روی پروژه متصل اجرا نشد. قبل از deploy باید migrationهای خارج از Git با migration فعلی تطبیق داده شوند؛ اجرای کورکورانه migration جدید می‌تواند به خطای «table already exists» یا دوگانگی schema منجر شود.

### گیت‌های باز — مرحله ۸ هنوز PASS نیست
1. ساخت canonical ingredient-variant registry و FK معتبر lot-to-variant؛ تا آن زمان stock projection عملیاتی مسدود بماند.
2. تطبیق migration drift زنده و یکسان‌سازی نام جدول‌ها/ستون‌ها/RPCها بین کد، migration و Supabase.
3. تبدیل endpointهای سناریویی فعلی به workflow عملیاتی متصل به داده تأییدشده، همراه با tenant/site/lot snapshots و traceability.
4. تکمیل stock projection و procurement با inbound delivery، lead time، safety stock، pack size و supplier caps واقعی.
5. تکمیل mixing sheets و reconciliation بچ/تلورانس.
6. اتصال رابط فارسی RTL به APIهای واقعی چندمخلوطی، Robust و inventory؛ صفحه فعلی هنوز این workflowها را ندارد.
7. آزمون‌های واقعی race/concurrency، idempotency تحت رقابت، cross-tenant RLS و stale snapshots.
8. اجرای کامل Root CI، Vendor CI و pgTAP روی آخرین SHA پس از اصلاحات.

**تصمیم:** مرحله ۸ باز است؛ مرحله ۹ شروع نشود؛ `production_eligible=false` باقی بماند. Endpointهای تازه صرفاً ابزار توسعه/آزمایش‌اند و برای تولید خوراک مجاز نیستند.

### Fail-closed hardening of scenario APIs — 2026-12-16

Both scenario endpoints now require `APP_ENV=development` explicitly. Missing, staging, test, or production environment values fail closed with HTTP 403. A regression test covers the unset-environment case. This is intentionally a development-only API surface, not an operational production endpoint.

## آخرین تأیید خودکار کد — 2026-12-16

کد روی commit `bd0609bf4f1703d26b1eccab44a4b11c9b937c25` آزمایش شد:

- Root CI / PR run `49811175042`: **SUCCESS**
  - Backend: **880 passed**
  - Frontend/Vitest: **60 passed**
  - Playwright: **2 passed**
  - Archive/scientific asset integrity، compile، dependency audit، OpenAPI export، Compose validation، production API image و hardened-container smoke test: **SUCCESS**
  - PWA build و HiGHS WASM smoke test: **SUCCESS**
- Stage 8 local Supabase / PR run `49811175008`: **SUCCESS**
  - Supabase CLI ثابت `2.108.0`
  - تمام migrationها و seedها روی دیتابیس تمیز اعمال شدند.
  - pgTAP: **26/26 passed**
- Vendor run `49811159617`: **SUCCESS**
  - active-app: **880 passed**
  - isolated/vendor: **5 passed**
  - runtime compile، archive integrity و production API image: **SUCCESS**

### اصلاحات آخرین دور
- دو endpoint سناریویی Multi-Blend و Robust فقط در `APP_ENV=development` قابل استفاده‌اند؛ نبودن متغیر محیطی یا هر محیط دیگر با 403 مسدود می‌شود.
- helper قدیمی `fetch_inventory_stock_snapshot` که قبلاً می‌توانست `snapshot_verified=true` همراه با `variant_id=null` و پارامترهای خرید صفر برگرداند، اکنون صریحاً با `STOCK_PROJECTION_BLOCKED` پاسخ 409 می‌دهد. import بلااستفاده آن از main حذف و تست رگرسیون افزوده شد.
- pgTAP از 12 به 26 assertion گسترش یافت. دو assertion اولیه درباره RPCها اشتباهاً SECURITY DEFINER انتظار داشتند؛ قرارداد واقعی این توابع SECURITY INVOKER با search_path ثابت است. تست‌ها با مدل امنیتی واقعی اصلاح شدند و 26/26 موفق شدند.

**محدوده این PASS:** این نتایج تأیید نرم‌افزار و دیتابیس محلی تمیز روی commit فوق هستند؛ تأیید عملیاتی دیتابیس متصل یا قابلیت تولید خوراک محسوب نمی‌شوند.

**گیت‌های باز مرحله ۸:** migration drift پروژه Supabase متصل؛ canonical ingredient-variant registry و FK lot-to-variant؛ endpointهای عملیاتی و snapshot/procurement تأییدشده؛ mixing-sheet workflow؛ UI فارسی RTL؛ آزمون concurrency واقعی، stale snapshot و cross-tenant RLS. تا بسته‌شدن این موارد، مرحله ۸ **IN PROGRESS — NOT PASS** و مرحله ۹ متوقف بماند.


## تأیید مجدد آخرین head شاخه — ۲۰۲۶-۱۲-۱۶

آخرین head شاخه `integration/v1.6.3-engine` برابر `3990d82d281fe9acef2994893cab12e6994cf27e` است. این commit فقط همین سند checkpoint را نسبت به commit کد `bd0609bf4f1703d26b1eccab44a4b11c9b937c25` به‌روزرسانی کرده و تغییر اجرایی کد ندارد.

روی head فعلی، سه workflow مجزا مجدداً **SUCCESS** گزارش کرده‌اند:
- Root CI: run `49811722145` — همه jobهای Archive/scientific integrity، Frontend/PWA/Playwright و Backend/API image موفق.
- Stage 8 local Supabase: run `49811722090` — job دیتابیس محلی موفق.
- Vendor v1.6.3: run `49811706751` — job بازسازی و اعتبارسنجی بسته موفق.

تعداد آزمون‌های گزارش‌شده در اجرای کد بلافاصله پیش از این commit مستند است: Backend 880، Frontend 60، Playwright 2، pgTAP برابر 26/26 و isolated/vendor برابر 5. چون commit فعلی فقط مستندات را تغییر داده، این شواهد با کد آن head یکسان‌اند؛ با این حال نباید تعداد آزمون‌ها را به‌عنوان شمارش استخراج‌شده از log اجرای جدید معرفی کرد.

### تفسیر صحیح وضعیت

سبز بودن CI به معنی تکمیل Stage 8 نیست. این workflowها صحت build، قراردادهای فعلی، migrationهای محلی و آزمون‌های موجود را تأیید می‌کنند؛ اما موارد زیر همچنان مانع PASS نهایی‌اند:
1. migration drift بین Supabase متصل و migrationهای canonical شاخه؛ تا زمان تطبیق، هیچ migration جدیدی روی پروژه متصل اجرا نشود.
2. نبود canonical ingredient-variant registry و FK معتبر lot-to-variant؛ stock projection عملیاتی باید fail-closed بماند.
3. نبود API عملیاتی و امن برای Multi-Blend و Robust متصل به snapshot معتبر؛ endpointهای موجود صرفاً development scenario هستند.
4. نبود UI محصولی فارسی برای inventory، multi-blend، robust و mixing sheets.
5. نبود workflow کامل mixing-sheet و reconciliation با وزن واقعی.
6. نبود آزمون واقعی PostgreSQL concurrency/race، stale snapshot و cross-tenant isolation برای تمام مسیرهای مرتبط.
7. نبود اتصال عملیاتی procurement به lead time، safety stock، pack size، inbound delivery و supplier caps تأییدشده.

**نتیجه:** آخرین کد/ساخت قابل‌آزمون سبز است، اما مرحله ۸ از نظر قابلیت محصولی و اتصال عملیاتی هنوز **IN PROGRESS — NOT PASS** است. مرحله ۹ نباید آغاز شود و `production_eligible=false` باید حفظ شود.


## رفع ایراد CI آرشیو و تأیید مجدد — ۲۰۲۶-۱۲-۱۶

در اجرای موازی Root CI روی commit `afe1f062`، job آرشیو به‌علت فرض نادرست درباره محل ریشه manifest پیوستگی v0.8 شکست خورد: ۳۱ مسیر manifest از working directory پیدا نشدند. این خطا مربوط به مسیر اعتبارسنجی آرشیو قدیمی است و به‌تنهایی خطای موتور Stage 8 نیست، اما گیت CI سراسری را مسدود می‌کرد.

اصلاح در `.github/workflows/ci.yml` ثبت شد:
- به‌جای اجرای مستقیم `sha256sum -c` از یک working directory فرضی، همه ریشه‌های ممکن در پوشه استخراج‌شده بررسی می‌شوند.
- برای PASS باید دقیقاً یک ریشه وجود داشته باشد که تمام مسیرها و SHA-256های manifest را منطبق کند.
- مسیرهای مطلق و traversal با `..` رد می‌شوند.
- در صورت شکست، فایل‌های مفقود یا دارای hash نامنطبق گزارش می‌شوند؛ هیچ فایل یا hash نادیده گرفته نمی‌شود.

Commit اصلاح: `b4f0119f0945cf817fd8b5bd48b70c80e6b4d563`.

روی همین commit اجرای مجدد Root CI و Stage 8 database workflow آغاز شده‌اند. در زمان ثبت این یادداشت هنوز نتیجه نهایی دریافت نشده؛ بنابراین این اصلاح تا سبز شدن workflow تأییدشده محسوب نمی‌شود.

تأیید قبلی دیتابیس محلی تمیز روی commit `afe1f062` موفق بود، اما این تأیید جایگزین تطبیق migration drift پروژه Supabase متصل نیست. دسترسی مستقیم Supabase در این نشست با خطای انتخاب حساب متصل مواجه شد؛ هیچ SQL یا migration روی پروژه زنده اجرا نشده است. پیش از هر تغییر زنده باید حساب اتصال و schema فعلی دوباره خوانده و migration drift با روش غیرمخرب حل شود.


## بازبینی مجدد دسترسی‌ها و شواهد — ۲۰۲۶-۱۲-۱۶ (نوبت دوم)

### وضعیت CI روی آخرین head شاخه

آخرین head شاخه `integration/v1.6.3-engine` در زمان ممیزی برابر `4184e8ce7ba699210dfb494df0bed3bf89885383` تأیید شد. اجرای workflowهای push و pull_request روی همین SHA:

- Root CI push run `49823264034`: **SUCCESS**؛ jobهای Archive/scientific asset integrity، Backend tests/API image و Frontend/PWA موفق.
- Vendor validation push run `49823263948`: **SUCCESS**؛ تمام مراحل vendor-and-test موفق.
- Root CI pull_request run `49823282108`: **SUCCESS**.
- Stage 8 local Supabase pull_request run `49823282098`: **SUCCESS**؛ start services، اعمال همه migrationها و seedها روی دیتابیس تمیز و pgTAP همگی موفق.

این نتیجه‌ها تأیید می‌کنند ایراد مسیر آرشیو رفع شده و workflowهای موجود روی SHA فعلی سبز هستند؛ اما فقط schema محلیِ تعریف‌شده در شاخه را تأیید می‌کنند، نه سازگاری با دیتابیس زنده یا تکمیل محصولی Stage 8.

### اتصال مجدد موفق به Supabase پروژه جیره

حساب متصل درست با نام `Feed Dradinehvand$` انتخاب شد. پروژه `dradinehvand feed` با ref `rizjpwmyvxvtbyzcnnvr` در وضعیت `ACTIVE_HEALTHY` است. این پروژه با پروژه واکسیناسیون `vzcczkavlopznljnnehp` متفاوت است.

فقط عملیات خواندنی انجام شد؛ هیچ migration، DDL یا داده‌ای روی دیتابیس زنده تغییر نکرد.

### یافته‌های قطعی از schema و migration history زنده

- migration history زنده شامل نسخه‌های `20261215230402_stage8_inventory_ledger` و `20261215233049_stage8_inventory_fk_indexes` است؛ این دو فایل با همین نسخه/نام در پوشه canonical شاخه وجود ندارند.
- دیتابیس زنده از جدول `inventory_sites` استفاده می‌کند؛ migration جدید شاخه جدول `feed_mill_sites` را می‌سازد و RPCهای آن نیز به همین نام وابسته‌اند.
- دیتابیس زنده در `ingredient_lots` ستون‌های `received_date` و `expiry_date` دارد؛ migration شاخه ستون‌های جداگانه `received_on` و `expires_on` اضافه می‌کند. قرارداد نام ستون‌ها یکسان نیست.
- جدول زنده `ingredient_lots` فقط `ingredient_id` را به `ingredient_catalog` متصل می‌کند؛ ستون/مرجع `variant_id` و جدول `ingredient_variants` وجود ندارد. FK معتبر lot-to-variant مشاهده نشد.
- جدول‌های موجود زنده `inventory_movements` و `inventory_reservations` نیز ستون‌ها و قراردادهایی متفاوت از تعریف تازه شاخه دارند؛ بنابراین صرفاً هم‌نام بودن جدول‌ها به معنی سازگاری migration نیست.
- RLS روی `ingredient_lots`، `inventory_sites`، `inventory_movements` و `inventory_reservations` فعال است. این مشاهده به‌تنهایی جایگزین ممیزی policyها، نقش‌ها و آزمون cross-tenant نیست.
- شمار رکوردهای فعلی در `ingredient_lots`، `inventory_sites`، `inventory_movements` و `inventory_reservations` صفر است؛ خالی بودن جدول‌ها drift ساختاری را برطرف نمی‌کند و مجوز اجرای migration ناسازگار نیست.

### تصمیم ایمنی و کارهای لازم

1. اجرای migration `20261216120000_stage8_inventory_ledger_fefo.sql` روی پروژه زنده **ممنوع/متوقف** بماند تا migrationهای خارج از Git بازیابی و قرارداد schema/RPC با یک migration reconciliation واحد و قابل‌آزمون canonical شود.
2. ساخت registry و lot-to-variant FK باید بر اساس هویت‌های واقعی مواد/واریانت‌ها انجام شود؛ از نگاشت خودکار `ingredient_id = variant_id` یا seed حدسی استفاده نشود.
3. endpointهای Multi-Blend و Robust فعلی فقط fixture توسعه را می‌پذیرند؛ عملیاتی یا production-ready نیستند.
4. stock projection همچنان fail-closed است؛ هیچ stockout date یا purchase quantity نباید از داده ناقص ساخته شود.
5. UI محصولی چندمخلوطی، Robust، موجودی و برگه اختلاط و reconciliation هنوز تکمیل نشده‌اند.
6. آزمون concurrency واقعی، race/idempotency روی PostgreSQL و آزمون RLS با دو tenant مستقل هنوز گیت عبورند.

**وضعیت مرحله ۸ پس از این بازبینی: IN PROGRESS — NOT PASS.** CIهای کد و دیتابیس محلی سبز هستند، اما migration drift زنده و قابلیت‌های عملیاتی فوق هنوز مانع عبورند. مرحله ۹ آغاز نشود و `production_eligible=false` حفظ شود.


### ممیزی عمیق‌تر قرارداد RPC و RLS دیتابیس زنده

در بازبینی read-only کاتالوگ توابع و policyها، اختلاف قرارداد RPC نیز تأیید شد:

- RPC زنده `adineh_record_inventory_movement` ورودی `p_notes` دارد و `p_metadata` ندارد؛ نسخه فعلی کد شاخه `p_metadata` می‌فرستد.
- دیتابیس زنده تابع `adineh_reserve_inventory_stock` را دارد؛ migration شاخه تابع متفاوت `adineh_reserve_inventory_fefo` با ورودی‌های متفاوت تعریف می‌کند.
- امضای زنده `adineh_release_inventory_reservation` بر مبنای `p_reservation_id` و `p_operation_id` است؛ نسخه شاخه بر مبنای `p_site_id` و `p_operation_id` نوشته شده است.
- امضای زنده `adineh_consume_inventory_reservation` بر مبنای `p_reservation_id`، `p_operation_id` و `p_occurred_at` است؛ نسخه شاخه از `p_site_id` و `p_consume_operation_id` استفاده می‌کند.
- RPCهای فعلی زنده `SECURITY DEFINER` هستند و `search_path=pg_catalog` دارند؛ migration جدید شاخه RPCهای جایگزین را `SECURITY INVOKER` تعریف می‌کند. این تفاوت امنیتی باید در migration reconciliation آگاهانه حفظ/تصمیم‌گیری شود؛ صرفاً تغییر نام یا جایگزینی تابع کافی نیست.
- policyهای خواندن چهار جدول inventory و lot فقط برای `authenticated` و با شرط `private.adineh_is_tenant_member(tenant_id)` تعریف شده‌اند. نوشتن مستقیم از طریق این policyها مجاز نشده است؛ RPCهای backend مسیر نوشتن هستند.

بنابراین ناسازگاری صرفاً تفاوت نام جدول و تاریخ نیست؛ قرارداد RPC و مدل privilege نیز متفاوت است. تا وقتی نسخه canonical این توابع با امضاها و ACLهای واقعی مقایسه، تست و در migration مستقل سازگار نشده باشد، API فعلی نباید به‌عنوان متصل به دیتابیس زنده اعلام شود.

**گیت اضافه‌شده به فهرست عبور:** تست contract/integration باید برای هر RPC نام، آرگومان‌ها، return shape، privilege/SECURITY mode، actor authorization، idempotency و رفتار cross-tenant را با schema زنده و schema تمیز پوشش دهد.


### بررسی کد API و رابط کاربری روی head فعلی

- در `frontend/src/App.tsx` هیچ مسیر/بخش یا حتی شناسه متنی برای inventory، multi-blend، robust، mixing sheet، FEFO یا stock projection وجود ندارد؛ بنابراین UI مرحله ۸ واقعاً پیاده‌سازی نشده است، نه اینکه صرفاً مخفی یا غیرفعال باشد.
- در `backend/src/adineh/main.py` مسیرهای inventory و دو endpoint سناریویی وجود دارند، اما stock projection عمداً پیش از محاسبه پاسخ مسدودکننده می‌دهد و endpointهای Multi-Blend/Robust فقط در محیط development و با داده synthetic کار می‌کنند.
- `backend/src/adineh/database.py` هنوز نام جدول و RPCهای migration جدید را فراخوانی می‌کند؛ با امضاها و نام‌های RPC زنده که در بخش قبل ثبت شد، این اتصال برای موجودی عملیاتی با دیتابیس زنده سازگار نیست.
- در کد backend هیچ endpoint یا قرارداد محصولی برای mixing-sheet و reconciliation بچ/وزن واقعی یافت نشد.

این یافته‌ها نشان می‌دهد گیت‌های عملیاتی مرحله ۸ صرفاً مستندسازی نشده‌اند؛ قابلیت‌های لازم هنوز در محصول وجود ندارند یا عمداً fail-closed هستند. تا زمان ساخت UI و API عملیاتی و تست اتصال واقعی، ادعای تکمیل Stage 8 مجاز نیست.


## اصلاحات اجرایی پس از ممیزی مجدد — ۲۰۲۶-۱۲-۱۶

### اصلاحات backend و قرارداد API

- adapter ایجاد محل انبار اکنون از RPC واقعی `adineh_create_inventory_site` با پارامترهای `p_tenant_id`، `p_actor_user_id`، `p_site_code`، `p_site_name`، `p_operation_id` و `p_timezone` استفاده می‌کند؛ اعتبارسنجی کد/نام با قیود واقعی دیتابیس همسو شد.
- خواندن محل‌ها از `inventory_sites` به‌جای جدول اشتباه `feed_mill_sites` انجام می‌شود.
- ثبت گردش موجودی با نام پارامترهای RPC زنده همسو شد: `p_notes` به‌جای `p_metadata` و movement type به حروف کوچک canonical تبدیل می‌شود. چون RPC زنده metadata را ذخیره نمی‌کند، درخواست دارای metadata غیرخالی قبل از هر نوشتن با 422 رد می‌شود تا داده silently drop نشود.
- آزادسازی و مصرف رزرو بر مبنای `reservation_id` و امضای واقعی RPC زنده انجام می‌شود. payloadهای API از فیلدهای استفاده‌نشده حذف شدند.
- رزرو چندمحموله‌ای FEFO همچنان fail-closed است؛ RPC فعلی زنده `adineh_reserve_inventory_stock` فقط یک lot را می‌پذیرد. اجرای چند RPC مستقل برای تخصیص چند lot اتمیک نیست و عمداً انجام نمی‌شود.
- projection موجودی همچنان تا registry و FK معتبر variant مسدود است.

### آزمون‌های افزوده‌شده و نتیجه بازبینی

فایل `backend/tests/test_stage8_live_inventory_contract.py` برای تطبیق نام RPC، رد metadata غیرقابل‌ذخیره، قرارداد رزرو و fail-closed بودن FEFO افزوده شد. تست موجود `test_stage8_live_inventory_rpc_contract.py` نیز برای payload جدید آزادسازی/مصرف به‌روز شد.

اولین اجرای Vendor test روی commitهای میانی، 888/890 و سپس 889/890 آزمون را گذراند و دو شکست ناشی از تست‌های قراردادی قدیمی/فرض نادرست در تست تازه را آشکار کرد؛ این موارد اصلاح شدند. اجرای مجدد روی head `77bcc9b7dad9d2c7051ac38312b4cb1fce5e118f` در زمان ثبت این یادداشت هنوز در حال اجراست؛ نتیجه نهایی PASS هنوز ثبت نشده است.

### محدودیت باقی‌مانده

این اصلاحات قرارداد backend موجودی را به schema زنده نزدیک کرده‌اند، اما مرحله هشتم را کامل نمی‌کنند: migration drift هنوز باید به‌صورت canonical و قابل‌بازتولید حل شود؛ variant registry و FK lot-to-variant، FEFO چندمحموله‌ای اتمیک، procurement، API عملیاتی Multi-Blend/Robust، UI فارسی، mixing-sheet reconciliation و آزمون‌های concurrency/RLS هنوز گیت‌های باز هستند. هیچ migration یا DDL روی پروژه زنده اجرا نشده است.

**وضعیت مرحله ۸: IN PROGRESS — NOT PASS.**


## تکمیل گردش چرخه عمر Batch و راستی‌آزمایی مجدد — 2026-12-16

### پیاده‌سازی جدید روی HEAD
- Migration جدید: `supabase/migrations/20261216190000_stage8_atomic_batch_lifecycle.sql`.
- جدول رویدادهای چرخه عمر Batch با کلید idempotency یکتا در محدوده tenant اضافه شد.
- RPC `adineh_transition_inventory_reservation_batch` عملیات release/consume را برای تمام تخصیص‌های یک Batch در یک تراکنش اجرا می‌کند؛ تخصیص ناقص یا وضعیت مختلط موجب rollback می‌شود.
- مجموع وزن تخصیص‌ها پیش از تغییر وضعیت با مقدار درخواستی Batch تطبیق داده می‌شود.
- هنگام consume، انقضای reservation و وضعیت جاری lot (verified، COA-approved و غیرمنقضی با timezone محل) دوباره کنترل می‌شود؛ هر movement مصرفی به reservation متناظر متصل می‌شود.
- کلید tenant-operation با advisory transaction lock سریال می‌شود. برای timestamp اختیاری، مقدار null در رویداد ذخیره می‌شود تا retry بدون timestamp به دلیل now() متفاوت، idempotency را نشکند.
- API adapter و endpoint محافظت‌شده `POST /v1/inventory/reservation-batches/transition` اضافه شد. دسترسی همچنان از نقش‌های inventory operator و tenant context عبور می‌کند؛ RPC فقط برای service_role مجاز است.
- آزمون‌های جدید API و migration contract افزوده شدند؛ تست pgTAP ساختار، RLS، مجوزها، قفل، اتصال movement و idempotency را کنترل می‌کند.

### CI روی HEAD دقیق
HEAD: `1820cc0b6cd215fd35ab52dfea13bd226c9c2e58`

- Root PR CI run **2918: SUCCESS**.
  - Backend: **906 passed**.
  - Frontend/Vitest: **60 passed**.
  - Playwright: **2 passed**.
  - Archive/scientific asset integrity، OpenAPI، production API image و PWA/offline checks موفق.
- Stage 8 database workflow run **115: SUCCESS**.
  - Migrationها و seedها روی Supabase محلی پاک اعمال شدند.
  - pgTAP: **67/67** در سه فایل stage8 inventory schema، variant FEFO و batch lifecycle؛ Result: PASS.
- Vendor workflow run **780: SUCCESS**.
  - Active-app tests: **906 passed**.
  - Isolated/vendor tests: **5 passed**.
  - Bundle integrity، source manifests، ingredient bank/vendor SQL و production API image موفق.
- این شواهد فقط برای HEAD فوق معتبرند. هیچ migration یا DDL روی Supabase زنده اجرا نشده است.

### وضعیت تصمیم
این تغییر، گیت «batch release/consume اتمیک در لایه DB/API» را از حالت پیاده‌سازی‌نشده به **پیاده‌سازی‌شده و CI-verified** ارتقا می‌دهد؛ اما هنوز آزمون race واقعی با دو تراکنش مستقل و دو tenant انجام نشده است.

**مرحله ۸ همچنان IN PROGRESS — NOT PASS است.** موارد مسدودکننده باقی‌مانده:
1. CRUD امن، review/approval مستقل و lot-binding عملیاتی برای ingredient variant registry.
2. Multi-Blend و Robust متصل به snapshot واقعی lot/COA و policyهای تأییدشده؛ endpointهای scenario موجود synthetic/development-only هستند.
3. Stock projection و procurement واقعی با lead time، safety stock، pack size، inbound delivery و supplier caps تأییدشده؛ مسیر فعلی fail-closed باقی بماند.
4. UI فارسی کامل برای variant، lot، inventory، batch reservation و چندجیره‌ای/Robust.
5. Mixing-sheet workflow و ثبت وزن واقعی/reconciliation.
6. آزمون concurrency/race واقعی، cross-tenant isolation و stale-snapshot در PostgreSQL.
7. تطبیق و اجرای migration روی Supabase زنده فقط پس از بازبینی مستقل migration history و schema؛ در این checkpoint هیچ تغییر زنده انجام نشده است.

مرحله ۹ شروع نشود و `production_eligible=false` حفظ شود.


## بازبینی مجدد اولویت‌ها و شواهد — ۲۰۲۶-۱۲-۱۶، commit `191f1825dee96c37b6fab5a3cf9d26e7d2491bdc`

### نتیجه CI روی آخرین commit ثبت‌شده

- Root CI run `49879804792`: **SUCCESS**
  - Backend: **920 passed**.
  - Frontend/Vitest: **60 passed**.
  - Playwright: **2 passed**.
  - HiGHS WASM smoke، archive/scientific integrity، dependency audit، OpenAPI، production API image و hardened-container smoke: موفق.
- Vendor v1.6.3 run `49879804941`: **SUCCESS**
  - Runtime: **920 passed**.
  - Ingredient Bank: **5 passed**.
  - Manifest: **275 files PASS**؛ compile، vendor SQL validation و API image: موفق.
- Stage 8 local Supabase run `49879805007`: **SUCCESS**
  - تمام migrationها و seedها روی دیتابیس محلی پاک اعمال شدند.
  - pgTAP: **108/108 passed** در چهار فایل stage8؛ Result: PASS.
- این شواهد روی commit فوق معتبرند؛ استقرار یا اعمال migration روی Supabase متصل انجام نشده است.

### اصلاحات فنی این نوبت

1. مهاجرت نهایی `20261216220000_stage8_batch_consume_variant_gate.sql` بازبینی شد. این migration تابع مصرف بچ را دوباره تعریف می‌کرد و ترتیب قفل سایت/بچ/محموله را که در migration قبلی اصلاح شده بود، بازنویسی و حذف می‌کرد.
2. تابع نهایی اصلاح شد تا قفل‌ها به ترتیب سایت، بچ، رزروهای مرتب‌شده FEFO و سپس lot/variant گرفته شوند؛ تخصیص متعلق به سایت دیگر رد می‌شود و قفل اشتراکی واریانت تأییدشده هنگام مصرف باقی می‌ماند.
3. آزمون FEFO به‌جای اتکا به ترتیب قدیمی `lot_id`، ترتیب انقضا، دریافت، lot و reservation را بررسی می‌کند. آزمون regex نیز با الگوی سازگار PostgreSQL بازنویسی شد.
4. workflow دیتابیس فقط با push و workflow_dispatch اجرا می‌شود؛ trigger موازی pull_request حذف شد تا دو stack محلی برای پورت‌های ثابت رقابت نکنند. نام سرویس ایمیل در exclude به `mailpit` اصلاح شد.

### اولویت‌بندی وضعیت مراحل بعدی

| اولویت | مرحله | شواهد فعلی | گیت‌های باقی‌مانده |
|---|---|---|---|
| P0 | ۸ — موجودی، FEFO، Multi-Blend، Robust و Mixing | مهاجرت محلی و 108 pgTAP، API/backend و قراردادهای موجود سبز | registry و batch در Supabase زنده deploy نشده؛ migration drift، API عملیاتی، UI، procurement، mixing sheets و race tests باز |
| P1 | ۲ و ۴ — داده علمی و بانک مواد اولیه | 65 ingredient catalog، 133 reference profiles | 91 profile ناقص، 40 missing، 2 ambiguous؛ 55 source version و 14 requirement profile در وضعیت draft؛ تأیید علمی/مجوز و داده‌های COA لازم |
| P2 | ۹ — Pre-Starter، رشد جبرانی و مکمل‌ها | کد v1.6.3 و مسیر Solver/Validator آزموده شده؛ 920 runtime tests موفق | 489 supplement specs در DB همگی draft؛ model_parameters زنده صفر؛ داده طولی BP/BPD و holdout مستقل فارم برای کالیبراسیون وجود ندارد؛ پروفایل Pre-Starter تأییدشده برای هر سویه/جنس لازم است |
| P3 | ۱۰ — API/DB/RLS/tenant security | 36+ جدول public مشاهده‌شده دارای RLS؛ migrationهای محلی و pgTAP سبز | tenant_memberships زنده صفر؛ آزمون دو tenant واقعی موجود نیست؛ هیچ FORCE RLS مشاهده نشده؛ migration drift و staging مستقل باید حل شود |
| P4 | ۱۱ — رابط فارسی و آفلاین | PWA/Vitest 60 و Playwright 2 موفق | صفحه‌های محصولی inventory، variant، Multi-Blend، Robust، procurement و mixing sheet در navigation فعلی وجود ندارند؛ تست iOS Safari و دستگاه دوم لازم است |
| P5 | ۱۲ — آزمون نهایی و انتشار | build، container smoke و تست‌های نرم‌افزاری سبز | داده واقعی چند فارم، آزمون کارخانه، concurrency/load، backup/restore، تأیید مستقل تغذیه و release gate لازم است |

### مشاهده فقط‌خواندنی Supabase متصل

پروژه متصل `rizjpwmyvxvtbyzcnnvr` در وضعیت ACTIVE_HEALTHY و PostgreSQL 17.12 است. در این نوبت فقط queryهای read-only اجرا شد:

- جداول موجودی `inventory_sites`، `inventory_movements`، `inventory_reservations` و `ingredient_lots` خالی‌اند؛ شمار lot/site/movement/reservation همگی صفر است.
- `ingredient_variants` و `inventory_reservation_batches` در schema متصل وجود ندارند؛ ستون `variant_id` نیز در `ingredient_lots` وجود ندارد.
- migration history متصل تا `20261215233049` می‌رسد؛ migrationهای registry و batch جدید شاخه در پروژه متصل اعمال نشده‌اند.
- تمام جدول‌های public بررسی‌شده RLS فعال دارند؛ FORCE RLS روی آن‌ها مشاهده نشد. policyهای tenant-scoped موجودند، اما به‌علت صفر بودن tenant membership و داده عملیاتی، آزمون دو tenant واقعی هنوز انجام نشده است.
- `ingredient_use_policies`، `ingredient_use_policy_reviews` و `model_parameters` در پروژه متصل رکوردی ندارند؛ 489 supplement specification همگی draft هستند.

### تصمیم گیت

**مرحله ۸ هنوز PASS نهایی نیست**؛ فقط گیت پیاده‌سازی محلی و CI آن تأیید شده است. گیت عملیاتی به علت نبود registry/batch در Supabase متصل، migration drift، نبود داده lot/COA و نبود UI/workflowهای محصولی باز می‌ماند.

مرحله ۹ از نظر نرم‌افزار قابل آزمون است، اما کالیبراسیون زیستی و فعال‌سازی داده‌های draft مجاز نیست. مراحل ۱۰ تا ۱۲ نیز با وجود بخش‌های آزموده‌شده، هنوز کامل نیستند. `production_eligible=false` حفظ شود؛ هیچ migration روی پروژه متصل اجرا نشود تا مسیر staging و تطبیق migration history تأیید شود.


## تأیید آخرین دور رابط انبار و API واریانت — ۲۰۲۶-۱۲-۱۶

### تغییرات جدید در شاخه
- فرم فارسی ثبت محل انبار با اعتبارسنجی ورودی و operation_id پایدار در retry حفظ شد.
- فرم ثبت پیش‌نویس ingredient variant افزوده شد؛ شناسه ماده، کد/نام واریانت، source_id، نسخه منبع، SHA-256، locator، evidence_class و license_status را می‌گیرد.
- ایجاد واریانت فقط draft است؛ UI هیچ ادعای approval نمی‌کند و هیچ lot را خودکار bind نمی‌کند.
- هنگام تغییر tenant، داده‌های draft و شناسه عملیات محلی پاک می‌شوند تا state یک tenant به tenant دیگر نشت نکند.
- تست‌های UI برای نمایش الزامات provenance، پیش‌نویس بودن و عدم ایجاد اتصال خودکار lot افزوده شدند.
- تست‌های API برای tenant/actor scope، نقش‌های مجاز ایجاد واریانت، owner-only reviewer assignment، actor واقعی در review و tenant-scoped listing افزوده شدند.

### شواهد خودکار آخرین commit
آخرین commit کدِ اعتبارسنجی‌شده پیش از ثبت این checkpoint: `288e0b2284462637cd862372747d2f8b4c2a25d4`

- Root CI run `49891230118`: **SUCCESS**
  - Backend: **926 passed**
  - Frontend/Vitest: **63 passed در ۸ فایل**
  - Playwright: **2 passed**
  - HiGHS WASM smoke، archive/scientific asset integrity، API image/container smoke: **SUCCESS**
- Vendor run `49891230172`: **SUCCESS**
- Local Supabase DB run `49891056006`: **SUCCESS**
  - تمام migrationها از صفر روی stack موقت اعمال شدند.
  - pgTAP: **108/108 passed** در ۴ فایل.
  - stack پس از تست متوقف شد.
- این workflow دیتابیس روی commit رابط کاربری `4cb064283f028b2efb7a32238f8e12204e9d71da` اجرا شد؛ از آن commit تا آخرین commit فقط تست‌های backend/API اضافه شده‌اند و هیچ SQL یا migration تغییر نکرده است.

### وضعیت دقیق گیت‌ها
- **کد و تست محلی:** PASS برای migration replay، pgTAP 108/108، API 926، Frontend 63 و E2E 2.
- **دیتابیس متصل:** NOT PASS؛ migration history زنده همچنان تا `20261215233049` است و migrationهای registry/batch شاخه هنوز deploy نشده‌اند.
- **امنیت tenant واقعی:** NOT VERIFIED؛ عضویت‌های tenant واقعی برای آزمون دو tenant وجود ندارد/قابل اثبات نیست.
- **رقابت واقعی چند session:** NOT VERIFIED؛ تست‌های فعلی lock-order و idempotency را با assertionهای schema/transaction پوشش می‌دهند اما جای race test مستقل دو connection را نمی‌گیرند.
- **workflow عملیاتی Multi-Blend/Robust/stock projection/procurement/mixing sheets:** NOT COMPLETE؛ endpointهای scenario فقط development-only و preview-only هستند؛ stock projection تا تکمیل binding و تطبیق schema عمداً blocked است؛ رابط کامل این گردش‌کارها هنوز وجود ندارد.
- **production_eligible=false** حفظ می‌شود.

### تصمیم
این دور، کیفیت و پوشش تست را بهتر کرده اما **مرحله ۸ هنوز IN PROGRESS — NOT PASS است**. هیچ migration یا write روی Supabase متصل انجام نشده است. ادامه کار روی دیتابیس زنده تا تهیه backup قابل‌بازیابی، snapshot schema-only و تطبیق migration drift متوقف می‌ماند؛ توسعه و تست روی محیط محلی رایگان ادامه‌پذیر است.


## دور تکمیلی ممیزی و رفع ایرادهای واقعی — ۲۰۲۶-۱۲-۱۶

### اصلاحات اجرایی
- در `backend/src/adineh_v163/procurement.py` تاریخ snapshot موجودی اکنون ISO date string یا `date` معتبر را می‌پذیرد، رشته تاریخ را صریح parse می‌کند، تاریخ malformed را رد می‌کند و snapshot با تاریخ آینده را fail-closed رد می‌کند.
- چهار آزمون رگرسیون برای تاریخ ISO معتبر، تاریخ آینده، حالت OPERATIONAL و قالب تاریخ نامعتبر افزوده شد.
- overlay متناظر به‌صورت deterministic و fail-closed در `backend/scripts/patch_v163_procurement_date_guard.py` برای runtime ایزوله v1.6.3 اعمال می‌شود؛ source archive اصلی بدون دستکاری حفظ شده است.
- Docker base image به mirror عمومی ECR تغییر کرد تا محدودیت Docker Hub 429 مانع build نشود؛ assertion آزمون static نیز با image واقعی همسو شد.

### شواهد CI روی HEAD `9aa7eed74259637cc872ea7e90f8dead8579caed`
- Root CI run `49897328574`: **SUCCESS**
  - Backend: **930 passed**.
  - Frontend/Vitest: **63 passed** در ۸ فایل.
  - Playwright: **2 passed**.
  - Archive/scientific asset integrity، compile، dependency audit، OpenAPI export، Compose validation، production API image و hardened-container smoke test: **SUCCESS**.
  - PWA build و HiGHS WASM smoke test: **SUCCESS**.
- Vendor v1.6.3 run `49897328520`: **SUCCESS**
  - Active-app/vendor runtime tests: **930 passed**.
  - Ingredient Bank: **5 passed**.
  - Archive integrity و manifest: **275 فایل root / 199 فایل core**؛ compile، source manifest، ingredient bank، vendor SQL و production API image: **SUCCESS**.
  - Runtime: **54 ماژول** و **21 فایل آزمون**.
- Stage 8 local Supabase run مرجع `49891056006`: **SUCCESS**؛ migration replay و pgTAP برابر **108/108**. از commit آن اجرا تا HEAD فوق هیچ فایل SQL یا migration تغییر نکرده است؛ این مدرک، آزمون دیتابیس زنده نیست.
- اجرای Security Advisor در ممیزی read-only قبلی: `issues=[]` در severity info؛ این نتیجه جایگزین آزمون cross-tenant و race واقعی نیست.

### وضعیت دقیق و موانع باقیمانده
1. schema متصل هنوز با migration chain شاخه همسان نیست: `inventory_sites` در برابر `feed_mill_sites`، تاریخ‌های `received_date/expiry_date` در برابر قراردادهای جدید و نبود `ingredient_variants`، `inventory_reservation_batches` و FK `ingredient_lots.variant_id`. هیچ DDL یا migration روی دیتابیس متصل اجرا نشده است.
2. مسیر `POST /v1/inventory/stock-projection` عمداً `STOCK_PROJECTION_BLOCKED` برمی‌گرداند تا binding lot-to-variant و parity دیتابیس تأیید شود.
3. endpointهای Multi-Blend و Robust فعلاً فقط synthetic/development scenario و preview-only هستند؛ API عملیاتی متصل به snapshot تأییدشده lot/COA و policy موجود نیست.
4. در رابط محصول، فقط workspace محدود inventory/variant وجود دارد؛ workflowهای محصولی Multi-Blend، Robust، stock projection، procurement، FEFO چندمحموله‌ای و mixing-sheet/reconciliation به UI کامل متصل نشده‌اند.
5. API یا UI کامل برای ثبت وزن واقعی و تطبیق برگه اختلاط با batch واقعی تأیید نشده است.
6. آزمون race با دو PostgreSQL session مستقل و آزمون end-to-end با دو tenant واقعی هنوز انجام نشده‌اند؛ تست‌های schema و lock contract جایگزین آن‌ها نیستند.
7. داده عملیاتی lot/site/movement/reservation در snapshot قبلی صفر بود؛ بنابراین هیچ ادعای FEFO واقعی، stockout، خرید یا اختلاط واقعی قابل پذیرش نیست.

### تصمیم گیت
**Stage 8 همچنان IN PROGRESS — NOT PASS است.** بخش نرم‌افزار، تست‌های backend/frontend، vendor packaging و build اکنون روی HEAD فوق سبز هستند؛ اما این به معنی تکمیل قابلیت محصولی یا تأیید دیتابیس زنده نیست. تا رفع موارد ۱ تا ۶ و عبور آزمون‌های عملیاتی، `production_eligible=false` حفظ شود و Stage 9 شروع نشود.


## دور تکمیلی: فهرست محموله‌ها، رفتار UI در migration drift و CI نهایی — ۲۰۲۶-۱۲-۱۶

### تغییرات اجرایی جدید روی HEAD `7341f6242926ab72ad07f118f960ba80495912d4`
- تابع `fetch_inventory_lots` با فیلتر اجباری tenant، حذف lotهای حذف‌شده، ترتیب پایدار expiry/received/lot_id و سقف صفحه 500 اضافه شد.
- API جدید `GET /v1/inventory/lots` فقط با tenant استخراج‌شده از هویت احراز‌شده کار می‌کند؛ tenant از query/body قابل override نیست.
- اگر ستون `variant_id` هنوز در schema زنده وجود نداشته باشد، پاسخ صریح `409 LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED` برمی‌گردد؛ هیچ هویت واریانت یا موجودی حدس زده نمی‌شود.
- مسیر خواندن variant registry نیز نبود جدول را با همین کد خطای migration گزارش می‌کند.
- رابط `InventoryWorkspace` فهرست lotها را نمایش می‌دهد و در صورت نبود migration، اطلاعات محل‌های انبار را به‌دلیل خطای مستقل variant/lot از دسترس خارج نمی‌کند؛ محدودیت‌ها جداگانه نمایش داده می‌شوند.
- آزمون‌های جدید API/adapter شامل tenant scoping، پاسخ cross-tenant، اندازه صفحه نامعتبر، migration missing و مسیر API با principal احراز‌شده هستند.

### شواهد CI روی HEAD `7341f6242926ab72ad07f118f960ba80495912d4`
- Root CI run `49901395077`: **SUCCESS**
  - Backend: **938 passed**.
  - Frontend/Vitest: **63 passed** در ۸ فایل.
  - Playwright: **2 passed**.
  - Archive/scientific assets، dependency audit، compile، OpenAPI، Compose، production API image و hardened-container smoke test: **SUCCESS**.
  - PWA build و HiGHS WASM smoke test: **SUCCESS**.
- Vendor v1.6.3 run `49901395145`: **SUCCESS**
  - Backend/vendor tests: **938 passed**.
  - Iran Ingredient Bank: **5 passed**.
  - Manifest: 275 فایل root و 199 فایل core؛ runtime شامل 54 ماژول و 21 فایل آزمون.
  - Compile، manifest، ingredient bank، vendor SQL و production API image: **SUCCESS**.
- Local Supabase run `49900765113`: **SUCCESS**؛ تمام migrationهای موجود در شاخه از دیتابیس پاک replay شدند و pgTAP برابر **108/108** موفق شد. لاگ اجرای replay صراحتاً migrationهای `20261216170000`، `20261216190000`، `20261216210000` و `20261216220000` را اعمال کرده است.
- اجرای مجدد local Supabase روی HEAD جدید `7341f624` با run `49901395082` در زمان ثبت این گزارش هنوز در حال اجرا است؛ هیچ فایل `supabase/**` بین run موفق `49900765113` و HEAD فعلی تغییر نکرده است.

### بازبینی مجدد دیتابیس متصل (read-only)
در بررسی مستقیم و فقط‌خواندنی در همین دور:
- `ingredient_lots`: صفر
- `inventory_sites`: صفر
- `inventory_movements`: صفر
- `inventory_reservations`: صفر
- `tenant_memberships`: صفر
- `ingredient_variants`، `inventory_reservation_batches` و `inventory_reservation_batch_events`: وجود ندارند.
- `ingredient_lots.variant_id`: وجود ندارد.
- RPCهای `adineh_reserve_inventory_fefo_batch` و `adineh_transition_inventory_reservation_batch`: وجود ندارند.
- Security Advisor: `issues=[]` در سطح info؛ این نتیجه جایگزین آزمون cross-tenant واقعی نیست.

### گیت نهایی
**Stage 8 همچنان IN PROGRESS — NOT PASS است.** کد و CI برای inventory lot listing و نمایش محدودیت migration تکمیل و سبز شده‌اند؛ با این حال migrationهای registry/batch روی دیتابیس متصل deploy نشده‌اند، داده و tenant membership واقعی وجود ندارد، stock projection/procurement عملیاتی هنوز fail-closed است و workflow کامل Multi-Blend/Robust/Mixing در UI/API عملیاتی تأیید نشده است. هیچ migration یا داده‌ای روی دیتابیس متصل تغییر نکرده است. `production_eligible=false` حفظ شود.


## بازتأیید نهایی دور بعدی — ۲۰۲۶-۱۲-۱۷

### وضعیت GitHub روی HEAD مستندات `a2a1dbb4fbd9e58938e2e6ee3f915052d5d00e6c`
- Root CI push run `49902045936`: **SUCCESS**؛ jobهای archive/scientific integrity، backend/API image و frontend/PWA همگی موفق.
- Root CI pull-request run `49902057571`: **SUCCESS**؛ backend دقیقاً **938 passed**؛ build و تست‌های OpenAPI/Compose/API image/hardened-container موفق.
- Frontend job در run فوق: نصب وابستگی‌ها، Chromium، audit و PWA build موفق. شمارش دقیق Vitest/Playwright از log این run استخراج نشده و در این سند ادعا نمی‌شود.
- Vendor v1.6.3 run `49902045961`: **SUCCESS**؛ runtime tests برابر **938 passed**، بانک مواد اولیه ایران **5 passed**، manifest شامل 275 فایل root و 199 فایل core، ساخت API image موفق.
- آخرین اجرای local Supabase روی کد و تمام migrationهای فعلی: run `49901395082`، **SUCCESS**؛ migration replay کامل از صفر، شامل migrationهای variant registry و batch lifecycle؛ pgTAP **108/108**. هیچ SQL/migration بعد از آن تا HEAD مستندات تغییر نکرده است.

### بازتأیید read-only پروژه متصل
در ۲۰۲۶-۱۲-۱۷، پروژه `rizjpwmyvxvtbyzcnnvr` مجدداً از طریق Supabase API و SQL فقط‌خواندنی بررسی شد:
- پروژه ACTIVE_HEALTHY، PostgreSQL 17.12.
- آخرین migration زنده همچنان `20261215233049_stage8_inventory_fk_indexes` است؛ migrationهای بعدی شاخه روی live اعمال نشده‌اند.
- شمارش زنده: tenant_memberships=0، ingredient_lots=0، inventory_sites=0، inventory_movements=0، inventory_reservations=0.
- `ingredient_variants`، `inventory_reservation_batches`، `inventory_reservation_batch_events`، `ingredient_lots.variant_id` و RPCهای FEFO batch در live وجود ندارند.
- Supabase issues check تکمیل شد؛ 43 مورد INFO از نوع unused-index و هیچ finding با شدت بالاتر در خروجی دریافت‌شده گزارش نشد. شاخص استفاده‌نشده حذف نشد؛ بدون workload واقعی حذف index مجاز نیست.
- هیچ DDL، migration، write، seed یا deploy روی پروژه متصل انجام نشد.

### تصمیم بدون تغییر
CI سبز، قابلیت‌های فعلی شاخه و migration replay محلی را تأیید می‌کند؛ اما به‌هیچ‌وجه سازگاری live یا workflow عملیاتی را ثابت نمی‌کند. به علت نبود schema-only snapshot قابل‌بازیابی، نبود tenant و داده عملیاتی، و نبود UI/API عملیاتی end-to-end، **Stage 8 = IN PROGRESS — NOT PASS** باقی می‌ماند. `production_eligible=false` حفظ شود و Stage 9 آغاز نشود.


## دور تکمیلی UI و بازاجرای کامل CI — ۲۰۲۶-۱۲-۱۷

### تغییرات ثبت‌شده در شاخه
روی HEAD کد `cdb67f2ae602b806f10a5ea28a09a1cbdd6e534a`:
- گردش‌کار واریانت در `InventoryWorkspace` از ثبت پیش‌نویس فراتر رفت: تخصیص بازبین مستقل (فقط owner)، ثبت تصمیم approve/block/supersede و اتصال lot به واریانت تأییدشده با provenance.
- فرم اتصال lot فقط محموله‌های `verified` با `coa_review_status=approved` و واریانت‌های `approved + active` را نمایش می‌دهد.
- کلاس مدرک اتصال lot به گزینه‌های سازگار با RPC دیتابیس محدود شد: فقط `COA` و `laboratory`. گزینه‌های نامعتبر قبلی حذف شدند.
- برای عملیات lifecycle، شناسه idempotency تا دریافت پاسخ معتبر حفظ می‌شود و شکل پاسخ سرور بررسی می‌شود.
- پاسخ‌های دیررس درخواست‌های tenant قبلی هنگام تغییر فضای کاری نادیده گرفته می‌شوند؛ state فرم‌های واریانت/بازبینی/اتصال نیز هنگام تغییر tenant پاک می‌شود.
- تست‌های UI به‌روزرسانی شدند. یک assertion اولیه که پیام مخصوص حالت loaded را در SSR اولیه انتظار داشت حذف شد؛ اجرای نهایی CI آن را تأیید کرد.

### شواهد نهایی CI روی HEAD فوق
- Root push run `49906543484`: **SUCCESS**.
- Root pull-request run `49906554584`: **SUCCESS**.
  - Backend: **938 passed**؛ compile، dependency audit، OpenAPI، Compose، production API image و hardened-container smoke test موفق.
  - Frontend/Vitest: **63 passed** در ۸ فایل.
  - Playwright: **2 passed**؛ PWA offline reload و HiGHS worker/WASM.
  - PWA precache manifest: **8 فایل** تأیید شد؛ HiGHS WASM smoke test موفق.
- Vendor run `49906543530`: **SUCCESS**؛ runtime **938 passed**، بانک مواد اولیه ایران **5 passed**، manifestها **275 فایل root / 199 فایل core**، build تصویر production موفق.
- Local Supabase run `49906543679`: **SUCCESS**؛ clean migration replay از صفر و pgTAP **108/108**. هیچ SQL/migration در این دور تغییر نکرده است.
- PR #4 هنوز Draft و باز است؛ merge انجام نشده است.

### تصمیم گیت
این دور، گردش‌کار UI واریانت را کامل‌تر کرد و build/testهای کد و replay محلی را سبز نگه داشت؛ اما پذیرش عملیاتی Stage 8 هنوز ممکن نیست. Multi-Blend و Robust همچنان preview/scenario هستند؛ stock projection/procurement fail-closed است؛ mixing/reconciliation به بچ واقعی متصل و تأیید نشده؛ آزمون race با دو session مستقل و دو tenant واقعی انجام نشده؛ و schema زنده هنوز migrationهای variant/batch را ندارد. **Stage 8 = IN PROGRESS — NOT PASS**؛ `production_eligible=false` حفظ و Stage 9 متوقف بماند.
