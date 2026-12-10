# تحویل بانک مواد اولیه به تیم کدنویسی

## هدف ادغام
این ماژول باید به‌عنوان لایه داده‌ای مکمل `core_engine` استفاده شود؛ منطق علمی موتور در UI یا کد frontend دوباره پیاده‌سازی نشود. Core engine v1.1 شامل requirement resolver، growth, ingredient lot matrix, ration analysis, formulation optimizer, independent validator, SafeForm و قواعد release است. این ماژول هویت مواد، variantها، priorها، داده‌های مطالعه‌ای و قالب lot assay را تکمیل می‌کند.

## قرارداد داده
- `ingredient_id`: شناسه canonical ماده؛ ثابت و مستقل از grade.
- `variant_id`: نوع فرآوری/درجه/نمونه مطالعه؛ هر نمونه مطالعه‌ای مستقل، variant جدا.
- `source_id`: شناسه منبع در `source_registry.csv`.
- `observation_id`: رکورد مشاهده؛ مقدار عددی به‌همراه unit, basis, energy_system, digestibility_system, population, method, sample_n, replicate_n و source_locator.
- `lot_id`: محموله فیزیکی تأمین‌کننده؛ باید از نمونه همان lot آمده باشد.
- `solver_eligible`: در تمام داده‌های ادبیات و study benchmark برابر false است.

## نگاشت پیشنهادی
| فایل | جدول Supabase | توضیح |
|---|---|---|
| ingredient_master.csv | ingredient_catalog | canonical ingredient IDs |
| ingredient_variants.csv | ingredient_variants | variant/processing registry |
| source_registry.csv | ingredient_research_sources | provenance و محدودیت منبع |
| nutrient_definition.csv | nutrient_definitions / analyte registry | تعریف analyte |
| nutrient_observations.csv | ingredient_observations | داده مطالعه‌ای و prior |
| quality_control_analytes.csv | ingredient_qc_analyte_definitions | پنل آزمون پیشنهادی |
| ingredient_lot_assay_template.csv | ingredient_lots + ingredient_assays | ورود COA همان lot |
| study_diet_formulations.csv | ingredient_study_diet_formulations | benchmark غیرعملیاتی |
| study_diet_nutrients.csv | ingredient_study_diet_nutrients | benchmark غیرعملیاتی |
| qc_evidence.csv | ingredient_study_qc_evidence | شواهد پژوهشی QC |

## رفتار دو حالت
### OPERATIONAL
- فقط داده‌های assay همان lot و همان variant که وضعیت lot و assay هر دو APPROVED دارند.
- basis، unit، method، lab، sample date، reviewer و energy/digestibility system باید قابل ردیابی باشد.
- اگر analyte ضروری ناقص است یا metadata ناسازگار است، Solver باید block کند؛ از literature mean برای پر کردن ماتریس استفاده نکند.

### SCENARIO
- priorهای Feedipedia/Evonik/NASEM، مطالعات ایرانی و ورودی دستی مجازند.
- در خروجی warning `UNVERIFIED_SCENARIO` و trace کامل منبع الزامی است.
- خروجی سناریو non-production است.

## قواعد غیرقابل تغییر
1. AME ≠ AMEn ≠ TME ≠ TMEn.
2. Total AA ≠ AID ≠ SID؛ adult rooster/excreta digestibility را SID نکنید.
3. ME/AME/AMEn با GE قابل جایگزینی نیست.
4. Total P ≠ phytate P ≠ available P ≠ digestible P.
5. as-fed ↔ DM فقط با DM همان lot.
6. CF ≠ NDF ≠ ADF.
7. داده NIRS تک‌نمونه‌ای مطالعه 2026، میانگین بازار ایران نیست.
8. 30% canola meal در مطالعه Hubbard 2026 یک treatment آزمایشی تحت cold stress است، نه حد مصرف یا توصیه عمومی.
9. جدول انرژی مطالعه 2015 تا رفع ابهام واحد وارد ماتریس نشود.
10. inclusion bounds خالی بمانند تا منبع/تأیید مشخص داشته باشند.

## ترتیب پیاده‌سازی
1. migration افزایشی `0002_iran_ingredient_bank.sql` را در محیط توسعه بررسی و اجرا کنید.
2. master canonical مواد را به `ingredient_catalog` import کنید؛ برای هر id، `name` و `ingredient_class` را map کنید.
3. variants و source registry را وارد کنید.
4. observations را با provenance کامل وارد کنید؛ `solver_eligible=false` را حفظ کنید.
5. قالب assay را به فرم ورود COA متصل کنید.
6. نمایش history و lot approvals را به موتور lot matrix متصل کنید.
7. تست‌های integration را اجرا کنید.
8. تا پایان آزمون آزمایشگاهی/فارم/کارخانه، release تولیدی صادر نشود.

## هشدار NASEM
فهرست Table 20-2 شامل 94 ماده است؛ خود این جدول یک ماتریس کامل ترکیبات عددی نیست و به NANP ارجاع می‌دهد. priorهای عددی موجود از جدول‌های دیگر NASEM در فایل‌های جدا و با نام جدول خود نگهداری شده‌اند.
