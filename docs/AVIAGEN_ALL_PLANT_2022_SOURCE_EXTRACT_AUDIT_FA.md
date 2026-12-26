# ممیزی استخراج مشخصات All-Plant آویژن — Ross و Arbor Acres (2022)

وضعیت: **Reference-only / Draft — غیرفعال برای Solver**  
تاریخ استخراج: 2026-12-18

## 1) اسناد رسمی و دامنه

دو PDF رسمی و مستقل بررسی شده‌اند:

1. **Ross Broiler Nutrition Specifications (All Plant Protein-Based Feeds) 2022**  
   https://ross-na.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf  
   Source ID ثبت‌شده: `ROSS_ALL_PLANT_2022`

2. **Arbor Acres Broiler Nutrition Specifications (All Plant Protein-Based Feeds) 2022**  
   https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf  
   Source ID ثبت‌شده: `ARBOR_ACRES_ALL_PLANT_2022`

صفحات رسمی محصول مربوط به سویه‌های ذکرشده، در صورت لینک‌کردن سند عمومی All-Plant، فقط شاهد اتصال مستند به آن سند هستند؛ این اتصال به معنی وجود جدول عددی اختصاصی برای هر زیرسویه نیست. دامنه جدول، همان As-Hatched و وزن هدف چاپ‌شده در PDF باقی می‌ماند.

## 2) استخراج داده

فایل مرجع خام:
`backend/vendor/adineh_v163/overrides/package/core_engine/data/aviagen_allplant_2022_reference_extract.csv`

SHA-256 فایل CSV مرجع: `cc56099d50a3d8f6f82f2a48d5e8f7115ac48308ea93dd7c5f10e631ad8079ce` · اندازه: `265,894` بایت. این هش مربوط به CSV استخراج‌شده است؛ هش PDFهای رسمی خارجی هنوز جداگانه تأیید نشده است.

**512 ردیف استخراج‌شده؛ همه solver_eligible=false**

| دسته | تعداد ردیف |
|---|---:|
| تعریف فاز سنی | 10 |
| مقادیر مواد مغذی | 390 |
| نسبت‌های متعادل اسیدآمینه | 90 |
| پاورقی و قواعد کاربرد | 22 |
| **جمع** | **512** |

هر دو سند در جداول عددی استخراج‌شده مقادیر یکسانی نشان می‌دهند؛ با این حال هر سند، URL، عنوان، source ID و provenance مستقل خود را حفظ کرده است. هیچ‌یک به دیگری alias نشده است.

## 3) دامنه مشترک جدول 1

- نوع گله: As-Hatched.
- وزن زنده هدف: 1.70–3.50 kg.
- سیستم مواد پروتئینی: All Plant Protein-Based Feeds.
- مراحل:
  - Starter: روز 0–10
  - Grower 1: روز 11–20
  - Grower 2: روز 21–30
  - Finisher 1: روز 31–40
  - Finisher 2: روز 41 تا بازار

سن 41 به بعد در این سند به وزن هدف بازار محدود است؛ از آن نباید برای وزن‌های خارج از 1.70–3.50 kg استفاده شود.

## 4) مبانی علمی که باید حفظ شوند

- **Energy:** مقادیر بر اساس آزمون‌های Metabolizable Energy منتشرشده توسط WPSA هستند. آن‌ها را به AME یا AMEn تغییر نام ندهید.
- **Digestible amino acids:** مقدمه هر دو PDF صریحاً روش Standardized Ileal Digestibility (SID) را ذکر می‌کند.
- **Calcium:** منبع صریحاً Total Calcium می‌گوید.
- **Available phosphorus:** روش classical availability است؛ فسفر معدنی مرجع 100% و منابع گیاهی 33% available تعریف شده‌اند.
- **Crude Protein:** پاورقی می‌گوید CP سطوح قابل‌دستیابی در جیره‌های corn/wheat/soy است و «requirement per se» نیست؛ نباید به‌صورت حداقل سخت مستقل وارد LP شود.
- **Trace minerals and vitamins:** جدول آن‌ها را با عنوان Added per kg بیان می‌کند؛ این ردیف‌ها نباید به‌اشتباه به‌عنوان total dietary concentration تلقی شوند.
- **Choline and Linoleic Acid:** در بخش Minimum Specification قرار گرفته‌اند.
- **Balanced AA ratios:** Appendix 1 نسبت هر AA به lysine=100 را نشان می‌دهد؛ این نسبت‌ها غلظت درصدی نیستند.

## 5) مقادیر کلیدی جدول 1

