# ممیزی استخراج مرجع تغذیه‌ای Cobb800 — نسخه 2026

تاریخ ممیزی: 2026-12-18  
وضعیت: **Reference-only / Draft — غیرفعال برای Solver**  
سند رسمی: [Cobb800 Broiler Nutrition and Management Supplement 2026](https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf)

## 1) نتیجه مهم

در سند رسمی Cobb800 نسخه 2026، برخلاف وضعیت قبلی فایل registry، جدول عددی تغذیه‌ای اختصاصی وجود دارد؛ بنابراین برچسب قبلی «Performance only; exact nutrition profile not yet integrated» دیگر توصیف کاملی از منبع نیست. جداول 20 و 21 از PDF به‌صورت خام و با provenance در فایل زیر استخراج شده‌اند:

`backend/vendor/adineh_v163/overrides/package/core_engine/data/cobb800_2026_reference_extract.csv`

این فایل منبع‌خوانی خام است و به resolver عملیاتی یا LP متصل نشده است. تمام 140 ردیف آن `solver_eligible=false` دارند.

## 2) مشخصات جدول اصلی — صفحه چاپی 20

| مرحله | سن تغذیه درج‌شده | بازه روزی که بدون تفسیر قابل استخراج است | AMEn kcal/kg | Digestible Lys % | Ca % | Available P % |
|---|---:|---:|---:|---:|---:|---:|
| Starter | 0–14 | 0 تا 14 | 3010 | 1.32 | 0.96 | 0.58 |
| Grower | 15–29 | 15 تا 29 | 3054 | 1.22 | 0.80 | 0.40 |
| Grower 2 | 30–39 | 30 تا 39 | 3098 | 1.11 | 0.74 | 0.37 |
| Finisher 1 | 40–49 | 40 تا 49 | 3119 | 0.98 | 0.68 | 0.34 |
| Finisher 2 | >50 | 51 به بعد | 3130 | 0.84 | 0.64 | 0.32 |

**روز 50 پوشش ندارد.** منبع برای Finisher 2 صریحاً `>50` نوشته است. در این extraction آن را از روز 51 تفسیر کرده‌ایم؛ هیچ مقداری برای روز 50 ساخته یا از روزهای مجاور کپی نشده است. تا تأیید کتبی Cobb یا نسخه اصلاحی، انتخاب جیره در روز 50 باید unsupported بماند.

### دیگر ردیف‌های جدول اصلی

- CP: 22، 19، 18، 17 و 16 درصد. به‌عنوان داده راهنمایی ثبت شده، نه قید سخت مستقل.
- Digestible Methionine: 0.55، 0.51، 0.47، 0.42 و 0.37 درصد.
- Digestible Met+Cys: 1.00، 0.94، 0.87، 0.77 و 0.66 درصد.
- Digestible Tryptophan: 0.21، 0.20، 0.18، 0.16 و 0.13 درصد.
- Digestible Threonine: 0.88، 0.82، 0.74، 0.66 و 0.56 درصد.
- Digestible Arginine: 1.43، 1.33، 1.22، 1.09 و 0.94 درصد.
- Digestible Valine: 1.00، 0.94، 0.87، 0.77 و 0.67 درصد.
- Digestible Isoleucine: 0.88، 0.82، 0.75، 0.68 و 0.58 درصد.
- Digestible Leucine: 1.45، 1.34، 1.22، 1.08 و 0.92 درصد.
- Linoleic acid: 1.20، 1.20، 1.00، 1.00 و 1.00 درصد.
- Choline: 1700، 1600، 1500، 1400 و 1400 mg/kg.
- Sodium (0.18–0.23%)، chloride (0.18–0.30%) و potassium (0.60–0.95%) فقط در ستون Grower 2 دارای مقدارند؛ این مقادیر به سایر فازها کپی نشده‌اند.
- Feeding amount/bird: 455، 1600، 1770، 2120 گرم و برای Finisher 2 عبارت Balance. این اعداد feed amount مرحله‌ای/تجمعی جدول‌اند، نه مصرف روزانه.

## 3) جدول نسبت اسیدهای آمینه — صفحه چاپی 21

جدول مستقل `Balanced Digestible Amino Acid Ratios` نسبت هر اسیدآمینه به digestible lysine=100 را ارائه می‌کند. این ردیف‌ها به‌عنوان ratio reference جداگانه استخراج شده‌اند، نه غلظت درصدی اسیدآمینه و نه قید سخت مستقل.

