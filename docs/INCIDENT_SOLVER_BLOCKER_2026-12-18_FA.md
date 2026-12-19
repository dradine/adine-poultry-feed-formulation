# گزارش عیب‌یابی توقف حل‌گر جیره — ۱۸ دسامبر ۲۰۲۶

## علت‌های قطعی مشاهده‌شده در محیط production

1. **شکست بارگذاری پروفایل نیاز غذایی (PostgREST 400):** کد API ستون و رابطهٔ `requirement_values.source_version_id` را در درخواست REST می‌خواند، اما این ستون در جدول production وجود نداشت. migration مربوط به source-version guard نیز در production اجرا نشده بود. نتیجه این بود که خواندن پروفایل‌های موردنیاز برای resolver شکست می‌خورد.
2. **شکست همگام‌سازی پیش‌نویس (PostgreSQL 23503):** گزینه‌های قابل انتخاب رابط کاربری با رجیستری `strain_profiles` یکسان نبودند. برخی شناسه‌های لاین در فرم وجود داشتند ولی رکورد مرجع پایگاه داده نداشتند؛ ذخیرهٔ پیش‌نویس با FK رد می‌شد.

## اصلاحات اعمال‌شده و راستی‌آزمایی‌شده

- migrationهای reference catalog، نسبت‌های ایده‌آل Indian River، source-version guard و strain registry در Supabase production اعمال شدند.
- `requirement_values.source_version_id` ایجاد و از منبع پروفایل والد backfill شد.
- نتیجهٔ SQL: 2,075 از 2,075 مقدار نیاز غذایی دارای source_version_id هستند؛ صفر ردیف بدون منبع باقی مانده است.
- FK با نام `requirement_values_source_version_id_fkey` موجود است.
- پنج شناسهٔ لاین قابل انتخاب که در رجیستری نبودند، به‌صورت metadata-only ثبت شدند: ROSS_BROILER_2022، ARBOR_ACRES_BROILER_2022، COBB700، ROSS_708 و HUBBARD_EDGE. این ثبت، پروفایل تغذیه‌ای ایجاد یا تأیید نمی‌کند.
- فایل‌های migration در این شاخه با versionهای ثبت‌شده در Supabase هماهنگ شده‌اند تا تاریخچهٔ migration دچار drift نشود.

## مانع علمی/عملیاتی باقی‌مانده

بررسی وضعیت دادهٔ production نشان داد:
- 19 رکورد requirement_profiles در وضعیت draft؛
- 60 رکورد source_versions در وضعیت draft؛
- 10 رکورد strain_profile_versions در وضعیت draft؛
- هیچ رکورد approved در این سه مجموعه وجود ندارد.

در نتیجه مسیر operational LP همچنان باید اجرای جیره را متوقف کند. تغییر این وضعیت به approved بدون بررسی منبع، محدودهٔ نژاد/جنس/سن، هش، پوشش مواد مغذی و تأیید reviewer مجاز نیست. کاربر فعلی نیز در تابع platform source reviewer مجاز تشخیص داده نشد.

## اقدام بعدی

مسیر جداگانهٔ **Research Preview** باید اضافه شود تا از داده‌های draft و ماتریس مواد اولیهٔ برآوردی/دستی با قیمت user-entered برای آزمون ریاضی LP استفاده کند؛ خروجی آن باید صریحاً `preview_only=true` و `production_eligible=false` باشد، بدون دور زدن مسیر operational و بدون ذخیره به‌عنوان فرمول تأییدشده. کمبود پوشش، provenance و محدودهٔ منبع باید در خروجی حفظ شود.
