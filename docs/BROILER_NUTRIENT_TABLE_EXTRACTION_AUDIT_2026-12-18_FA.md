# ممیزی استخراج جداول تغذیه‌ای سویه‌های گوشتی — 2026-12-18

وضعیت: **استخراج متنی مبتنی بر صفحات رسمی/نمایه‌شده؛ نه تأیید نهایی داده برای Solver**  
شاخه مبنا: `integration/v1.6.3-engine`  
شاخه این تغییر: `docs/nutrient-table-audit-2026-12-18`

## 1) قواعد ممیزی

- هر مقدار باید به سند، نسخه، صفحه/جدول، مرحله، سن، وزن هدف/بازار، جنس/نوع گله، واحد و مبنای تغذیه‌ای متصل باشد.
- «Digestible AA» را بدون تصریح منبع به SID تبدیل نمی‌کنیم؛ فقط وقتی منبع صریحاً SID گفته باشد، basis برابر SID ثبت می‌شود.
- AME، AMEn و kcal/kg قابل جایگزینی خاموش نیستند. اگر تبدیل واحد لازم باشد، تبدیل ریاضی و مقدار خام منبع هر دو نگهداری می‌شوند.
- Total Ca، available P و digestible P سه فیلد متمایزند. نبود روش/تعریف در سند باید null/unknown بماند.
- CP در برخی راهنماها صرفاً سطح قابل دستیابی/راهنمای فرمولاسیون است و الزام مستقل نیاز محسوب نمی‌شود؛ footnote منبع باید همراه داده بماند.
- داده استخراج‌شده در این سند، seed یا مقدار فعال در production نیست. تمام منبع‌ها تا بازبینی مستقل و ثبت فایل/hash واقعی در وضعیت draft/reference باقی می‌مانند.

## 2) شواهد استخراج‌شده از منابع رسمی

### 2.1 Cobb500 Broiler Performance & Nutrition Supplement (2022)

سند رسمی Cobb، نسخه 2022؛ عنوان جلد «Cobb500 Broiler Performance & Nutrition Supplement (2022)».  
URL: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf

این سند دو جدول تغذیه‌ای مستقل دارد و انتخاب جدول به بازار/وزن هدف وابسته است؛ یک جدول واحد نباید برای همه وزن‌ها استفاده شود.

**Medium and Large Bird Market — صفحه 8 (شماره صفحه سند):**
- دوره‌ها: Starter روز 0–12؛ Grower 1 روز 13–28؛ Grower 2 روز 29–39؛ Finisher 1 روز 40–49؛ Finisher 2 بیش از 50.
- Feeding amount: 455 g برای Starter و 2100 g برای هر یک از Grower 1، Grower 2 و Finisher 1؛ این‌ها feeding amount/bird جدول‌اند، نه سن جایگزین.
- AMEn: به‌ترتیب 2900، 2950، 3050، 3100 و 3150 kcal/kg (12.13، 12.34، 12.76، 12.97 و 13.18 MJ/kg).
- ساختار خوراک: Starter crumble و مراحل بعد pellet.
- پروتئین خام به‌صورت بازه ارائه شده است (21–22، 19–20، 18–19، 17–18، 17–18 درصد).
- جدول دارای بخش Digestible Amino Acids است. مقادیر نباید از جدول Small Bird Market جایگزین شوند.

**Small Bird Market — صفحه 9:**
- دوره‌ها: Starter روز 0–8؛ Grower 1 روز 9–18؛ Grower 2 روز 19–28؛ Finisher بیش از 29.
- AMEn: 2900، 2950، 3020 و 3100 kcal/kg (12.13، 12.34، 12.64 و 12.97 MJ/kg).
- Digestible lysine: 1.26، 1.16، 1.08 و 1.04 درصد؛ digestible Met+Cys: 0.94، 0.88، 0.83 و 0.80 درصد.
- Calcium: 0.96، 0.80، 0.74 و 0.72 درصد؛ available P: 0.54، 0.40، 0.37 و 0.36 درصد.
- سند صریحاً AMEn را تعریف می‌کند: Apparent Metabolizable Energy corrected by Nitrogen.
- Footnote برای available P توصیه می‌کند در استفاده از آنزیم‌های برون‌زاد با شرکت آنزیمی/متخصص مشورت شود.
- این جدول به‌عنوان پروفایل کوچک‌جثه/بازار کوچک ثبت شود؛ نه default عمومی Cobb500.

