# ممیزی تکمیلی قرارداد کامل مواد مغذی در مرز فرمولاسیون
تاریخ: ۲۰۲۶-۱۲-۱۹
شاخه: `integration/v1.6.3-engine`

## یافته
بازبینی مسیر API و guard نشان داد که در مدل `FormulationRequest` فیلد `requirements` از payload کاربر دریافت می‌شود و حداقل طول آن یک است. در `resolve_request_requirements()`، Resolver برای nutrientهای موجود در همین فهرست ورودی اجرا می‌شود و مقایسه source-backed نیز روی همان اقلام انجام می‌شود. تابع `validate_formulation_coverage()` فقط `coverage_status` تصمیم‌های دریافت‌شده را بررسی می‌کند؛ خودش مجموعه الزامی مستقل را تعریف یا محاسبه نمی‌کند.

بنابراین، در این لایه اثباتی وجود ندارد که فهرست ارسالی دقیقاً همه مواد مغذی mandatory متناسب با product × sex × age/phase × market class × weight را پوشش دهد. ممکن است مسیر دیگری بخشی از این کنترل را انجام دهد؛ به همین دلیل این مورد به‌عنوان نقص اثبات‌شده در قرارداد مستقل سرور و ریسک بالقوه مسیرهای پایین‌دست ثبت می‌شود، نه ادعای قطعی درباره نبود هرگونه کنترل دیگر.

## محل‌های کد
- `backend/src/adineh/schemas.py`: `FormulationRequest.requirements` از client می‌آید و تنها `min_length=1` دارد.
- `backend/src/adineh/engine_guard.py`: `validate_formulation_coverage()` فقط تصمیم‌های حاضر را می‌سنجد؛ loop تطبیق درخواست نیز روی `request.requirements` اجرا می‌شود.
- `backend/src/adineh/main.py`: endpointهای analysis / formulation / reoptimize از `resolve_request_requirements()` استفاده می‌کنند؛ call chain کامل solver باید در remediation پوشش داده شود.

## اقدام پیگیری
Issue #21 ایجاد شد:
https://github.com/dradine/adine-poultry-feed-formulation/issues/21

موارد الزامی:
1. قرارداد نسخه‌دار و server-owned برای mandatory nutrients، با scope دقیق سویه، جنس، سن/فاز، وزن/کلاس بازار و سیستم انرژی/هضم‌پذیری.
2. ساخت فهرست مورد انتظار از source rows تأییدشده سمت سرور؛ payload کلاینت صرفاً ورودی پیشنهادی باشد، نه مرجع completeness.
3. رد کردن missing/duplicate/unsupported/ambiguous nutrients و وابستگی‌های ratio قبل از LP.
4. تعریف semantics برای قیدهای اجباری، target، maximum، ratio و reference-only؛ همچنین ویتامین‌ها، مواد معدنی و افزودنی‌ها با unit/basis دقیق.
5. negative tests برای حذف تک‌به‌تک nutrientها، ارسال subset تک‌ردیفی، حذف ratio dependency و عبور از مرز phase/sex/market؛ اثبات عدم فراخوانی solver.
6. golden contract tests برای هر محصول عملیاتی و تمام مرزهای پشتیبانی‌شده.

## محدودیت ایمنی
- هیچ فهرست mandatory از روی داده فعلی حدس زده نشود.
- مقادیر missing با صفر، proxy سویه دیگر، interpolation یا extrapolation پر نشوند.
- گیت partial coverage و `production_eligible=false` حفظ شود.
- PR #4 Draft و unmerged باقی بماند.
- تا تعیین قرارداد علمی کامل، هیچ claim مبنی بر آمادگی تولید یا کفایت جیره صادر نشود.

## وضعیت workflowهای docs-only قبلی
روی commit `6cbec63867c37c1f61d0b3a17eebe476bb73b974` هر دو workflow زیر SUCCESS شدند:
- Root CI run 4193 / 50413059781
- Vendor run 1399 / 50413059790

این‌ها فقط تأیید می‌کنند مستندات commit قبلی از CI عبور کرده‌اند؛ نقص قرارداد mandatory nutrient با این نتیجه رفع نشده است.
