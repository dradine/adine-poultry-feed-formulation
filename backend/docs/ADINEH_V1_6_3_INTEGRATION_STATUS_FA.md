# وضعیت اتصال ایزوله موتور Adineh v1.6.3

- SHA-256 بسته مرجع: e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743
- تعداد فایل‌های Manifest اصلی: 273
- تعداد فایل‌های Manifest هسته: 198
- ماژول‌های Runtime: 54
- فایل‌های آزمون Runtime: 21

کد اجرایی در namespace مستقل adineh_v163 قرار دارد و package فعال adineh را جایگزین نمی‌کند. داده‌های runtime از vendor/adineh_v163/package/core_engine/data خوانده می‌شوند. نسخه کامل بسته، مستندات، بانک مواد اولیه، آزمون‌ها و Migrationهای مرجع در backend/vendor/adineh_v163/package نگهداری می‌شوند.

هفت Migration داخل بسته متعلق به قرارداد دیتابیس مستقل آن هستند و صرفاً برای ممیزی حفظ شده‌اند؛ هیچ‌کدام به supabase/migrations فعال منتقل نمی‌شوند. اتصال API و UI، برابری ریاضی با موتور فعال، آزمون‌های End-to-End و تأیید علمی/میدانی هنوز گیت‌های مستقل بعدی هستند. production_eligible=false و NO-GO حفظ می‌شوند.

## اصلاحات سازگاری و آزمون‌های رگرسیون
- RatioConstraint با metadata مستقل numerator/denominator، نسبت‌های lower/upper و ratio_scale توسعه داده شد.
- Zero-price در فرمولاسیون عادی مسدود است؛ تنها probe داخلی ENTRY_PRICE_* برای تحلیل قیمت سربه‌سر مجاز می‌ماند.
- منبع APPROVED_LOT_ANALYSIS_SET فقط پس از اعتبارسنجی cohort در Backend مجاز است؛ شناسه ساختگی کلاینت پذیرفته نمی‌شود.
- نسخه اصلی vendor بدون تغییر حفظ شده است؛ patch فقط روی runtime namespace اعمال می‌شود.
- گیت‌های API/UI parity، staging و تأیید علمی/میدانی همچنان باز هستند.
