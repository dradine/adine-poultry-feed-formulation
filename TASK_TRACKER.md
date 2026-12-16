# پیگیری کارها

## انجام‌شده و راستی‌آزمایی‌شده
- [x] تأیید مخزن مستقل `dradine/adine-poultry-feed-formulation`.
- [x] ثبت الزامات Offline-first، رابط فارسی/شمسی و اتصال‌پذیری اختیاری.
- [x] پیدا کردن دو ZIP در Library: `Adineh_Developer_Handoff_v0_8_DOWNLOAD.zip` و `Adineh_MVP_Engineering_v0_9_DOWNLOAD.zip`.
- [x] تأیید اتصال Supabase `Feed Dradinehvand$`، سازمان Free و پروژه مستقل `rizjpwmyvxvtbyzcnnvr`.
- [x] تأیید خالی بودن schema public و migration history؛ هیچ SQL تغییردهنده اجرا نشده.
- [x] ایجاد شاخه کاری `chore/2026-12-04-reconcile-project-state`.

## مسدود / نیازمند ورودی
- [ ] دسترسی به بایت‌های ZIP: materialize خام از Library مجاز نشد؛ هر دو ZIP باید دوباره در همین گفتگو به‌صورت attachment قابل دسترسی بارگذاری شوند.
- [ ] استخراج و بررسی کامل سورس، وابستگی‌ها، build، تست و امنیت.
- [ ] بازیابی و خواندن تصمیمات v0.8 و scientific model register v0.7؛ مسیرهای مورد انتظار در main موجود نبودند.

## اولویت اجرای بعدی
1. [ ] ممیزی واقعی ZIPها و تطبیق manifest/hash؛ اجرای تست‌ها در محیط clean و ثبت دقیق خروجی.
2. [ ] تثبیت معماری و stack با حداقل تغییر ضروری بر مبنای سورس.
3. [ ] بازبینی علمی بانک مواد اولیه، نیازهای تغذیه‌ای و موتور؛ داده ناشناخته صفر فرض نشود و provenance/version اجباری باشد.
4. [ ] آماده‌سازی migration + rollback و اجرای staging-only.
5. [ ] پیاده‌سازی و آزمون RLS با دو tenant و دو test users.
6. [ ] تکمیل JWT verification، identity و tenant authorization سمت backend پیش از اتصال frontend.
7. [ ] پیاده‌سازی Offline-first، Outbox/Inbox، idempotency، tombstone و conflict resolution.
8. [ ] فارسی‌سازی کامل، RTL، تقویم شمسی و ساعت ۲۴ ساعته.
9. [ ] API نسخه‌دار/OpenAPI و import/export استاندارد برای ارتباط اختیاری با محصولات دیگر.
10. [ ] CI، تست خودکار reproducible، امنیت dependencyها و release gate.

## ممنوع تا تأیید علمی/امنیتی
- [ ] انتشار production یا توصیه بالینی/تغذیه‌ای موتور بدون اعتبارسنجی.
- [ ] Sakomura M1/M2، NASEM14-1 factorial، allometry زیستی، realized/compensatory growth، economics/profit، robust optimization، MILP و plant feasibility در production.
- [ ] اجرای migration قبل از بررسی ZIP و تأیید schema/RLS.