**هشدار ساختاری:** Cobb500 2022 شامل performance objectives جداگانه برای as-hatched، male و female (صفحات ابتدایی) است؛ جدول تغذیه‌ای دو بازار در صفحات 8–9 ارائه شده است. این دو محور (performance sex vs nutrition market table) باید در مدل داده جدا بمانند و نباید فرض شود که جدول nutrient به‌صورت مستقل برای هر جنس منتشر شده است.

### 2.2 Cobb700 Broiler Performance & Nutrition Supplement

URL رسمی: https://www.cobbgenetics.com/assets/Cobb-Files/Cobb700_Broiler_Supplement.pdf

صفحه تغذیه‌ای رسمی، عنوان «C700 Broiler Nutrient Recommendations»:
- دوره‌ها: Starter روز 0–14؛ Grower روز 15–27؛ Finisher 1 روز 28–38؛ Finisher 2 روز 39–51؛ Finisher 3 بیش از 52.
- AMEn (kcal/kg): 2977، 3032، 3131، 3164، 3197؛ معادل‌های MJ/kg درج‌شده در سند: 12.45، 12.69، 13.10، 13.24، 13.38.
- Digestible lysine: 1.26، 1.16، 1.08، 1.00، 0.94 درصد.
- Calcium: 0.94، 0.84، 0.74، 0.72، 0.70 درصد؛ available P: 0.47، 0.42، 0.37، 0.36، 0.35 درصد.
- سند می‌گوید amino acid values بر پایه Standardized Ileal Digestibility (SID) assays هستند؛ بنابراین برای این سند basis صریحاً SID است.
- «Feeding amount/bird» و «feeding period» هر دو ثبت شوند؛ مقدار خوراک تجمعی/مرحله‌ای نباید به‌جای سن یا مقدار مصرف روزانه تفسیر شود.
- نسخه/سال جلد PDF باید در دریافت باینری و ثبت hash نهایی تأیید شود؛ تا آن زمان version metadata نهایی محسوب نشود.

### 2.3 Cobb800 Broiler Nutrition and Management Supplement (2026)

URL رسمی: https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf  
عنوان واقعی جلد: **Cobb800 Broiler Nutrition and Management Supplement 2026**.

صفحه 20، جدول Broiler Nutrition Recommendations:
- دوره‌ها: Starter روز 0–14؛ Grower روز 15–29؛ Grower 2 روز 30–39؛ Finisher 1 روز 40–49؛ Finisher 2 بیش از 50.
- AMEn (kcal/kg): 3010، 3054، 3098، 3119، 3130؛ AMEn (MJ/kg): 12.59، 12.78، 12.96، 13.05، 13.10.
- Digestible lysine: 1.32، 1.22، 1.11، 0.98، 0.84 درصد.
- CP: 22، 19، 18، 17، 16 درصد.
- منبع amino acids را «Digestible Amino Acids» می‌نامد، اما در جدول مورد بررسی روش SID را صریحاً ذکر نمی‌کند؛ پس basis نباید SID فرض شود.
- Available P در جدول درج شده، اما روش/تعریف محاسبه در همان سند مشخص نشده؛ این متادیتا unknown بماند.
- منبع performance objectives مجزای as-hatched، male و female دارد؛ این تمایز باید حفظ شود.

### 2.4 Ross Broiler Nutrition Specifications (2022)

URL رسمی: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf

مقدمه سند سه دامنه بازار را جدا می‌کند:
- as-hatched با وزن هدف ≤2.0 kg؛
- as-hatched با وزن هدف 2.0–3.5 kg؛
- as-hatched با وزن هدف >3.5 kg.

