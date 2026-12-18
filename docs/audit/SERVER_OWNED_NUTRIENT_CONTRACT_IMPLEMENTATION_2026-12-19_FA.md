# پیاده‌سازی قرارداد سمت سرور مواد مغذی — ۲۰۲۶-۱۲-۱۹

## تغییر فنی
در مسیر فرمولاسیون، فهرست مواد مغذی مورد انتظار اکنون از ردیف‌های منبع نسخه‌دار و scope معتبر سمت سرور مشتق می‌شود؛ payload کاربر دیگر نمی‌تواند با ارسال یک زیرمجموعه، تعریف کند که «کامل» یعنی چه.

### منطق
- `eligible_requirement_ids()` در `backend/src/adineh/requirements.py` فقط پروفایل‌هایی را می‌پذیرد که scope محصول، جنس، سن، وزن زنده/بازار و سایر شروط resolver را پاس کنند.
- ردیف‌های خارج از بازه، و ردیف‌های `reference_only` از قرارداد قیدی کنار گذاشته می‌شوند.
- برای `FormulationRequest` در `resolve_request_requirements()`، مجموعه شناسه‌های ارسالی باید دقیقاً با مجموعه شناسه‌های منبع سمت سرور برابر باشد.
- شناسه‌های حذف‌شده یا اضافه/ناسازگار با خطای `BLOCKED_INCOMPLETE_REQUIREMENT_SET` و HTTP 422 رد می‌شوند.
- مسیر analysis-only همچنان می‌تواند برای تحلیل یک فرمول ثبت‌شده، مواد مغذی انتخابی را بررسی کند؛ الزام مجموعه کامل مختص ساخت candidate فرمولاسیون است.
- گیت مستقل `coverage_status != complete` حفظ شده است؛ قرارداد کامل شناسه‌ها جایگزین تأیید علمی یا coverage approval نیست.

## تست‌های اضافه‌شده
- استخراج فقط nutrientهای constraint و حذف reference-only و ردیف خارج از فاز.
- مرز وزن Hubbard در 2200 و 2201 گرم برای انتخاب profile.
- آزمون‌های قبلی resolver و guard حفظ شده‌اند.

## وضعیت داده واقعی در فایل مرجع
از `data/requirements/breeder_profiles_v1.json`:

| پروفایل | ردیف | شناسه nutrient قیدی | فازها | پوشش |
|---|---:|---:|---|---|
| Cobb500 medium/large | 85 | 16 | 5 | partial |
| Cobb500 small | 68 | 16 | 4 | partial |
| Hubbard EP 1.8–2.2 kg | 60 | 11 | 3 | partial |
| Hubbard EP 2.2–3.0 kg | 80 | 11 | 4 | partial |

هر چهار پروفایل همچنان `partial` هستند. این اعداد شمارش ردیف‌ها و شناسه‌های موجودند، نه اثبات کامل‌بودن نیازهای جیره. برای همین فرمولاسیون عملیاتی همچنان باید در گیت coverage متوقف شود تا missing vitamin/mineral/additive specifications و تمام وابستگی‌های قیدی از منابع معتبر استخراج و تأیید شوند.

## ملاحظات علمی
- Cobb500 2022: amino acids با digestibility label خود منبع (digestible) و انرژی AMEn؛ نباید به SID یا ME-WPSA تبدیل شود.
- Hubbard Efficiency Plus 2022: amino acids و minerals بر مبنای هر 1000 kcal ME؛ ستون total و digestible مستقل؛ نسبت‌ها باید در مدل solver به‌درستی به انرژی متصل شوند.
- NASEM 2026: جدول 14-1 برای Cobb500 early-developing و دامنه/جنس مشخص؛ lookup محدود و partial، نه مجوز پرکردن خلأهای عمومی.
- هیچ مقدار تغذیه‌ای جدید، approval status، migration یا داده Supabase در این تغییر ساخته یا تأیید نشده است.

## وضعیت انتشار
این تغییر باید با Root CI، Vendor CI و Stage 8 validation بررسی شود. PR #4 باز و Draft می‌ماند؛ هیچ merge یا deployment انجام نشده است.
