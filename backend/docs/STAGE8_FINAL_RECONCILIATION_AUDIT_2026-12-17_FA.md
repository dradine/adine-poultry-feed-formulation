# ممیزی تطبیقی نهایی مرحله ۸ — ۲۰۲۶-۱۲-۱۷

## نتیجه اجرایی
**وضعیت مرحله ۸: IN PROGRESS — NOT PASS. مرحله ۹ آغاز نشود.**
**production_eligible=false** باقی بماند.

این ممیزی برای جلوگیری از دوباره‌کاری، شاخه `integration/v1.6.3-engine`، PR #4، کد موتور، API، adapter دیتابیس، migrationها، تست‌های backend/frontend، workflowهای GitHub و پروژه Supabase متصل را با یکدیگر تطبیق داد. این سند وضعیت فعلی را بر گزارش‌های قدیمی‌تر اولویت می‌دهد. موارد قدیمی‌تر در checkpoint فقط تاریخچه تغییرات‌اند؛ اگر با این سند تعارض دارند، یافته‌های همین ممیزی ملاک‌اند.

## ۱. هویت و وضعیت مخزن
- Repository: `dradine/adine-poultry-feed-formulation`
- Branch: `integration/v1.6.3-engine`
- PR: [#4](https://github.com/dradine/adine-poultry-feed-formulation/pull/4)
- PR state: open, Draft, mergeable=true, merged=false.
- HEAD زمان ممیزی: `14a9e04959241bb0b77c128112e86230fdfec408` (این ممیزی و یادداشت تحویل).
- آخرین commit اجرایی که آزمون‌های کامل کد و DB روی آن اجرا شده‌اند: `cdb67f2ae602b806f10a5ea28a09a1cbdd6e534a`.
- از commit اجرایی فوق تا HEAD مستندات، تغییر اجرایی یا SQL/migration گزارش نشده؛ commitهای بعدی فقط مستندات‌اند.

## ۲. ماتریس تطبیق مرحله ۸

| حوزه | پیاده‌سازی موجود | آزمون/شاهد | نتیجه |
|---|---|---|---|
| موتور Multi-Blend | LP چندفرمولی با قیود اشتراکی موجود در v1.6.3 | تست موتور و regressionها در backend suite | موتور موجود؛ مسیر عملیاتی API/UI وجود ندارد |
| موتور Robust | interval-robust با adverse bounds و provenance fields موجود | تست adverse-bound، ratio و interval validation | موتور موجود؛ اتصال به COA/lot تأییدشده عملیاتی نیست |
| Procurement | محاسبه نیاز/کسری/حد خرید/pack/cost در core موجود؛ guard تاریخ snapshot نیز اضافه شده | تست‌های procurement و تاریخ snapshot | کتابخانه محاسباتی موجود؛ ورودی‌های خرید/تأمین واقعی و adapter عملیاتی متصل نیست |
| Stock projection | موتور scenario و کنترل تازگی/هویت در core موجود | تست‌های unit برای stale/unverified/mismatch/zero stock | API فعال عمداً fail-closed است؛ stock snapshot معتبر از DB زنده قابل تولید نیست |
| Inventory ledger | migration و RPCهای site/movement/reserve/release/consume | local DB replay و pgTAP | روی DB محلی تست شده؛ schema زنده فقط بخشی از این زنجیره را دارد |
| Variant registry | migrationها و workflow draft/reviewer/approve/block/supersede و lot binding در شاخه موجود | API/UI tests و pgTAP | در branch موجود؛ در Supabase زنده deploy نشده |
| FEFO batch | migration/RPC رزرو اتمیک چند lot و batch lifecycle در branch موجود | تست‌های local DB و API contract | در local replay موفق؛ در live وجود ندارد |
| Mixing sheet | موتور برگه توزین، گردکردن و metadata محموله در core موجود | تست‌های core/workbench | تولید برگه پیش‌بینی‌شده موجود؛ workflow محصولی ثبت وزن واقعی و reconciliation با ledger تکمیل/تأیید نشده |
| UI موجودی | InventoryWorkspace شامل site/lot/variant review و bind | Vitest | بخشی از workflow واریانت/lot موجود؛ جایگزین UI کامل procurement/multi-blend/robust/mixing نیست |
| امنیت tenant | tenant-scoped routes، actor از principal احراز‌شده، RLS و RPC contract | تست‌های API و static/pgTAP | تست‌های قراردادی موفق؛ دو tenant واقعی و آزمون cross-tenant واقعی اثبات نشده |
| Concurrency | transaction/locking/idempotency logic و assertionهای migration | pgTAP و unit/API | آزمون race با دو اتصال مستقل PostgreSQL هنوز اجرا/اثبات نشده |

## ۳. بررسی کد و تصمیم اصلاحی

### ۳.۱ Multi-Blend و Robust
فایل‌های مرجع:
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/multi_blend.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/robust_formulation.py`
- `backend/src/adineh/main.py` مسیرهای `/v1/multi-blend/scenario` و `/v1/robust-formulation/scenario`

هر دو endpoint فقط با `APP_ENV=development` و ورودی صریحاً synthetic قابل استفاده‌اند؛ نقش کاربر نیز owner/nutritionist است. خروجی preview-only و `production_eligible=false` است. این محدودسازی صحیح است و نباید برای بستن ظاهری Stage 8 حذف شود. گام واقعی بعدی ساخت operational API مبتنی بر داده‌های server-side و نسخه‌دار است، نه پذیرش ماتریس/قیمت/موجودی آزاد از client.

### ۳.۲ Stock projection
- `backend/src/adineh/main.py` مسیر `POST /v1/inventory/stock-projection` پاسخ `STOCK_PROJECTION_BLOCKED` می‌دهد.
- `backend/src/adineh/database.py` تابع `fetch_inventory_stock_snapshot` نیز 409 می‌دهد و دیگر `variant_id` ساختگی یا procurement settings صفر تولید نمی‌کند.
- این رفتار با schema زنده و فقدان binding معتبر هماهنگ است؛ در این ممیزی تغییر کد لازم/ایمن تشخیص داده نشد.

### ۳.۳ Procurement و mixing
هسته‌های محاسباتی موجود را نباید دوباره از صفر نوشت. شکاف واقعی در orchestration/API/UI است: snapshot یکپارچه و immutable، منبع/نسخه قیمت، supplier caps، min order، pack size، inbound delivery، lead time، safety stock، ثبت batch واقعی، وزن واقعی و variance reconciliation باید به ledger متصل شوند. تا آن زمان برگه اختلاط فقط دستور توزین مورد انتظار است و نباید به‌عنوان batch تولیدشده یا مصرف ثبت‌شده گزارش شود.

### ۳.۴ Inventory/variant lifecycle
`InventoryWorkspace` در شاخه قابلیت ثبت draft، تخصیص بازبین مستقل، تصمیم review و lot binding با provenance را دارد. فرم اتصال lot به واریانت approved/active و lot verified با COA approved محدود شده است. این قسمت از UI تکرار/بازنویسی نمی‌شود؛ توسعه بعدی باید به workflowهای عملیاتی چندجیره‌ای، robust، خرید، رزرو چندمحموله‌ای و reconciliation محدود شود.

### ۳.۵ Migration drift
یافته قدیمی درباره نام‌های `feed_mill_sites` و `received_on/expires_on` تاریخی است و در شاخه فعلی اصلاح شده: قرارداد canonical فعلی `inventory_sites` و `received_date/expiry_date` است. migration `20261216120000_stage8_inventory_ledger_fefo.sql` compatibility gate است. مانع زنده فعلی، نبود migrationهای بعدی variant registry و batch lifecycle است، نه همان اختلاف نام‌های قدیمی.

## ۴. شواهد آزمون روی آخرین commit اجرایی

### Root CI
- Push run `49906543484`: SUCCESS.
- Pull-request run `49906554584`: SUCCESS.
- Backend: **938 passed**.
- Frontend/Vitest: **63 passed** در ۸ فایل.
- Playwright: **2 passed** (PWA offline reload و HiGHS worker/WASM).
- PWA precache: 8 فایل؛ HiGHS WASM smoke، archive/scientific asset integrity، OpenAPI/Compose، production API image و hardened-container smoke: SUCCESS.

### Vendor v1.6.3
- Run `49906543530`: SUCCESS.
- Runtime/backend: **938 passed**.
- Iran Ingredient Bank: **5 passed**.
- Archive manifest: **275 فایل root / 199 فایل core**؛ compile و production API image: SUCCESS.
- اجرای vendor موفق روی HEAD اجرایی فوق، بنابراین گزارش قدیمی archive manifest mismatch با این اجرای جدید جایگزین شده است؛ مانع فعلی vendor نیست.

### Local Supabase database
- Run `49906543679`: SUCCESS.
- Log اثبات می‌کند تمام migrationها از دیتابیس پاک replay شدند، از جمله:
  - `20261216120000_stage8_inventory_ledger_fefo`
  - `20261216170000_stage8_variant_registry_atomic_fefo`
  - `20261216190000_stage8_atomic_batch_lifecycle`
  - `20261216210000_stage8_variant_registry_workflow`
  - `20261216220000_stage8_batch_consume_variant_gate`
- `supabase test db`: All tests successful؛ pgTAP در checkpoint همین HEAD برابر **108/108** ثبت شده است.
- این شواهد فقط clean local replay را ثابت می‌کنند، نه deploy یا رفتار DB متصل.

### آخرین HEAD مستندات
روی HEAD `14a9e04959241bb0b77c128112e86230fdfec408`:
- Root push run `49914036433`: SUCCESS.
- Root PR run `49914047155`: SUCCESS.
- Vendor run `49914035854`: SUCCESS؛ log: 938 passed، ایران ingredient bank 5 passed، manifest 275 files.
- Root CI log: Backend 938 passed، Vitest 63 passed، Playwright 2 passed، PWA/WASM و build checks موفق.
- این commit فقط سند تحویل را افزوده است؛ آخرین اجرای DB محلی معتبر همچنان run `49906543679` است چون SQL/migration تغییر نکرده است.

## ۵. Supabase متصل — بازبینی فقط‌خواندنی ۲۰۲۶-۱۲-۱۷
Project: `rizjpwmyvxvtbyzcnnvr`, PostgreSQL 17.12, ACTIVE_HEALTHY.
آخرین migration زنده: `20261215233049_stage8_inventory_fk_indexes`.

SQL read-only تازه:
- `tenant_memberships = 0`
- `ingredient_lots = 0`
- `inventory_sites = 0`
- `inventory_movements = 0`
- `inventory_reservations = 0`
- `ingredient_variants`: absent
- `inventory_reservation_batches`: absent
- `inventory_reservation_batch_events`: absent
- `ingredient_lots.variant_id`: absent

Migrationهای بعدی شاخه در live اعمال نشده‌اند. Security/performance/health checks همگی اجرا شدند؛ severity warning query خروجی `issues=[]` داشت. این ارزیابی، نبود تست واقعی tenant/race را جبران نمی‌کند.

**هیچ DDL، migration، seed، write یا deploy روی DB زنده انجام نشد.** چون backup/schema snapshot با مسیر restore قابل‌اثبات در دسترس نیست، اجرای migrationهای جدید روی DB زنده در این مرحله ایمن و قابل‌تأیید نیست.

## ۶. گیت‌های باقی‌مانده برای PASS
1. تهیه backup قابل‌بازیابی و schema-only snapshot از DB زنده؛ سپس migration drift reconciliation و replay روی clone همان schema.
2. اعمال کنترل‌شده migrationهای variant/batch پس از review، backup و replay سازگار؛ سپس re-read schema/history/RPC ACL.
3. ایجاد tenant membership و داده آزمایشی معتبر (با رضایت/مجوز مناسب) برای حداقل دو tenant و lot/COA/assay واقعی؛ آزمون cross-tenant.
4. آزمون race با دو PostgreSQL session مستقل برای reserve/adjust/consume/release و batch transition؛ اثبات no negative stock، no double consume، idempotent retry و rollback.
5. ساخت operational Multi-Blend/Robust APIs که داده را از DB سرور و requirement/source/policy/price/lot snapshots تأییدشده بخوانند؛ client-supplied synthetic scenario مسیر عملیاتی نشود.
6. اتصال stock projection/procurement به lot balances، active reservations، inbound/supplier caps، lead time، safety stock، pack/min-order، قیمت و currency provenance.
7. تکمیل mixing batch lifecycle: formula revision + immutable snapshot + weigh sheet + operator actual weights + variance checks + atomic consumption/reconciliation.
8. تکمیل UI فارسی RTL برای موارد 5–7 و اجرای E2E با داده tenant واقعی.
9. اجرای Root/Vendor/DB CI روی آخرین SHA پس از تغییرات، سپس بازبینی علمی/عملیاتی مستقل.

## ۷. اقدام انجام‌شده در این ممیزی
- تطبیق شاخه/PR/HEAD، مسیرهای کد و migrationها انجام شد.
- CI جدید HEAD و logهای job بررسی شدند؛ archive/vendor مانع قبلی دیگر جاری نیست.
- clean local DB replay و pgTAP شواهد دوباره بررسی شدند.
- Supabase متصل با metadata، migration history و SQL فقط‌خواندنی مجدداً بررسی شد.
- تناقض تاریخی نام schema در گزارش‌های قدیمی با اصلاح موجود در شاخه روشن شد.
- تغییر اجرایی جدید اعمال نشد، چون APIهای عملیاتی و دیتابیس زنده فاقد داده/ساختار تأییدشده‌اند؛ حذف fail-closed یا اجرای migration بدون مسیر بازیابی، ریسک ساخت داده/نتیجه کاذب دارد.
- PR description و اسناد تحویل باید با همین وضعیت جاری همسو نگه داشته شوند.

## ۸. دستور ادامه کار بدون دوباره‌کاری
از همین شاخه و PR #4 ادامه بده. ابتدا این سند را بخوان، سپس فقط گیت‌های بخش ۶ را اجرا کن. موتورهای core موجود را بازنویسی نکن مگر تست رگرسیون مشخصی نقص آن‌ها را ثابت کند. هیچ داده synthetic را به production تبدیل نکن. هیچ migration زنده را بدون backup/restore proof اعمال نکن. پس از هر تغییر، commit SHA، CI run IDs و نتایج دقیق را به این سند و checkpoint اضافه کن.

**تصمیم نهایی این ممیزی: Stage 8 هنوز قابل تأیید نیست؛ Stage 9 شروع نشود.**


## بازبینی مستقل کاتالوگ زنده و وضعیت هشدارها — ۲۰۲۶-۱۲-۱۷

این پیوست بر اساس بازخوانی مستقیم metadata، migration history و SQL فقط‌خواندنی پروژه متصل تهیه شد؛ هیچ write، DDL یا migration اجرا نشده است.

### نتیجه schema و migration history
- PostgreSQL زنده: 17.12، وضعیت پروژه: ACTIVE_HEALTHY.
- آخرین migration ثبت‌شده: `20261215233049_stage8_inventory_fk_indexes`.
- از هفت ساختار مورد انتظار مرحله ۸، فقط این پنج جدول در schema زنده موجودند: `ingredient_lots`، `inventory_sites`، `inventory_movements`، `inventory_reservations` و `tenant_memberships`.
- این سه ساختار در schema زنده غایب‌اند: `ingredient_variants`، `inventory_reservation_batches` و `inventory_reservation_batch_events`. ستون `ingredient_lots.variant_id` نیز وجود ندارد.
- نام‌گذاری واقعی schema در این بازبینی با قرارداد canonical فعلی هم‌خوان است: `inventory_sites`، `received_date` و `expiry_date`. اختلاف تاریخی `feed_mill_sites` / `received_on` نباید به‌عنوان مانع جاری تکرار شود.
- شمار رکوردهای عملیاتی: `tenant_memberships=0`، `ingredient_lots=0`، `inventory_sites=0`، `inventory_movements=0` و `inventory_reservations=0`.

### RPC و RLS
- پنج RPC موجودی legacy در live موجودند: create site، record movement، reserve single lot، release reservation و consume reservation.
- هر پنج تابع با `SECURITY DEFINER` و `search_path=pg_catalog` مشاهده شدند؛ ACL هرکدام فقط `postgres` و `service_role` را مجاز می‌کند.
- policyهای مشاهده‌شده برای چهار جدول موجودی فقط SELECT و tenant-membership scoped هستند؛ نوشتن مستقیم از طریق policy به کاربران authenticated داده نشده است.
- RPCهای FEFO batch و batch transition در live وجود ندارند؛ این با غیبت schema batch هم‌راستاست.
- این بررسی کاتالوگ، آزمون end-to-end با دو tenant واقعی یا اثبات race دو session مستقل محسوب نمی‌شود.

### وضعیت Advisor
- Security Advisor: بدون lint finding.
- Issues در severityهای warning و critical: خالی.
- در سطح info تعداد ۴۳ مورد unused-index گزارش شده است؛ این‌ها به‌تنهایی مجوز حذف index نیستند و بدون workload واقعی حذف نمی‌شوند.

### تصمیم اجرایی
این بازبینی، نام‌گذاری canonical فعلی را تأیید می‌کند اما گیت live را نمی‌بندد: registry و batch در live غایب‌اند، داده عملیاتی وجود ندارد، و backup/restore قابل‌بازیابی اثبات نشده است. بنابراین migration زنده همچنان متوقف می‌ماند؛ Stage 8 برابر **IN PROGRESS — NOT PASS** و `production_eligible=false` باقی می‌ماند.


## اجرای مجدد CI و تطبیق شکاف کدنویسی — HEAD مورخ ۲۰۲۶-۱۲-۱۷

### CI روی commit `b780cddcd1acfa66ba183ad9ef69d548b745e4a5`
- Root push: run `49918550386` — SUCCESS.
- Root pull request: run `49918563152` — SUCCESS.
- Vendor: run `49918550530` — SUCCESS.
- Root backend: 938 passed؛ Vendor runtime: 938 passed؛ Iran Ingredient Bank: 5 passed.
- Root archive/scientific asset integrity، backend/API image، frontend/PWA و vendor compile/manifest/image موفق.
- Vendor manifest: 275 فایل root و 199 فایل core.
- اجرای DB محلی روی این SHA انجام نشده است. آخرین اجرای DB همچنان run `49906543679` با clean migration replay و pgTAP برابر 108/108 است؛ از آن اجرا تا این بازبینی SQL/migration تغییر نکرده است.

### شکاف کدنویسی که از schema drift مستقل است
بازخوانی مستقیم `backend/src/adineh/database.py` و `backend/src/adineh/main.py` نشان داد:
- تابع `fetch_inventory_stock_snapshot` در تمام مسیرها پس از اعتبارسنجی اولیه، به‌صورت قطعی HTTP 409 با کد `STOCK_PROJECTION_BLOCKED` پرتاب می‌کند؛ هنوز مسیر موفقی برای ساخت snapshot ندارد.
- route مربوط به `POST /v1/inventory/stock-projection` نیز پاسخ blocked را hard-code می‌کند و حتی تابع snapshot را فراخوانی نمی‌کند.
- بنابراین پس از اعمال migrationهای variant/batch هم stock projection خودبه‌خود عملیاتی نخواهد شد؛ باید adapter سمت سرور و route جداگانه پیاده‌سازی و آزموده شوند.
- routeهای Multi-Blend و Robust فعلی فقط previewهای synthetic در محیط development هستند. باز کردن آن‌ها در production یا پذیرش ماتریس/قیمت/موجودی آزاد از client ممنوع است.
- RPCهای batch در migrationهای شاخه وجود دارند و API transition به آن‌ها متصل است، اما در live وجود ندارند.
- تست‌های pgTAP فعلی چندین invariant از جمله RLS، ACL، idempotency، FEFO order، variant approval، عدم self-approval و batch lifecycle را بررسی می‌کنند؛ اما تست چند-session همزمان مستقل در suite فعلی اثبات نشده است.

### ترتیب اجرایی تثبیت‌شده
1. تست concurrency دو اتصال مستقل PostgreSQL روی local Supabase؛ بدون اتکا به mock یا تست تک‌transaction.
2. تکمیل snapshot سروری از ledger/lot/reservation با کنترل tenant/site/variant، reconciliation مانده و stale snapshot؛ سپس افزودن schema و provenance برای inbound/supplier/procurement settings.
3. پیاده‌سازی operational Multi-Blend/Robust از snapshotها و requirement/policy/assay/price تأییدشده؛ مسیر synthetic صرفاً preview بماند.
4. تکمیل mixing batch lifecycle شامل immutable formula/snapshot، توزین واقعی، variance، و مصرف/تطبیق اتمیک ledger.
5. تکمیل UI RTL و E2E با fixtureهای محلی دو tenant.
6. اجرای Root، Vendor و local DB CI روی یک SHA نهایی.
7. live rollout فقط پس از backup/restore proof و بررسی migration drift؛ در نبود این مدرک هیچ DDL زنده انجام نشود.

**تصمیم:** Stage 8 همچنان **IN PROGRESS — NOT PASS** و `production_eligible=false` است. Stage 9 شروع نشود.


---

## بازبینی اجرایی زنده پس از مهاجرت‌های مرحله ۸ — ۲۰۲۶-۱۲-۱۷

### مهاجرت‌های زنده
با مجوز صریح مالک پروژه، پنج مهاجرت افزایشی از همین شاخه روی پروژه Supabase متصل اعمال شدند. فایل‌های GitHub با نسخه‌های ثبت‌شده در تاریخچه زنده هم‌تراز شدند تا migration drift ناشی از timestamp خودکار ابزار باقی نماند.

| نسخه زنده | نام |
|---|---|
| 20261217113156 | stage8_inventory_ledger_fefo |
| 20261217113203 | stage8_variant_registry_atomic_fefo |
| 20261217113208 | stage8_atomic_batch_lifecycle |
| 20261217113213 | stage8_variant_registry_workflow |
| 20261217113217 | stage8_batch_consume_variant_gate |

هیچ جدول یا ستونی حذف نشد. دو RPC موجودی/مصرف با نسخه‌های سخت‌گیرانه‌تر جایگزین شدند. مهاجرت‌ها داده‌های موجود در کاتالوگ علمی را تغییر ندادند.

### آزمون تراکنشی مستقیم روی Supabase زنده
یک fixture کامل در یک تراکنش اجرا و در انتها ROLLBACK شد. نتیجه پیش از rollback:
- ایجاد site و variant موفق.
- جلوگیری از self-approval و تأیید توسط reviewer مستقل موفق.
- ثبت COA، تأیید lot و اتصال evidence-backed به variant موفق.
- ثبت دو رسید ۸ کیلوگرمی موفق.
- رزرو FEFO مقدار ۱۲ کیلوگرم از دو lot موفق و جمع تخصیص دقیقاً ۱۲ کیلوگرم بود.
- retry رزرو idempotent بود.
- درخواست بیش از موجودی رد شد.
- مصرف batch هر دو رزرو را به‌صورت اتمیک مصرف و دو movement ثبت کرد.
- retry مصرف idempotent بود.
- تلاش کاربر tenant دیگر رد شد.

پس از ROLLBACK، شمار رکوردهای عملیاتی tenant/site/lot/movement/reservation/variant/batch/event همگی صفر باقی ماندند. داده‌های علمی موجود نیز باقی ماندند: added_supplement_specs=489 و requirement_values=1440.

### وضعیت امنیت و Advisor بعد از migration
- Security Advisor: بدون finding.
- Health Advisor: بدون finding.
- RLS و FORCE RLS روی چهار جدول جدید فعال است.
- ACL هفت RPC حساس بررسی شد؛ فقط postgres و service_role مجازند.
- هشدارهای ۴۳ unused-index از نوع INFO هستند و حذف نشدند.

### CI پس از هم‌ترازی migrationها
روی HEAD 26c081ea84ef90da99ec60b0aff4f0a6502c2537:
- DB workflow run 50043302288: در حال اجرا هنگام ثبت این گزارش.
- Root CI run 50043301919: pending هنگام ثبت.
- Vendor run 50043302082: در حال اجرا هنگام ثبت.
نتیجه نهایی باید پس از پایان هر سه run به این سند افزوده شود.

### گیت‌های باقی‌مانده — هنوز Stage 8 PASS نیست
1. پشتیبان منطقی و Restore Drill مستقل هنوز اثبات نشده است.
2. تست race با دو اتصال مستقل PostgreSQL هنوز اجرا نشده؛ تست تراکنشی فوق تک‌اتصالی است.
3. tenant/site/lot واقعی وجود ندارد؛ workflow واقعی کاربر و فارم هنوز E2E نشده است.
4. adapter عملیاتی stock snapshot و تنظیمات تأمین/lead time/min-order/pack-size هنوز کامل نیست.
5. APIهای operational Multi-Blend و Robust و UI متصل به داده server-side هنوز کامل نیستند.
6. ثبت actual weigh و reconciliation با دفتر انبار هنوز workflow محصولی کامل ندارد.
7. بازبینی علمی و عملیاتی مستقل و CI نهایی روی آخرین SHA لازم است.

**تصمیم:** migration parity و مسیرهای اصلی RPC اکنون روی دیتابیس زنده آماده و با fixture تراکنشی آزموده شده‌اند؛ اما Stage 8 همچنان IN PROGRESS — NOT PASS و production_eligible=false است. Stage 9 شروع نشود.


### بازیابی migrationهای تاریخی remote-only و رفع کامل drift — ۲۰۲۶-۱۲-۱۷
در تطبیق دقیق‌تر مشخص شد ۶ نسخه قدیمی در Supabase زنده ثبت شده بودند اما فایل متناظر در GitHub وجود نداشت. به‌جای حدس‌زدن، SQL اصلی هر شش migration مستقیماً از ستون statements در supabase_migrations.schema_migrations بازیابی شد و با نام و timestamp دقیق در supabase/migrations شاخه integration ثبت شد:

- 20261215212703_register_adineh_engine_versions_0_10_3_v163_preview
- 20261215212707_sync_ingredient_catalog_with_v163_bank
- 20261215212710_enrich_evonik_2025_soybean_46_statistics
- 20261215212714_cobb800_and_aviagen_2025_source_corrections
- 20261215212718_harden_engine_candidate_tenant_lot_guards
- 20261215223727_stage7_manual_workbench_engine_test_passed

هر شش SQL از منبع اصلی migration history بازیابی شد؛ هیچ SQL بازسازی‌شده یا حدسی استفاده نشد. بررسی ایستا هیچ DROP TABLE/COLUMN/SCHEMA، TRUNCATE یا DELETE FROM در این شش فایل نشان نداد. migrationهای اصلی شامل ثبت engine versions، همگام‌سازی ۴۱ شناسه بانک مواد، اصلاح آمار Evonik، ثبت داده‌های منبع Cobb800/Aviagen، سخت‌سازی RPCهای engine/sync و ثبت gate آزمون Stage 7 هستند.

**نتیجه تطبیق manifest:** فایل‌های local GitHub = 93، نسخه‌های remote Supabase = 93، missing remote = 0، unapplied local = 0، name mismatch = 0. بنابراین migration-history drift کاملاً برطرف شد.

HEAD پس از بازیابی: 1c25c5860907387ee715b2a2007c1dc25a82097f. اجرای clean local Supabase reset و Root/Vendor CI روی این HEAD در حال اجراست؛ نتیجه نهایی باید پس از پایان ثبت شود.


### تکمیل snapshot اتمیک موجودی و اتصال API — ۲۰۲۶-۱۲-۱۷
دو migration افزایشی جدید اعمال و در GitHub با نسخه زنده ثبت شدند:
- 20261217114510_stage8_atomic_stock_snapshot
- 20261217114708_stage8_atomic_stock_snapshot_record_hash

RPC جدید public.adineh_get_inventory_stock_snapshot به‌صورت STABLE / SECURITY DEFINER با search_path محدود pg_catalog ایجاد شد و فقط postgres/service_role اجازه اجرا دارند. تابع در یک statement/MVCC snapshot واحد، عضویت کاربر، سایت فعال و timezone، واریانت فعال و مستقل‌تأییدشده، محموله verified با COA approved، تاریخ دریافت/انقضا، گردش ورود/خروج، رزروهای فعال و مانده FEFO را محاسبه می‌کند. مانده منفی، رزرو بیش از موجودی، تاریخ نامعتبر، محموله منقضی دارای رزرو و انتخاب واریانت مبهم را رد می‌کند. hash و version هم در سطح کل snapshot و هر رکورد ماده برمی‌گردد.

Backend اکنون از همین RPC اتمیک استفاده می‌کند و هویت tenant/actor/site، hash، version، UUID واریانت، تاریخ، ترتیب FEFO و تطبیق جمع lot balance با stock_kg را مستقل اعتبارسنجی می‌کند. API پوشش موجودی و روز احتمالی اتمام را محاسبه می‌کند؛ اما خرید پیشنهادی و production release همچنان false هستند، چون lead time، safety stock، MOQ، pack size و قیمت تأییدشده تأمین‌کننده هنوز داده عملیاتی ندارند.

### آزمون مستقیم RPC اتمیک روی Supabase زنده
در یک تراکنش fixture و ROLLBACK:
- variant با reviewer مستقل تأیید شد.
- lot با COA تأییدشده و binding مستند ایجاد شد.
- رسید ۸ کیلوگرمی و رزرو فعال ۲ کیلوگرمی ثبت شد.
- RPC اتمیک موجودی ۶ کیلوگرم را بازگرداند.
- variant_id، snapshot_hash و snapshot_version در سطح رکورد با مقدار بالادستی تطبیق داشتند.
- تراکنش ROLLBACK شد؛ پس از آن tenant/site/variant/lot/movement/reservation/batch همگی صفر باقی ماندند.

### وضعیت زنده پس از آخرین migration
- Security Advisor: بدون finding.
- Health Advisor: بدون finding.
- RPC snapshot: STABLE، SECURITY DEFINER، ACL فقط postgres/service_role.
- داده علمی حفظ شده: 489 added_supplement_specs و 1440 requirement_values.
- migration manifest: local=95 و remote=95؛ missing/unapplied/name mismatch همگی صفر.

### وضعیت CI
HEAD در زمان ثبت این بخش: e51ea566ad480f91503beeaeabd0c1f0a7171422.
- DB run 50045570700: در حال اجرا.
- Root run 50045570659: در حال اجرا.
- Vendor run 50045570685: pending.
تا زمان دریافت لاگ نهایی، این runها PASS محسوب نمی‌شوند.

**Stage 8 همچنان IN PROGRESS — NOT PASS؛ production_eligible=false.**


### اتصال رابط کاربری پوشش موجودی — ۲۰۲۶-۱۲-۱۷
در frontend، InventoryWorkspace اکنون Candidate آخر صفحه فرمولاسیون را دریافت می‌کند و پنل پوشش موجودی را نمایش می‌دهد:
- انتخاب سایت فعال انبار.
- ورود تولید روزانه خوراک و افق ۱ تا ۳۶۵ روز.
- انتخاب صریح واریانت در صورت وجود چند واریانت approved برای یک ماده.
- محاسبه و نمایش موجودی قابل استفاده، مصرف روزانه، روزهای پوشش و روز پیش‌بینی‌شده اتمام.
- Candidate آفلاین با هشدار مشخص نمایش داده می‌شود.
- پنل هیچ خرید یا مجوز تولیدی ایجاد نمی‌کند؛ خرید و production_eligible همچنان false است.
- آزمون Vitest برای نمایش guarded panel افزوده شد.

این UI فقط از API اتمیک server-side استفاده می‌کند؛ موجودی یا واریانت از client به‌عنوان منبع حقیقت پذیرفته نمی‌شود.


### افزودن آزمون مستقل هم‌زمانی و Restore Drill محلی — در انتظار CI
دو harness به workflow اختصاصی Stage 8 اضافه شدند:
- `backend/scripts/stage8_inventory_race_test.sh`: دو session مستقل PostgreSQL هم‌زمان برای رزرو ۷ کیلوگرم از موجودی ۱۰ کیلوگرمی و سپس دو مصرف هم‌زمان یک batch؛ انتظار دقیقاً یک رزرو موفق، یک مصرف موفق، مانده رزرو ۷ کیلوگرم و دقیقاً یک movement مصرف است. خطای contender بازنده باید SQLSTATE مورد انتظار 23514 باشد.
- `backend/scripts/stage8_local_backup_restore_test.sh`: pg_dump/pg_restore از دیتابیس محلی در یک database مستقل؛ تطبیق شمار داده‌های علمی، دفترکل، migration history و وجود RPC اتمیک پس از Restore.

Workflow اکنون هر دو script را syntax-check و اجرا می‌کند. این harnessها هنوز PASS محسوب نمی‌شوند تا CI نهایی روی HEAD تکمیل و لاگ‌ها بررسی شوند. Restore Drill محلی نیز جایگزین backup/restore واقعی پروژه زنده نیست.


---

## الحاقیهٔ قطعی ممیزی و گیت‌های بعدی — ۲۰۲۶-۱۲-۱۷، ۱۳:۳۱ UTC

این بخش جدیدترین وضعیت معتبر است و هر گزارش قدیمی‌تر در همین فایل را که با آن تعارض دارد، supersede می‌کند.

### هویت و CI روی HEAD دقیق

- HEAD شاخه: `3aa6454831e77b3857db17e94f469bb0ca925c31`
- PR #4: باز، Draft، mergeable=true، merged=false؛ base=`feature/v0.10-foundation`.
- PR شامل ۶۵۵ commit، ۴۶۵ فایل، ۶۹٬۲۶۱ addition و ۵۳ deletion است؛ ادغام خودکار/عجولانه مجاز نیست و بازبینی دامنهٔ PR قبل از merge لازم است.
- Root push run `50064137803`: SUCCESS.
- Root PR run `50064149787`: SUCCESS.
- Vendor push run `50064137797`: SUCCESS.
- Stage 8 DB push run `50064137823`: SUCCESS.
- Stage 8 DB PR run `50064149814`: SUCCESS.

### شواهد آزمون

- Backend: **946 passed**.
- Frontend/Vitest: **64 passed** در ۸ فایل.
- Playwright: **2 passed** (offline PWA reload و HiGHS worker/WASM).
- Vendor v1.6.3: **946 runtime tests + 5 isolated vendor tests passed**.
- Vendor archive: SHA-256 `e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743`؛ manifest برابر ۲۷۵ فایل root و ۱۹۹ فایل core؛ ۵۴ runtime modules و ۲۱ runtime tests.
- pgTAP: **122/122 passed**.
- دو session مستقل PostgreSQL: رزرو ۷ کیلوگرم و مصرف batch هم‌زمان؛ exactly-one winner و یک movement مصرف موفق.
- Local backup/restore: PASS؛ schema/data منتخب اپلیکیشن، داده‌های مرجع، ledger counts، migration history و RPC اتمیک پس از restore تطبیق شدند.
- Restore drill محلی عمداً schemaهای مدیریت‌شدهٔ Storage و Realtime را خارج از دامنه نگه می‌دارد و Auth/extension dependencies لازم را بازسازی می‌کند؛ این آزمون، backup کامل سرویس Supabase یا backup/restore پروژهٔ زنده نیست.

### اصلاحات جدید در شاخه

1. `backend/scripts/stage8_local_backup_restore_test.sh` اصلاح شد تا dump فقط schemaهای اپلیکیشن و Auth را شامل شود، مقصد scratch از schema پیش‌فرض خالی شود و PostgreSQL extensions لازم قبل از restore نصب شوند.
2. migration افزایشی `20261217131000_stage8_fk_covering_indexes.sql` چهار index برای child-side FKهای variant/lot/batch اضافه می‌کند.
3. چهار assertion مستقل pgTAP برای این indexها افزوده شد؛ migration و assertionها در clean local replay موفق‌اند.
4. این migration هنوز روی Supabase زنده deploy نشده است.

### Supabase زنده — read-only snapshot

- Project: `rizjpwmyvxvtbyzcnnvr`، PostgreSQL 17.12، ACTIVE_HEALTHY.
- Migration history زنده: ۹۵ نسخه؛ آخرین نسخه `20261217114708_stage8_atomic_stock_snapshot_record_hash`.
- Public tables: ۴۳؛ RLS enabled: **43/43**؛ RLS disabled: صفر.
- سه جدول variant/batch و سه RPC کلیدی stage 8 در live وجود دارند.
- Security Advisor: بدون finding؛ Health Advisor: بدون finding.
- Performance Advisor: چهار unindexed-FK INFO (همان چهار موردی که migration جدید پوشش می‌دهد) و ۴۲ unused-index INFO. ایندکس‌های unused بدون workload/query-plan evidence حذف نشوند.
- چهار index جدید در live وجود ندارند تا زمان backup/restore proof و rollout کنترل‌شده؛ بنابراین migration local branch یک نسخه جلوتر از live است.

### وضعیت دادهٔ علمی و عملیاتی زنده

- Ingredient catalog: ۶۵ ماده.
- Ingredient reference profiles: ۹۱ partial، ۴۰ missing، ۲ ambiguous_variant، **۰ complete**.
- Source versions: ۵۵، همگی Draft؛ approved=0.
- Requirement profiles: ۱۴، همگی Draft؛ approved=0.
- Ingredient-use policies: صفر.
- Tenants/memberships: صفر/صفر.
- Ingredient variants/lots/sites/movements/reservations/batches: همگی صفر.
- Approved lot analyses و lot prices: صفر.
- هیچ دادهٔ واقعی tenant/lot/COA/assay/price برای end-to-end عملیاتی وجود ندارد.

### وضعیت انتشار و اتصال سرویس‌ها

- Root/Vendor/DB CI روی HEAD سبز است؛ این فقط صحت خودکار کد و آزمون‌های محلی را ثابت می‌کند.
- هیچ public deployment URL معتبر یا deployment configuration کامل در مخزن ثبت نشده است.
- Frontend برای اجرا به `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL` نیاز دارد؛ backend به secrets سمت سرور نیاز دارد.
- بدون tenant واقعی، approved requirement/source/use-policy، lot-specific COA/assay/price و backend/frontend deployment، استفادهٔ تولیدی از جیره مجاز نیست.
- `production_eligible=false` باقی بماند. PR #4 Draft بماند. Stage 9 آغاز نشود.

### ممیزی پوشش UI در برابر API

- UI فعلی هفت بخش اصلی دارد: dashboard، formulation، ingredient bank، requirement profiles، reports، inventory و settings.
- `InventoryWorkspace` به API موجودی و stock-projection متصل است و نمایش پوشش موجودی را تا بارگذاری معتبر inventory محدود می‌کند.
- APIهای `/v1/multi-blend/scenario` و `/v1/robust-formulation/scenario` در backend وجود دارند، اما در `frontend/src/App.tsx` و اجزای فعلی، flow یا درخواست frontend برای آن‌ها پیدا نشد.
- APIهای ساخت/صف بازبینی/تأیید `ingredient-use-policy` در backend وجود دارند، اما UI فعلی فقط policyهای تأییدشده را مصرف می‌کند؛ صفحهٔ ساخت و بازبینی این policyها در frontend وجود ندارد.
- مسیر end-to-end برای purchase order، supplier quotation/lead-time و mixing/actual-weighing در UI فعلی دیده نشد؛ این‌ها باید به‌عنوان قابلیت‌های تکمیل‌نشده در فازهای بعدی ساخته شوند، نه اینکه API موجودی به‌تنهایی به‌عنوان procurement یا manufacturing تلقی شود.
- صفحهٔ بازبینی requirement/source موجود است، اما فعال‌سازی آن منوط به platform reviewer مجاز و شواهد منبع/مجوز است.

### برنامهٔ اجرای باقی‌مانده به ترتیب وابستگی

1. **Live backup/restore proof:** اجرای runbook در محیط مالک با DB password، ذخیرهٔ dump و SHA-256 خارج از Git، restore روی PostgreSQL 17 جداگانه، مقایسهٔ schema/RLS/RPC/ACL/data. CI local جایگزین این گیت نیست.
2. **Live FK index rollout:** پس از گیت ۱، بازبینی migration `20261217131000_stage8_fk_covering_indexes.sql`، اعمال کنترل‌شده، سپس بررسی pg_indexes و Performance Advisor؛ انتظار حذف چهار unindexed-FK finding.
3. **Tenant/auth acceptance:** ساخت دو حساب/tenant مجاز، membership واقعی، cross-tenant API/RLS/Storage probes، retry/idempotency/offline conflict و audit actor.
4. **Scientific approval:** تعیین reviewer مجاز، تکمیل license/source approval و ۱۴ requirement profile؛ بازبینی ۱۳۳ پروفایل ماده (۰ کامل)، بدون مقدارسازی حدسی.
5. **Operational ingredient evidence:** ثبت محصول/variant، COA، lot، آزمایشگاه، same-lot analyses، قیمت و effective dates واقعی؛ تأیید مستقل و supersession audit.
6. **Procurement and scenario APIs:** اتصال supplier price, MOQ, pack size, lead time, safety stock, inbound quantities و immutable snapshots؛ تبدیل Multi-Blend/Robust از synthetic preview به server-derived operational APIs فقط بعد از evidence gates.
7. **Manufacturing:** تکمیل mixing batch lifecycle شامل issued sheet، actual weighed amounts، operator sign-off، variance checks و atomic inventory reconciliation.
8. **UI/PWA field acceptance:** E2E با دو tenant و داده واقعی؛ iOS Safari/Android واقعی، دو دستگاه، قطع/وصل شبکه، conflict resolution و COA retrieval.
9. **Deployment and release:** انتخاب سرویس‌های رایگان پس از تأیید quota/region، تنظیم secrets امن، health/auth/sync smoke tests، ثبت URL واقعی، سپس بازبینی علمی، کارخانه خوراک، مقررات ایران و sign-off متخصص.

**تصمیم نهایی این الحاقیه:** آزمون‌های خودکار Root/Vendor/DB و local restore/race گیت سبز دارند؛ اما Stage 8 و release کلی هنوز به‌علت live backup/restore، live FK index rollout، دادهٔ علمی/عملیاتی تأییدشده، tenant E2E و deployment واقعی قابل PASS نهایی نیستند.


---

## بازبینی تکمیلی پس از آخرین CI و پوشش API/UI — ۲۰۲۶-۱۲-۱۷، ۱۳:۴۰ UTC

### آخرین HEAD و اجرای مجدد تمام workflowهای مرتبط

- HEAD فعلی شاخه: `e6c6b5cf7afa6940b7fd012910bbf48f49038661`.
- PR #4 هنوز open، Draft، mergeable=true و merged=false است؛ base=`feature/v0.10-foundation`، شامل ۶۶۰ commit و ۴۶۵ فایل. ادغام مستقیم توصیه نمی‌شود؛ دامنهٔ PR باید قبل از merge به تغییرات قابل بازبینی/تقسیم‌شده محدود شود.
- Root push `50065442257`: SUCCESS.
- Root PR `50065450213`: SUCCESS.
- Vendor push `50065442237`: SUCCESS.
- Stage 8 DB push `50065442257` نیست؛ اجرای DB push `50064137823` و DB PR `50065450205`: هر دو SUCCESS.
- Stage 8 DB PR `50065450205`: SUCCESS.
- Backend: **946 passed**.
- Frontend/Vitest: **64 passed** در ۸ فایل.
- Playwright: **2 passed**؛ offline PWA reload و HiGHS worker/WASM.
- Vendor: **946 runtime tests + 5 isolated tests passed**؛ manifest integrity، archive integrity، هفت migration vendored و Docker image build موفق.
- Database: pgTAP **122/122**؛ independent-session FEFO race PASS؛ local application-schema backup/restore PASS.
- PWA precache: هشت asset با status 200؛ WASM حدود 3.99 MB در IndexedDB و worker فعال؛ این‌ها browser automation روی Chromium هستند، نه تأیید میدانی iOS/Android.

### ممیزی دسترسی و مرزهای امنیتی API

- `security.py` در production/test path توکن Supabase را با الگوریتم مجاز، issuer، audience، exp و sub اعتبارسنجی می‌کند؛ سپس membership فعال همان user در tenant درخواستی را با publishable key/RLS بررسی می‌کند.
- مسیر development/test از API key جداگانه استفاده می‌کند و principal آن user_id ندارد؛ مسیرهای نیازمند هویت واقعی و platform reviewer در این حالت باید fail closed بمانند.
- عملیات inventory در routeهای اصلی به tenant principal و نقش مجاز محدود شده‌اند. Multi-Blend و Robust scenario endpointها صریحاً فقط در `APP_ENV=development` و فقط برای ورودی synthetic فعال‌اند؛ این‌ها endpoint تولیدی نیستند.
- این بازبینی کد، جای آزمون واقعی دو tenant و حملات cross-tenant را نمی‌گیرد؛ چون live tenants/memberships صفر هستند، هیچ تست end-to-end با هویت واقعی اجرا نشده است.

### پوشش واقعی Frontend در برابر API

- موجود: workspaceهای Dashboard، Formulation، Ingredient Bank، Requirement Profiles، Reports، Inventory و Settings؛ InventoryWorkspace مسیر site/variant/lot و stock projection و عملیات reviewer variant را دارد.
- موجود در backend ولی فاقد UI کامل: ساخت/صف بازبینی/تصویب ingredient-use-policy؛ این policyها برای کنترل مجاز بودن مصرف ماده ضروری‌اند.
- موجود فقط به شکل scenario API توسعه‌ای و فاقد flow عملیاتی UI: Multi-Blend و Robust formulation.
- در frontend/API مسیر عملیاتی کامل برای mixing-sheet issuance، actual weighing، operator sign-off و reconciliation تولید مشاهده نشد؛ وجود ماژول‌های Python به معنی API/UI عملیاتی نیست.
- procurement واقعی (supplier quotation، MOQ، lead time، purchase order، receiving و تطبیق فاکتور) هنوز end-to-end پیاده نشده؛ stock projection جای procurement را نمی‌گیرد.
- بنابراین Stage 8 inventory ledger/FEFO و batch lifecycle در سطح DB/API آزمایش‌شده‌اند، ولی قابلیت‌های انتهایی خرید و تولید کارخانه هنوز برای بهره‌برداری کامل آماده نیستند.

### سناریوی جیره و معنای علمی تست‌ها

- تست‌های چهار فاز Pre-starter/Starter/Grower/Finisher با ماتریس مواد و نیازهای **synthetic** اجرا می‌شوند؛ نتیجهٔ مورد انتظار candidate-only و independently validated است، نه nutrient recommendation.
- سناریوی جیره‌های منتشرشده Ross 308 (Hashemi et al. 2024) صرفاً mass balance، محاسبه هزینه بر پایه قیمت‌های مرجع/فرضی و برگه توزین ۱۰۰۰ kg را می‌سنجد. منبع مقاله AME/Total AA دارد و با ME-WPSA/SID Ross قابل مقایسه مستقیم نیست. تمام quoteها pending review و solver-ineligible هستند.
- هیچ قیمت عمومی/فرضی، داده مقاله، مقدار میانگین NASEM یا placeholder به‌عنوان COA یا پروفایل تأییدشدهٔ ماده عملیاتی وارد نشده است. این fail-closed بودن باید حفظ شود.

### Warningهای CI که blocker عملکردی نیستند ولی باید پاک‌سازی شوند

- هشدار deprecated بودن Node.js 20 در GitHub Actions و dependencyهای legacy `punycode` / `url.parse()`.
- هشدار نصب pip با root در build container.
- این موارد اجرای فعلی را fail نکرده‌اند، اما برای نگهداری بلندمدت باید actionها، base image و dependencyها به‌روزرسانی و دوباره CI شوند.

### گیت انتشار

Stage 8 خودکار روی HEAD فوق PASS است؛ **Stage 8 عملیاتی/انتشار نهایی هنوز PASS نیست** تا live backup/restore proof، rollout ایندکس‌های FK پس از backup، دادهٔ علمی/عملیاتی تأییدشده، دو-tenant E2E، UI تکمیل‌شدهٔ policy/procurement/manufacturing، تست واقعی دستگاه‌ها و deployment امن انجام شود. `production_eligible=false` و PR #4 Draft باقی بمانند.


---

## الحاقیه بازبینی مستقیم Supabase و CI — ۲۰۲۶-۱۲-۱۷، ۱۵:۵۳ UTC

این الحاقیه بر پایه خواندن مستقیم پروژه Supabase متصل و اجرای SQL صرفاً خواندنی تهیه شده است. در این بازبینی هیچ DDL، migration، seed، write، deploy یا تغییر داده انجام نشد. در صورت تعارض با snapshotهای زمانی قبلی همین سند، این الحاقیه برای وضعیت زنده در زمان ثبت ملاک است.

### وضعیت زنده پایگاه داده

- پروژه: `rizjpwmyvxvtbyzcnnvr`، طرح Free، PostgreSQL `17.12.0.002`، وضعیت `ACTIVE_HEALTHY`.
- تاریخچه زنده شامل ۹۵ migration است و آخرین نسخه ثبت‌شده `20261217114708_stage8_atomic_stock_snapshot_record_hash` است.
- برخلاف snapshot قدیمی‌تر ابتدای این گزارش، جداول `ingredient_variants`، `ingredient_variant_events`، `inventory_reservation_batches` و `inventory_reservation_batch_events` اکنون در live وجود دارند؛ RPCهای lifecycle و stock snapshot نیز در migrationهای زنده ثبت شده‌اند.
- تمام ۴۳ جدول public دارای RLS هستند؛ ۴ جدول علاوه بر آن FORCE ROW LEVEL SECURITY دارند.
- Migration افزایشی `20261217131000_stage8_fk_covering_indexes` در شاخه توسعه موجود است اما هنوز در تاریخچه live ثبت نشده و چهار ایندکس آن در کاتالوگ زنده وجود ندارند.

### شمارش داده زنده

| جدول/دامنه | رکورد |
|---|---:|
| ingredient_catalog | ۶۵ |
| source_documents | ۵۰ |
| source_versions | ۵۵ |
| requirement_profiles | ۱۴ |
| requirement_values | ۱٬۴۴۰ |
| ingredient_reference_profiles | ۱۳۳ |
| added_supplement_specs | ۴۸۹ |
| strain_profiles | ۸ |
| tenants / tenant_memberships | ۰ / ۰ |
| ingredient_variants / variant events | ۰ / ۰ |
| ingredient_lots / lot prices / analyses | ۰ / ۰ / ۰ |
| inventory_sites / movements / reservations / batches | ۰ / ۰ / ۰ / ۰ |
| ingredient_use_policies / reviews | ۰ / ۰ |
| formula candidates / engine runs | ۰ / ۰ |

داده‌های مرجع و کاتالوگ در دیتابیس وجود دارند، اما پروفایل‌های مرجع به‌معنی داده تأییدشده برای تولید نیستند. هیچ tenant، lot، COA، assay، قیمت محموله یا policy تأییدشده عملیاتی وجود ندارد؛ بنابراین موتور باید همچنان fail-closed بماند.

### Advisorهای زنده

- Security Advisor: بدون finding.
- Health Advisor: بدون finding.
- Performance Advisor: چهار هشدار `unindexed_foreign_keys` برای روابط variant/lot/batch و ۴۰ هشدار اطلاعاتی `unused_index`.
- چهار ایندکس پوشاننده در migration شاخه تعریف شده‌اند. هشدارهای unused index به‌تنهایی دلیل حذف ایندکس نیستند؛ حذف فقط با query-plan و شواهد بار واقعی مجاز است.

### شواهد CI روی کد فعلی

- Root CI push run `50086555163`: SUCCESS؛ jobهای Backend و Frontend/PWA و integrity موفق.
- Vendor v1.6.3 run `50086554922`: SUCCESS.
- DB workflow موفق قبلی شامل pgTAP برابر ۱۲۲/۱۲۲، آزمون race با دو session مستقل و local backup/restore round-trip است. این آزمون محلی است و جای export و restore مستقل از live را نمی‌گیرد.
- کد/CI سبز، به‌تنهایی اثبات اعتبار علمی پروفایل‌ها، رفتار دو tenant واقعی یا آمادگی تولید نیست.

### انتشار و محدودیت اجرایی

- فایل `frontend/wrangler.toml` مسیر خروجی `dist` را برای Cloudflare Pages تعریف می‌کند؛ اما workflow انتشار و URL عمومی تأییدشده وجود ندارد.
- فرانت‌اند برای قابلیت‌های آنلاین به `VITE_API_BASE_URL` نیاز دارد و Backend فعال FastAPI/Python است. انتشار صرفاً static در GitHub Pages یا Cloudflare Pages، API پایتون را اجرا نمی‌کند.
- تا تعیین میزبان رایگان سازگار برای Backend و تأمین امن متغیرهای محیطی، URL برنامه نباید به‌عنوان نسخه عملیاتی اعلام شود.

### تصمیم و ادامه کار

1. مالک باید اسکریپت `scripts/stage8/backup-live-supabase.sh` را در محیط محلی مجاز اجرا کند؛ رمز دیتابیس نباید در چت یا GitHub قرار گیرد. سپس restore drill مستقل طبق runbook باید موفق شود.
2. پس از ارائه شواهد export/restore، migration چهار ایندکس با کنترل و تطبیق migration history اعمال و Advisor دوباره بررسی شود.
3. داده واقعی و تأییدشده و دو حساب/tenant مجاز برای E2E لازم است؛ ساخت داده آزمایشی در live ممنوع است.
4. تکمیل UI/API مربوط به policy review، Multi-Blend/Robust عملیاتی، procurement و mixing باید با حفظ قراردادهای علمی و provenance انجام شود.
5. انتشار فقط وقتی انجام شود که Frontend و Backend هر دو روی میزبان رایگان سازگار، با secrets امن و URL واقعی آزمون‌شده باشند.

**وضعیت نهایی بدون تغییر:** `production_eligible=false`؛ PR #4 Draft و unmerged؛ Stage 9 آغاز نشود.


## ۱۰. استقرار واقعی Railway — ۲۰۲۶-۱۲-۱۷

### پروژه و سرویس‌ها
- Railway project: `afae9922-0f41-439d-80d8-25cc52f574c0` — `Adineh Broiler Feed Formulation`.
- Environment: `production` (`ac4f520f-fb45-473b-be44-5b98a471d06c`).
- Source هر دو سرویس: `dradine/adine-poultry-feed-formulation`، branch `integration/v1.6.3-engine`، commit `4afa629ab0f7735a4753cabd86954edccc399183`.
- Backend service `Adineh API`، id `32221026-d016-4f18-9e65-cd24358d6b34`، root `/backend`، Dockerfile builder، healthcheck `/health`، deployment `697c53be-83d1-4f20-8744-bd78828a7826` = SUCCESS، service state = online، یک replica در `ams`.
- Frontend service `Adineh Frontend`، id `3cd84d7d-208e-4e03-864a-e533e1aa37a8`، root `/frontend`، Railpack static output، deployment `96795b75-eb8b-4e41-9028-71147d2d63dd` = SUCCESS، service state = online، یک replica در `ams`.
- Public domains: `https://adineh-api-production.up.railway.app` و `https://adineh-frontend-production.up.railway.app`.
- Railway environment status در زمان ممیزی هر دو سرویس را `online`، هر کدام با یک replica running و بدون critical issue گزارش کرد. دامنه‌ها توسط Railway مدیریت می‌شوند. بررسی HTTP مستقل از مرورگر در این محیط ابزار ممکن نشد؛ وضعیت online/موفقیت deployment شاهد Railway است و نباید با E2E کامل محصول اشتباه گرفته شود.

### تنظیمات اعمال‌شده
- Backend: `APP_ENV=production`، `LOG_LEVEL=INFO`، `SUPABASE_URL`، `SUPABASE_PUBLISHABLE_KEY` و `CORS_ORIGINS=https://adineh-frontend-production.up.railway.app`.
- Frontend: `VITE_SUPABASE_URL`، کلید عمومی `VITE_SUPABASE_ANON_KEY` (مقدار آن publishable key است)، `VITE_API_BASE_URL=https://adineh-api-production.up.railway.app`، `RAILPACK_STATIC_FILE_ROOT=dist` و `RAILPACK_SPA_OUTPUT_DIR=dist`.
- Build command نهایی Frontend برابر `npm run build` است؛ نصب dependencyها به مرحلهٔ install خود Railpack واگذار شده تا اجرای دوبارهٔ `npm ci` در build step با cache-mounted `node_modules` تداخل نکند. `MISE_HTTP_TIMEOUT=120` برای تحمل تأخیر موقت دانلود Node ثبت شده است.
- دو تلاش ابتدایی Frontend شکست خوردند: اول `npm error code EBUSY` و سپس timeout دانلود Node از `nodejs.org`. تنظیم build اصلاح شد و deployment نهایی SUCCESS شد. هیچ کد موتور، migration یا schema برای رفع این خطا تغییر نکرد.

### وضعیت پلن و هزینه
- قرائت زنده Railway: plan=`trial`، balance=$5، usage=$0، currentBill=$0، projectedBill=$0، invoice ندارد و workspace هیچ paid plan ندارد.
- طبق مستند رسمی Railway، Free plan برابر $0، بدون کارت بانکی و دارای $5 اعتبار مصرف منابع در هر دوره است؛ سرویس‌های container در Free پس از ۵ تا ۱۰ دقیقه idle می‌خوابند و در صورت اتمام اعتبار تا دورهٔ بعد متوقف می‌شوند. Trial اعتبار یک‌بارهٔ $5 برای ۳۰ روز است؛ پس از آن باید روی Free بماند و به Hobby ارتقا داده نشود.
- نکتهٔ مهم اصلاحی: Frontend در اتصال فعلی به‌صورت Railway generic service با Railpack static file serving ساخته شده، نه resource نوع Website/CDN بدون container. بنابراین هر دو سرویس container هستند و از اعتبار مصرف منابع استفاده می‌کنند؛ static Website واقعی فقط در صورت تبدیل از طریق Railway Website workflow قابل ادعاست. این تبدیل از ابزار متصل فعلی پشتیبانی نشد و بدون نیاز انجام نشده است.
- هیچ پلن پولی، کارت، پرداخت یا upgrade انجام نشده است.

### مانع امنیتی و گیت‌های باقیمانده
- `SUPABASE_SERVICE_ROLE_KEY` در ابزارهای متصل قابل دریافت نبود و هنوز در Railway API Variables تنظیم نشده است. به همین علت endpointهای backend که به Supabase privileged client نیاز دارند تا افزودن secret کار نخواهند کرد. مالک باید secret/service-role key را مستقیماً در Railway → Adineh API → Variables وارد کند؛ هرگز در چت/GitHub/Frontend قرار نگیرد.
- `SUPABASE_JWT_SECRET` فقط در صورتی لازم است که access-token واقعی از الگوریتم HS256 استفاده کند؛ اگر signing key الگوریتم ES256/RS256 باشد، کد از JWKS استفاده می‌کند و secret اضافه نشود.
- Supabase زنده همچنان tenant و membership عملیاتی صفر دارد؛ هیچ user/tenant/lot/COA/assay یا دادهٔ ساختگی اضافه نشد. آزمون login، tenant isolation واقعی، Storage، sync/offline و golden formulation روی دو tenant هنوز انجام نشده است.
- Railway deployment موفق به‌معنی عبور از دروازهٔ علمی/عملیاتی نیست. `production_eligible=false`، PR #4 Draft/unmerged و Stage 9 متوقف می‌ماند.


### ۱۰.۱. تثبیت سقف منابع و حالت خواب — ۲۰۲۶-۱۲-۱۷

پس از deploy اولیه، برای انطباق قطعی با سقف Free، هر دو سرویس با تنظیمات `1 vCPU` و `0.5 GB RAM` محدود و `sleepApplication=true` شدند. آخرین deploymentها:
- API: `5db684c2-7e02-4df3-aefc-e0037a4122e1` = SUCCESS.
- Frontend: `c8ea4e20-d749-4f05-be03-fc0be1b0f9f9` = SUCCESS.
- Railway environment status پس از اعمال limits: هر دو سرویس `online`، یک replica running، بدون critical issue.
- اوج حافظهٔ مشاهده‌شده در پنجرهٔ اندازه‌گیری: API حدود 224.3 MB و Frontend حدود 75.1 MB؛ هر دو زیر سقف 500 MB هستند.
- هزینهٔ مصرف منابع به قیمت فهرست از شروع دوره تا 16:32 UTC برابر تقریباً `$0.0005902` است؛ قرائت bill هنوز `currentBill=$0` و credit balance برابر $5 است. هزینهٔ قیمت فهرست با مبلغ invoice یکسان نیست؛ اعتبار Trial آن را پوشش می‌دهد.
- این محدودسازی و sleep mode برای جلوگیری از عبور از سقف Free انجام شد؛ هیچ پلن پولی یا کارت بانکی فعال نشده است.
