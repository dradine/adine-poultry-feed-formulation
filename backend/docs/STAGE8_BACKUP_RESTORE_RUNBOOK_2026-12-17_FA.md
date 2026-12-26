# راهنمای تهیه پشتیبان پروژه زنده برای مرحله ۸

تاریخ ثبت: ۲۰۲۶-۱۲-۱۷  
پروژه: `rizjpwmyvxvtbyzcnnvr`  
طرح Supabase: Free

## هدف و محدوده

این ابزار فقط یک خروجی منطقی محلی از پروژه زنده تهیه می‌کند و هیچ migration، DDL، seed، write یا deploy انجام نمی‌دهد. چون پروژه روی طرح Free است، نباید وجود backup خودکار روزانه را فرض کنیم.

اسکریپت زیر سه خروجی می‌سازد:
- `roles.sql`: نقش‌های سفارشی قابل‌انتقال که Supabase CLI مجاز به dump آن‌هاست.
- `schema.sql`: schema اپلیکیشن که Supabase CLI از دیتابیس می‌خواند.
- `data.sql`: داده‌های قابل‌انتقال schema اپلیکیشن.
- `migration-history.txt`: تاریخچه migration متصل.
- `MANIFEST.txt`: نسخه CLI و SHA-256 فایل‌ها.

Supabase CLI به‌صورت پیش‌فرض schemaهای مدیریت‌شده Supabase مانند `auth` و `storage` را از dump کنار می‌گذارد. بنابراین این خروجی را «پشتیبان منطقی schema و داده اپلیکیشن» بدانید، نه نسخه کامل قابل جایگزینی کل سرویس Supabase. تنظیمات Auth، Storage objects، secrets، API keys، Edge Functions و provider settings به مسیر پشتیبان جداگانه نیاز دارند.

## پیش‌نیازها

1. Docker Desktop اجرا باشد.
2. Supabase CLI نصب باشد.
3. از ریشه مخزن `dradine/adine-poultry-feed-formulation` استفاده شود.
4. دسترسی مالک/مجاز به پروژه متصل موجود باشد.
5. رمز دیتابیس فقط در prompt محلی Supabase CLI وارد شود؛ آن را در چت، GitHub، فایل اسکریپت یا command history قرار ندهید.

## اجرا

در ترمینال، از ریشه مخزن:

```bash
bash scripts/stage8/backup-live-supabase.sh
```

اسکریپت پروژه را با ref ثابت `rizjpwmyvxvtbyzcnnvr` link می‌کند و CLI رمز دیتابیس را به‌صورت تعاملی می‌پرسد. خروجی پیش‌فرض خارج از مخزن و در مسیر زیر ذخیره می‌شود:

```
~/.local/share/adineh-stage8-backups/rizjpwmyvxvtbyzcnnvr/<UTC timestamp>/
```

مجوز پوشه و فایل‌ها محدود می‌شود. هیچ فایل backup نباید به Git اضافه یا در مخزن عمومی commit شود؛ فایل `data.sql` ممکن است اطلاعات حساس داشته باشد.

در صورت نیاز به مسیر ذخیره متفاوت، قبل از اجرا متغیر `STAGE8_BACKUP_ROOT` را تنظیم کنید.

## معیار موفقیت export

- هر چهار فایل `roles.sql`, `schema.sql`, `data.sql`, `migration-history.txt` موجود و غیرخالی باشند.
- `MANIFEST.txt` ساخته شده و SHA-256 همه خروجی‌ها را ثبت کرده باشد.
- migration history با آخرین migration ثبت‌شده در ممیزی تطبیق داده شود.
- فایل‌ها خارج از Git نگهداری شوند.

## Restore proof — گیت جداگانه و اجباری

موفقیت export به‌تنهایی به معنی اثبات بازیابی نیست. قبل از live migration باید فایل‌ها در یک محیط کاملاً جدا و دورریختنی با PostgreSQL 17 و اجزای لازم Supabase restore شوند؛ سپس موارد زیر بررسی شوند:

1. اجرای موفق roles/schema/data با توقف روی اولین خطا.
2. شمارش و مقایسه رکوردهای جدول‌های کلیدی.
3. وجود viewها، functionها، triggerها، constraintها، indexها و RLS policyها.
4. بررسی grants و function ACLها، مخصوصاً `SECURITY DEFINER` و `service_role`.
5. اجرای تست‌های read-only و pgTAP مرتبط.
6. ثبت log، نسخه ابزارها و SHA-256 خروجی‌ها.

اگر restore به دلیل وابستگی به schemaهای مدیریت‌شده، extension، role یا داده Auth شکست خورد، آن را اصلاح و دوباره آزمایش کنید؛ شکست restore را با تغییر مستقیم live دور نزنید.

**ممنوع:** `supabase db reset --linked`، `supabase db push` یا اجرای مستقیم migrationهای Stage 8 روی پروژه زنده در این گیت. این دستورات برای این runbook لازم نیستند و می‌توانند دیتابیس متصل را تغییر دهند.

## وضعیت فعلی — بازبینی ۲۰۲۶-۱۲-۱۷، ۱۳:۳۱ UTC

- پروژه Free است؛ backup روزانه خودکار را فرض نمی‌کنیم.
- آخرین migration زنده: `20261217114708_stage8_atomic_stock_snapshot_record_hash`؛ ۹۵ migration ثبت‌شده است.
- سه جدول variant/batch و RPCهای FEFO/batch/snapshot در live وجود دارند؛ ۴۳/۴۳ جدول public دارای RLS هستند.
- داده عملیاتی واقعی هنوز وجود ندارد: tenant، membership، variant، lot، site، movement، reservation، batch، use-policy، assay تأییدشده و lot price همگی صفرند.
- Restore Drill محلی اکنون در CI موفق است: runهای push `50064137823` و PR `50064149814`، pgTAP برابر ۱۲۲/۱۲۲، race test دو session مستقل و backup/restore محلی PASS.
- این آزمون، dump/restore کامل پروژه زنده نیست. اسکریپت export باید توسط مالک در محیط محلی مجاز با رمز دیتابیس اجرا شود؛ خروجی و MANIFEST خارج از Git نگهداری شوند و سپس روی PostgreSQL 17/Supabase محلی جداگانه restore و بررسی شوند.
- migration افزایشی `20261217131000_stage8_fk_covering_indexes.sql` چهار هشدار FK را در شاخه رفع می‌کند و clean local replay آن موفق است؛ هنوز روی live اعمال نشده است.
- تا ثبت live export و restore proof، اجرای migration index روی live متوقف بماند.
- `production_eligible=false` باقی بماند و Stage 9 آغاز نشود.