برای جدول 2 (2.0–3.5 kg):
- Starter روز 0–10؛ Grower روز 11–24؛ Finisher 1 روز 25–39؛ Finisher 2 از روز 40 تا بازار.
- AME درج‌شده kcal/kg: 2975، 3050، 3100، 3125؛ در جدول با MJ/kg: 12.4، 12.8، 13.0، 13.1.
- Digestible lysine: 1.32، 1.18، 1.08، 1.02 درصد.
- Total calcium: 0.95، 0.75، 0.65، 0.60 درصد؛ available phosphorus: 0.50، 0.42، 0.36، 0.34 درصد.
- برای >3.5 kg، جدول 3 دارای پنج مرحله است و Finisher 3 از روز 52 تا بازار ادامه دارد؛ نباید جدول سه/چهارمرحله‌ای به آن تعمیم یابد.
- مقدمه سند صریحاً می‌گوید مقادیر digestible amino acids بر پایه آزمون‌های Standardized Ileal Digestibility (SID) هستند؛ بنابراین تمام مقادیر AA این سند با basis برابر SID ثبت شوند. همچنین energy system بر اساس آزمون‌های ME منتشرشده توسط WPSA است و available P با classical availability system تعریف شده است.
- Appendix 1 نسبت‌های balanced protein را بر پایه lysine=100% می‌دهد؛ این نسبت‌ها باید به‌عنوان ratio/derived specification جدا ذخیره شوند، نه مقدار درصدی اسیدآمینه.

### 2.5 Arbor Acres Broiler Nutrition Specifications (2022)

URL رسمی: https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-BroilerNutritionSpecifications2022-EN.pdf

جدول 1 برای as-hatched با وزن هدف ≤2.0 kg:
- Starter روز 0–10؛ Grower روز 11–24؛ Finisher روز 25 تا بازار.
- انرژی kcal/kg: 2975، 3050، 3100.
- Digestible lysine: 1.32، 1.18، 1.08 درصد؛ digestible Met+Cys: 1.00، 0.92، 0.86 درصد.
- CP به‌صورت 23.0، 21.5، 19.5 درصد درج شده، اما footnote سند تصریح می‌کند CP هدف مستقل الزام‌آور نیست؛ تمرکز باید بر پروفایل amino acid کافی باشد و این سطوح می‌توانند در جیره‌های مبتنی بر corn/wheat و soybean meal حاصل شوند.
- Total calcium: 0.95، 0.75، 0.65 درصد؛ available phosphorus: 0.50، 0.42، 0.36 درصد.
- مقدمه سند صریحاً می‌گوید مقادیر digestible amino acids بر پایه آزمون‌های SID هستند و available P بر مبنای classical availability system تعریف شده است؛ این دو متادیتا باید برای همه جداول AA/P این سند حفظ شوند. سند برای بازارهای وزنی دیگر جداول جداگانه دارد؛ جدول 1 به کل Arbor Acres تعمیم داده نشود.

### 2.6 Indian River Broiler Nutrition Specifications (2022)

نسخه رسمی Plant Protein-Based:
https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf

Table 1، as-hatched با وزن هدف 1.70–3.50 kg:
- Starter روز 0–10؛ Grower 1 روز 11–20؛ Grower 2 روز 21–30؛ Finisher 1 روز 31–40؛ Finisher 2 از روز 41 تا بازار.
- انرژی kcal/kg: 2975، 3050، 3075، 3100، 3125.
- Digestible lysine: 1.26، 1.14، 1.06، 1.02، 0.98 درصد.
- Digestible Met+Cys: 0.96، 0.89، 0.84، 0.82، 0.78 درصد.
- Total calcium: 0.95، 0.75، 0.70، 0.65، 0.60 درصد؛ available P: 0.50، 0.42، 0.39، 0.36، 0.34 درصد.
- عنوان صریحاً «All Plant Protein-Based Feeds» است؛ در مدل source scope ثبت شود و برای سایر ingredient systems بدون ارزیابی قابل تعمیم نیست.
- اگر سندهای Indian River دیگر (مثلاً دامنه وزن/نوع پروتئین متفاوت) وجود دارند، باید source variant مستقل باشند.

### 2.7 Hubbard Efficiency Plus Broiler Guide (2022-03-25)

URL رسمی متصل در DB:
https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf

صفحه 8، بخش 5.2:
- توصیه مواد مغذی به صورت g per 1000 kcal (Mcal) of metabolizable energy بیان شده است.
- دو وزن بازار/سن متفاوت: 1.8–2.2 kg و 2.2–3 kg.
- برای 1.8–2.2 kg: Starter 0–10، Grower 10–22، Finisher 22 تا پایان.
- برای 2.2–3 kg: Starter 0–10، Grower 10–22، Finisher 22–38، Finisher 2 از 38 تا پایان.
- ستون‌های Total و Digestible amino acids هر دو وجود دارند. ذخیره هر دو مبنا لازم است؛ انتخاب digestible به‌جای total نباید با تبدیل یا حدس انجام شود.
- انرژی به‌صورت بازه kcal/kg و MJ/kg ارائه می‌شود؛ نباید به یک مقدار ثابت تقلیل یابد.
- این منبع فقط به Hubbard Efficiency Plus متصل شود، نه Hubbard EDGE.

