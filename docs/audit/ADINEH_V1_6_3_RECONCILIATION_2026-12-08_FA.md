# گزارش تطبیق نسخه ۱.۶.۳ با نرم‌افزار فعلی آدینه
تاریخ ممیزی: ۱۴۰۵/۰۹/۱۷ — 2026-12-08  
مخزن: dradine/adine-poultry-feed-formulation  
شاخه کاری تطبیق: integration/v1.6.3-engine  
شاخه مبنا: feature/v0.10-foundation

## ۱. مرجع و صحت آرشیو
- نام آرشیو: Adineh_Broiler_Ration_Developer_Package_v1_6_3_CompGrowth_PreStarter_Final.zip
- محل مرجع: شاخه main
- Commit بارگذاری: dcf14baa9ee5882b980c0b00e65a38b99d43e534
- SHA-256 آرشیو دریافت‌شده: e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743
- تعداد ورودی‌های ZIP با احتساب پوشه‌ها: ۳۰۱
- تعداد فایل‌های استخراج‌شده: ۲۶۹
- آزمون سلامت ZIP: PASS
- Compileall هسته: PASS
- Core Engine: ۴۳۹ تست PASS
- Iranian Ingredient Bank: ۵ تست PASS

نسخه ZIP واقعاً از GitHub دریافت و استخراج شد؛ صرفاً نام یا توضیحات فایل مبنای ممیزی نبوده است.

## ۲. نتیجه تطبیق معماری فعلی و بسته جدید
نسخه فعلی برنامه در شاخه feature/v0.10-foundation با Backend پایتون، FastAPI، Frontend React/Vite و Supabase توسعه یافته است. نسخه اجرایی برنامه 0.10.2 است.

در Backend فعلی:
- Solver فعال از ماژول‌های موجود در namespace قدیمی adineh استفاده می‌کند.
- بخشی از اتصال پژوهشی v1.1 برای پیش‌نمایش ماتریس محموله وجود دارد.
- مسیرهای تحلیل و فرمولاسیون موجود در /v1/rations/analyze و /v1/rations/formulate به Solver فعلی متصل هستند.
- مسیرهای ثبت محموله، COA، آنالیز، قیمت، سیاست مصرف ماده اولیه، همگام‌سازی و گزارش وجود دارند.

در Frontend فعلی شش بخش اصلی دیده می‌شود: نمای کلی، فرمولاسیون جیره، بانک مواد اولیه، استانداردهای تغذیه‌ای، گزارش‌ها و تنظیمات.

اما موتور v1.6.3 هنوز به API و UI اصلی متصل نیست. به‌خصوص مسیرهای کامل زیر هنوز در Backend فعلی وجود ندارند:
- Manual Workbench با دو عملیات مستقل Analyze Exact Formula و Re-optimize
- PriceBook و سناریوهای قیمت
- Multi-Blend با موجودی مشترک
- Robust Formulation
- Mixing Sheet و تطبیق وزن واقعی
- Finished-feed costing
- Stock projection و برنامه خرید
- Pellet-mill screening
- Empirical bootstrap risk
- گزارش‌های چندگزینه‌ای اقتصادی/متعادل/کیفی
- APIهای رشد بالقوه، رشد تحقق‌یافته و رشد جبرانی متصل به داده‌های گله

بنابراین وجود موتورهای مستقل در ZIP به معنی اتصال آن‌ها به برنامه اصلی نیست.

## ۳. تصمیم معماری برای جلوگیری از دوباره‌کاری
موتور قبلی نباید در این مرحله حذف یا با موتور جدید جایگزین شود.

راهکار تطبیق:
1. کد v1.6.3 در namespace مستقل adineh_v163 نگهداری شود.
2. namespace قدیمی adineh و Solver فعلی تا پایان آزمون parity حفظ شوند.
3. یک Adapter مستقل بین مدل‌های Pydantic/داده‌های Supabase و قراردادهای v1.6.3 نوشته شود.
4. تبدیل واحد، basis، digestibility system و energy system فقط با crosswalk صریح و آزمون golden مجاز باشد.
5. هر مسیر جدید ابتدا در حالت SCENARIO یا read-only آزمایش شود.
6. جایگزینی Solver فقط پس از تطبیق کامل محدودیت‌ها، ratios، هزینه، تشخیص infeasibility، sensitivity و Independent Validator انجام شود.

### محدودیت مهم نسبت‌ها
در formulation.py نسخه ۱.۶.۳، RatioConstraint الزام می‌کند صورت و مخرج نسبت، unit و basis و system_id یکسان داشته باشند. در نتیجه این قرارداد مستقیماً برای نسبت‌های انرژی‌نرمال‌شده مانند g/1000kcal_ME قابل استفاده نیست.

