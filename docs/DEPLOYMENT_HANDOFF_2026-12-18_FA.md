# تحویل وضعیت پروژه Adineh — ۲۰۲۶-۱۲-۱۸

این سند مرجع جاری است و بر سند تاریخی `DEPLOYMENT_HANDOFF_2026-12-17_FA.md` تقدم دارد. قبل از ادامه، HEAD، CI، وضعیت Railway و تاریخچه Migration زنده را دوباره بررسی کنید.

## 1) وضعیت واقعی کد و آزمون‌ها

- Repository: `dradine/adine-poultry-feed-formulation`
- Branch فعال استقرار: `integration/v1.6.3-engine`
- HEAD تأییدشده: `65ea5c907e76611e36e65322a4cc46bac4662b59`
- Root CI run `50192545543`: SUCCESS.
  - Backend: **1002 passed**.
  - Frontend/Vitest: **64 passed در 8 فایل**.
  - Playwright: **3 passed**؛ شامل نمایش مسیرهای تحلیل/ساخت جیره، تفکیک Candidate عملیاتی و پیش‌نمایش پژوهشی، و آزمون HiGHS worker و PWA آفلاین.
  - PWA precache: هشت فایل موجود و تأییدشده.
  - HiGHS WASM smoke: حل نمونه با `x=2, y=2, objective=10`.
  - Archive/scientific asset integrity: موفق؛ PDF اصلی NASEM 2026 با 701 صفحه و بسته‌های continuity بررسی شدند.
- Vendor workflow run `50192545551`: SUCCESS.
- Stage 8 database workflow run `50191751657`: SUCCESS؛ اجرای migrationها روی Supabase محلی پاک، pgTAP، race test مستقل و backup/restore round-trip موفق.
- این نتایج، آزمون نرم‌افزار/زیرساخت‌اند؛ جایگزین آزمون میدانی، کارخانه‌ای، آزمایشگاه یا تأیید تغذیه‌ای نیستند. پس از یک اجرای موازی flaky در CI، Playwright به یک worker سریالی تغییر کرد؛ اجرای نهایی روی HEAD فوق هر سه E2E را پاس کرد و در صورت شکست، diagnostics به‌صورت artifact ذخیره می‌شود.

## 2) استقرار Railway

پروژه Railway: `Adineh Broiler Feed Formulation`، محیط `production`.

| سرویس | دامنه | آخرین deployment | وضعیت |
|---|---|---|---|
| Frontend | https://adineh-frontend-production.up.railway.app | `cb2a6264-de35-4b4c-a34f-c2390978a2d1` | SUCCESS / Online |
| API | https://adineh-api-production.up.railway.app | `69a9557b-4034-47ff-be92-7a66678ffc01` | SUCCESS / Online |

