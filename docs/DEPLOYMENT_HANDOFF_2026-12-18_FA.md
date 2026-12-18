# تحویل وضعیت پروژه Adineh — ۲۰۲۶-۱۲-۱۸

این سند مرجع جاری است و بر سند تاریخی `DEPLOYMENT_HANDOFF_2026-12-17_FA.md` تقدم دارد. قبل از ادامه، HEAD، CI، وضعیت Railway و تاریخچه Migration زنده را دوباره بررسی کنید.

## تکمیل ثبت منابع Aviagen All-Plant — 2026-12-18

- PR #17 ادغام شد: https://github.com/dradine/adine-poultry-feed-formulation/pull/17؛ merge commit `f8587ef0616b18a4a9bac23278fc0ed5ff1aa50d`.
- دو منبع رسمی مستقل با شناسه‌های `ROSS_ALL_PLANT_2022` و `ARBOR_ACRES_ALL_PLANT_2022` در source_register بسته اصلی و Override ثبت شده‌اند. URLهای پین‌شده: Ross `https://ross-na.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf`؛ Arbor Acres `https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf`.
- CSV استخراجی 512 ردیف دارد؛ SHA-256 `cc56099d50a3d8f6f82f2a48d5e8f7115ac48308ea93dd7c5f10e631ad8079ce` و اندازه 265,894 بایت. هر دو زنجیره Manifest بسته اصلی و Override همگام شده‌اند.
- CI PR: Backend **1035 passed**، Frontend/PWA و archive integrity موفق. Vendor workflow پس از merge (`50369471069`) موفق شد؛ source register و CSV در بسته تولیدشده باقی ماندند و validation، SQL static checks، suite موتور و build تصویر API موفق شدند.
- هر 512 ردیف `solver_eligible=false` باقی مانده‌اند؛ منبع‌ها در Supabase ثبت/تأیید نشده‌اند، Solver/Resolver تغییر نکرده و هیچ deploy عملیاتی جدیدی انجام نشده است.
- هش باینری PDFهای رسمی و بازبینی مستقل انسانی هنوز gate باز هستند؛ هش CSV، هش PDF محسوب نمی‌شود.

## رجیستری یکپارچه منابع سویه‌های گوشتی — 2026-12-18

- نقطه شروع واحد برای اسناد شرکت‌ها: [BROILER_BREEDER_SOURCE_REGISTRY_2026-12-18_FA.md](BROILER_BREEDER_SOURCE_REGISTRY_2026-12-18_FA.md).
- نتیجه تطبیق read-only با Supabase و ایرادهای provenance: [BREEDER_SOURCE_AUDIT_2026-12-18_FA.md](BREEDER_SOURCE_AUDIT_2026-12-18_FA.md).
- Supabase دارای 15 strain canonical است؛ handoffهای قدیمی که 8 پروفایل را گزارش می‌کنند snapshot تاریخی‌اند و باید با شناسه‌های زنده تطبیق داده شوند.
- مورد پرریسک: `COBB500_NUTRITION_2024` به URL میزبان ثالث و سال 2024 ثبت شده، اما PDF قابل مشاهده متن `Revised April 2012` دارد؛ تا تطبیق با فایل رسمی Cobb، برای Solver استفاده نشود. رکورد حذف نشود.
- `COBB800_2026` منبع اختصاصی رسمی 5-2026 دارد. مکمل‌های Aviagen 2025 برای Ross/Indian River/Arbor Acres، سند مکمل هستند و با Nutrition Specifications عددی 2022 یکی نیستند.
- هیچ source/profile از draft به approved ارتقا نیابد و هیچ منبع قدیمی حذف نشود؛ اصلاح فقط با source version جدید و audit trail انجام شود.

## 1) وضعیت واقعی کد و آزمون‌ها

- Repository: `dradine/adine-poultry-feed-formulation`
- Branch فعال استقرار: `integration/v1.6.3-engine`
- Runtime source commit آزموده‌شده و مستقر Frontend: `fb0df42da9690645575ddc983daeee308d468929`؛ commitهای قبلی `6308fa5...` و `e8a1279...` اصلاح UI و آزمون‌های انتهایی را اضافه کردند.
- Root CI run `50302509830`: SUCCESS.
  - Backend: **1009 passed**.
  - Frontend/Vitest: **64 passed در 8 فایل**.
  - Playwright: **4 passed**؛ شامل نمایش و دسترسی به مسیرهای تحلیل/ساخت جیره در دسکتاپ و موبایل، تفکیک Candidate عملیاتی و پیش‌نمایش پژوهشی، و آزمون HiGHS worker و PWA آفلاین.
  - PWA precache: هشت فایل موجود و تأییدشده.
  - HiGHS WASM smoke: حل نمونه با `x=2, y=2, objective=10`.
  - Archive/scientific asset integrity: موفق؛ PDF اصلی NASEM 2026 با 701 صفحه و بسته‌های continuity بررسی شدند.
