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