- هر سرویس یک replica فعال در منطقه `ams` دارد.
- Frontend deployment از commit `fef9bbaea852716f59d9bea9d7729580de85d220` و API deployment از HEAD `65ea5c907e76611e36e65322a4cc46bac4662b59` ساخته شده‌اند؛ تغییرات HEAD اخیر فقط آزمون/CI بوده و کد runtime Frontend تغییر نکرده است.
- Railway environment status در آخرین بررسی: دو سرویس Online، صفر replica crashed، صفر warning/critical فعال و صفر deployment failure اخیر.
- healthcheck پیکربندی‌شده API روی `/ready` است؛ لاگ Railway پاسخ `200 OK` از API و Supabase را نشان می‌دهد.
- API endpoint مستقل `/ready` اکنون healthcheck اصلی Railway API است. لاگ deployment `e71b8cb6-7d5e-4553-8130-7029e443da3a` پاسخ `GET /ready` برابر 200 و درخواست Supabase REST برابر 200 را ثبت کرده و healthcheck succeeded شده است. کلید service-role فقط از سمت سرور استفاده می‌شود و مقدار آن در گزارش درج نشده است.
- فقط دامنه‌های Railway در سرویس‌ها ثبت شده‌اند؛ custom domain به Railway متصل نیست.
- نام متغیرهای `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `CORS_ORIGINS` در API و `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` در Frontend وجود دارند. مقادیر secret خوانده یا در Git/گزارش منتشر نشده‌اند.

## 3) وضعیت Supabase زنده

- Project: `rizjpwmyvxvtbyzcnnvr`، نام `dradinehvand feed`، region `eu-central-2`، PostgreSQL 17.12.0.002، وضعیت `ACTIVE_HEALTHY`.
- تعداد فایل‌های Migration در مخزن: 100.
- تعداد Migrationهای ثبت‌شده در Supabase: 100.
- Missing migration: صفر؛ migration اضافه خارج از مخزن: صفر.
- Migration ایندکس‌های پوشاننده Stage 8 با نسخه زنده `20261218002117_stage8_fk_covering_indexes` در مخزن هم‌نسخه شده است.
- چهار ایندکس additive اعمال شدند؛ پس از آن Supabase Advisor دیگر `unindexed_foreign_keys` را برای آن چهار رابطه گزارش نکرد.
- تمام 43 جدول public دارای RLS و دست‌کم یک policy هستند؛ جدول RLS-disabled یا بدون policy: صفر.
- Supabase Advisor: همه گروه‌های security/performance/health بررسی کامل شده‌اند. هشدار امنیتی باقی‌مانده: `auth_leaked_password_protection` غیرفعال است. 43 unused-index finding فعلاً دلیل حذف ایندکس نیست؛ دیتابیس هنوز بار عملیاتی کافی ندارد.

## 4) ممیزی داده زنده و گیت علمی

| داده | تعداد/وضعیت |
|---|---:|
| tenants / عضویت فعال | 1 / 1 |
| ingredient_catalog | 65 |
| ingredient_lots | 0 |
| ingredient_analyses | 0 |
| ingredient_lot_prices | 0 |
| requirement_profiles | 19؛ هر 19 مورد draft |
| requirement_values | 2,075 |
| source_documents | 53 |
| source_versions | 60؛ هر 60 مورد draft |
| ingredient_use_policies | 0 |
| formula_candidates / engine_runs | 0 / 0 |
| ingredient_variants / inventory_sites / inventory_movements | 0 / 0 / 0 |
| ingredient_reference_profiles | 133: تعداد 40 missing، تعداد 91 partial، تعداد 2 ambiguous_variant |
| ingredient_inclusion_guidance | 39 |
| ingredient_aa_digestibility | 704 |
| ingredient_digestibility_summaries | 7 |
| added_supplement_specs | 890؛ هر 890 مورد draft |
| Platform Source Reviewer فعال | 0 |

مجوز اسناد منبع: 45 unknown، پنج public_domain، دو research_only و یک non_commercial.

### پوشش سویه
در registry تعداد 15 سویه selectable وجود دارد؛ فقط 8 سویه نسخه `strain_profile_versions` و پروفایل نیاز متصل دارند. هفت سویه بدون نسخه پروفایل هستند:
- Arbor Acres Broiler 2022
- Arbor Acres Plus S
- Arian (proxy)
- Cobb 700
- Hubbard EDGE
- Ross 708
- Ross Broiler 2022

نسخه‌های موجود برای Arbor Acres Plus، Arian Broiler، Cobb 800، Cobb 500، Hubbard Efficiency Plus، Indian River، Ross 308 و Ross 308 AP هستند؛ تمام نسخه‌های موجود draft هستند. Indian River در registry و در پروفایل‌های نیاز وجود دارد، اما تأیید علمی/عملیاتی ندارد.

### کنترل کیفیت عددی requirement_values
- تعداد کل: 2,075.
- واحد، basis، source_version_id و source_locator برای همه ردیف‌ها پر است.
- lower/upper/target به‌صورت هم‌زمان برای همه رکوردها الزامی نیست؛ نقش `constraint` و `reference_only` باید حفظ شود. تمام 949 ردیف `constraint` مقدار lower دارند؛ 802 مورد upper ندارند و target برای این نقش در schema استفاده نشده است.
- در داده‌های بررسی‌شده bounds وارونه، target خارج از bounds یا مقدار منفی دیده نشد.
- 461 رکورد در حداقل یکی از دو مرز سنی، age_day_min یا age_day_max، مقدار NULL دارند؛ این موارد باید بر اساس scope و منبع تفسیر شوند و به‌صورت خودکار سن فرضی دریافت نکنند.
- این بررسی ساختاری است؛ اعتبار زیستی مقدارها و تطبیق صفحه/جدول منبع هنوز به بازبینی مستقل نیاز دارد.

## 5) وضعیت دکمه‌ها و خروجی

در کد Frontend و آزمون E2E:
- دکمه‌های «تحلیل جیره موجود» و «ساخت جیره جدید» قابل مشاهده‌اند.
- مسیر تحلیل، دکمه «اجرای تحلیل جیره موجود» دارد.
- مسیر ساخت، دکمه «ساخت جیره عملیاتی و مقایسه سناریوها» دارد.
- «پیش‌نمایش پژوهشی غیرقابل استفاده برای تولید» مسیر مجزا دارد.
- آزمون E2E بررسی می‌کند کلیک ساخت Candidate عملیاتی در صورت ناقص‌بودن گیت‌ها پیام مسدودکننده نشان دهد؛ خروجی پژوهشی نباید با Candidate عملیاتی اشتباه شود.
- کد و همین build روی Railway با commit فوق deploy شده‌اند؛ آزمون UI در مرورگر CI است، نه آزمون روی دستگاه واقعی کاربر.

## 6) موانع غیرقابل دور زدن

1. **هیچ Platform Source Reviewer فعالی ثبت نشده است.** مالک Workspace به‌تنهایی مجوز تأیید منبع سراسری ندارد. این allowlist باید برای فرد واجد صلاحیت، پس از احراز هویت و تصمیم مستقل، توسط مسیر مدیریتی مورد اعتماد ثبت شود. نقش reviewer را خودکار به مالک یا عامل نرم‌افزاری اعطا نکنید.
2. همه پروفایل‌های نیاز، نسخه‌های منبع و مشخصات مکمل draft هستند. قبل از تأیید باید NASEM 2026 به‌عنوان مرجع اصلی، جداول رسمی breeder برای سویه‌های مربوط، شماره جدول/صفحه، نسخه، hash استخراج نرمال‌شده، مجوز و scope سویه/جنس/سن/فاز بررسی شوند.
3. محموله واقعی، COA/آنالیز آزمایشگاهی، قیمت معتبر، ارز و تاریخ اعتبار ثبت نشده‌اند؛ بنابراین حل‌گر عملیاتی ورودی کافی ندارد.
4. هیچ سیاست مصرف تأییدشده‌ای وجود ندارد؛ حداقل/حداکثر ورود مواد اولیه نباید با حدس یا درصدهای عمومی ساخته شود.
5. هفت سویه selectable هنوز پروفایل نسخه‌دار ندارند و همه سویه‌های دارای نسخه نیز draft هستند.
6. تنظیم Leaked Password Protection در Supabase Auth باید فعال شود.
7. آزمون واقعی signup/email confirmation/workspace، tenant isolation دو حساب، درخواست عمومی `/ready`، CORS واقعی و iOS/Android هنوز باید انجام شوند.

## 7) ترتیب ادامه کار

1. ابتدا وضعیت branch، CI، Railway و migration drift را دوباره بخوان.
2. تست و تأیید مستقل پروفایل‌های سویه/جنس/سن را با NASEM 2026 و breeder catalogs تکمیل کن؛ هیچ مقدار فاقد منبع را پر نکن.
3. فرآیند رسمی Platform Source Reviewer را با فرد واجد صلاحیت فعال کن؛ خودت نقش یا مجوز ایجاد نکن.
4. سیاست‌های مصرف مواد اولیه را فقط با منبع/نسخه و شواهد دقیق ایجاد و بازبینی کن.
5. ورود محموله، COA، آنالیز، قیمت و ارز واقعی را با audit trail کامل تست کن.
6. بعد از عبور گیت‌ها، تست candidate، validation مستقل، rounded validation، چندسناریویی، robust formulation، mixing sheet و batch projection را با داده واقعی انجام بده.
7. تنها پس از تأیید آزمایشگاهی/کارخانه‌ای و بازبینی دامپزشک تغذیه، وضعیت تولید را بررسی کن.

**وضعیت نهایی:** کد، آزمون‌های CI، migrationها و دو سرویس Railway با موفقیت مستقر شده‌اند؛ دکمه‌های تحلیل و ساخت در کد وجود دارند. اما خروجی عملیاتی جیره به‌درستی به علت فقدان داده‌های واقعی و تأییدهای علمی مسدود است. این پروژه هنوز `production_eligible=false` است.
