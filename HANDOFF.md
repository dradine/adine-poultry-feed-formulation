# انتقال کار بین گفتگوها

در شروع هر گفتگوی جدید:
1. مخزن `dradine/adine-poultry-feed-formulation` را بررسی کن.
2. فایل‌های PROJECT_MASTER.md، HANDOFF.md، DEVELOPMENT_LOG.md، DATABASE_STATUS.md، TASK_TRACKER.md و DECISIONS.md را بخوان.
3. آخرین commit، branch، workflow/CI، migration و وضعیت واقعی Supabase را بررسی کن.
4. وضعیت واقعی را با اسناد تطبیق بده؛ سند قدیمی را حقیقت قطعی فرض نکن.
5. کارهای انجام‌شده را تکرار نکن؛ کار نیمه‌تمام را با حفظ تغییرات ادامه بده.
6. هر تغییر مهم را در DEVELOPMENT_LOG.md و TASK_TRACKER.md ثبت کن و تصمیم پایدار را در DECISIONS.md بیاور.
7. هیچ رمز، توکن یا داده حساس را در مخزن یا گزارش ننویس.

## وضعیت راستی‌آزمایی‌شده — 2026-12-04

### GitHub
- مخزن: https://github.com/dradine/adine-poultry-feed-formulation
- شاخه پیش‌فرض: `main`
- آخرین commit بررسی‌شده روی main: `cdd553225cf3a8188cbee1337fd4cc61dc1bf867`
- شاخه کاری برای ثبت وضعیت: `chore/2026-12-04-reconcile-project-state`
- فقط شاخه main در فهرست شاخه‌ها دیده شد؛ شاخه کاری در همین مرحله ساخته شد.
- مخزن Public است؛ سورس ZIP یا داده علمی تأییدنشده نباید تا تغییر visibility/بازبینی مجوزها در آن commit شود.

### ZIPهای پیدا شده در Library
- `/جیره/Adineh_Developer_Handoff_v0_8_DOWNLOAD.zip` — 36,360,715 bytes
- `/جیره/Adineh_MVP_Engineering_v0_9_DOWNLOAD.zip` — 73,646 bytes
- هر دو فایل در Library فهرست شدند، اما materialize خام هر دو با خطای عدم مجوز مسیر بایت ناموفق بود. بنابراین محتوای ZIP، تست‌ها و manifest هنوز در این گفتگو قابل راستی‌آزمایی نیست. از گزارش‌های قبلی درباره 156 تست یا 56 فایل به‌عنوان نتیجه قطعی استفاده نکن تا ZIPها واقعاً استخراج و بررسی شوند.
- برای ادامه ممیزی، هر دو ZIP را مستقیماً در گفتگوی جاری دوباره بارگذاری کن (یا دسترسی raw-byte آن‌ها در Library اصلاح شود).

### Supabase مستقل پروژه جیره
- اتصال: `Feed Dradinehvand$`
- سازمان: `dradinehvand`, id `atxadfjjtimcwbewvblx`, plan `free`
- پروژه: `dradinehvand feed`, ref `rizjpwmyvxvtbyzcnnvr`
- region: `eu-central-2`; PostgreSQL 17.12; status `ACTIVE_HEALTHY`
- فهرست schema public در زمان بررسی هیچ جدولی نشان نداد؛ migration history نیز خالی بود.
- هنوز هیچ migration، جدول، policy یا داده‌ای روی این پروژه اعمال نشده است.

### گیت‌های باز
1. استخراج و ممیزی واقعی هر دو ZIP؛ خواندن تصمیمات v0.8 و register علمی v0.7.
2. تطبیق ساختار سورس با اسناد و تعیین stack/معماری واقعی.
3. بررسی فایل migration واقعی و rollback؛ در GitHub مسیر `supabase/migrations/202612040001_initial_schema.sql` پیدا نشد.
4. staging schema و RLS دو tenant؛ تست جداسازی خواندن/نوشتن.
5. احراز هویت JWT، هویت کاربر و مجوز tenant سمت backend قبل از اتصال frontend.
6. CI و آزمون‌های reproducible در محیط clean.
7. امنیت repo عمومی و تصمیم کاربر درباره Private کردن آن.

## قواعد ایمنی اجرا
- هیچ migration روی production اجرا نشود؛ ابتدا migration از روی سورس ZIP بازبینی و staging جداگانه آماده شود.
- هزینه غیرصفر بدون تأیید صریح کاربر ایجاد نشود.
- service_role فقط سمت سرور؛ هرگز در کلاینت یا Git.
- تا بسته‌شدن گیت‌های علمی/داده‌ای، خروجی موتور candidate است و تأیید انسانی/audit جدا می‌ماند.
