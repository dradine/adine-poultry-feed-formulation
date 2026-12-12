# وضعیت اتصال ایزوله موتور Adineh v1.6.3

- SHA-256 بسته مرجع: e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743
- تعداد فایل‌های Manifest اصلی: 276
- تعداد فایل‌های Manifest هسته: 199
- ماژول‌های Runtime: 54
- فایل‌های آزمون Runtime: 21
- شاخه: `fix/precision-aware-batch-validation-2026-12-10`

## معماری و مرزبندی

کد اجرایی در namespace مستقل `adineh_v163` قرار دارد و package فعال `adineh` را جایگزین نمی‌کند. داده‌های runtime از `backend/vendor/adineh_v163/package/core_engine/data` خوانده می‌شوند. نسخه کامل بسته، مستندات، بانک مواد اولیه، آزمون‌ها و Migrationهای مرجع در `backend/vendor/adineh_v163/package` نگهداری می‌شوند.

هفت Migration داخل بسته متعلق به قرارداد دیتابیس مستقل آن هستند و صرفاً برای ممیزی حفظ شده‌اند؛ هیچ‌کدام به `supabase/migrations` فعال منتقل نمی‌شوند. Migrationهای فعال برنامه نیز فقط پس از بررسی drift و تأیید سازگاری مجازند روی Supabase زنده اعمال شوند.

## وضعیت اتصال API و UI

- Endpoint مجزای `POST /v1/rations/formulate/v1.6.3-preview` پیاده‌سازی شده است.
- رابط کاربری، انتخاب موتور `v163` را از مسیر legacy جدا می‌کند و endpoint مجزا را با نشست معتبر و هدر tenant فراخوانی می‌کند.
- اجرای v1.6.3 فقط پس از عبور از source gate، requirement resolution، lot/assay validation، price validation و ingredient-use policy gate مجاز است.
- پاسخ با شناسه موتور مستقل `ration_lp_v163_preview`، نسخه معنایی ثبت‌شده، source snapshot و persistence مستقل candidate ذخیره می‌شود.
- پاسخ موتور همواره `production_eligible=false` و `result_class=candidate_only` دارد؛ مسیر Preview مجوز صدور دستور تولید نیست.
- آزمون‌های API دسترسی نقش، tenant-scoped resolution، persistence، ثبت نسخه موتور، خطاهای basis و حضور endpoint در OpenAPI را پوشش می‌دهند.
- آزمون مقایسه‌ای legacy/v1.6.3 روی fixture مصنوعی، هزینه، نسبت CP/ME، ترکیب گرد‌شده و اعتبارسنجی مستقل را مقایسه می‌کند. این parity فقط برای همان fixture و قراردادهای پوشش‌داده‌شده معتبر است؛ اثبات هم‌ارزی همه مدل‌ها یا همه جیره‌ها نیست.

## سازگاری واحد و قیود

- RatioConstraint با metadata مستقل numerator/denominator، نسبت‌های lower/upper و ratio_scale پشتیبانی می‌شود.
- قرارداد نسبت انرژی فقط با numerator/denominator واحددار و basis یکسان پذیرفته می‌شود؛ metadata ناسازگار یا denominator مفقود fail-closed است.
- Adapter عمومی فقط basis صریح as-fed را می‌پذیرد. داده‌های dry-matter، as-reported، per-1000-kcal خام و digestibility نامشخص نباید با relabeling یا تبدیل ضمنی وارد solver شوند.
- Zero-price در فرمولاسیون عادی مسدود است؛ تنها probe داخلی `ENTRY_PRICE_*` برای تحلیل قیمت سربه‌سر مجاز می‌ماند.
- منبع `APPROVED_LOT_ANALYSIS_SET` فقط پس از اعتبارسنجی cohort در Backend مجاز است؛ شناسه ساختگی کلاینت پذیرفته نمی‌شود.
- نسخه اصلی vendor بدون تغییر حفظ شده است؛ patch فقط روی runtime namespace اعمال می‌شود.

## آزمون CI آخرین checkpoint

Commit `51dfc2b90a90ba58f9d99fa302aafe30dbde7e86`:
- Backend: 947 passed.
- v1.6.3 core engine: 472 passed.
- Iran ingredient bank: 5 passed.
- Frontend/Vitest: 63 passed.
- Playwright: 2 passed.
- npm audit: صفر آسیب‌پذیری گزارش‌شده.
- Supabase migration reset/history check روی دیتابیس محلی تازه: موفق.
- OpenAPI export، HiGHS WASM smoke، PWA/offline browser، production Docker build و hardened-container smoke: موفق.

## گیت‌های باز و تصمیم انتشار

1. آزمون E2E واقعی با tenantهای احراز هویت‌شده، lot/COA/assay/price واقعی و دو کاربر مستقل انجام نشده است.
2. Supabase زنده فاقد tenant، membership، lot، assay، price، engine run و approved source/requirement/policy record در آخرین ممیزی است؛ migrationهای جدید این شاخه روی پروژه زنده اعمال نشده‌اند.
3. پروفایل‌های Hubbard Efficiency Plus و Arian نیازمند adapter اختصاصی با حفظ دقیق energy/digestibility basis هستند؛ Indian River مسیر مستقل دارد و هنوز به adapter عمومی متصل نیست.
4. پوشش پروفایل‌های Ross 308 AP، Ross 708، Hubbard EDGE، Hubbard REDBRO و Hubbard MINI مستقل و تأییدشده نیست؛ fallback مجاز نیست.
5. مدل premix/added vitamin-mineral dose، قیدهای کارخانه، دقت batch/micro-dosing و آزمون واقعی دستگاه/آفلاین کامل نشده‌اند.
6. lot assay واقعی، تأیید متخصص، backtest فارم و پذیرش کارخانه خوراک انجام نشده است.

**تصمیم فعلی: Research / Candidate-only — NO-GO برای production و صدور جیره تجاری.** سبز بودن CI به معنی تأیید علمی، زیستی، عملیاتی یا مجوز تولید نیست. موتور legacy حفظ شود و هیچ داده synthetic یا profile draft به داده عملیاتی ارتقا نیابد.
