# یادداشت تحویل مرحله ۸ برای ادامه در گفت‌وگوی بعدی
تاریخ: ۲۰۲۶-۱۲-۱۷
شاخه: `integration/v1.6.3-engine`
PR: [#4](https://github.com/dradine/adine-poultry-feed-formulation/pull/4)
HEAD مستندات PR: `f4e53ad89b5716617a470cf55413bd625b488872`
آخرین HEAD اجرایی تأییدشده در checkpoint: `cdb67f2ae602b806f10a5ea28a09a1cbdd6e534a`

## دستور شروع برای گفت‌وگوی بعدی
کار را از همین شاخه و PR شماره ۴ ادامه بده؛ پروژه را از صفر نساز، شاخه جدید نساز و به مرحله ۹ نرو. ابتدا HEAD شاخه، PR، workflowها و وضعیت فایل‌های زیر را دوباره از GitHub بخوان؛ سپس موارد باز را به ترتیب اولویت اجرا کن. تمام تغییرات کد، تست و تصمیم‌ها باید commit شوند و این سند به‌روز بماند.

## وضعیت تأییدشده در این بازبینی
- PR #4 باز، Draft، mergeable و merge نشده است.
- CI روی HEAD مستندات `f4e53ad`:
  - Root push run `49907468973`: SUCCESS.
  - Root pull-request run `49907477819`: SUCCESS.
  - Vendor run `49907468963`: SUCCESS.
- شواهد تست ثبت‌شده برای کد اجرایی commit `cdb67f2`:
  - Backend: 938 passed.
  - Frontend/Vitest: 63 passed در ۸ فایل.
  - Playwright: 2 passed.
  - Vendor runtime: 938 passed؛ بانک مواد اولیه ایران: 5 passed.
  - Local Supabase clean replay و pgTAP: 108/108.
  - PWA precache (۸ فایل)، HiGHS WASM، production API image و hardened-container smoke test موفق.
- این شواهد فقط build/test و migration محلی را ثابت می‌کنند؛ به معنی پذیرش عملیاتی یا اجازه تولید خوراک نیستند.

## یافته‌های کد در بازبینی ۲۰۲۶-۱۲-۱۷
### API و انبار
فایل: `backend/src/adineh/main.py`
- مسیرهای inventory شامل site، lot، variant registry، reviewer assignment، review، lot-variant binding، movement، reserve FEFO، release، consume و reservation-batch transition وجود دارند.
- `POST /v1/inventory/stock-projection` عمداً `STOCK_PROJECTION_BLOCKED` برمی‌گرداند و stockout date یا purchase quantity نمی‌سازد. تا زمانی که migration زنده، lot-to-variant binding، موجودی و reservationهای قابل‌تطبیق تأیید نشده‌اند، این fail-closed behavior را حذف نکن.
- `POST /v1/multi-blend/scenario` و `POST /v1/robust-formulation/scenario` فقط در `APP_ENV=development` و با fixtureهای صریحاً synthetic قابل استفاده‌اند؛ برای production باز یا به داده‌های کاربر قابل‌اتصال نکن.

### لایه داده
فایل: `backend/src/adineh/database.py`
- `fetch_inventory_stock_snapshot` به علت نبود schema/داده معتبر live باید fail-closed بماند.
- هیچ mapping از `ingredient_id` به `variant_id` مجاز نیست.
- قبل از تغییرات، قرارداد RPC، tenant identity، grants، SECURITY mode و schema واقعی را دوباره بخوان.

### موتور v1.6.3
مسیرها:
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/multi_blend.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/robust_formulation.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/stock_projection.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/procurement.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/mixing_sheet.py`

موتورهای Multi-Blend، interval-robust، stock projection، procurement و mixing-sheet در بسته v1.6.3 موجودند. وجود موتور به معنی اتصال عملیاتی امن در API/UI نیست. برای حالت OPERATIONAL تمام داده‌های لازم باید explicit، tenant/site/variant/lot-bound، دارای provenance و تازه باشند؛ missing stock/cap/price نباید به‌صورت unlimited یا صفر فرض شود.

### UI
فایل: `frontend/src/components/InventoryWorkspace.tsx`
- UI انبار شامل فهرست site/lot/variant و گردش lifecycle پیش‌نویس، بازبینی مستقل و اتصال lot با provenance است.
- هنگام تغییر tenant، پاسخ‌های دیررس کنار گذاشته می‌شوند و فرم‌ها پاک می‌شوند.
- این UI هنوز جایگزین workflow کامل چندجیره‌ای، robust، procurement، mixing sheet و reconciliation نیست.

## وضعیت Supabase متصل — فقط خواندنی
Project ref: `rizjpwmyvxvtbyzcnnvr`
آخرین migration زنده گزارش‌شده: `20261215233049_stage8_inventory_fk_indexes`
در آخرین بازبینی:
- `tenant_memberships=0`
- `ingredient_lots=0`
- `inventory_sites=0`
- `inventory_movements=0`
- `inventory_reservations=0`
- غایب در live: `ingredient_variants`، `ingredient_lots.variant_id`، `inventory_reservation_batches`، `inventory_reservation_batch_events` و RPCهای FEFO batch.
- Security Advisor: 43 مورد INFO از نوع unused-index؛ هیچ index حذف نشود بدون workload واقعی.
- هیچ DDL، migration، seed، write یا deploy روی پروژه زنده انجام نشده است.

**ممنوعیت ایمنی:** migrationهای عقب‌مانده را کورکورانه روی پروژه متصل اجرا نکن. پیش از هر DDL باید schema-only backup قابل‌بازیابی، snapshot بدون داده حساس، replay روی clone همان schema و برنامه rollback تأییدشده وجود داشته باشد. ابزار/اتصال فعلی snapshot قابل‌بازیابی را ثابت نکرده است.

## کارهای باز به ترتیب اولویت
1. **API قراردادهای عملیاتی:** بررسی schemaهای Pydantic و routeها؛ طراحی endpointهای نسخه‌دار برای Multi-Blend و Robust که فقط از فرمول‌های ذخیره‌شده/معتبر، requirement profile تأییدشده، ingredient-use policy، قیمت معتبر، lot/COA/assay تأییدشده و snapshot ثابت استفاده کنند. درخواست حاوی ماتریس/قیمت/موجودی آزاد از client برای مسیر operational پذیرفته نشود. تا فراهم شدن داده واقعی، API باید 409/423 fail-closed بدهد.
2. **Variant/live migration parity:** migrationهای registry و reservation batch را با schema واقعی تطبیق بده؛ migration drift را مستند کن. ابتدا فقط local clone و تست؛ live deploy بدون backup/restore proof ممنوع.
3. **Stock projection/procurement:** adapter snapshot tenant/site/variant/lot-bound بساز؛ expiry/received FEFO، active reservation، movement ledger، inbound delivery، supplier caps، min order، pack size، lead time، safety stock و currency/price provenance را صریح اعتبارسنجی کن. snapshot stale یا عدم تطابق جمع lotها باید block کند.
4. **Mixing sheet و reconciliation:** endpoint/UI با formula revision و stock snapshot ثابت؛ batch mass، scale increment/tolerance، ترتیب توزین، lot/variant و operator sign-off؛ ثبت وزن واقعی و variance؛ reconciliation اتمیک با رزرو/مصرف lot. هیچ برگه پیش‌بینی‌شده‌ای را «تولید انجام‌شده» معرفی نکن.
5. **UI فارسی RTL:** workflowهای واقعی multi-blend، robust، stock projection/procurement، mixing sheet و reconciliation را به API متصل کن؛ وضعیت preview/blocked/approved/consumed و دلایل block آشکار باشد.
6. **Race و isolation:** تست PostgreSQL با دو session مستقل برای reserve/adjust/consume و transition batch؛ idempotency در race، عدم موجودی منفی، عدم double-consume، lock order و rollback؛ دو tenant مجزا و آزمون cross-tenant read/write.
7. **آزمون نهایی:** Root CI، Vendor CI، clean Supabase local replay، pgTAP، API integration، frontend/Vitest و Playwright روی آخرین SHA؛ log واقعی را بخوان، نه صرفاً conclusion.
8. پس از هر تغییر، همین سند و `STAGE8_IMPLEMENTATION_CHECKPOINT_2026-12-16_FA.md` را به‌روز کن و commit SHA، run IDs، شمارش تست‌ها و گیت‌های باز را ثبت کن.

## معیار PASS مرحله ۸
تمام موارد زیر باید هم‌زمان برقرار باشند:
- Multi-Blend و Robust operational API با داده تأییدشده و traceability؛ نه فقط scenario.
- stock projection و procurement با snapshot معتبر و قیود خرید/تأمین واقعی.
- FEFO multi-lot و reservation batch با migration parity و race safety.
- mixing-sheet generation + actual weigh reconciliation متصل به ledger.
- UI RTL کامل و E2E با tenant واقعی/معتبر.
- آزمون مستقل concurrency، idempotency، stale snapshot و cross-tenant isolation.
- آخرین Root/Vendor/DB CI سبز و migration سازگار با schema زنده.
- بازبینی علمی/عملیاتی مستقل و ورودی‌های واقعی تأییدشده.

تا تحقق کامل:
- وضعیت: **IN PROGRESS — NOT PASS**
- `production_eligible=false`
- مرحله ۹ شروع نشود.
- هیچ خروجی synthetic یا scenario برای تنظیم جیره واقعی فارم استفاده نشود.

## یادداشت این نشست
در این نشست PR/HEAD و workflowهای push/PR/vendor مجدداً بررسی شدند و کدهای API، database adapter، موتورهای v1.6.3 و InventoryWorkspace مرور شدند. تغییر اجرایی یا migration انجام نشد؛ زیرا اتصال عملیاتی بدون داده تأییدشده و schema parity امن نیست. این سند برای جلوگیری از تکرار ممیزی و شروع مستقیم گفت‌وگوی بعدی از گیت‌های مشخص بالا اضافه شده است.
