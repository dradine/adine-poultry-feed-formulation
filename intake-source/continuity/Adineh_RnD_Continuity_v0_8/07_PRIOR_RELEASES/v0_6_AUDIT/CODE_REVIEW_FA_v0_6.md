# گزارش ممیزی کد و معماری — آدینه v0.6.0
تاریخ: 2026-12-04

## دامنه بررسی
سورس‌کد اجرایی در ZIP اصلی v0.3 وجود ندارد. کد بررسی‌شده از بسته مرجع ریاضی v0.5.6 بازیابی شده است:
- `reference_engine.py`
- `test_reference_engine.py`
- `Supabase_Schema_Blueprint_v0_5.sql`
- `API_Contract_v0_5.yaml`

این کد یک harness محاسباتی محدود است، نه موتور تولیدی جیره‌نویسی.

## اجرای مجدد
- کد قدیمی v0.5: 35 تست unittest اجرا شد و PASS شد.
- کد fail-closed بازبینی‌شده v0.6: 33 تست unittest اجرا شد و PASS شد.
- YAML با PyYAML parse شد.
- SQL در این محیط به PostgreSQL اجرا نشد؛ `psql`/PostgreSQL در دسترس نبود. بنابراین هیچ ادعای اجرای migration وجود ندارد.
- `ruff`/`sqlfluff` در محیط موجود نبود؛ lint تخصصی مستقل اجرا نشده است.

## یافته‌های Python
### اصلاح‌شده در v0.6
1. تبدیل واحدهای ورودی/خروجی در توابع feed-intake صریح شده؛ kcal/day ÷ Mcal/kg عدد g/day می‌دهد و تابع kg/day جداست.
2. ورودی‌های NaN/Inf در تبدیل‌ها، DEB، نسبت‌ها و انرژی رد می‌شوند.
3. درصدهای الکترولیت منفی رد می‌شوند.
4. مقدار as-fed منفی رد می‌شود.
5. covariance باید finite، square، symmetric و PSD باشد.
6. validator آزمایشی شکل ورودی و finite بودن آن را کنترل می‌کند.
7. Model 1 و Model 2 به‌صورت fail-closed مسدودند.
8. Allometry candidate تا تأیید تفسیر log-intercept مسدود است.
9. Solver fixture بعد از حل، status و قیود را مستقل دوباره بررسی می‌کند.

### ایرادهای نسخه v0.5 که اصلاح یا محدود شدند
- Model 2 یک سقف hard-coded برابر 5 kg برای BPm داشت که منبع علمی نداشت؛ نسخه v0.6 این مدل را به‌طور کامل مسدود می‌کند، نه اینکه سقف دلخواه را اصلاح کند.
- تستی با عنوان «رد واحد اشتباه BWG» در واقع فقط به دلیل منفی شدن AAD خطا می‌داد و unit validation انجام نمی‌داد.
- یک تست energy label به‌صورت tautological نسبت `x*1000/x` را بررسی می‌کرد، نه تبدیل واحد مستقل.
- تست‌های Model 1 و Model 2 مقدارهای illustrative را می‌سنجیدند، نه golden value تأییدشده از منبع اولیه.
- برخی توابع NaN/Inf و مقادیر منفی را کنترل نمی‌کردند.

## SQL Blueprint v0.5
14 جدول تعریف شده است، اما:
- هیچ `CREATE POLICY` یا `ENABLE ROW LEVEL SECURITY` وجود ندارد؛ فقط comment می‌گوید بعداً اضافه شود.
- tenant_id در چند جدول nullable است و جدول tenant/membership/role وجود ندارد.
- قیود CHECK برای بازه‌ها، ترتیب min/target/max، درصد رطوبت و مقادیر فیزیکی کافی نیست.
- جداول formula header/lines، ingredient price snapshots، formulation constraints، solver diagnostics، validation results، approvals و immutable input snapshots کامل نیستند.
- ایندکس‌های عملیاتی و سیاست retention/backup تعریف نشده‌اند.
- این فایل migration production نیست؛ فقط blueprint است.

## OpenAPI YAML v0.5
- YAML parse می‌شود، اما `https://<python-compute-service>/api` URL معتبر/نهایی نیست.
- security scheme و bearer JWT مشخص نشده است.
- پاسخ‌های 202/200 فاقد schema، job lifecycle کامل، خطاهای 4xx/5xx و idempotency هستند.
- `/v1/validation/run` request body ندارد؛ مسیر `/jobs/{job_id}` schema پارامتر را کامل تعریف نکرده است.
- `solver_options` آزاد و بدون schema است.
- `is_proxy` نباید از client پذیرفته شود؛ باید از profile/version در سرور مشتق شود.
- endpointهای formulation هنوز ورودی صریح formula lines، ingredient prices، bounds و constraints را کامل تعریف نمی‌کنند.

## توصیه معماری
- Pyomo + HiGHS برای optimizer production قابل ارزیابی است؛ SciPy/HiGHS در harness فقط fixture است.
- Analyzer، Optimizer و Validator باید سه مسیر مستقل باشند.
- Validator نباید از همان تابع objective/constraint generator موتور اصلی استفاده کند.
- هر خروجی باید با source snapshot، profile version، ingredient lot snapshot، formula version، solver/version/tolerance و post-rounding validation ثبت شود.
- RLS و تست cross-tenant منفی قبل از داده واقعی الزامی‌اند.

## محدودیت اعتبار
33 تست v0.6 فقط محاسبات پایه و fixture مصنوعی را پوشش می‌دهند. این تست‌ها نه دقت زیستی مدل را اثبات می‌کنند، نه جیره کامل را تأیید می‌کنند، نه آمادگی تولید را.