- Vendor workflow run `50302509828`: SUCCESS.
- Stage 8 database workflow run `50191751657`: SUCCESS؛ اجرای migrationها روی Supabase محلی پاک، pgTAP، race test مستقل و backup/restore round-trip موفق.
- این نتایج، آزمون نرم‌افزار/زیرساخت‌اند؛ جایگزین آزمون میدانی، کارخانه‌ای، آزمایشگاه یا تأیید تغذیه‌ای نیستند. پس از یک اجرای موازی flaky در CI، Playwright به یک worker سریالی تغییر کرد؛ اجرای نهایی روی HEAD فوق هر سه E2E را پاس کرد و در صورت شکست، diagnostics به‌صورت artifact ذخیره می‌شود.

## 2) استقرار Railway

پروژه Railway: `Adineh Broiler Feed Formulation`، محیط `production`.

| سرویس | دامنه | آخرین deployment | وضعیت |
|---|---|---|---|
| Frontend | https://adineh-frontend-production.up.railway.app | `8f54ce86-d611-4421-95a4-25cf718d6b3d` | SUCCESS / Online |
| API | https://adineh-api-production.up.railway.app | `3d1f3709-df39-4fbc-af60-b273a0ab63b1` | SUCCESS / Online |

- هر سرویس یک replica فعال در منطقه `ams` دارد.
- Frontend deployment از commit `fb0df42da9690645575ddc983daeee308d468929` ساخته شده است؛ API deployment از commit `f117c7fef180576f389daa284b5e1adeec9e1b1c` ساخته شده و به‌صورت Online است. API پس از تغییرات اخیر UI نیازی به redeploy نداشت.
- Railway environment status در آخرین بررسی: دو سرویس Online، صفر replica crashed، صفر warning/critical فعال و صفر deployment failure اخیر.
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
| ingredient_lots | 1؛ محموله ذرت ثبت‌شده ولی unverified |
| ingredient_analyses | 0 |
| ingredient_lot_prices | 1؛ قیمت کاربرثبت‌شده با اعتبار فعلی |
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

محموله زنده `MAIZE_GRAIN` با کد `1`: وضعیت `unverified`، بدون COA، `coa_review_status=not_submitted` و بدون تأیید مسئول؛ یک قیمت `user_entered` برابر 650,000 IRR/kg ثبت شده و فعلاً معتبر است. این قیمت به‌تنهایی مجوز ورود محموله به حل‌گر نیست. هیچ آنالیز تأییدشده‌ای وجود ندارد.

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

در اصلاح UI commit `fb0df42da9690645575ddc983daeee308d468929`:
- دکمه‌های انتخاب حالت «تحلیل جیره موجود» و «ساخت جیره جدید» در ابتدای صفحه حفظ شده‌اند.
- دکمه اجرای تحلیل و دکمه تولید چندسناریویی در بخش بالای فرم باقی مانده‌اند.
- یک نوار اجرای نهایی در **انتهای فرم** اضافه شده است تا کاربر پس از تکمیل اطلاعات مجبور نباشد به ابتدای صفحه برگردد.
- در حالت ساخت، دکمه **«تولید خروجی جیره»** و دکمه مجزای **«پیش‌نمایش پژوهشی (غیرعملیاتی)»** نمایش داده می‌شوند.
- در حالت تحلیل، دکمه **«تحلیل و دریافت گزارش جیره»** نمایش داده می‌شود.
- پیام وضعیت/علت توقف در کنار دکمه انتهایی نمایش داده می‌شود.
- طراحی نوار اجرا برای موبایل به حالت تمام‌عرض و چندردیفه تنظیم شده است.
- آزمون E2E جدید وجود دکمه‌های انتهایی را بررسی می‌کند؛ CI نهایی روی commit فوق: Vitest **64/64** و Playwright **4/4** موفق.
- Railway browser verifier روی deployment `8f54ce86-d611-4421-95a4-25cf718d6b3d`، نمایش دکمه خروجی نهایی و دکمه تحلیل را **VERIFIED** کرد. verifier قدیمی‌تر نیز مسیر اولیه دکمه‌های ساخت/تحلیل را در deployment قبلی بررسی کرده بود.
- Railway API `/ready` با پاسخ HTTP 200 و `supabase=ok` از طریق verifier تأیید شد.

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


