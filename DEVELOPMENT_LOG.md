# گزارش توسعه

## 2026-12-04 — پایه‌گذاری اسناد پروژه
- مخزن GitHub `dradine/adine-poultry-feed-formulation` بررسی شد.
- مخزن Public، شاخه پیش‌فرض main و در زمان بررسی بدون سورس (size=0) بود.
- نیازمندی‌های Offline-first، رابط فارسی/شمسی، API قابل اتصال به سامانه‌های دیگر و امنیت مخزن عمومی ثبت شد.
- معماری آفلاین به‌عنوان معماری هدف اولیه مستند شد: PWA/Service Worker، IndexedDB، Outbox/Inbox، عملیات idempotent، tombstone و مدیریت تعارض.
- فناوری نهایی عمداً تعیین نشد؛ باید پس از دریافت و بررسی ZIP انجام شود.

## 2026-12-04 — ثبت معماری خانواده محصولات
- نیاز آینده برای محصولات مجزای پولت، مرغ تخم‌گذار، مرغ مادر و شترمرغ ثبت شد.
- سند ARCHITECTURE_PRODUCT_FAMILY.md ایجاد شد.
- تصمیم بعدی کاربر: نرم‌افزارهای گروه‌های طیور مستقل باشند و ارتباط بین آن‌ها اختیاری و نسخه‌دار باشد.

## 2026-12-04 — تطبیق وضعیت واقعی ZIP، GitHub و Supabase
- دو ZIP پروژه در Library پیدا شدند: `Adineh_Developer_Handoff_v0_8_DOWNLOAD.zip` (36,360,715 bytes) و `Adineh_MVP_Engineering_v0_9_DOWNLOAD.zip` (73,646 bytes).
- تلاش برای materialize خام هر دو فایل ناموفق بود؛ بنابراین هیچ ادعایی درباره محتوا، تعداد فایل‌ها یا تست‌های آن‌ها تأیید نشده است.
- اتصال Supabase با نام `Feed Dradinehvand$` تأیید شد. سازمان `dradinehvand` روی Free plan و پروژه مستقل `dradinehvand feed` با ref `rizjpwmyvxvtbyzcnnvr` در region `eu-central-2` و PostgreSQL 17 فعال است.
- فهرست جداول public خالی و migration history خالی است؛ هیچ تغییر دیتابیسی انجام نشد.
- در مخزن، main تنها شاخه مشاهده‌شده و آخرین commit آن `cdd553225cf3a8188cbee1337fd4cc61dc1bf867` بود.
- مسیرهای `docs/FINAL_TRANSFER_DECISIONS_FA_v0_8.md`, `docs/SCIENTIFIC_MODEL_REGISTER_FA_v0_7.md` و `supabase/migrations/202612040001_initial_schema.sql` در main یافت نشدند.
- شاخه `chore/2026-12-04-reconcile-project-state` برای ثبت این وضعیت ایجاد شد.
- گام بعدی: دریافت دوباره ZIPها به‌صورت attachment قابل خواندن، استخراج و ممیزی کامل؛ سپس پیاده‌سازی مبتنی بر سورس واقعی.
