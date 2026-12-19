# بازبینی مجدد اتصال Supabase و گیت مرحله ۸ — ۲۰۲۶-۱۲-۱۶

## دامنه و روش

این بازبینی به‌صورت read-only روی پروژه متصل با ref برابر `rizjpwmyvxvtbyzcnnvr` انجام شد. هیچ DDL، migration، درج/ویرایش/حذف داده یا عملیات موجودی اجرا نشد. شاخه کد بررسی‌شده `integration/v1.6.3-engine` و HEAD آن `02b4bea7e4ceddbe6180e6a3fe03777eb452117e` است.

## وضعیت migration و schema زنده

- آخرین migration ثبت‌شده در دیتابیس: `20261215233049_stage8_inventory_fk_indexes`.
- migrationهای مرحله ۸ بعد از آن، از جمله گیت سازگاری FEFO و migrationهای variant registry و batch lifecycle، در تاریخچه دیتابیس زنده ثبت نشده‌اند.
- جدول‌های `inventory_sites`، `inventory_movements`، `inventory_reservations` و `ingredient_lots` وجود دارند.
- ستون‌های تاریخ lot در schema زنده `received_date` و `expiry_date` هستند.
- `ingredient_lots.variant_id` وجود ندارد؛ جدول‌های `ingredient_variants`، `inventory_reservation_batches` و `ingredient_variant_events` نیز وجود ندارند.
- RPCهای زنده inventory پنج تابع single-lot هستند: create site، record movement، reserve stock، release reservation و consume reservation. تابع batch transition در DB زنده وجود ندارد.
- شمار رکوردهای فعلی inventory sites، movements، reservations و lots صفر است؛ این فقط وضعیت داده در لحظهٔ ممیزی است و آزمون عملکرد، concurrency یا سلامت آینده را اثبات نمی‌کند.
- جدول `tenant_memberships` نیز در حال حاضر صفر رکورد دارد؛ بنابراین جداسازی tenant با دو هویت واقعی در این محیط قابل اثبات نیست.

## کنترل دسترسی

- RLS روی هر چهار جدول inventory و lot فعال است.
- `FORCE ROW LEVEL SECURITY` روی این چهار جدول فعال نیست.
- پنج RPC موجود از نوع SECURITY DEFINER، با مالک postgres و `search_path=pg_catalog` هستند.
- privilege واقعی بررسی شد: برای هر پنج RPC، EXECUTE برای `anon` و `authenticated` رد و برای `service_role` مجاز است. این موضوع exposure مستقیم RPC را محدود می‌کند، اما جایگزین آزمون end-to-end نقش actor، عضویت tenant و مسیر backend نیست.
- Supabase Security Advisor: بدون finding.
- Health Advisor: بدون finding.
- Performance Advisor: ۴۳ finding از نوع INFO با عنوان unused index؛ این موارد به‌تنهایی دلیل حذف index نیستند. indexهای inventory نیز با توجه به خالی بودن جداول هنوز استفاده نشده‌اند.

## تصمیم فنی و ایمنی

**مرحله ۸ هنوز PASS نیست.** نبود registry و FK واریانت، نبود batch reservation/transition در DB زنده، نبود داده و membership واقعی، و نبود آزمون دو tenant و race در محیط متصل، مانع تأیید عملیاتی هستند.

1. هیچ migration بعدی نباید مستقیماً روی دیتابیس متصل اجرا شود تا زمانی که یک staging قابل‌بازسازی از همین schema و migration history ایجاد و تمام migrationهای بعدی روی آن replay و آزمون شوند.
2. هیچ lot موجودی نباید با حدس `ingredient_id = variant_id` backfill شود. اتصال lot به variant فقط با provenance قابل‌ردیابی و بررسی مستقل مجاز است.
3. تا استقرار و آزمون batch lifecycle و canonical variant registry، multi-lot FEFO و stock projection عملیاتی باید fail-closed بمانند.
4. endpointهای Multi-Blend و Robust فعلی که فقط development scenario هستند، قابلیت عملیاتی محسوب نمی‌شوند.
5. UI محصولی inventory/variant/multi-blend/robust/mixing، procurement متکی بر داده واقعی، concurrency، stale snapshot و cross-tenant integration همچنان گیت‌های بازند.
6. `production_eligible=false` حفظ شود؛ این ممیزی مجوز تولید یا مصرف تجاری جیره صادر نمی‌کند.

## وضعیت CI کد

روی HEAD مستندات `02b4bea7e4ceddbe6180e6a3fe03777eb452117e`:
- Root CI run `49880410966`: SUCCESS.
- Vendor CI run `49880411012`: SUCCESS.
- Stage 8 local Supabase run `49879805007`: SUCCESS؛ pgTAP برابر 108/108.
- Root CI و Vendor CI روی commit کد والد `191f1825dee96c37b6fab5a3cf9d26e7d2491bdc` نیز موفق بوده‌اند؛ backend 920، frontend/Vitest 60، Playwright 2 و vendor ingredient-bank 5 آزمون موفق گزارش شده‌اند.

این شواهد، تست‌های تعریف‌شده روی کد و دیتابیس محلی را تأیید می‌کنند، نه deploy یا تکمیل عملیاتی مرحله ۸.

## گام بعدی با اولویت

گام بعدی باید ساخت و اعتبارسنجی staging هم‌شکل با schema واقعی باشد؛ در صورت نبود پروژه staging مجزا، از اجرای migration روی پروژه متصل خودداری شود. پس از staging، migrationهای registry و batch باید روی snapshot schema واقعی replay شوند و تست‌های RLS، actor authorization، atomic FEFO، idempotency و race روی آن اجرا شوند. سپس UI و workflowهای محصولی به APIهای تأییدشده متصل شوند.
