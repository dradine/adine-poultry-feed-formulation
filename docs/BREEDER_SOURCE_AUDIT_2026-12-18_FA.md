# ممیزی تطبیق منابع سویه‌های گوشتی با رجیستری زنده
تاریخ: 2026-12-18
شاخه مستندسازی: docs/broiler-breeder-source-registry-2026-12-18
پروژه Supabase: rizjpwmyvxvtbyzcnnvr
روش: فقط خواندن (read-only)؛ هیچ رکورد، پروفایل، migration یا وضعیت تأییدی در Supabase تغییر نکرده است.

## خلاصه اجرایی
1. فهرست canonical زنده شامل 15 strain_profile است؛ فهرست هشت‌تایی handoff قدیمی برای پوشش همه سویه‌ها کافی نیست.
2. همه پروفایل‌های مورد بررسی draft هستند. source metadata یا موفقیت تست، تأیید علمی نیست.
3. برای Indian River، مشخصات عددی رسمی 2022 و مکمل تغذیه‌ای 2025 دو سند جدا هستند. مکمل 2025 راهنمای تفسیر/تصمیم است و نباید سال مشخصات عددی را به 2025 تغییر داد.
4. رکورد COBB500_NUTRITION_2024 مشکل جدی provenance دارد: URL میزبان ثالث و سال 2024 ثبت شده، درحالی‌که فایل قابل مشاهده با عنوان Cobb500 supplement متن «Revised April 2012» دارد. تا تطبیق byte-level با نسخه رسمی، استفاده آن برای solver باید مسدود شود. رکورد نباید حذف شود.
5. منبع اختصاصی Cobb800 5-2026 در دیتابیس وجود دارد و به پروفایل Cobb800 وصل شده؛ در مقابل، Cobb700، Hubbard EDGE، Ross 708، Arbor Acres Plus S و Arbor Acres/Ross general profileهای فاقد source-version اختصاصی متصل باقی مانده‌اند.
6. فایل راهنمای آرین 1399 کاربرارائه‌شده است؛ سند پرورش است و تا بررسی محتوای جداول 15–19 نباید به‌عنوان مشخصات تغذیه‌ای کامل یا استاندارد رسمی معرفی شود.
7. این مرحله فقط رجیستری و ممیزی را مستند می‌کند؛ seed یا داده عددی تغذیه‌ای جدید ساخته/تغییر داده نشده است.

## موجودی canonical زنده
شناسه‌های مشاهده‌شده در public.strain_profiles:
- ARIAN — Arian، proxy به ROSS_308؛ نه توصیه رسمی آرین.
- ARIAN_BROILER — Arian Broiler.
- ARBOR_ACRES_BROILER_2022 — Arbor Acres Broiler 2022 (general).
- ARBOR_ACRES_PLUS — Arbor Acres Plus.
- ARBOR_ACRES_PLUS_S — Arbor Acres Plus S.
- INDIAN_RIVER — Indian River Broiler.
- ROSS_BROILER_2022 — Ross Broiler 2022 (general).
- ROSS_308 — Ross 308.
- ROSS_308_AP — Ross 308 AP.
- ROSS_708 — Ross 708.
- COBB500 — Cobb500.
- COBB700 — Cobb 700.
- COBB_800 — Cobb800 Broiler.
- HUBBARD_EFFICIENCY_PLUS — Hubbard Efficiency Plus.
- HUBBARD_EDGE — Hubbard EDGE.

