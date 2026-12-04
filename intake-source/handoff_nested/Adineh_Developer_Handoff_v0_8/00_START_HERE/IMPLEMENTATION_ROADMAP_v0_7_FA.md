# نقشه اجرای پیاده‌سازی آدینه — v0.7

## فاز صفر — قفل داده و قراردادها

- تثبیت profile ID و variant دقیق پنج خط اولیه.
- نهایی‌کردن nutrient ontology و واحدها.
- استخراج کامل جدول‌های Ross 308 AP، Cobb500، Hubbard Efficiency Plus و Arbor Acres Plus از نسخه‌های رسمی ثبت‌شده.
- حفظ Arian به‌صورت proxy صریح Ross.
- تکمیل source registry و hash برای هر import.

## فاز یک — زیرساخت

- GitHub repository، branch protection، CI و versioning.
- Supabase staging، tenant membership، RLS و test cross-tenant.
- migrations با rollback و seed data versioned.
- API مطابق OpenAPI v0.6 draft.

## فاز دو — داده و provenance

- nutrient definitions و conversion registry.
- strain profile versions و requirement profile versions.
- ingredient catalog، ingredient lots، COA/NIR/lab analyses.
- immutable snapshots و hash.

## فاز سه — موتور تحلیل جیره

- عرضه هر nutrient از ترکیب فرمول و lot snapshot.
- مقایسه با profile انتخاب‌شده، نمایش کمبود/زیادی و نسبت‌ها.
- هیچ تغییر خودکار در فرمول کاربر.
- آزمون golden و independent recomputation.

## فاز چهار — LP candidate

- continuous LP با cost، inclusion bounds، nutrient lower/upper و mass balance.
- infeasibility diagnosis، solver status، shadow price/reduced cost در نسخه production.
- rounding، re-solve و independent validation.
- خروجی candidate-only؛ بدون auto-approval.

## فاز پنج — مدل‌های زیستی محدود

- Gompertz potential curves فقط برای exact source scope.
- NASEM14-1 table lookup فقط Cobb500 early-developing.
- NASEM14-3 فقط male pooled Ross/Cobb در دامنه مجاز.
- Model1/Model2/allometry پس از رفع گیت‌های منبع.

## فاز شش — داده واقعی و مدل‌های پیشرفته

- Farm longitudinal data و hold-out validation.
- realized growth/feed intake، compensatory growth و economics.
- scenario LP/robustness با داده lot variability.
- MILP، multi-blend و mill constraints پس از ورود داده کارخانه.

## وضعیت مجوز

شروع فازهای صفر تا چهار مجاز است. فعال‌سازی تولیدی فاز پنج و شش مجاز نیست تا گیت‌های علمی/داده‌ای مربوط بسته شوند.


## الحاقیه تصمیم‌های مالک — بسته v0.8
- ماژول مقررات اختصاصی ایران در MVP لازم نیست؛ ادعای انطباق قانونی انجام نشود.
- Arian proxy بر پایه Ross 308 با برچسب صریح و hash منبع مجاز است؛ variant واقعی منبع حفظ شود.
- اطلاعات کارخانه پیش‌شرط فازهای زیرساخت، تحلیل جیره و LP عمومی نیست؛ schema و ورود دستی اختیاری در فاز بعد فراهم شود.
- مواد اولیه ادبیات فقط prior؛ lot واقعی باید با COA/lab تأیید شود.
