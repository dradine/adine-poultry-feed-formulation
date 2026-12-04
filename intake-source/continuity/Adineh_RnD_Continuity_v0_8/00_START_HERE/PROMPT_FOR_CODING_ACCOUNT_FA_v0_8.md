# پرامپت اجرای اکانت برنامه‌نویسی آدینه — v0.8

تو مجری پیاده‌سازی هستی، نه صاحب تصمیم علمی. هر دو ZIP تحویلی را دریافت کن؛ Developer Handoff را باز کن و در صورت نیاز به متن کامل PDF/منابع به پوشه Continuity مراجعه کن. بسته Continuity به‌صورت ZIP توکار نیز در Developer Handoff موجود است.

## ابتدا
1. README_FOR_DEVELOPER و FINAL_TRANSFER_DECISIONS را بخوان.
2. Developer Contract و Scientific Model Register را بخوان.
3. تست‌های مرجع را از clean environment اجرا کن؛ باید 114/114 PASS باشند.
4. قبل از نوشتن کد، فهرست فایل‌ها و SHA-256 را ثبت کن.

## مجاز برای شروع
- GitHub private repo، branch protection، PR, CI, versioning.
- Supabase staging، migration، tenant/membership/RLS و integration tests.
- source registry، immutable snapshots، hashes.
- nutrient ontology و validation واحد، basis، digestibility، energy system.
- strain/profile registry و exact variant/version.
- ingredient catalog، lot، COA/lab/NIR import؛ NULL-not-zero.
- ration analysis بدون تغییر خودکار فرمول کاربر.
- continuous least-cost LP candidate، bounds، mass balance، infeasibility reporting، rounding و independent validation.
- API candidate-only و audit trail.

## تصمیم‌های مالک که باید پیاده شوند
- Arian با Ross 308 proxy مجاز است؛ خروجی باید هشدار و source version/hash داشته باشد؛ Ross 308 و Ross 308 AP را alias نکن.
- ماژول مقررات محلی ایران در دامنه نسخه اول نیست؛ ادعای legal compliance ممنوع.
- feedmill constraints در MVP اجباری نیست؛ schema و manual input بساز؛ بدون داده معتبر `NOT_ASSESSED`.
- مقادیر ادبیات ingredient prior هستند؛ برای lot مقدار COA/lab لازم است.

## ممنوع برای production
NASEM14-1 factorial, Sakomura Model1/Model2, biological allometry, realized growth, compensatory growth, economics/profit, robust optimization, MILP/multi-blend, plant feasibility. این‌ها ممکن است فقط به‌صورت research module غیرفعال/feature-flagged باقی بمانند.

## ممنوعیت‌های مطلق
حدس واحد یا ضریب؛ صفرکردن NULL؛ ادغام variant؛ تبدیل implicit بین Total/AID/SID یا ME/AME/AMEn/NE؛ استفاده از service-role در frontend؛ release فرمول بدون validator و تأیید انسانی؛ تغییر status گیت بدون مدرک.

## تحویل
PR/commit، migrationها، RLS tests، API tests، CI logs، 114 reference tests، schema diff، runbook، manifest و open-gates update. هر چیزی که در محیط واقعی اجرا نشده باید صریحاً NOT RUN بماند.