## یافته‌های منبع موجود در Supabase
| Source ID | سند/وضعیت مشاهده‌شده | ارزیابی ممیزی |
|---|---|---|
| ARBOR_ACRES_NUTRITION_2022 | Arbor Acres Plus Nutrition Specifications، 2022؛ به profile Plus متصل؛ draft | منبع معتبر شرکتی از نظر نوع سند/لاین؛ canonical URL فعلی صفحه محصول است و locator PDF مستقیم است؛ نسخه/صفحات و دامنه market-weight باید بازبینی شوند |
| AVIAGEN_ARBOR_ACRES_2025_SUPPLEMENT | مکمل تغذیه 2025؛ source metadata hash، draft | منبع همراه معتبر؛ به‌تنهایی مشخصات عددی جایگزین 2022 نیست |
| AVIAGEN_ROSS_2025_SUPPLEMENT | مکمل تغذیه 2025؛ metadata hash، draft | منبع همراه معتبر؛ باید به منبع Ross و دامنه مناسب متصل شود |
| AVIAGEN_IR_POCKET_GUIDE_2025 | Pocket Guide 2025؛ metadata hash، draft | سند مدیریتی/راهنمای سریع، نه جدول نیاز تغذیه‌ای |
| IR_NUTR_2022_STD | Indian River Nutrition Specifications 2022؛ extract 2022، draft | منبع عددی اصلی فعلی؛ اعداد و scope باید صفحه‌به‌صفحه بررسی شوند |
| COBB500_2022 | Cobb500 supplement 2022؛ URL رسمی Cobb؛ draft | منبع نسخه‌دار مناسب برای ادامه بررسی؛ هیچ داده‌ای به‌طور خودکار approved نیست |
| COBB500_NUTRITION_2024 | URL میزبان ثالث appec-h.com؛ publication_year=2024؛ metadata hash | مشکوک/ناسازگار: PDF در دسترس با «Revised April 2012» شناخته می‌شود. سال 2024 و canonical URL فعلی قابل اتکا نیست؛ not_for_solver تا تعیین تکلیف |
| COBB800_2026 | Cobb800 Broiler Nutrition and Management Supplement 2026؛ متصل به COBB_800؛ draft | سند اختصاصی رسمی؛ عنوان ثبت‌شده در DB نادقیق است و باید به عنوان واقعی جلد تصحیح شود. منبع مقدار AMEn را صریح دارد؛ «digestible amino acids» را بیان می‌کند اما روش digestibility و روش available-P را مشخص نمی‌کند؛ این عدم‌قطعیت باید حفظ شود |
| HUBBARD_NUTRITION_2022 | Hubbard Efficiency Plus Broiler Guide 2022؛ متصل به EP؛ draft | راهنمای رسمی دارای nutrient recommendations؛ مبنای g/kg per 1000 kcal ME و ستون‌های total/digestible نباید عوض شوند |
| ROSS_BROILER_NUTRITION_2022 | Ross Broiler Nutrition Specifications 2022؛ رکورد عمومی؛ profile اتصال‌یافته ندارد | احتمال alias/duplicate با رکورد Ross 2022 دیگر؛ قبل از حذف/ادغام canonical URL و scope تطبیق شود |
| ROSS_NUTRITION_2022 | Ross 308 AP Nutrition Specifications؛ locator به همان Ross 2022 PDF؛ profile AP متصل؛ draft | سند Ross 2022 برای AP استفاده شده؛ تأیید شود سند رسمی و متن دقیقاً AP را پوشش می‌دهد، نه صرفاً Ross 308 عمومی |
| ARIAN_BROILER_GUIDE_1399 | User-supplied PDF، صفحات چاپی 44–47، جداول 15–19؛ draft | هویت فایل و صفحات ثبت شده، اما جنس/وزن هدف نامشخص و عنوان «Rearing Guide» است؛ تا تعیین نوع جدول، فقط reference-only |

در این snapshot source registry همچنین دارای چندین مقاله و منبع مواد اولیه/افزودنی است؛ این‌ها منابع تخصصی ingredient/biology هستند و نباید به‌جای توصیه شرکت برای یک strain به کار روند.

## اسناد رسمی که در وب بررسی و در رجیستری GitHub ثبت شدند، اما هنوز به همه رکوردهای DB متصل نشده‌اند
- Aviagen Indian River Broiler Nutrition Supplement 2025: https://aviagen.com/assets/Tech_Center/LIR_Broiler/Aviagen_IR_BroilerNutritionSupplement.pdf
- Aviagen Ross Broiler Nutrition Supplement 2025: https://aviagen.com/assets/Tech_Center/Ross_Broiler/Aviagen_Ross_BroilerNutritionSupplement.pdf
- Aviagen Arbor Acres Broiler Nutrition Supplement 2025: https://aviagen.com/assets/Tech_Center/AA_Broiler/Aviagen_AA_BroilerNutritionSupplement.pdf
- Cobb700 Broiler Performance & Nutrition Supplement: https://www.cobbgenetics.com/assets/Cobb-Files/Cobb700_Broiler_Supplement.pdf
- Cobb800 5-2026: https://cobbgenetics.com/assets/Cobb-Files/Cobb800_5-2026_Digital.pdf
- Cobb500 official 2022: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf
- Hubbard Efficiency Plus Broiler Guide, printed revision V/P-2022-03: https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf
- Hubbard Efficiency Plus Broiler Guide, printed revision V/P-2022-05: https://www.hubbardbreeders.com/media/broiler-guide-efficiency-plus-en-20220503-ld.pdf
- Hubbard official Efficiency Plus document hub: https://www.hubbardbreeders.com/hubbard-efficiency-plus