## 8) ادامه ممیزی منابع و اصلاح provenance — 2026-12-18
- PR #18 با commit ادغام `665b4e97e7f6f78248bfff34ef74453e715dc3aa` ادغام شد. دو alias `AVIAGEN_ROSS_2022` و `AVIAGEN_ARBOR_ACRES_2022` در source_register هر دو مسیر package و override ثبت شدند؛ این شناسه‌ها به منابع canonical دارای پسوند `_NUMERIC` اشاره می‌کنند و 888 ردیف داده موجود بازنویسی نشدند.
- آزمون regression `test_breeder_source_id_registry.py` اضافه شد و source_idهای فایل پایه و دو خروجی generated را با source_register کنترل می‌کند. PR CI روی head `7a94120fa6e08bebccfedfc903358882e80e7ebe` موفق شد؛ Backend tests، Frontend/PWA، archive integrity، OpenAPI، production API image و smoke test موفق بودند.
- Vendor workflow روی commit `665b4e97e7f6f78248bfff34ef74453e715dc3aa` موفق شد؛ core-engine suite، ingredient bank validation، manifest و build production API image همگی موفق بودند و package نهایی در commit `b608171c4c5eb59477524ad7e63a35ec225c9886` ثبت شد. پس از vendor، هر دو source_register در package و override همچنان hash یکسان دارند و هر دو alias موجودند.
- در Hubbard Efficiency Plus دو PDF رسمی با revision چاپی متفاوت تأیید شد: مارس `V/P-2022-03` و مه `V/P-2022-05`. مقادیر قابل مشاهده جدول اصلی تغذیه‌ای صفحه 8 در متن استخراج‌شده یکسان‌اند، اما hash باینری و تطبیق تمام صفحات انجام نشده است. source_register محلی به نسخه مه اشاره دارد؛ locator snapshot دیتابیس به نسخه مارس اشاره کرده بود. این ناسازگاری metadata باز است و هیچ اصلاح زنده دیتابیس انجام نشده است.
- CI push روی commit `665b4e97...` ابتدا به‌دلیل خطای موقت GitHub HTTP/2/transport در fetch/clone شکست خورد؛ پس از retry، Backend CI موفق شد و Stage 8 نیز با موفقیت migrations/seeds روی دیتابیس محلی تمیز، pgTAP، race harness و backup/restore round-trip را گذراند. این آزمون‌ها local هستند و هیچ داده زنده Supabase را تغییر ندادند.
- snapshot دیتابیس 15 canonical strain ID دارد، درحالی‌که strain_product_registry موتور 17 product row دارد؛ این دو فهرست نباید یکی فرض شوند. COBB_MVx500 research-only، HUBBARD_REDBRO و HUBBARD_MINI blocked هستند؛ COBB_500/COBB_700 با COBB500/COBB700 در DB اختلاف شناسه دارند و ARIAN proxy نیز product row مستقل ندارد. crosswalk و تست resolver هنوز باز است.
- هیچ nutrient value، strain profile approval، Solver eligibility، source_document دیتابیس، Supabase live data یا deployment عملیاتی تغییر نکرده است. تمام پروفایل‌ها همچنان draft/blocked بر اساس گیت‌های قبلی هستند.

## 9) Hubbard EDGE — قفل منطقه‌ای و تفکیک Broiler/Parent Stock
- صفحه رسمی Hubbard EDGE عرضه را به USA و Canada محدود می‌کند و Broiler Performance Objectives را ارائه می‌دهد. کتابخانه رسمی، PS Nutrition Recommendations برای EDGE Females/M77/M99 را جداگانه فهرست می‌کند؛ این سند Parent Stock است، نه جیره جوجه گوشتی. در فهرست رسمی بررسی‌شده، Broiler Nutrition Guide/Specifications اختصاصی EDGE پیدا نشد.
- منبع مرجع `HUBBARD_EDGE_PRODUCT_PAGE_2026` فقط reference-only است و هیچ nutrient value از آن استخراج نشده است. در `strain_product_registry.csv` وضعیت EDGE همچنان `BLOCKED` و `proxy_allowed=false` است؛ `source_scope` اکنون USA/Canada-only و نبود سند تغذیه‌ای broiler را مشخص می‌کند.
- این PR فقط metadata و آزمون regression را تغییر می‌دهد. region-aware UI gating در این مرحله پیاده‌سازی نشده و نباید ادعا شود که UI/DB آن را enforce می‌کند. تا دریافت سند اختصاصی و اجرای gate، EDGE نباید به‌عنوان گزینه عملیاتی بازار ایران عرضه شود و هیچ مقدار Efficiency Plus به آن منتقل نمی‌شود.
- هیچ نیاز تغذیه‌ای، پروفایل approved، Solver eligibility، live Supabase data یا deployment تغییر نکرده است.