| ماده مغذی | Starter | Grower 1 | Grower 2 | Finisher 1 | Finisher 2 |
|---|---:|---:|---:|---:|---:|
| ME (kcal/kg) | 2975 | 3050 | 3075 | 3100 | 3125 |
| Digestible Lysine % | 1.26 | 1.14 | 1.06 | 1.02 | 0.98 |
| Digestible Met+Cys % | 0.96 | 0.89 | 0.84 | 0.82 | 0.78 |
| Digestible Methionine % | 0.53 | 0.49 | 0.47 | 0.45 | 0.43 |
| Crude Protein % (advisory) | 22.0 | 20.5 | 19.0 | 18.0 | 17.5 |
| Total Calcium % | 0.95 | 0.75 | 0.70 | 0.65 | 0.60 |
| Available Phosphorus % | 0.50 | 0.42 | 0.39 | 0.36 | 0.34 |
| Choline mg/kg (minimum) | 1700 | 1600 | 1500 | 1450 | 1450 |
| Linoleic Acid % (minimum) | 1.25 | 1.20 | 1.00 | 1.00 | 1.00 |

فایل CSV تمام مقادیر جدول را شامل می‌شود: 9 اسیدآمینه، انرژی با سه واحد چاپی، مواد معدنی، عناصر کم‌مقدار افزوده، ویتامین‌های افزوده، کولین، لینولئیک اسید، نسبت‌های Appendix و پاورقی‌ها.

## 6) پاورقی‌های حساس برای موتور

1. CP قید مستقل نیاز نیست.
2. برای رسیدن به سطوح اسیدآمینه، ممکن است feed-grade amino acids یا جیره پیچیده‌تر لازم باشد.
3. در صورت تغییر حلالیت limestone، مواد اولیه، phosphate یا استفاده از enzyme، ماتریس دقیق Ca و avP لازم است.
4. تغذیه withdrawal باید مقررات محلی دوره منع مصرف دارو را رعایت کند؛ منبع می‌گوید می‌تواند با استاندارد آخرین خوراک فرموله شود.
5. جداول as-hatched هستند؛ استفاده از sex-separate growing می‌تواند نیازمند adjustment باشد، اما جدول جداگانه male/female در این PDF ارائه نشده است.
6. منبع به‌عنوان guide استفاده شود و شرایط محلی، قوانین و بازار لحاظ شوند.

## 7) محدودیت اتصال

- هر 512 ردیف `solver_eligible=false` دارند.
- هیچ ردیفی به breeder requirements عملیاتی یا LP متصل نشده است.
- دو source ID در فایل source_register بسته اصلی و Override ثبت شده‌اند؛ source_document مستقل در Supabase هنوز ایجاد/تأیید نشده است. ثبت DB باید جداگانه و با حفظ standard/all-plant distinction انجام شود.
- PDFهای خارجی در مرورگر اسناد رسمی بازبینی شده‌اند، اما دانلود باینری مستقل در محیط کاری و محاسبه SHA-256 فایل PDF هنوز انجام نشده است. هش CSV استخراجی، جایگزین هش PDF منبع نیست.
- قبل از فعال‌سازی، فایل باینری، hash، صفحات/پاورقی‌ها، applicability و review مستقل باید تأیید شوند.

**نتیجه:** دو سند رسمی All-Plant برای Ross و Arbor Acres اکنون به‌صورت مستقل و کامل در سطح reference extract ثبت شده‌اند. آن‌ها نه جایگزین مشخصات standard هستند و نه مجوز خودکار تولید جیره.


## 8) اصلاحات ممیزی تکمیلی — 2026-12-18

**وضعیت نهایی ثبت:** PR شماره 17 در شاخه `integration/v1.6.3-engine` ادغام شد (merge commit: `f8587ef0616b18a4a9bac23278fc0ed5ff1aa50d`). CI مربوط به بسته مرجع، آزمون‌های Backend (1035 passed)، Frontend/PWA و گردش‌کار vendor موفق شدند. اجرای vendor از روی بسته مرجع و overlay نیز source register و CSV را در بسته نهایی حفظ کرد.

- URL هر دو سند در داده استخراجی به میزبان منطقه‌ای رسمیِ قابل‌بازشدن تغییر یافت: Ross به `ross-na.aviagen.com` و Arbor Acres به `aa-intl.aviagen.com`. شناسه سند، نسخه 2022 و محتوای عددی تغییر نکرده است.
- دو رکورد `ROSS_ALL_PLANT_2022` و `ARBOR_ACRES_ALL_PLANT_2022` به `source_register.csv` بسته اصلی و Override اضافه شدند؛ قبلاً فایل extract شناسه‌ها را داشت، اما رجیستری منبع بسته این دو رکورد را نداشت.
- آزمون جدید وجود هر دو رکورد و URL دقیق را در هر دو source register کنترل می‌کند.
- SHA-256 و اندازه CSV و هر دو زنجیره Manifest بسته اصلی و Override به‌روزرسانی شدند.
- تطبیق متنی PDFهای رسمی تأیید می‌کند که جداول عددی Table 1 در دو سند برای همین دامنه یکسان‌اند؛ Appendices نیز نسبت‌های AA متناظر را نشان می‌دهند. این تطبیق، دو سند را به یک منبع واحد تبدیل نمی‌کند.
- فایل‌های PDF باینری هنوز در runner دریافت و هش نشده‌اند؛ بنابراین گیت PDF-hash و بازبینی مستقل انسانی همچنان باز است.