## اصلاحات/تصمیم‌های لازم، بدون حذف تاریخچه
1. COBB500_NUTRITION_2024: حفظ رکورد و تمام FKها؛ پس از ثبت شواهد، mark as invalidated/not_for_solver با علت «year/host/version mismatch». نسخه رسمی 2022 به‌صورت source version مستقل باقی بماند.
2. ROSS_BROILER_NUTRITION_2022 و ROSS_NUTRITION_2022: حذف نشوند؛ تعیین شود آیا دو رکورد به یک PDF واحد اشاره می‌کنند یا دامنه/بازار متفاوت دارند. اگر alias هستند، alias mapping و supersession audit ثبت شود.
3. ARIAN_BROILER_GUIDE_1399: به‌عنوان user-supplied source باقی بماند؛ تا تحلیل جدول‌ها به requirement constraint تبدیل نشود.
4. AVIAGEN_IR_POCKET_GUIDE_2025: source type آن management/pocket guide ثبت شود و از جایگاه nutrition specification خارج بماند.
5. مکمل Indian River 2025 باید به‌عنوان source document مستقل ثبت شود؛ آن را به source version مشخصات 2022 ادغام نکنید.
6. Cobb700 باید منبع رسمی مستقل و profile version اختصاصی داشته باشد؛ از Cobb500 copy نشود.
7. عنوان source_document مربوط به COBB800_2026 باید با عنوان واقعی جلد «Cobb800 Broiler Nutrition and Management Supplement 2026» تصحیح شود؛ source_id و تاریخچه version/profile حفظ شوند.
8. دو فایل رسمی Hubbard از نظر revision متفاوت‌اند: مارس V/P-2022-03 و مه V/P-2022-05. متن استخراج‌شده از جدول اصلی توصیه‌های تغذیه‌ای صفحه ۸، مقادیر قابل مشاهده را یکسان نشان می‌دهد؛ اما تمام صفحات و تفاوت‌های مدیریتی byte-level تطبیق نشده‌اند و hash باینری PDFها در دسترس نیست. رجیستری محلی HUBBARD_EP_2022 به فایل مه اشاره می‌کند، درحالی‌که locator منبع متصل در snapshot دیتابیس به فایل مارس اشاره داشته است؛ این ناسازگاری metadata باز است و نباید با overwrite یا ادغام revisionها پنهان شود.
9. Ross 308، Ross 708 و Arbor Acres Plus / Plus S اکنون از طریق صفحات رسمی محصول به مشخصات عمومی Broiler 2022 و نسخه All-Plant متصل شده‌اند؛ این mapping باید صریح و غیر-proxy باقی بماند. Ross 308 AP همچنان نیازمند تأیید دامنه سند اختصاصی است. Hubbard EDGE فقط در USA/Canada عرضه می‌شود و هنوز سند تغذیه‌ای broiler-specific تأییدشده ندارد.
10. هیچ status از draft به reviewed/approved تغییر نکند؛ این اقدام نیازمند بررسی صفحه‌به‌صفحه و reviewer واجد صلاحیت است.

## Hubbard EDGE — قفل دامنه بازار و سند تغذیه‌ای
صفحه رسمی محصول Hubbard EDGE صریحاً availability را به USA و Canada محدود می‌کند و Broiler Performance Objectives را فهرست می‌کند. کتابخانه رسمی Hubbard، سند Broiler Performance Objectives – Edge را جدا از PS Nutrition Recommendations – Hubbard EDGE Females & M77/M99 Males نشان می‌دهد؛ سند دوم مربوط به parent stock است و نمی‌تواند نیازهای تغذیه‌ای جوجه گوشتی را تأمین کند. در فهرست رسمی بررسی‌شده، Broiler Nutrition Guide/Specifications اختصاصی EDGE پیدا نشد. شناسه مرجع `HUBBARD_EDGE_PRODUCT_PAGE_2026` فقط برای هویت محصول و market scope ثبت شده است؛ `HUBBARD_EDGE` همچنان BLOCKED می‌ماند و نباید برای بازار ایران به‌عنوان گزینه عملیاتی عرضه شود. این تغییر فقط metadata است و region-aware UI gating هنوز پیاده‌سازی نشده؛ هیچ داده‌ای از Efficiency Plus به آن منتقل نمی‌شود.