### 2.8 Aviagen Nutrition Supplements (2025)

Aviagen در اطلاعیه رسمی 8 آوریل 2025 تصریح می‌کند Nutrition Supplement جداگانه برای Arbor Acres، Indian River و Ross منتشر شده و به‌عنوان companion guide در کنار Management Handbook و Broiler Nutrition Specifications استفاده می‌شود. بنابراین:
- Supplements سال 2025 اسناد تکمیلی موضوعی هستند؛ جایگزین خودکار جداول عددی Nutrition Specifications 2022 نیستند.
- در source registry به‌عنوان `nutrition_supplement` و با رابطه companion_to به specification متناظر ثبت شوند.
- منبع‌ها نباید تاریخ مشخصات عددی را به 2025 تغییر دهند.
- برای استخراج قواعد انرژی، balanced protein، macro minerals، trace minerals، feed program و feed ingredients از مکمل استفاده شود؛ اما مقدار عددی جدول requirement فقط با سند/جدول صریح و scope دقیق ثبت شود.

## 3) تفاوت‌های مهم که مانع نرمال‌سازی خاموش می‌شوند

| تفاوت | نمونه مشاهده‌شده | الزام برای داده/موتور |
|---|---|---|
| وزن هدف بازار | Ross ≤2، 2–3.5، >3.5 kg؛ Cobb500 small vs medium/large | market_weight_band اجباری در source applicability |
| فازهای سنی | Indian River پنج مرحله؛ Ross >3.5 پنج مرحله؛ Hubbard فاز وابسته به وزن بازار | phase boundaries باید از منبع حفظ شوند؛ merge فازها ممنوع مگر transformation ثبت‌شده |
| انرژی | AME در برخی Aviagen specs؛ AMEn صریح در Cobb | energy_system enum و raw source value نگهداری شود |
| اسیدآمینه | SID صریح در Ross 2022، Arbor Acres 2022 و Cobb700؛ روش نامشخص در Cobb500 و Cobb800 | digestibility_basis باید برای هر سند مستقل و source-grounded باشد |
| فسفر | Available P با روش تعریف‌نشده در برخی اسناد | phosphorus_basis و method جدا؛ تبدیل به dP ممنوع بدون منبع/روش |
| CP | footnote Arbor Acres می‌گوید CP الزام مستقل نیست | constraint type = advisory/achievable، نه hard minimum خودکار |
| جنس | performance objectives جدا برای male/female/as-hatched؛ جدول nutrient ممکن است جدا نباشد | performance profile و nutrient profile دو موجودیت مستقل |

## 4) پیشنهاد ساختار canonical داده برای ورود بعدی

هر requirement row حداقل این فیلدها را داشته باشد:
- `strain_id`, `source_document_id`, `source_version_id`
- `table_id`, `page_number`, `source_locator`, `extraction_status`
- `bird_type` (as_hatched/male/female/unknown)
- `market_weight_min_kg`, `market_weight_max_kg`, `market_scope_label`
- `phase_code`, `age_start_day`, `age_end_day_exclusive` یا قاعده end-inclusive مستند
- `nutrient_code`, `value_min`, `value_max`, `value_exact`, `unit`
- `energy_system`, `amino_acid_basis`, `phosphorus_basis`, `calcium_basis`
- `constraint_type` (minimum/maximum/range/target/advisory)
- `source_text`, `review_status`, `reviewer`, `reviewed_at`

نکته: فیلدهای unknown نباید با default علمی پر شوند. تاریخ انتهای فاز باید به‌صورت یک قرارداد واحد در موتور تعریف شود تا هم‌پوشانی/شکاف روزها ایجاد نشود؛ در زمان import باید boundaryها به‌صورت testable تبدیل شوند.

## 5) دروازه‌های قبل از فعال‌سازی Solver

