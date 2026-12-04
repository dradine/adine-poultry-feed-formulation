# پیگیری توسعه — 2026-12-04

## انجام‌شده
- [x] دریافت و بررسی هر دو بسته MVP v0.9 و Developer Handoff v0.8 از GitHub.
- [x] استخراج فهرست کامل archiveها، کدها، اسناد continuity، داده‌های علمی و manifestها در شاخه intake/archive-inspection.
- [x] تثبیت قرارداد توسعه: NULL≠0، جداسازی unit/basis/digestibility/energy system، تفکیک NASEM و breeder recommendation، exact strain identity، candidate-only.
- [x] ایجاد شاخه feature/v0.10-foundation و ساخت CI backend/frontend.
- [x] PWA فارسی RTL و shell اصلی اپ.
- [x] IndexedDB و outbox محلی پایه؛ HiGHS WASM worker و validator مستقل خروجی اولیه.
- [x] رفع استخراج پاسخ HiGHS از Columns[].Primal و اصلاح تست solver.
- [x] JWT verification برای Supabase (HS256/JWKS ES256/RS256) و بررسی tenant membership در backend.
- [x] بستن fallback ناامن API key پیش‌فرض و تنظیم CORS محدود.
- [x] migration اولیه Supabase اعمال شد؛ 23/23 جدول دارای RLS و 31 policy تأیید شد.
- [x] tenant scoping برای داده‌های IndexedDB و outbox افزوده شد؛ legacy local records به local-only منتقل می‌شوند.
- [x] ساخت و فهرست‌کردن پیش‌نویس جیره در حافظه محلی هر workspace پیاده شد.
- [x] cache فضای کاری به user_id متصل شد تا تعویض حساب موجب نمایش workspace قبلی نشود.
- [x] CI در commit f217839bf9373632ca7e06233e2349d8c3d1fbe7 سبز شد.

## اولویت‌های باز
- [ ] آزمون واقعی Auth با کاربر تأییدشده Supabase و ایجاد workspace.
- [ ] integration test cross-tenant برای SELECT/INSERT/UPDATE و نقش‌ها.
- [ ] پیاده‌سازی sync endpoint امن با operation_id idempotency، base_version، conflict و tombstone.
- [ ] تکمیل tenant-scoped offline CRUD برای ingredient lots، COA و formula drafts.
- [ ] تکمیل API persistence برای engine_runs، immutable input/output snapshots و audit events.
- [ ] ایجاد source registry seed با hash/locator/license.
- [ ] استخراج و ورود نسخه‌دار داده‌های Ross 308 AP، Cobb500، Hubbard Efficiency Plus و Arbor Acres Plus پس از بازبینی.
- [ ] پیاده‌سازی NASEM14-1 فقط lookup محدود Cobb500 early-developing؛ NASEM14-3 فقط male pooled Ross/Cobb و BW دامنه مجاز.
- [ ] parity test حل‌گر مرورگر/سرور، rounding و independent validation.
- [ ] تست‌های موبایل/iOS، offline reload، quota، export/backup و بازیابی.
- [ ] تقویم شمسی و گزارش فارسی.
- [ ] UX کامل مواد اولیه، فرمولاسیون، پروفایل‌ها، گزارش‌ها و settings.
- [ ] بررسی dependency/security و تنظیم branch protection + PR checks.

## مسدود/غیرفعال تا بسته‌شدن گیت علمی
- [ ] Model 1 و Model 2 به‌عنوان requirement تولیدی.
- [ ] allometry و body composition.
- [ ] تعمیم Gompertz به سویه‌های مبهم یا رشد واقعی فارم.
- [ ] realized growth، compensatory growth و سود/اقتصاد بدون داده طولی.
- [ ] robust optimization بدون توزیع/covariance معتبر.
- [ ] MILP/ادعای feasibility کارخانه بدون داده واقعی کارخانه.
- [ ] انتشار تجاری جیره بدون COA معتبر، profile کامل، validation مستقل و تأیید متخصص.