## چک‌لیست مرحله بعد
- [ ] استخراج کامل 15 canonical strain ID و تمام source_versions و requirement_profiles مرتبط، با شمارش قابل تکرار.
- [ ] دریافت فایل‌های PDF از دامنه رسمی، ثبت hash از بایت واقعی فایل (نه metadata hash)، زمان دریافت و URL نهایی.
- [ ] تطبیق صفحه/جدول/پاورقی برای هر nutrient، unit، basis، sex, age, target live-weight band و feeding phase.
- [ ] بازبینی source scope و نوع سند (nutrition vs management vs performance).
- [ ] آزمون resolver برای جلوگیری از نشت Cobb500 به Cobb700/800، Ross308 به Ross708، EP به EDGE و proxy آرین به عنوان strain native.
- [ ] آزمون عدم تعارض source priority و fallback per-nutrient.
- [ ] بازبینی مستقل و ثبت license/use status؛ draft تا آن زمان.
- [ ] اجرای migration/seed فقط پس از تهیه diff قابل بازبینی و تست clean replay؛ هیچ حذف فیزیکی منبع انجام نشود.

## محدودیت این ممیزی
این ممیزی عمدتاً بررسی read-only از metadata دیتابیس و صفحات رسمی است. استثنا: PDF آرین 1399 که داخل مخزن موجود است، از روی بایت‌های واقعی دریافت و SHA-256 آن با manifest بسته تطبیق داده شد. PDFهای رسمی خارجی (Aviagen/Cobb/Hubbard) هنوز در این محیط به‌صورت byte-level دریافت و hash نشده‌اند؛ تمام صفحات همه جداول نیز بازبینی نشده‌اند و هیچ داده تغذیه‌ای جدیدی به DB وارد یا تأیید نشده است. بنابراین این سند گزارش وضعیت و مسیر اصلاح است، نه گواهی تأیید علمی یا مجوز تولید تجاری.


## الحاقیه: پیوند رسمی محصول به PDFهای عمومی Aviagen (2026-12-18)

بررسی مستقیم بخش Document Downloads صفحات رسمی محصول نشان داد چند واریانت که در ممیزی اولیه «فاقد پیوند منبع» تلقی شده بودند، از صفحه رسمی خود به PDFهای عمومی Nutrition Specifications وصل هستند:

- **Ross 308 / Ross 308 FF:** صفحه رسمی https://aviagen.com/tmea/brands/ross/products/ross-308 در بخش «Ross 308 / Ross 308 FF Broiler» فایل‌های Broiler Nutrition Specifications، All Plant Protein-Based و Nutrition Supplement را لینک می‌کند.
- **Ross 708:** صفحه رسمی آمریکای شمالی https://aviagen.com/na/brands/ross/products/ross-708 در بخش «Ross 708 Broiler» همان سه نوع سند را لینک می‌کند.
- **Arbor Acres Plus / Arbor Acres Plus S:** صفحه رسمی https://aviagen.com/eu/brands/arbor-acres/products/arbor-acres-plus در بخش «Arbor Acres Plus S / Arbor Acres Plus Broiler» فایل‌های Broiler Nutrition Specifications، All Plant Protein-Based و Nutrition Supplement را لینک می‌کند.

PDFهای استاندارد لینک‌شده:
- Ross Broiler Nutrition Specifications 2022: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf
- Arbor Acres Broiler Nutrition Specifications 2022: https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-BroilerNutritionSpecifications2022-EN.pdf

PDFهای All-Plant جداگانه:
- Ross: https://aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf
- Arbor Acres: https://aviagen.com/assets/Tech_Center/AA_Broiler/AA-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf

