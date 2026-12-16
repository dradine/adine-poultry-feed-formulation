# راهکار تکمیل مرحله ۸ بدون خرید Supabase staging — ۲۰۲۶-۱۲-۱۶

## تصمیم هزینه‌ای

برای این پروژه هیچ پروژه Supabase پولی یا سرویس staging جدید خریداری نمی‌شود. به‌جای آن از PostgreSQL/Supabase محلی و موقت در GitHub Actions استفاده می‌کنیم. این محیط در هر اجرا از صفر ساخته می‌شود، تمام migrationها و seedها را replay می‌کند، pgTAP را اجرا می‌کند و سپس حذف می‌شود. اجرای آن به اعتبار/رمز پروژه Supabase متصل وابسته نیست و دیتابیس زنده را لمس نمی‌کند.

این روش برای تست migration، schema، trigger، RPC، قفل‌گذاری، atomicity و regression مناسب است؛ اما جایگزین تست روی نسخهٔ واقعی schema زنده یا تست دو tenant واقعی نیست. برای این دو مورد باید از snapshot بی‌نام و بدون دادهٔ شخصی schema زنده استفاده شود؛ تا قبل از تولید و بازبینی آن snapshot، هر ادعای compatibility با دیتابیس زنده ممنوع است.

## زیرساخت رایگان موجود

Workflow موجود:
`.github/workflows/stage8-inventory-db.yml`

مراحل:
1. راه‌اندازی Supabase CLI با نسخه pin شده روی runner موقت.
2. شروع سرویس‌های محلی لازم و حذف سرویس‌های غیرضروری.
3. اجرای `supabase db reset --local` برای replay کامل migrationها و seedها از صفر.
4. اجرای `supabase test db` و pgTAP.
5. خاموش کردن stack در پایان، حتی در صورت شکست تست.

آخرین اجرای کامل قبلی: run `49879805007`، نتیجه SUCCESS و pgTAP برابر 108/108. اجرای جدید پس از هر تغییر در پوشه `supabase/` نیز خودکار فعال می‌شود.

## رفع CI نامرتبط با محصول

اجرای CI روی commit `6c36be2` به علت خطای زیر در runner جدید `ubuntu-latest` شکست خورد:
- Playwright `install --with-deps`
- feed سیستم‌عامل Microsoft با HTTP 403 پاسخ داد؛ بنابراین نصب وابستگی‌های Chromium قبل از اجرای تست‌های frontend متوقف شد.

این شکست ناشی از تست محصول یا TypeScript نبود. برای پایدارسازی، فقط job مربوط به frontend روی `ubuntu-24.04` pin شد؛ سایر jobها بدون تغییر باقی ماندند. اجرای بعدی باید نتیجه را تأیید کند.

## گیت‌های فنی که باید در همین محیط رایگان عبور کنند

- Clean migration replay از صفر و بررسی ترتیب migrationها.
- pgTAP برای schema، FK، RLS، trigger، RPC و lifecycle.
- FEFO بر اساس expiry_date، received_date، lot_id با tie-breaker پایدار.
- lock order یکسان در همه مسیرها: site سپس batch/reservation و سپس lot.
- rejection صریح lot/variant/site ناسازگار.
- atomic reserve/consume/release و rollback کامل در صورت خطا.
- idempotency برای درخواست تکراری و جلوگیری از double consume.
- race tests با دو session مستقل PostgreSQL برای دو رزرو هم‌زمان و transition هم‌زمان.
- تست‌های authorization با نقش‌های anon/authenticated/service_role و actor/tenant معتبر و نامعتبر.
- آزمون snapshot/version stale در مسیرهای inventory و mixing.
- contract tests بین API، schema و UI؛ تا وقتی UI workflow وجود ندارد، آن بخش PASS نمی‌شود.

## گیت سازگاری دیتابیس متصل

در دیتابیس متصل، migration history تا `20261215233049` است و migrationهای registry/batch بعدی اعمال نشده‌اند. برای عدم تحمیل هزینه، از دیتابیس محلی CI استفاده می‌شود و schema زنده فقط read-only باقی می‌ماند.

قبل از هر deploy آینده:
1. snapshot فقط-schema از DB زنده با `pg_dump --schema-only --no-owner --no-privileges` توسط دسترسی مجاز پروژه گرفته شود؛ داده‌ها، secrets و auth records صادر نشوند.
2. snapshot در artifact خصوصی/محافظت‌شدهٔ CI نگهداری شود؛ نه در repo عمومی.
3. migrationهای بعد از آخرین migration زنده روی clone محلی از snapshot اعمال شوند.
4. هر اختلاف غیرقابل‌توضیح، FK/backfill مبهم یا رکورد ناسازگار، migration را fail کند.
5. تنها پس از عبور تست‌ها، برنامهٔ migration با backup و rollback plan بازبینی شود.

تا وقتی snapshot و آزمون‌های بالا موجود نیست، اجرای migration روی دیتابیس متصل ممنوع است.

## وضعیت تصمیم

- هزینه staging: صفر.
- Supabase production: read-only در ممیزی؛ بدون migration/deploy.
- CI local: ابزار staging موقت برای آزمون migration و رفتار.
- stage 8: باز تا عبور همه گیت‌های فنی، schema compatibility، UI و concurrency.
- `production_eligible=false` حفظ می‌شود.