Solver فعلی Backend برای این نوع نسبت، محاسبه وزنی nutrient بر انرژی وزنی را دارد. تا زمان افزودن EnergyNormalizedRatioConstraint به موتور جدید و تهیه golden tests، Solver فعلی نباید حذف شود و هیچ تبدیل ضمنی g/1000kcal به g/kg مجاز نیست.

## ۴. تعارض قطعی Migrationهای بسته با Supabase موجود
هفت Migration داخل core_engine/supabase/migrations متعلق به یک قرارداد دیتابیس مستقل هستند و نباید مستقیماً روی پروژه فعلی اجرا شوند.

نمونه تعارض‌های واقعی:
- Migration 0001 جدول ingredient_catalog را با کلید id و ستون‌های name/variant/ingredient_class تعریف می‌کند؛ جدول زنده فعلی ingredient_catalog از ingredient_id و canonical_name و ingredient_group استفاده می‌کند.
- Migration 0001 جدول source_documents را با کلید id و source_key تعریف می‌کند؛ جدول زنده فعلی source_documents از source_document_id و source_id استفاده می‌کند.
- Migration 0001 جدول nutrient_definitions را با کلید id و nutrient_key تعریف می‌کند؛ جدول زنده فعلی nutrient_definitions از nutrient_id و nutrient_name استفاده می‌کند.
- Migrationهای بعدی به کلیدهای id این جداول ارجاع می‌دهند. چون CREATE TABLE IF NOT EXISTS جدول موجود را با ساختار جدید جایگزین نمی‌کند، اجرای مستقیم می‌تواند در Foreign Key و Indexهای بعدی شکست بخورد.

همچنین سیاست‌های RLS بسته جدید به claim سفارشی tenant_id در JWT تکیه دارند؛ مسیر صدور و اعتبارسنجی این claim با مدل عضویت و مجوزهای پروژه فعلی یکسان فرض نشده است.

تصمیم: هفت Migration بسته فقط به‌عنوان منبع مرجع در آرشیو نگهداری شوند. برای اتصال، باید Adapter یا Migrationهای additive سازگار با schema فعلی طراحی شوند. هیچ‌یک از هفت Migration بسته روی دیتابیس زنده اجرا نشده‌اند.

## ۵. وضعیت Migrationهای خود برنامه فعلی
ممیزی read-only تاریخچه Remote:
- Migrationهای ثبت‌شده در Supabase: ۷۵
- فایل‌های SQL فعلی در شاخه برنامه: ۷۸
- سه Migration محلی که در Remote ثبت نشده‌اند:
  1. 20261206110000_atomic_lot_price_recording.sql
  2. 20261206120000_assay_cohort_supersession.sql
  3. 20261206130000_serialize_assay_cohort_review.sql

دو اختلاف اجرایی مهم نیز با SQL زنده تأیید شد:
- Backend برای ثبت قیمت، RPC با نام adineh_record_lot_price را فراخوانی می‌کند؛ این تابع در دیتابیس زنده وجود ندارد. بنابراین ثبت قیمت از این مسیر تا اجرای Migration مربوطه در محیط مجاز، آماده بهره‌برداری واقعی نیست.
- تابع زنده adineh_review_ingredient_analysis هنوز نسخه قدیمی است و قفل‌گذاری روی ردیف lot و کنترل cohort بر اساس sample_date/lab_name را ندارد. Migration 06130000 این مشکل concurrency را هدف گرفته است.

RLS در آخرین ممیزی ثبت‌شده ۳۶/۳۶ بوده است؛ این موضوع جایگزین آزمون واقعی دو tenant و دو کاربر نیست.

هیچ Migration روی دیتابیس زنده در این ممیزی اجرا نشده است. اجرای سه Migration برنامه فعلی باید ابتدا در Staging مجزا و با تست rollback/permission انجام شود.

## ۶. Lockfile و نصب وابستگی‌ها
فایل core_engine/requirements-lock.txt نسخه‌ها را pin کرده، اما Hashهای SHA-256 لازم برای نصب با --require-hashes را ندارد.

نصب سخت‌گیرانه در Python 3.13.18 روی SciPy 1.17.0 متوقف شد و Hash واقعی wheel را گزارش کرد؛ کنترل Hash نباید با نصب بدون hash دور زده شود.

برای ادغام در Backend، از backend/requirements.lock برنامه که دارای Hash است استفاده می‌شود. Lockfile اصلی بسته در آرشیو مرجع بدون تغییر نگهداری می‌شود تا نقص آن پنهان نشود.