**تفسیر:** این‌ها پیوند رسمی product page به سند هستند؛ نه استنتاج از شباهت نام و نه proxy. با این حال، PDFها جدول اختصاصی جدا برای Ross308، Ross708، Arbor Acres Plus یا Plus S ارائه نمی‌کنند؛ منبع عمومی باید با linkage صریح و scope اصلی خودش ثبت شود. برای Ross308AP چنین product-page linkage در این بررسی پیدا نشد.

**اصلاح مهم برای DB:** رکورد `ROSS_NUTRITION_2022` در snapshot به Ross 308 AP وصل است، ولی URL آن به PDF عمومی Ross Broiler 2022 اشاره دارد. صفحه Ross308/308FF، AP را در عنوان محصول خود ذکر نمی‌کند. بنابراین این اتصال DB به‌تنهایی سند اختصاصی AP محسوب نمی‌شود و باید تا بررسی بیشتر `scope_unverified / not_for_solver` بماند. رکورد حذف نشود و FKها حفظ شوند.

**All-Plant source records:** دو PDF بالا در بررسی فعلی به‌عنوان source document مستقل در Supabase تأیید نشده‌اند؛ باید جدا از sourceهای standard ثبت شوند. ادغام یا overwrite ممنوع است، چون دامنه All Plant Protein-Based با standard specification یکی نیست.


### Indian River: تأیید پیوند رسمی دو سند عددی 2022

صفحه رسمی Indian River Broiler در Aviagen، در بخش Document Downloads هر دو فایل «Broiler Nutrition Specifications» و «Broiler Nutrition Specifications (All plant-protein based feeds)» را به‌عنوان اسناد مستقل فهرست می‌کند و Nutrition Supplement را نیز جداگانه نشان می‌دهد:
https://aviagen.com/ap/brands/indian-river/products/indian-river-meat

- Standard 2022: https://ross-intl.aviagen.com/assets/Tech_Center/LIR_Broiler/IR-BroilerNutritionSpecifications2022-EN.pdf
- All-Plant 2022: https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf

در این بررسی، این دو فایل نباید به‌عنوان نسخه‌های تکراری یا interchangeable تلقی شوند. All-Plant جدول پنج‌مرحله‌ای برای وزن هدف 1.70–3.50 kg دارد؛ Standard جداول بازار وزنی مستقل دارد. وجود منبع standard در DB به معنی ثبت خودکار All-Plant نیست؛ برای All-Plant source_document و source_version جدا لازم است.


### وضعیت extraction اسناد All-Plant Ross و Arbor Acres

دو PDF رسمی All-Plant که در صفحات محصول Ross 308، Ross 708 و Arbor Acres Plus/Plus S لینک شده‌اند، به‌صورت مستقل استخراج شدند:
- `ROSS_ALL_PLANT_2022`
- `ARBOR_ACRES_ALL_PLANT_2022`

فایل reference extract:
`backend/vendor/adineh_v163/overrides/package/core_engine/data/aviagen_allplant_2022_reference_extract.csv`

این فایل 512 ردیف دارد: 10 phase definition، 390 nutrient specification، 90 balanced-AA ratio و 22 footnote. مبانی ME-WPSA، SID، Total Ca و classical avP از متن مقدمه هر دو PDF ثبت شده‌اند. CP به‌عنوان advisory و Added Vitamins/Trace Minerals به‌عنوان supplemental additions نگهداری شده‌اند. همه ردیف‌ها solver_eligible=false هستند؛ هیچ migration یا DB source_document جدیدی ایجاد نشده است.

## اصلاح یکپارچگی شناسه‌های منبع جیره
ممیزی فایل‌های داده نشان داد 444 ردیف Ross و 444 ردیف Arbor Acres در breeder_nutrition_specs.csv به شناسه‌های AVIAGEN_ROSS_2022 و AVIAGEN_ARBOR_ACRES_2022 ارجاع می‌دهند، اما source_register قبلاً فقط شناسه‌های canonical با پسوند _NUMERIC را داشت. در PR #18 دو alias سازگار با تاریخچه به source_register در package و override اضافه شد؛ هیچ nutrient value یا source_id قدیمی بازنویسی نشد. آزمون regression جدید تمام شناسه‌های منبع را در فایل پایه و خروجی‌های generated با رجیستری تطبیق می‌دهد. این تغییر در PR #18 با CI موفق ادغام شد؛ هیچ تغییر Supabase یا Solver eligibility انجام نشد.
