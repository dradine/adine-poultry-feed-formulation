# ممیزی تکمیلی کاتالوگ سویه‌ها — 2026-12-11

## تصمیم و دامنه

این سند، اصلاحات علمی جدیدی را ثبت می‌کند که پس از ممیزی 2026-12-10 و جست‌وجوی مجدد در اسناد رسمی سازندگان انجام شد. موارد زیر بر گزارش قبلی تقدم دارند:

1. انرژی جداول Ross و Arbor Acres که در داده قدیمی با `ME_WPSA` برچسب خورده بود، باید `AMEn` باشد؛ WPSA 1989 روش/معادله محاسبه است، نه یک سیستم انرژی مستقل.
2. مشخصات رسمی Cobb800 نسخه 5-2026 پیدا و به کاتالوگ افزوده شد؛ این سویه دیگر در فهرست «فاقد منبع عددی» نیست، اما پروفایل آن همچنان Draft و غیرقابل‌استفاده تجاری است.
3. نسبت‌های ایده‌آل اسیدهای آمینه Aviagen 2025 و Cobb800 2026 به‌صورت guidance با مرجع lysine ذخیره شده‌اند؛ این نسبت‌ها در v1.6.3 به‌عنوان قید مستقل LP اجرا نمی‌شوند.

## منابع رسمی جدید

- Ross Broiler Nutrition Supplement 2025: https://aviagen.com/assets/Tech_Center/Ross_Broiler/Aviagen_Ross_BroilerNutritionSupplement.pdf
  - PDF page 4: انرژی متعارف جیره AMEn است؛ مقادیر انرژی جدول‌های تغذیه بر اساس معادلات WPSA 1989 هستند.
  - PDF page 4: اسیدهای آمینه قابل‌هضم جدول مشخصات بر مبنای SID هستند.
  - PDF page 5, Table 1: نسبت‌های ideal AA به lysine در پنج بازه سنی.
  - PDF page 7: سیستم classical availability برای P؛ total Ca؛ و choline به‌عنوان حداقل مشخصات جیره کامل.
- Arbor Acres Broiler Nutrition Supplement 2025: https://aviagen.com/assets/Tech_Center/AA_Broiler/Aviagen_AA_BroilerNutritionSupplement.pdf
  - همان توضیح سیستم انرژی AMEn/WPSA 1989 و نسبت‌های ideal AA در PDF pages 4-5.
- Cobb800 Broiler Nutrition and Management Supplement 5-2026: https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf
  - PDF page 20, Table 20: پنج فاز تغذیه‌ای و مقادیر انرژی/مواد مغذی.
  - PDF page 21, Table 21: نسبت‌های digestible AA به lysine و مقادیر مکمل ویتامین/مینرال.

**تمام سه سند در این مرحله با `license_status=unknown` و `approval_status=draft` ثبت می‌شوند.** SHA-256 ثبت‌شده در migration فقط hash فراداده منبع است، نه hash بایت‌های PDF؛ فایل PDF در این migration بایگانی نشده است.

## اصلاح Ross و Arbor Acres

- 24 ردیف انرژی در breeder catalogue برای Ross و Arbor Acres اصلاح شد: `nutrient_id=AMEN`, `nutrient_system=AMEn`, `energy_system=AMEn`.
- نسخه عددی جدول‌ها همچنان 2022 است؛ هیچ مقدار انرژی یا اسیدآمینه‌ای بازنویسی نشده است.
- WPSA 1989 در notes/source locator به‌عنوان روش محاسبه باقی می‌ماند و دیگر به‌عنوان energy_system مستقل ثبت نمی‌شود.
- سیستم SID برای amino acids و classical available-P برای Aviagen حفظ شده است.
- کولین همچنان `CHOLINE` با قید `MINIMUM` در جیره کامل است؛ به `ADDED_CHOLINE` تبدیل نمی‌شود.
- 90 ردیف نسبت ایده‌آل اسیدآمینه (45 Ross و 45 Arbor) از مکمل 2025 اضافه شد. مرجع نسبت `DIGESTIBLE_LYSINE` است و نسبت‌ها در گروه‌های سنی 0–10، 11–24، 25–39، 40–51 و >52 روز ثبت شده‌اند.
- روز 52 در جدول نسبت‌ها پوشش صریح ندارد؛ روز 53 به بعد گروه `AGE_53_PLUS` است. این فاصله به‌صورت خودکار پر نمی‌شود.
- نسبت‌های ideal AA از آزمایش‌های داخلی Aviagen و ادبیات منتشرشده استخراج شده‌اند؛ راهنمای تعادل‌اند، نه حداقل مطلق مستقل و نه قید سخت LP.

