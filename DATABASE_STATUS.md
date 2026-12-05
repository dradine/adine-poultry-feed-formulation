# وضعیت پایگاه داده

## وضعیت واقعی — 2026-12-04
- اتصال فعال موردنظر: `Feed Dradinehvand$`
- سازمان: `dradinehvand`, شناسه `atxadfjjtimcwbewvblx`, طرح Free.
- پروژه مستقل: `dradinehvand feed`, ref `rizjpwmyvxvtbyzcnnvr`.
- منطقه: `eu-central-2`; PostgreSQL 17.12; وضعیت `ACTIVE_HEALTHY`.
- فهرست جداول schema `public` خالی است.
- تاریخچه migration خالی است.
- هیچ migration، SQL DDL، seed، policy یا داده‌ای اجرا نشده است.

## اصول طراحی دیتابیس آتی
- schema migrationها در Git ثبت و نسخه‌بندی شوند.
- RLS برای همه جداول قابل‌دسترسی از Data API فعال و سیاست‌ها بر اساس مالکیت/نقش طراحی شوند.
- زمان‌ها در UTC/ISO 8601 و تاریخ‌های بدون زمان به‌صورت DATE ذخیره شوند.
- برای همگام‌سازی: UUID، version، updated_at، deleted_at/tombstone و sync metadata در نظر گرفته شود.
- کلیدهای محرمانه در مخزن ذخیره نشوند.
- دیتابیس سرور مرجع همگام‌شده است؛ نسخه محلی مرورگر باید امکان کار آفلاین را حفظ کند.

## گیت‌های پیش از migration
1. استخراج ZIP v0.8 و v0.9 و شناسایی schema و مدل دامنه واقعی.
2. بررسی خط‌به‌خط migration و نوشتن rollback/recovery plan.
3. اجرای آزمایشی فقط در همین پروژه مستقل پس از تأیید طرح migration و تست محلی.
4. فعال‌سازی RLS روی همه جداول exposed؛ دو tenant و دو test users برای آزمون جداسازی.
5. تست اینکه tenant A نتواند رکورد tenant B را بخواند یا تغییر دهد.
6. بررسی API و سیاست‌های دسترسی؛ نبود policy یعنی client write ممنوع.
7. engine run، formula approval و audit writes فقط از backend مجاز باشند.

## موارد ممنوع
- استفاده از پروژه‌های قدیمی واکسیناسیون یا سلامت/پرورش.
- قرار دادن service_role یا secret در کلاینت یا Git.
- اجرای migration روی production پیش از review و تست.
- ایجاد هزینه غیرصفر بدون تأیید صریح کاربر.