- [ ] فایل PDF باینری رسمی دریافت شود و SHA-256 روی بایت‌های واقعی محاسبه شود.
- [ ] عنوان جلد، تاریخ/نسخه، تعداد صفحات و URL نهایی با فایل تطبیق داده شود.
- [ ] هر ردیف با page/table/footnote تطبیق دو نفره شود.
- [ ] applicability سویه، نوع گله، جنس، بازار وزنی، سن و سیستم مواد پروتئینی تأیید شود.
- [ ] انرژی، digestibility، Ca و P basis تأیید شود.
- [ ] conflict و precedence per-nutrient تست شود.
- [ ] resolver negative tests برای cross-strain leakage اجرا شود.
- [ ] status علمی به‌صورت مستقل از ingestion/automated test ثبت شود.
- [ ] فقط پس از review، migration/seed قابل بازپخش ساخته شود؛ هیچ source قدیمی فیزیکی حذف نشود.

## 6) منابع وب برای ردیابی

- Cobb500 official 2022, medium/large table: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf#page=10
- Cobb500 official 2022, small table: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf#page=11
- Cobb700 official supplement: https://www.cobbgenetics.com/assets/Cobb-Files/Cobb700_Broiler_Supplement.pdf#page=10
- Cobb800 official 2026, nutrition table: https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf#page=20
- Ross 2022 specs, table 2: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf#page=4
- Arbor Acres 2022 specs, table 1: https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-BroilerNutritionSpecifications2022-EN.pdf#page=3
- Indian River 2022 plant-protein specs: https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf#page=3
- Hubbard Efficiency Plus 2022 guide: https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf#page=8
- Aviagen official 2025 supplement announcement: https://aviagen.com/en/news-room/press-releases/latest-arbor-acres-indian-river-and-ross-broiler-management-advice-now-available

---
**نتیجه:** این ممیزی نشان می‌دهد منابع کافی برای شروع یک import pipeline کنترل‌شده برای Cobb500، Cobb700، Cobb800، Ross، Arbor Acres، Indian River و Hubbard Efficiency Plus وجود دارد؛ اما این به معنی آماده بودن همه پروفایل‌ها برای تولید جیره نیست. Hash واقعی، بررسی کامل صفحات، تعیین applicability و بازبینی مستقل هنوز دروازه‌های باز هستند.


## 7) الحاقیه تکمیلی پس از بررسی بیشتر صفحات (2026-12-18)

### 7.1 Indian River Nutrition Supplement 2025 — نکات مهم برای مدل

منبع رسمی:
https://aviagen.com/assets/Tech_Center/LIR_Broiler/Aviagen_IR_BroilerNutritionSupplement.pdf

بررسی صفحات 5، 6 و 11 نشان می‌دهد این Supplement فقط متن عمومی نیست و برای پیاده‌سازی سیاست تغذیه‌ای و applicability اطلاعات مهمی دارد:
- مفهوم **Balanced Protein (BP)** را با سطح digestible lysine و ideal amino-acid profile مرتبط می‌کند؛ نمونه منبع: 100% BP در Starter برابر 1.32% digestible lysine و 110% BP برابر 1.45% است. این مثال را نباید به‌عنوان الزام عمومی همه بازارها یا همه سویه‌ها ثبت کرد.
- ideal amino-acid profile نسبت هر AA به lysine=100 را ارائه می‌کند؛ نسبت‌ها باید در مدل داده با nutrient concentration و minimum requirement اشتباه نشوند.
- Supplement توصیه می‌کند digestible AA همراه با عوامل مؤثر بر intake، از جمله انرژی، feed management و feed form، ارزیابی شود؛ قیمت نهاده و ارزش محصول/بازار در انتخاب nutrient density دخیل‌اند.
- Supplement به امکان برنامه‌های تغذیه‌ای جدا برای نر و ماده اشاره می‌کند؛ روش عملی پیشنهادی می‌تواند کوتاه کردن دوره Grower ماده‌ها باشد. این یک تصمیم feed-program/sex applicability است و به‌تنهایی یک جدول عددی requirement جداگانه برای هر جنس تولید نمی‌کند.
- کیفیت مواد اولیه و به‌روزرسانی ماتریس مواد با آنالیزهای روتین را برجسته می‌کند؛ این راهنما جای COA/assay واقعی محموله را نمی‌گیرد.
- در نتیجه، مدل باید سه لایه مستقل داشته باشد: numeric nutrient specification، ideal AA ratio/BP strategy، و feeding program/sex/market policy.

