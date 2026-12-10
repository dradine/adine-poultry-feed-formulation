# تغییرات آدینه v1.6.1

## قابلیت‌های توسعه‌یافته برای parity با نرم‌افزارهای مرجع
- توسعه benchmark تطبیقی UFFDA، UFFF/BQP، WUFFDA 1.x/2.1، UffdAu، Feedsoft، FACT، FeedForté، OptiFormula و DietForge.
- ماتریس parity با وضعیت صریح IMPLEMENTED / SCREENING / NOT IMPLEMENTED BY DESIGN.
- سناریوهای چندمتغیره و re-optimization مستقل هر scenario.
- محاسبه Entry Price مواد استفاده‌نشده با binary search و full LP re-solve.

## ریسک، اقتصاد و عملیات
- empirical bootstrap risk analysis با حفظ همبستگی درون ردیف نمونه هر ماده و فرض استقلال بین مواد.
- finished-feed costing: raw material، shrink، overhead، freight، packaging، markup/gross margin، tax و bag costing.
- stock projection: daily consumption، inbound deliveries، stockout، lead time، safety stock، MOQ، pack size و supplier cap.
- pellet-mill screening از ingredient profiles و حدود اختصاصی سایت؛ بدون ادعای پیش‌بینی PDI یا throughput.

## اصلاحات و کنترل کیفیت
- اصلاح density-factor sweep: به‌صورت پیش‌فرض فقط nutrient density تغییر می‌کند؛ scale کردن ingredient bounds نیازمند opt-in و ID صریح است.
- regression tests برای entry price، multi-parametric، costing، stock projection، pellet screening و empirical risk.
- توسعه قالب‌های JSON/CSV و قرارداد API v1.6.

## مرز علمی
- BQP و optimum-density کلاسیک بدون ضرایب پاسخ معتبر و محلی پیاده‌سازی عملیاتی نمی‌شوند.
- statistical price forecast با داده‌های عمومی کم/متداخل ساخته نمی‌شود؛ سناریوهای تاریخ‌دار و contract locks باقی می‌مانند.
- risk bootstrap، probability تجربی تحت sample rows و فرض استقلال مواد مختلف است؛ stochastic optimizer با covariance joint ادعا نمی‌شود.

## پایگاه داده
- migration 0007: persistence برای multi-parametric، entry-price، empirical risk، costing، stock projection و pellet-mill screening.

## Quadratic response (BQP-inspired)
- اضافه‌شدن `QuadraticResponseModel` برای ورود دستی intercept، ضرایب خطی/درجه‌دوم، metadata، دامنه اعتبار و provenance.
- ارزیابی response surface و multi-start SLSQP با fixed feed intake و feed budget.
- هیچ ضریب زیستی پیش‌فرضی اضافه نشده؛ خروجی local scenario است و classic BQP/global optimum ادعا نمی‌شود.


## v1.6.1 — Indian River adapter integration
- افزودن رجیستری غیرپراکسی Indian River و قفل نسخه منبع.
- افزودن داده‌های استخراج‌شده و adapter پروفایل/فاز و guardها.
- حفظ تعارض‌های منبع و gateهای تولید؛ عدم ادعای اتصال کامل LP یا اعتبارسنجی زیستی.


## v1.6.3 — breeder catalogue audit (10 December 2026)
- Corrected Ross/Arbor Acres <=2.0 kg finisher age domain to 25-market.
- Completed Cobb 500 Small phase electrolyte and linoleic-acid rows; fixed open-ended >29/>50 age parsing.
- Removed unsupported classical available-P assumption from Cobb 500; added explicit Cobb-specific unspecified availability metadata.
- Added a separate Cobb 700 source-versioned profile with AMEn, SID AA, SID ratios and page-8 micronutrient conversions.
- Added exhaustive golden and negative tests across all six numeric breeder profiles and all four Indian River profiles.
- Corrected Arian nutrient-specific phase overlap test; added adapter mappings for digestible/available unspecified systems.
- No production approval is granted; unverified variants remain blocked and all breeder records remain non-production-eligible.

## v1.6.2 — 8 December 2026
- Added scenario-only compensatory growth module; pre-starter/Starter extension guards; Indian River fail-closed gates; Factorial AA Model 2 source conflict guard.