| نسبت | Starter | Grower 1 | Grower 2 | Finisher 1 | Finisher 2 |
|---|---:|---:|---:|---:|---:|
| Lysine | 100 | 100 | 100 | 100 | 100 |
| Methionine | 42 | 42 | 42 | 43 | 44 |
| Met+Cys | 76 | 77 | 78 | 79 | 79 |
| Tryptophan | 16 | 16 | 16 | 16 | 16 |
| Threonine | 67 | 67 | 67 | 67 | 67 |
| Arginine | 108 | 109 | 110 | 111 | 112 |
| Valine | 76 | 77 | 78 | 79 | 80 |
| Isoleucine | 67 | 67 | 68 | 69 | 69 |
| Leucine | 110 | 110 | 110 | 110 | 110 |

پاورقی Cobb هشدار می‌دهد اگر نسبت digestible Leu/Lys از 145% بیشتر شود، ممکن است نیاز digestible valine افزایش یابد. این توصیه شرطی است؛ مقدار valine در extraction به‌طور خودکار تغییر داده نمی‌شود.

## 4) مبانی و محدودیت‌های تفسیر

- **Energy:** منبع AMEn را صریحاً به‌صورت Apparent Metabolizable Energy corrected by Nitrogen تعریف می‌کند.
- **Amino acids:** منبع عبارت Digestible Amino Acids را به‌کار می‌برد، اما روش SID را در سند بررسی‌شده صریحاً مشخص نمی‌کند. بنابراین basis برابر `digestible_unspecified` است؛ تبدیل به SID ممنوع.
- **Calcium:** برچسب جدول فقط Calcium است؛ در extraction به Total Calcium تغییر نام داده نشده و basis نامشخص باقی مانده است.
- **Available phosphorus:** مقدار avP درج شده، اما روش classical یا روش دیگر در سند مشخص نشده؛ در نتیجه `available_method_unspecified` است.
- **Phytase:** پاورقی منبع برای ماتریس phytase در سطح 500 FTU/kg و نیز superdosing از 1,100 FTU یا بالاتر (با همان عبارت منبع)، تعدیل جداگانه Ca و avP را توضیح می‌دهد. این adjustment فقط پس از داشتن محصول/دوز/ماتریس معتبر و بررسی فرمولاسیون قابل اعمال است؛ در CSV به‌عنوان footnote ثبت شده و در مقادیر پایه اعمال نشده است.
- **Sex/market weight:** جدول تغذیه‌ای صفحه 20 یک جدول عمومی است و در همان جدول دامنه وزن هدف بازار یا تفکیک عددی male/female مشخص نشده است. وجود performance objectives مجزای as-hatched/male/female در بخش دیگری از supplement، مجوز ساخت سه جدول تغذیه‌ای جنسی نیست.
- **Source file:** PDF باینری هنوز در محیط کاری دریافت و hash نشده است؛ URL و صفحه رسمی قابل ردیابی‌اند اما SHA-256 واقعی ثبت نشده است.

## 5) دروازه‌های اتصال آینده

1. دریافت فایل باینری از URL رسمی و محاسبه SHA-256 واقعی.
2. تطبیق تصویری جداول صفحات 20 و 21، پاورقی phytase و عنوان جلد.
3. پرسش از Cobb درباره روز 50 و تفسیر دقیق `>50`، نیز روش digestibility، Ca و available P.
4. تأیید اینکه جدول عمومی برای بازار و جنس مدنظر فارم قابل استفاده است.
5. ساخت mapping canonical nutrient codes بدون تحمیل Total Ca یا SID.
6. اضافه کردن negative tests برای روز 50، اختلاط با Cobb500/Cobb700 و هرگونه نشت بین فازها.
7. بازبینی مستقل و مجوز منبع پیش از ساخت migration/seed یا اتصال به LP.

**نتیجه:** Cobb800 دیگر «فاقد سند عددی» نیست؛ یک سند رسمی دارای جدول تغذیه‌ای شناسایی و استخراج شده است. اما پروفایل هنوز برای تولید جیره آماده نیست و در کاتالوگ با وضعیت `BLOCKED_REFERENCE_EXTRACT_ONLY` باقی می‌ماند.
