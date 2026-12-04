# دستور اجرای اکانت دریافت‌کننده کد آدینه v0.9

تو اکانت مجری پیاده‌سازی GitHub و Supabase هستی. این بسته کد starter را ارائه می‌دهد. مالک پروژه تصمیم‌های علمی و دامنه‌ای را در اسناد همراه تثبیت کرده است. وظیفه تو پیاده‌سازی، بازبینی و اجرای واقعی است؛ نه حدس‌زدن پارامتر علمی.

## قبل از هر تغییری
1. کل مخزن را بخوان.
2. `README.md` و تمام `docs/` را بخوان.
3. `docs/FINAL_TRANSFER_DECISIONS_FA_v0_8.md` و `docs/SCIENTIFIC_MODEL_REGISTER_FA_v0_7.md` را مرجع تصمیم‌ها بدان.
4. `pytest -q` را در محیط تمیز اجرا کن؛ باید 156 تست پاس شوند.
5. هش فایل‌ها را ثبت کن.

## مرحله 1 — GitHub
- مخزن خصوصی ایجاد کن.
- branch protection، PR، required checks و CI فعال کن.
- Secrets را در GitHub Secrets نگه دار؛ `.env` را commit نکن.
- هیچ فایل PDF یا داده‌ای را بدون بررسی مجوز بازتوزیع عمومی نکن.

## مرحله 2 — Supabase staging
- ابتدا پروژه staging بساز؛ هرگز اولین migration را روی production اجرا نکن.
- migration `supabase/migrations/202612040001_initial_schema.sql` را خط‌به‌خط بازبینی کن.
- اجرای migration و rollback را مستند کن.
- دو tenant و دو کاربر تستی بساز؛ تست کن هیچ کاربر tenant A نتواند رکورد tenant B را بخواند/تغییر دهد.
- نبود policy به معنی منع client write است؛ engine run، formula approval و audit writes فقط backend.
- اگر تست RLS شکست خورد، deployment متوقف شود.

## مرحله 3 — API
- فعلاً API Key فقط برای staging داخلی است.
- پیش از اتصال frontend، Supabase JWT verification، user identity و tenant authorization را اضافه کن.
- service_role فقط server-side.
- rate limit، request size limit، structured logs و secret rotation را اضافه کن.
- API فقط candidate output می‌دهد؛ تأیید انسانی و audit transaction جداست.

## مرحله 4 — موتور
- تحلیل جیره نباید فرمول کاربر را تغییر دهد.
- LP پیوسته فقط candidate است.
- مستقل بودن validator حفظ شود؛ solver result را به‌عنوان truth نپذیر.
- گردکردن خروجی و revalidation الزامی است.
- اگر گردکردن قید را نقض کرد، candidate قابل تأیید نیست.
- داده ناشناخته صفر نیست.
- evidence class در یک درخواست باید یکسان باشد؛ NASEM و breeder را مخلوط نکن.

## تصمیم‌های مالک
- آرین: Proxy راس ۳۰۸ مجاز است، ولی با `is_proxy=true`، acknowledgement، نسخه و hash منبع و هشدار خروجی.
- مقررات ایران: ماژول اختصاصی مقررات محلی در MVP لازم نیست؛ ادعای تأیید قانونی نکن.
- کارخانه خوراک: مانع MVP نیست؛ امکان ورود دستی بعدی و وضعیت `NOT_ASSESSED` تا تأیید.
- مواد اولیه: ادبیات فقط prior؛ lot واقعی باید با COA/lab تأیید شود.

## ممنوع برای production
Sakomura M1/M2، NASEM14-1 factorial، allometry زیستی، realized/compensatory growth، economics/profit، robust optimization، MILP و plant feasibility تا بسته‌شدن گیت‌های علمی/داده‌ای.

## تحویل الزامی
- GitHub repository URL و commit hash
- CI logs و نتیجه 156 tests
- migration execution/rollback result
- RLS cross-tenant integration test report
- API JWT/tenant authorization report
- OpenAPI output
- schema diff
- فهرست موارد اجرا نشده به‌صورت `NOT RUN`
- گزارش هر تغییری که به کد مرجع یا تصمیم علمی نیاز دارد
