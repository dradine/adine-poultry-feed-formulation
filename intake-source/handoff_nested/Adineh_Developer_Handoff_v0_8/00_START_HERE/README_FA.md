# آدینه — بسته نهایی استمرار و تحویل توسعه v0.8

## وضعیت مجوز
**GO محدود برای شروع کدنویسی زیرساخت و موتورهای عمومی candidate-only.**
**NO-GO برای فعال‌سازی تولیدی مدل‌های زیستی/فاکتوریل حل‌نشده یا انتشار جیره تجاری.**

## حقیقت آزمون‌ها
کد مرجع موتور v0.7 از clean environment با دستور unittest اجرا شد: **114 آزمون، 114 PASS، صفر FAIL**. عدد 107 در یک JSON قدیمی stale بوده و با اجرای clean جدید جایگزین شده است. این آزمون‌ها واحد/مرزی/synthetic هستند و اعتبارسنجی فارم یا زیستی نیستند.

## تطبیق NASEM
PDF کاری 701 صفحه‌ای کاربر و Workbook مرجع v0.5.5 بررسی شده‌اند:
- Table 14-1: 616 مقدار عددی از 56 روز × 11 مقدار، بدون اختلاف.
- Table 14-3: 110 مقدار عددی از 55 رکورد × دو مقدار، بدون اختلاف.
این تطبیق، صحت کل کتاب یا همه جدول‌های استخراج‌شده را ثابت نمی‌کند.

## تصمیم‌های مالک پروژه
- ماژول اختصاصی قوانین ایران برای نسخه اول لازم نیست؛ ادعای انطباق قانونی ممنوع.
- Arian می‌تواند با Proxy راس 308 استفاده شود؛ هشدار و provenance الزامی است. Ross 308 و Ross 308 AP alias نیستند.
- داده کارخانه برای شروع MVP لازم نیست؛ schema و ورود دستی بعدی پیش‌بینی شود و وضعیت تا زمان تأیید `NOT_ASSESSED` باشد.
- داده ادبیات مواد اولیه فقط prior است؛ COA/lab برای lot verification لازم است.

## موتورهای مجاز
Source registry، nutrient ontology، profile registry، ingredient/COA data capture، ration analysis، continuous LP candidate، independent recomputation، API candidate-only، GitHub/CI و Supabase staging/RLS tests.

## موتورهای مسدود برای production
NASEM14-1 factorial، Sakomura Model1/Model2، biological allometry، realized growth، compensatory growth، economics، robust optimization، MILP و plant feasibility.

## ساختار
- `00_START_HERE`: دستورالعمل‌ها، تصمیم‌های مالک، پرامپت‌ها و قرارداد.
- `01_FINAL_REPORT`: گزارش ممیزی و ماتریس نهایی.
- `02_AUDIT_REGISTERS`: آزمون‌ها، گیت‌ها، وضعیت ماژول‌ها و hash verification.
- `03_REFERENCE_CODE`: کد مرجع و آزمون‌های قابل اجرا.
- `04_ARCHITECTURE`: OpenAPI draft و Supabase SQL blueprint draft.
- `05_ORIGINAL_ARCHIVES`: ZIP اصلی v0.3 و ZIP داخلی v0.2.
- `06_NASEM_AND_RESEARCH`: PDF و Workbookهای پژوهشی.
- `07_PRIOR_RELEASES`: نسخه‌های تاریخی v0.4 تا v0.7.
- `08_SOURCE_DECISIONS`: تصمیم‌های نهایی و سیاست انتقال.

## فایل‌هایی که به اکانت برنامه‌نویس بدهید
1. `Adineh_Developer_Handoff_v0_8.zip`
2. `Adineh_RnD_Continuity_v0_8.zip` (نسخه کامل و مستقل؛ درون Developer ZIP نیز embed شده است).

هر دو را در کامپیوتر و فضای ذخیره‌سازی جداگانه نگه دارید. به لینک چت به‌عنوان تنها نسخه پشتیبان اعتماد نکنید.