## پروفایل Cobb800 — نسخه 5-2026

### مرزهای فاز

| فاز | سن منبع |
|---|---:|
| Starter | 0–14 |
| Grower 1 | 15–29 |
| Grower 2 | 30–39 |
| Finisher 1 | 40–49 |
| Finisher 2 | بالاتر از 50 |

**روز 50 در جدول منبع پوشش ندارد.** Finisher 2 از روز 51 قابل resolve است. در آزمون مرزی، روز 50 باید خطا بدهد و نباید با نزدیک‌ترین فاز جایگزین شود.

### مشخصات عددی Table 20

مقادیر انرژی kcal/kg؛ اسیدهای آمینه، Ca، AvP و linoleic acid بر حسب درصد؛ choline بر حسب mg/kg feed.

| شاخص | Starter | Grower 1 | Grower 2 | Finisher 1 | Finisher 2 |
|---|---:|---:|---:|---:|---:|
| AMEn | 3010 | 3054 | 3098 | 3119 | 3130 |
| Crude protein (reference/monitor) | 22 | 19 | 18 | 17 | 16 |
| Digestible Lys | 1.32 | 1.22 | 1.11 | 0.98 | 0.84 |
| Digestible Met | 0.55 | 0.51 | 0.47 | 0.42 | 0.37 |
| Digestible Met+Cys | 1.00 | 0.94 | 0.87 | 0.77 | 0.66 |
| Digestible Trp | 0.21 | 0.20 | 0.18 | 0.16 | 0.13 |
| Digestible Thr | 0.88 | 0.82 | 0.74 | 0.66 | 0.56 |
| Digestible Arg | 1.43 | 1.33 | 1.22 | 1.09 | 0.94 |
| Digestible Val | 1.00 | 0.94 | 0.87 | 0.77 | 0.67 |
| Digestible Ile | 0.88 | 0.82 | 0.75 | 0.68 | 0.58 |
| Digestible Leu | 1.45 | 1.34 | 1.22 | 1.08 | 0.92 |
| Calcium (draft total-Ca interpretation) | 0.96 | 0.80 | 0.74 | 0.68 | 0.64 |
| Available P | 0.58 | 0.40 | 0.37 | 0.34 | 0.32 |
| Linoleic acid | 1.20 | 1.20 | 1.00 | 1.00 | 1.00 |
| Choline minimum in complete feed (mg/kg) | 1700 | 1600 | 1500 | 1400 | 1400 |

- انرژی صریحاً AMEn است.
- منبع فقط عبارت Digestible Amino Acids را به‌کار می‌برد و روش SID/AID را مشخص نمی‌کند؛ بنابراین در کاتالوگ CSV مقدار `digestible_unspecified` ثبت شده و SID فرض نشده است. در مدل فعلی Supabase این وضعیت با کد عمومی `digestible` به‌همراه `amino_acid_digestibility_method_specified=false` ذخیره می‌شود.
- روش available-P مشخص نشده؛ بنابراین در CSV مقدار `available_unspecified` ثبت شده و به classical یا Cobb500 نگاشت نشده است. در Supabase کد عمومی `available` همراه با `available_phosphorus_method_specified=false` ذخیره می‌شود.
- برچسب منبع برای Ca فقط Calcium است؛ تفسیر total-Ca در این پروفایل Draft است و نیاز به بازبینی متخصص دارد.
- Na، Cl و K فقط برای Grower 2 ارائه شده‌اند: Na 0.18–0.23%، Cl 0.18–0.30% و K 0.60–0.95%. این مقادیر به فازهای دیگر کپی نشده‌اند.
- مقادیر CP به‌صورت reference/monitor نگهداری شده‌اند و قید حداقل سخت نیستند.
- choline به‌صورت حداقل جیره کامل ثبت شده است؛ سهم مواد اولیه باید محاسبه شود.