### 7.2 Hubbard Efficiency Plus — نسخه جایگزین مورخ 2022-05-03

URL رسمی جایگزین:
https://www.hubbardbreeders.com/media/broiler-guide-efficiency-plus-en-20220503-ld.pdf

جست‌وجوی متن این URL نشان می‌دهد این هم سند رسمی Efficiency Plus Broiler Guide است و همان واحد g/kg per 1,000 kcal ME و همان فصل 5.2 Nutrient Recommendations را معرفی می‌کند. با این حال، تا دریافت باینری و مقایسه checksum و جدول‌ها:
- دو URL باید به‌عنوان دو source artifact/locator مجزا باقی بمانند؛
- نباید صرفاً بر اساس شباهت عنوان، یکی را duplicate یا superseding اعلام کرد؛
- رکورد DB فعلی 2022-03-25 را حذف یا خودکار به 2022-05-03 تغییر ندهید؛
- تاریخ 2022-05-03 در نام URL به‌تنهایی تاریخ revision روی جلد را ثابت نمی‌کند.

### 7.3 Cobb700 — وضعیت نسخه

صفحه رسمی Cobb700، جدول nutrient و صراحت SID تأیید شده‌اند؛ با این حال، تاریخ/edition دقیق PDF باید از جلد فایل باینری تأیید شود. سابقه اطلاعیه Cobb در 2020 به عرضه supplement Cobb700 اشاره می‌کند، اما این اطلاعیه به‌تنهایی ثابت نمی‌کند فایل فعلی PDF همان نسخه 2020 است. سال انتشار را از metadata یا سن نتیجه جست‌وجو استنتاج نکنید.

### 7.4 وضعیت hash و استخراج

در محیط کاری فعلی دریافت مستقیم PDF با ابزار runtime ممکن نشد (عدم دسترسی DNS/شبکه از محیط فایل). بنابراین:
- هیچ SHA-256 فایل PDF در این ممیزی ثبت نشده است؛
- هش metadata/URL یا hash محتوای استخراج‌شده جایگزین هش باینری نیست؛
- جداول نقل‌شده در این سند، شواهد استخراج متنی از صفحات PDF رسمی و نمایه‌شده هستند و باید در مرحله بعد با فایل باینری و تصویر صفحه مقابله شوند.


## 8) اصلاحات تطبیق منبع و داده موجود (2026-12-18)

بازبینی مستقیم مقدمه PDFهای رسمی Ross 2022 و Arbor Acres 2022 نشان داد هر دو سند صراحتاً مبنای **SID assays** را برای digestible amino acids بیان می‌کنند. همچنین هر دو سند سیستم classical availability را برای available phosphorus توضیح می‌دهند. بنابراین عبارت قبلی این گزارش درباره نامشخص بودن روش SID برای Ross نادرست بود و با این نسخه اصلاح شد. مقادیر موجود در فایل‌های داده موتور که برای Ross و Arbor Acres با `SID` ثبت شده‌اند از این جهت با متن منبع سازگارند.

**مرز وزن دقیق 2.0 kg نیازمند احتیاط جداگانه است:** مقدمه هر دو سند جدول 1 را برای `≤2.0 kg` و جدول 2 را برای `2.0–3.5 kg` معرفی می‌کند، اما عنوان چاپی Table 1 در صفحات جدول از عبارت `<2.0 kg` استفاده می‌کند و Table 2 از 2.0 kg آغاز می‌شود. در نتیجه exact 2.0 kg در متن دو بخش هم‌پوشانی/ابهام دارد. هیچ key داخلی مثل `<2.0kg` نباید این تعارض را با تفسیر «شامل 2.0» حل کند. انتخاب جدول برای وزن دقیق 2.0 kg تا تأیید کتبی breeder یا اصلاح رسمی سند باید مسدود بماند.

منابع شواهد:
- Ross 2022 introduction, pp. 2–3: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf
- Arbor Acres 2022 introduction, pp. 2–3: https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-BroilerNutritionSpecifications2022-EN.pdf
- Cobb700 official nutrient table and SID footnote: https://www.cobbgenetics.com/assets/Cobb-Files/Cobb700_Broiler_Supplement.pdf#page=10