## ۷. آزمون‌های تطبیقی
- run_validation.sh بسته در محیط استخراج‌شده: ۴۳۹ تست Core Engine و ۵ تست Ingredient Bank موفق.
- Backend فعلی به‌تنهایی در محیط محلی: ۳۵۴ تست موفق؛ دو تست parser مربوط به pglast در این محیط اجرا نشدند، چون وابستگی pglast نصب نبود و دسترسی شبکه محلی برای نصب وجود نداشت.
- پس از شبیه‌سازی namespace مستقل برای موتور ۱.۶.۳، مجموع تست‌های Backend و موتور جدید: ۷۹۳ PASS و دو تست parser به علت نبود pglast در محیط محلی deselect شدند.
- در GitHub Actions یک اجرای اولیه ادغام آزمایشی به‌دلیل تکرار نام ماژول test_requirements.py در دو مجموعه تست هنگام collection متوقف شد. راهکار اصلاحی: پیشوند یکتا برای نام تست‌های v1.6.3 و حفظ importهای pathlib. این اصلاح در harness محلی آزموده شد؛ اجرای نهایی GitHub Actions هنوز باید تأیید شود.

این اعداد آزمون نرم‌افزاری هستند و تأیید علمی یا عملیاتی جیره محسوب نمی‌شوند.

## ۸. وضعیت علمی که باید بدون تغییر حفظ شود
- مدل مکانیکی رشد جبرانی نباید در نبود BP_actual، cmax، tau و سقف‌های معتبر، مقدار پیش‌فرض بسازد.
- مدل تجربی Solka فقط در دامنه مطالعه و population تعریف‌شده قابل استفاده است.
- Pre-Starter بدون پروفایل کامل و منبع/نسخه/سیستم انرژی و اسیدآمینه تأییدشده، عملیاتی نمی‌شود.
- داده پژوهشی، synthetic و quarantined وارد Solver عملیاتی نمی‌شوند.
- Starter هندی‌ریور فقط در دامنه سنی مستند و با Override مجاز تمدید می‌شود.
- مقادیر تأییدشده NASEM 2026 در این ممیزی دوباره استخراج یا بازنویسی نشده‌اند.
- تمام خروجی‌ها تا بسته‌شدن گیت‌های علمی، آزمایشگاهی، کارخانه‌ای، امنیتی و فارم، production_eligible=false می‌مانند.

## ۹. نقشه اجرای بعدی
### A. اتصال هسته
- واردکردن source v1.6.3 در namespace مستقل
- افزودن تست import و data-path
- اجرای تمام ۴۳۹ تست در CI برنامه
- Adapter مدل‌های Ingredient/Nutrient/Constraint با کنترل unit/basis/system
- افزودن parity tests برای energy-normalized ratios و ratioهای AA

### B. API و Persistence
- طراحی schema additive برای formulation drafts و immutable input snapshots
- افزودن Analyze Exact Formula و Re-optimize به‌صورت دو API مستقل
- استخراج tenant_id/site_id و نقش از principal احراز هویت‌شده در Backend
- ذخیره نسخه فرمول، تغییرات و audit events به شکل append-only
- عدم پذیرش authorized_expert_override از payload کلاینت

### C. UI فارسی
- Formula Workbench با افزودن/حذف/جایگزینی/قفل/اجبار مواد
- نمایش provenance، واحد، مبنا، سیستم و status داده
- نمایش جداگانه PASS، NON_COMPLIANT، SCENARIO و BLOCKED
- گزارش رشد بالقوه/واقعی/جبرانی و Pre-Starter با دامنه اعتبار و هشدار
- اتصال تدریجی PriceBook، Multi-Blend، Robust، Mixing و Costing

### D. Staging و Release
- تهیه Staging مجزا؛ پروژه زنده فعلی Staging تلقی نشود.
- تطبیق Migrationهای برنامه فعلی و سه Migration pending
- اجرای RLS و آزمون دو tenant/دو user
- E2E از ثبت lot/COA/assay/price تا تحلیل و ذخیره draft
- حفظ NO-GO تولید تا داده واقعی، sign-off متخصص و آزمون فارم/کارخانه

## ۱۰. تصمیم ممیزی
نسخه ۱.۶.۳ از نظر سلامت آرشیو، Compileall و تست‌های مستقل هسته قابل استفاده به‌عنوان مرجع پیاده‌سازی است.

اما:
- هنوز به Backend و Frontend برنامه اصلی متصل نیست.
- هفت Migration بسته با schema زنده فعلی سازگار مستقیم ندارند.
- سه Migration برنامه فعلی در Remote اعمال نشده‌اند.
- ثبت قیمت در مسیر RPC فعلی به Migration pending وابسته است.
- parity نسبت انرژی‌نرمال‌شده باید حفظ و تکمیل شود.
- نصب مستقل lock بسته در حالت hash-verified قابل تأیید نیست.

بنابراین این شاخه صرفاً مسیر تطبیق مهندسی است؛ ادعای تکمیل نرم‌افزار یا مجوز تولید صادر نمی‌کند.
