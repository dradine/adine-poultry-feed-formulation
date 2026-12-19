# ممیزی تکمیلی ریزمغذی‌های افزوده Cobb500 و محدودیت منبع Hubbard
تاریخ: ۲۰۲۶-۱۲-۱۹

## منابع رسمی
1. Cobb-Vantress, *Cobb500 Broiler Performance & Nutrition Supplement (2022)*، PDF صفحه 11، جدول “Supplementary Vitamins and Trace Elements (Per Tonne)”.
   URL: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf
2. Hubbard, *Efficiency Plus Broiler Guide and Nutrient Specifications* (2022-03-25)، بخش 5.2، PDF صفحه 8.
   URL: https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf

## کشف در داده مخزن
در `data/requirements/breeder_profiles_v1.json`:
- ۲ پروفایل Cobb500 (medium/large و small) وجود دارد، اما هیچ رکوردی از strain `COBB500` در آرایه `supplements` ثبت نشده است.
- ۴۳۲ ردیف supplements فعلی متعلق به Ross 308 AP و Arbor Acres Plus است.
- بنابراین جدول افزوده ویتامین/trace elements در PDF رسمی Cobb 2022 استخراج نشده است؛ نباید با این تصور که از قبل وارد شده، گیت coverage را باز کرد.
- Hubbard در بخش 5.2 می‌گوید توصیه‌های ویتامین و مواد معدنی تابع محدودیت‌های قانونی است و آخرین توصیه‌ها «در صورت درخواست» ارائه می‌شود. در نتیجه از این سند، اعداد رسمی افزوده ویتامین/مینرال برای Hubbard قابل استخراج نیست.

## جدول Cobb: مقدار گزارش‌شده در منبع و تبدیل واحد
تبدیل‌ها صرفاً تبدیل ابعادی از مقدار «به ازای هر تن خوراک» به «به ازای هر کیلوگرم خوراک» هستند؛ این جدول به معنی تأیید قانونی یا محصولی نیست.

| ریزمغذی | واحد چاپ‌شده | Starter | Grower | Finisher 1 & 2 | واحد نرمال‌شده |
|---|---|---:|---:|---:|---|
| Vitamin A | MIU/t | 10–13 | 10 | 10 | IU/kg: 10,000–13,000 / 10,000 / 10,000 |
| Vitamin D3 | MIU/t | 5 | 5 | 5 | IU/kg: 5,000 |
| Vitamin E | KIU/t | 80 | 50 | 50 | IU/kg: 80 / 50 / 50 |
| Vitamin K | g/t | 3 | 3 | 3 | mg/kg: 3 |
| Vitamin B1 | g/t | 3 | 2 | 2 | mg/kg: 3 / 2 / 2 |
| Vitamin B2 | g/t | 9 | 8 | 6 | mg/kg: 9 / 8 / 6 |
| Vitamin B6 | g/t | 4 | 3 | 3 | mg/kg: 4 / 3 / 3 |
| Vitamin B12 | mg/t | 20 | 15 | 15 | mg/kg: 0.020 / 0.015 / 0.015 |
| Biotin — maize diets | mg/t | 150 | 120 | 120 | mg/kg: 0.150 / 0.120 / 0.120 |
| Biotin — wheat diets | mg/t | 200 | 180 | 180 | mg/kg: 0.200 / 0.180 / 0.180 |
| Choline | g/t | 500 | 400 | 350 | mg/kg: 500 / 400 / 350 |
| Folic acid | g/t | 2 | 2 | 1.5 | mg/kg: 2 / 2 / 1.5 |
| Nicotinic acid | g/t | 60 | 50 | 50 | mg/kg: 60 / 50 / 50 |
| Pantothenic acid | g/t | 15 | 12 | 10 | mg/kg: 15 / 12 / 10 |
| Manganese | g/t | 100 | 100 | 100 | mg/kg: 100 |
| Zinc | g/t | 100 | 100 | 100 | mg/kg: 100 |
| Iron | g/t | 40 | 40 | 40 | mg/kg: 40 |
| Copper | g/t | 15 | 15 | 15 | mg/kg: 15 |
| Iodine | g/t | 1 | 1 | 1 | mg/kg: 1 |
| Selenium | g/t | 0.35 | 0.35 | 0.35 | mg/kg: 0.35 |

## ملاحظات علمی/فنی ضروری
- جدول Cobb مقادیر «افزوده‌شده» را گزارش می‌کند؛ این‌ها مقدار کل ویتامین/عنصر در خوراک نیستند.
- خود Cobb می‌گوید سطح ویتامین/trace element با منبع و تأمین‌کننده تغییر می‌کند، نمونه اعداد بر مبنای منابع معدنی غیرآلی و یک منبع Vitamin D3 است و باید حدود قانونی محلی بررسی شود.
- Vitamin A در Starter یک بازه است. جدول فعلی `added_supplement_specs` در seed function فقط `value` عددی واحد دارد؛ نباید midpoint انتخاب یا range به یک عدد تبدیل شود.
- Biotin برای جیره ذرت و گندم دو مقدار جدا دارد؛ باید scope غله در داده حفظ شود.
- منبع یک ستون Grower و یک ستون ترکیبی Finisher 1 & 2 دارد. نگاشت آن به زیر‌فازهای Cobb medium/large و small باید با منطق جدول خوراک‌دهی و review متخصص تأیید شود؛ نباید مقدار جدید یا تفاوت فازی ساخته شود.
- این مقادیر به‌تنهایی تضمین آنالیز پرمیکس یا ماده اولیه نیستند. label/COA محصول، فرم شیمیایی، منبع معدنی، vitamin D3 source، خلوص و قوانین ایران باید جداگانه بررسی شوند.
- NASEM Table 14-5 در موتور داده‌های خودش را با طبقه‌بندی تجربی، guidance و NRC1994-shaded نگه می‌دارد؛ نباید آن را به‌عنوان توصیه افزوده اختصاصی Hubbard یا Cobb جایگزین کرد.
- Seed function فعلی hash را در سطح source_id جمع می‌کند و version label حداقل را انتخاب می‌کند؛ افزودن یک نسخه جدید برای همان source_id بدون اصلاح seed/version logic می‌تواند به immutable hash mismatch منجر شود. نسخه قبلی نباید overwrite شود.

## وضعیت و پیگیری
Issue #24 ایجاد شد: `[Scientific data gap] Import Cobb500 2022 added vitamins and trace minerals safely`.
تا انجام range-aware schema، version-aware immutable seed، نگاشت فاز، تطبیق قانونی/COA و review متخصص:
- هیچ supplement row جدیدی وارد production seed یا Supabase نشده است.
- همه پروفایل‌های Cobb و Hubbard همچنان `partial` می‌مانند.
- هیچ مجوز عملیاتی برای فرمولاسیون صادر نمی‌شود.


## شکاف اتصال به موتور
بازبینی کد runtime نشان داد:
- `fetch_requirement_profiles()` در `backend/src/adineh/database.py` فقط `requirement_values` را می‌خواند و `added_supplement_specs` را select نمی‌کند.
- `backend/src/adineh/engine_guard.py` هیچ مسیر resolution یا guard برای added-supplement specs ندارد.

پس حتی seed کردن جدول supplements به‌تنهایی بر candidate formulation اثر نمی‌گذارد. برای استفاده واقعی، لازم است قرارداد API مستقل برای added amounts، تطبیق label/COA محصول یا پرمیکس، واحد و دوز، legal limits، قیمت و validator مستقل طراحی شود. تا آن زمان این داده‌ها صرفاً provenance/reference هستند و نباید در candidate یا توصیه تغذیه‌ای اعمال شوند.
