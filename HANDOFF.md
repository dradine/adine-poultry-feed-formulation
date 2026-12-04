# انتقال کار بین گفتگوها

در شروع هر گفتگوی جدید:
1. مخزن `dradine/adine-poultry-feed-formulation` را بررسی کن.
2. فایل‌های PROJECT_MASTER.md، HANDOFF.md، DEVELOPMENT_LOG.md، DATABASE_STATUS.md، TASK_TRACKER.md و DECISIONS.md را بخوان.
3. آخرین commit، branch، workflow/CI، migration و وضعیت واقعی Supabase را بررسی کن.
4. وضعیت واقعی را با اسناد تطبیق بده؛ سند قدیمی را حقیقت قطعی فرض نکن.
5. کارهای انجام‌شده را تکرار نکن؛ کار نیمه‌تمام را با حفظ تغییرات ادامه بده.
6. هر تغییر مهم را در DEVELOPMENT_LOG.md و TASK_TRACKER.md ثبت کن و تصمیم پایدار را در DECISIONS.md بیاور.
7. هیچ رمز، توکن یا داده حساس را در مخزن یا گزارش ننویس.

## وضعیت تحویل اولیه (تاریخی؛ با وضعیت اجرایی جدید در ادامه جایگزین شده است)
- مخزن: https://github.com/dradine/adine-poultry-feed-formulation
- شاخه پیش‌فرض: main
- مخزن در زمان ایجاد این اسناد Public و خالی بوده است.
- هنوز ZIP پروژه تحویل نشده؛ بنابراین سورس، وابستگی‌ها، معماری فعلی و صحت الگوریتم‌ها بررسی نشده‌اند.
- Supabase مستقل پروژه هنوز انتخاب/ایجاد نشده است.
- قدم بعدی: دریافت ZIP، بررسی کامل، سپس تعیین stack و طراحی اجرایی بر مبنای کد واقعی.


## ادامه کار — وضعیت واقعی 2026-12-04
- مخزن: dradine/adine-poultry-feed-formulation
- شاخه فعال: feature/v0.10-foundation
- بسته MVP v0.9 و Developer Handoff v0.8 هر دو از GitHub دریافت و archive inspection انجام شده است؛ شاخه intake/archive-inspection صرفاً آرشیو استخراج‌شده و مرجع بررسی است، نه شاخه انتشار.
- مرجع علمی/قراردادی: فایل‌های continuity v0.8، به‌ویژه Developer_Contract، IMPLEMENTATION_ROADMAP، ENGINE_STATUS، OPEN_GATES، DATA_DICTIONARY و SOURCE_REGISTER.
- Supabase مستقل: project id = rizjpwmyvxvtbyzcnnvr. migration اولیه با نام initial_schema_v0_9_1 اعمال شده است.
- راستی‌آزمایی live DB: 23/23 جدول RLS فعال، 31 policy، 4 trigger، 2 private tenant helper و 7 strain profile seed.
- آخرین commit شاخه: af2f563521b78e02ca7762355c5401d7ec2d4e2d؛ CI مربوط به run 47365081729 برای backend و frontend موفق است.
- پیش‌نویس جیره اکنون در IndexedDB ذخیره و در همان workspace فهرست می‌شود؛ حل‌گر عمداً تا تکمیل profile و matrix معتبر غیرفعال است.
- کلید cache فضای کاری با user_id احراز‌شده namespace شده و با تغییر حساب، workspace قبلی پیش از بارگذاری مجدد پاک می‌شود.
- هیچ service-role key، JWT secret یا credential در مخزن ثبت نشده است.
- ادامه مسیر: (1) تست احراز هویت واقعی و cross-tenant با حساب‌های آزمایشی، (2) sync endpoint idempotent + optimistic concurrency/conflict، (3) tenant-scoped local data، (4) ingestion منبع/نسخه و پروفایل‌های عددی با گیت‌های علمی، (5) persistence و گزارش candidate، (6) آزمون دستگاه و پذیرش کاربر.
- هرگز migration موجود را از نو اجرا نکن؛ تغییرات بعدی باید migration افزایشی جدید داشته باشند.