### نسبت‌های Table 21

همه نسبت‌ها درصدی از digestible lysine هستند؛ نه نسبت انرژی و نه الزاماً SID.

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

این نسبت‌ها در کاتالوگ با `constraint_type=RATIO` و `ratio_reference_system=DIGESTIBLE_LYSINE` ذخیره شده‌اند؛ adapter آن‌ها را به LP منتقل نمی‌کند.

### مکمل‌های ویتامین و trace mineral

19 ردیف مکمل در سه گروه Starter/Grower/Finisher ثبت شده‌اند (57 ردیف). این‌ها مقدار افزوده‌شونده‌اند، نه minimum کل جیره و نه maximum قانونی. دو مقدار biotin برای corn و wheat جدا نگه داشته شده‌اند.

واحدهای g در جدول منبع به mg/kg تبدیل شده‌اند (برای نمونه 100 g/1000 kg = 100 mg/kg). این تفسیر از جفت مقادیر metric/imperial و مقیاس عملی تغذیه‌ای استفاده می‌کند و **تا تأیید منبع/تأمین‌کننده، Draft باقی می‌ماند**. پایداری و بازیابی ویتامین در خوراک کامل، شکل شیمیایی trace minerals و قوانین محلی باید جداگانه بررسی شوند.

### Phytase

پاورقی منبع برای phytase، تعدیل ماتریس Ca/available-P را به دوز/ماتریس آنزیم مشروط می‌کند. این تعدیل در baseline اعمال نشده است؛ فقط به‌صورت conditional note نگهداری می‌شود. بدون محصول، فعالیت، ماتریس معتبر و آنالیز lot نباید از مقادیر Ca/P کم شود.

## وضعیت داده و تست

- تعداد ردیف‌های breeder catalogue پس از این اصلاح: **1913**.
- هفت خانواده عددی مستقل در کاتالوگ: Ross generic 2022، Arbor Acres 2022، Cobb 500، Cobb 700، Hubbard Efficiency Plus، Arian و Cobb800 2026-05.
- Ross 308 AP همچنان پروفایل مستقلِ تأییدنشده است؛ وجود جدول عمومی Ross به معنی اثبات همسانی آن با AP نیست.
- Ross 708، Hubbard EDGE و Indian River همچنان در adapter عمومی بدون پروفایل مستقل باقی می‌مانند؛ هیچ fallback ضمنی مجاز نیست. Indian River منبع/موتور جداگانه دارد و تا اتصال رسمی به adapter، نباید به Ross/Cobb نگاشت شود.
- Cobb800 در CSV دارای 180 ردیف است: 78 ردیف requirement-level در مدل Supabase، 45 ردیف ratio guidance و 57 ردیف added-micronutrient.
- Migration `20261211120000_cobb800_and_aviagen_2025_source_corrections.sql` source metadata، 78 requirement values و 57 supplement specs را اضافه می‌کند و انرژی 30 ردیف Draft Ross/Arbor را در DB به AMEn اصلاح می‌کند. Migration در CI محلی اجرا می‌شود؛ روی Supabase زنده اعمال نشده است.
- تمام source/profile/supplement records جدید `draft` هستند؛ `production_eligible=false`. هیچ جیره تجاری یا توصیه فارم از این داده‌ها صادر نمی‌شود.

## Release gate

- Source transcription / resolver metadata QA: پس از CI.
- Synthetic solver QA: پس از CI.
- Production feeding release: **NO-GO** تا اخذ مجوز منبع، بازبینی علمی، تأیید روش digestibility/available-P، سیاست مصرف مواد، lot/COA/assay/price واقعی، آزمون کارخانه و تأیید متخصص تغذیه.
