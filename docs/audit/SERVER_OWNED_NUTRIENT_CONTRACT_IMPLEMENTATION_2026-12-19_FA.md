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


## کنترل تکمیلی سیستم قابلیت هضم اسیدهای آمینه
ممیزی داده‌های واقعی نشان داد:
- Cobb500 2022، سیستم amino-acid را با برچسب منبع `digestible` نگه می‌دارد و انرژی آن `AMEn` است. تبدیل خودکار به SID یا total مجاز نیست.
- Hubbard Efficiency Plus 2022 دو ستون مجزا برای `total` و `digestible` دارد؛ هر دو بر مبنای g/1000 kcal ME و با ratio linkage به ME ذخیره شده‌اند. انتخاب یک ستون باید صریح باشد و نباید بین دو سیستم برای nutrientهای مختلف اختلاط بی‌اعلان رخ دهد.
- NASEM 2026 lookup در policy صریح `NASEM_minimum` برای Cobb500 از سیستم SID استفاده می‌کند؛ بنابراین SID فقط در این مسیر و با scope مجاز است، نه به‌عنوان تبدیل توصیه Cobb500 2022.

در `engine_guard.py` گیت انتخاب سیستم اضافه شد:
- Cobb500 با policy شرکت/auto: فقط `digestible`.
- Cobb500 با policy صریح NASEM minimum: فقط `SID`.
- Hubbard EP: فقط `digestible` یا `total`، با انتخاب صریح.
- ناسازگاری با HTTP 422 و کدهای `BLOCKED_DIGESTIBILITY_SYSTEM_MISMATCH` یا `BLOCKED_DIGESTIBILITY_SYSTEM_SELECTION_REQUIRED` رد می‌شود.

UI موجود در حالت «پیش‌فرض منبع سویه» برای Cobb500 و Hubbard EP مقدار `digestible` می‌فرستد؛ انتخاب دستی total برای Hubbard همچنان قابل پشتیبانی است. تست‌ها اکنون هر دو ستون Hubbard را به‌صورت مستقل resolve می‌کنند و مسیر NASEM SID را از مسیر Cobb breeder digestible جدا نگه می‌دارند.


## نتیجه اعتبارسنجی GitHub Actions
روی commit `6f841ddc4ce730b4d1e715a85244a0eb689f7859`:
- Root CI (PR run 4223 / ID `50414369435`): SUCCESS
  - Backend: 1,093 passed
  - Frontend: 64 passed
  - Playwright: 4 passed
  - PWA build/verify و hardened API container smoke test: PASS
  - OpenAPI export/verification و Compose validation: PASS
- Vendor validation (run 1414 / ID `50414364868`): SUCCESS
  - v1.6.3 core engine: 486 passed
  - Iranian ingredient bank: 5 passed
  - compileall، source manifest و vendor SQL validation: PASS
  - API image build: PASS
- Stage 8 database verification (run 911 / ID `50414369413`): SUCCESS
  - clean migration/seed replay و pgTAP: PASS
  - independent-session reservation/consumption race test: PASS
  - backup/restore round-trip: PASS

PR #4 remains open, Draft, and unmerged. These CI results validate software and database regression suites; they do not upgrade scientific source approval or partial nutrient coverage. Production eligibility remains blocked.
