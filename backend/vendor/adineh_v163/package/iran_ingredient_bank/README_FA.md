# بانک مواد اولیه خوراک جوجه گوشتی آدینه — v1.0

## هدف
این ماژول داده‌ای مکمل موتور اصلی آدینه v1.1 است. داده‌ها را با شناسه ماده، variant، منبع، مبنای رطوبتی، روش، جمعیت آزمون و سیستم انرژی/قابلیت هضم نگه می‌دارد. این ماژول به‌تنهایی یک ماتریس آزمایشگاهی کامل از تمام محموله‌های بازار ایران نیست.

## دامنه بسته
- 41 ماده در کاتالوگ canonical
- 41 variant با تفکیک نمونه‌های مستقل مطالعات 2008، 2010، 2015، 2018 و 2026
- 449 مشاهده long-form از مطالعات داخلی و پایگاه‌های جهانی
- 35 منبع ثبت‌شده
- 94 ردیف فهرست مواد NASEM Table 20-2
- 55 آزمون/آنالیت QC پیشنهادی
- 180 ردیف فرمول‌های آزمایشی Hubbard (4 تیمار × 3 فاز)
- 240 ردیف ترکیب محاسبه‌شده/اندازه‌گیری‌شده جیره‌های آزمایشی
- 19 مشخصه اجزای پرمیکس مطالعه محلی
- 12 ردیف شواهد QC آفلاتوکسین
- 84 مقدار انرژی مطالعه 2015 در قرنطینه واحد

## فایل‌های کلیدی
- `Adineh_Iranian_Feed_Ingredient_Bank_v1_0.xlsx`: دفترکار جامع چندشیتی، مناسب مرور و ممیزی
- `Adineh_Iranian_Feed_Ingredient_Bank_Research_Report_FA.docx`: گزارش علمی فارسی
- `docs/SCIENTIFIC_RESEARCH_REPORT_FA.md`: نسخه Markdown گزارش
- `data/catalogs/ingredient_master.csv`: شناسه و هویت مواد
- `data/catalogs/ingredient_variants.csv`: گونه، درجه، فرآوری و نمونه مطالعه
- `data/catalogs/source_registry.csv`: شناسنامه منابع و محدودیت‌ها
- `data/iran_studies/nutrient_observations.csv`: مشاهده‌های عددی long-form با provenance
- `data/catalogs/quality_control_analytes.csv`: آزمون‌های QC بدون حد عددی ساختگی
- `data/templates/ingredient_lot_assay_template.csv`: قالب ورود COA/آزمایش lot
- `data/templates/formulation_constraint_template.csv`: حدود فرمولاسیون؛ عمداً خالی
- `data/iran_studies/study_diet_formulations.csv`: فرمول‌های آزمایشی Hubbard؛ فقط benchmark
- `data/iran_studies/study_diet_nutrients.csv`: آنالیز جیره‌های آزمایشی؛ فقط benchmark
- `data/iran_studies/study_energy_values_unresolved.csv`: داده انرژی با واحد مبهم؛ قرنطینه
- `data/source_priors/`: priorهای جهانی Feedipedia، Evonik و NASEM
- `source_context/Arian_Broiler_Rearing_Guide_1399_user_supplied.pdf`: PDF اصلی راهنمای آرین ۱۳۹۹

## قاعده حیاتی موتور
**همه داده‌های ادبیات، priorهای جهانی، NIRS تک‌نمونه‌ای و جیره‌های آزمایشی `solver_eligible=false` هستند.** این‌ها برای مرور، کنترل معقول‌بودن و حالت SCENARIO هستند. حالت OPERATIONAL فقط باید از آنالیز تأییدشده همان lot/variant استفاده کند.

## قواعد علمی لازم‌الاجرا
1. AME، AMEn، TME و TMEn سیستم‌های متفاوت‌اند؛ خودکار تبدیل یا ادغام نشوند.
2. Total AA، AID، SID، digestibility مدفوعی و قابلیت هضم خروس بالغ مجزا بمانند.
3. Total P، phytate P، available P و digestible P قابل جایگزینی نیستند.
4. as-fed و DM فقط با DM همان lot تبدیل شوند.
5. CF، NDF و ADF جدا نگهداری شوند.
6. نمونه‌های مطالعه‌ای مستقل، variant جدا دارند؛ میانگین‌گیری بدون تطبیق نمونه/روش/جمعیت ممنوع.
7. انرژی جدول‌های 9 و 10 مطالعه 2015 به علت تعارض واحد چاپ‌شده و متن روش در قرنطینه است.
8. حدود inclusion خالی هستند؛ هیچ سقف یا کف عمومی بدون منبع/دامنه سویه و سن ساخته نشده است.
9. قیمت از ترکیب غذایی جدا و تاریخ‌دار نگهداری شود.
10. آزمون‌های قانونی/حدود آلاینده‌ها تا بازیابی متن رسمی جاری ایران به‌عنوان rule فعال وارد نشوند.

## ترتیب ورود داده به Supabase
1. `ingredient_master.csv` به `ingredient_catalog` (شناسه canonical)
2. `ingredient_variants.csv` به `ingredient_variants`
3. `source_registry.csv` به `ingredient_research_sources`
4. `nutrient_definition.csv` به `nutrient_definitions` یا جدول اختصاصی analyte
5. `nutrient_observations.csv` به `ingredient_observations`
6. QC definitions و قالب lot assay
7. داده‌های study diets و QC به جداول benchmark
8. lot/COA واقعی پس از دریافت و review

## اجرای کنترل کیفیت بسته
از ریشه `iran_ingredient_bank`:
```bash
python src/validate_bank.py
python -m pytest -q tests
```

## وضعیت تحویل
این ماژول برای اتصال نرم‌افزاری و توسعه UI/API آماده است. آزمایش lot واقعی، آزمون کارخانه/میکسر، آزمون فارم و تأیید متخصص تغذیه در گیت نهایی باقی می‌ماند و نباید با تست نرم‌افزاری اشتباه شود.
