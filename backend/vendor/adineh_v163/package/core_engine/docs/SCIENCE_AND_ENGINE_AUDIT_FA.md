# ممیزی علمی و مهندسی آدینه — نسخه 1.1.0

## 1) تصمیم معماری

معماری منتخب، موتور هیبریدی و ماژولار است:

- **Requirement source:** نیازهای نسخه‌دار NASEM 2026 و breeder guideهای دقیق؛ هیچ هدفی بین strain/productها به‌صورت خودکار منتقل نمی‌شود.
- **Growth potential:** مدل‌های Gompertz/body-protein و allometry؛ این‌ها رشد بالقوه پژوهشی‌اند.
- **Realized growth:** باید از داده روزانه flock، FI واقعی، diet lot، محیط و سلامت محاسبه/کالیبره شود؛ مدل تولیدی فارم در این بسته ادعا نشده است.
- **Requirement:** نیاز روزانه برحسب mg/bird/day و غلظت جیره با FI واقعی/پیش‌بینی‌شده دو خروجی جدا هستند.
- **Ingredient matrix:** ماتریس آزمایش‌شده یک lot/COA با تاریخ نمونه و آزمایشگاه واحد برای حالت عملیاتی؛ prior و داده دستی فقط برای سناریو؛ برای آن‌ها دو scenario builder مستقل وجود دارد.
- **Formulation:** LP baseline با قیدهای واحد/مبنای یکسان، inclusion bounds و ratio constraints؛ MILP و قیود کارخانه به فاز بعدی متصل می‌شوند.
- **Independent validator:** محاسبه مجدد خارج از Solver.
- **Safety:** لایه مستقل قواعد معتبر و مشاهده آزمایشگاهی؛ MTL پژوهشی با قانون ایران یکی نیست.
- **Release:** آمادگی تحویل کدنویسی از آمادگی تولید تجاری جدا شده است.

## 2) اصلاحات مهم نسخه 1.1.0

| موضوع | اصلاح انجام‌شده | نتیجه |
|---|---|---|
| پروفایل آرین | استخراج جداول 15–19 و 25 از کاتالوگ کاربر، با نسخه 1399 و locator صفحه/جدول | داده عددی آرین به رجیستری و master افزوده شد |
| سیستم digestible AA آرین | چون منبع SID/AID را تعیین نمی‌کند، `DIGESTIBLE_UNSPECIFIED` ثبت شد | از relabel اشتباه به SID جلوگیری شد |
| اختلاف بازه‌های سنی آرین | 36–45 در جدول 15/16 و 35–42 در جدول 17/18 حفظ شد | overlap روز 35 و کمبود پوشش روز 43–45 block می‌شود؛ حدس/برون‌یابی وجود ندارد |
| عملکرد آرین | نقاط هفتگی دقیق و مشتقات FI/ADG بازه‌ای جدا شدند | روزانه‌سازی و برون‌یابی انجام نمی‌شود |
| واحد/basis/system در Solver | metadata برای هر nutrient و هدف اجباری شد؛ ratio numerator/denominator باید هم‌واحد/هم‌basis/هم‌سیستم باشند | جلوگیری از ترکیب AME/AMEn/NE، SID/total و as-fed/DM |
| ماتریس دستی و prior | `ManualScenarioMatrixBuilder` و `run_mode=SCENARIO` اضافه شد | کار توسعه بدون COA ممکن است؛ خروجی non-production |
| ماتریس عملیاتی | status به‌تنهایی کافی نیست؛ COA ID، locator، sample date، lab، reviewer و approval date نیز لازم‌اند | Solver عملیاتی فقط ماتریس lot تأییدشده را می‌پذیرد |
| تحلیل جیره | metadata اجباری و کنترل قیمت/جرم افزوده شد | تحلیل با nutrient vector بی‌واحد اجرا نمی‌شود |
| NE requirement | پروتئین پر به پروتئین بدن اضافه شد | retention پروتئین از هر دو جزء محاسبه می‌شود |
| Daily model | سهم پرشدگی دیگر پیش‌فرض پنهان ندارد | ورودی باید صریح باشد |
| SafeForm | نبود observation، duplicate، unit mismatch، rule مبهم/منقضی/بدون provenance block می‌شود | PASS بدون داده آزمایشگاهی مشاهده‌شده صادر نمی‌شود |
| Resolver proxy | هر رکورد `is_proxy=True` نیازمند اجازه صریح است | حتی proxy هم‌نام با مقصد بدون اجازه پذیرفته نمی‌شود |
| Rounding/manufacturing | largest-remainder rounding و کنترل batch/micro-dose/CV سخت‌گیرانه‌تر شد | مقدار صفر ناخواسته یا عدم تعادل بچ گزارش می‌شود |
| Release policy | Developer handoff و Production release دو تصمیم مستقل شدند | آزمون فارم/آزمایشگاه/کارخانه مانع شروع کدنویسی نیست |

## 3) NASEM 2026 adapter — دامنه دقیق

### Table 14-1
56 ردیف روزانه، نر/ماده، Cobb 500 early-developing، روز 1–56. خروجی شامل BW، ME intake، FI، SID Lys % diet و mg/bird/day. این جدول نباید به Ross یا Arian یا Arbor Acres منتقل شود.

### Table 14-2
نسبت‌های digestible AA نسبت به SID Lys. نسبت‌ها به total AA یا total Lys تبدیل نمی‌شوند مگر تبدیل مشخص و منبع‌دار باشد.

### Table 14-3
55 رکورد (11 AA × 5 باند BW). منبع شواهد نر Ross/Cobb؛ رگرسیون Lys دامنه midpoint BW برابر 108–4306 g دارد. جدول باندی و دامنه رگرسیون یکی نیستند. هیچ extrapolation یا تعمیم به ماده و سویه دیگر مجاز نیست.

### Table 14-5
125 سلول (25 nutrient × 5 باند وزن). تنها 14 سلول empirical minimum هستند. سلول‌های shaded/NRC 1994 و bold-italic guidance به‌صورت خودکار وارد هدف نمی‌شوند. واحد در API به‌صورت `per_kg_feed_as_reported` نگهداری می‌شود و به‌صورت ضمنی as-fed فرض نشده است.

### شواهد پشتیبان
Table 14-6 و 14-7، صفحات خام Table 14-4/14-7، Table 5-1 و Table 20-2 از workbook مرجع نیز به CSVهای traceable صادر شده‌اند. این جداول در بسته به‌عنوان شواهد/واژگان مرجع حفظ شده‌اند؛ داده‌های documentation به‌صورت خودکار target قابل حل‌گر تلقی نمی‌شوند.

## 4) پروفایل‌های breeder و آرین

### مشخصات نسخه‌دار
`data/breeder_nutrition_specs.csv` شامل 1,447 ردیف است:
- 1,239 ردیف از اسناد نسخه‌دار 2022 برای Ross، Arbor Acres، Cobb500 و Hubbard Efficiency Plus.
- 208 ردیف آرین از کاتالوگ نسخه 1399.

انرژی، digestibility system، phosphorus system، market class و واحدها جدا نگهداری شده‌اند. مقادیر Hubbard به صورت g/1000 kcal ME باقی می‌مانند؛ تبدیل به g/kg فقط با ME density انتخاب‌شده انجام می‌شود. در راهنمای Hubbard، vitamin/trace mineral numeric specification منتشر نشده و available-on-request معرفی شده است؛ از سایر سویه‌ها به‌صورت خودکار کپی نشده است.

### آرین
جدول 15 و 16 آخرین فاز را 36–45 روز و جدول 17 و 18 آخرین فاز را 35–42 روز چاپ کرده‌اند. Resolver در هم‌پوشانی روز 35 برای nutrientهای متأثر خطا می‌دهد. در روز 43–45 فقط nutrientهای جدول 15 قابل بازیابی‌اند. جدول 25 فقط نقاط هفتگی و میانگین جنسیتی دارد؛ وزن روز صفر ندارد. فایل مشتقات هفتگی، داده مشتق‌شده را با source rows جدا نگه می‌دارد.

کاتالوگ آرین 1399 به‌عنوان آخرین سند ارائه‌شده در این پروژه ثبت شده است؛ این به معنی تأیید revision جاری سال 2026 نیست.

### پروفایل رشد
Sakomura 2026 در این بسته برای Ross308/Cobb500/Hubbard نر و ماده وجود دارد. نام Hubbard در آن مقاله لزوماً به Efficiency Plus اشاره نمی‌کند؛ هیچ تطبیق ژنتیکی قطعی ادعا نشده است. پروفایل رشد اختصاصی Arian در این منابع وجود ندارد و ساخته نشده است.

## 5) رشد، اسیدآمینه و انرژی

### Gompertz body protein
24 پارامتر رشد Gompertz از جدول 1 Sakomura 2026 در `data/growth/sakomura_2026_broiler_growth_parameters.csv` وارد شده‌اند: whole-body، body-protein، feather weight و feather protein برای Ross308/Cobb500/Hubbard، نر و ماده. 18 ضریب آلومتری آب/چربی/خاکستر از جدول 2 نیز وارد شده‌اند. residual آغاز منحنی گزارش می‌شود؛ منحنی به‌صورت مصنوعی به وزن روز صفر force-fit نمی‌شود.

`BP(t)=BPmax × exp(-exp(-B(t-t*)))`

`PD(g/day)=1000 × B × BP(kg) × ln(BPmax/BP)`

واحد B برابر day⁻¹ و BP/BPmax برحسب kg است.

### Allometry
`ln(Y)=a+b ln(BP)` و `Y=exp(a)×BP^b`. واحد BP باید دقیقاً همان واحد کالیبراسیون ضرایب باشد؛ تغییر g به kg مستلزم تبدیل intercept است.

### مدل‌های فاکتوریل اسیدآمینه
دو مدل M1 و M2 برای Lys، Met+Cys، Thr، Val، Ile و Trp از جدول‌های 6 و 7 Sakomura 2026 پیاده‌سازی شده‌اند. در M1 ضرایب deposition به‌صورت mg/day با BWG برحسب g/day تفسیر شده‌اند؛ متن مقاله واحد AAD را g/day و footnote واحد BWG را kg/day چاپ کرده، اما این ترکیب با مقیاس ضرایب و مقدار فیزیولوژیک خروجی سازگار نیست. آداپتور، تفسیر سازگار را مستند می‌کند و برای AAD منفی در BWG پایین خطا می‌دهد. M2 با BP/BPm kg، FP g، PD/FPD g/day و FL=0.01 day⁻¹ محاسبه می‌شود. هیچ میانگین‌گیری خودکار بین دو مدل وجود ندارد. تأیید مستقل تفسیر M1 با نسخه کامل مقاله اولیه 2015 یا پاسخ نویسنده همچنان یک گیت علمی باز است، نه مانع پیاده‌سازی نرم‌افزار.

### انرژی ME و NE
- ME requirement از معادلات پژوهشی دما/رشد استفاده می‌کند. در عبارت cold-side جدول، علامت چاپ‌شده با توضیح فیزیولوژیک ناسازگار بود؛ کد از فرم افزایشی دمای سرد استفاده می‌کند و یادداشت منبع را حفظ می‌کند.
- NE requirement شامل نگهداری، retention پروتئین و retention چربی است. پروتئین deposition ورودی باید مجموع پروتئین بدن و feather protein باشد.
- feathering fraction باید صریح وارد شود؛ منحنی سنی پرشدگی در منابع واردشده وجود ندارد.
- NE concentration ترکیب‌محور از digestible nutrients است و جایگزین اندازه‌گیری مستقیم NE نیست.

### MsChick 2026
چهار phenotype Ross 308/Cobb 500 نر/ماده در `data/growth/mschick_2026_phenotype_reference.csv` ثبت شده‌اند، اما مکمل‌ها و تمام معادلات/ماتریس‌ها در بسته موجود نیستند. بنابراین این پروفایل‌ها reference-only هستند و MsChick implementation کامل معرفی نشده است.

## 6) ماتریس مواد اولیه

### داده‌های واردشده
- NASEM Table 3-1: 266 رکورد digestibility aggregate، AID/SID تفکیک‌شده.
- NASEM Appendix C3: 68 ردیف انرژی با روش AME/AMEn و regression/substitution مجزا.
- NASEM Table 6-1: 22 ردیف منابع معدنی؛ نه ترکیب کامل ingredient.
- Evonik 2025: 60 ردیف global ingredient priors، 12 poultry digestibility coefficients و 7 process-quality indicators.
- Feedipedia: 12 ردیف جهانی/منطقه‌ای ذرت و کنجاله سویا.

### قاعده استفاده
Solver فقط با lot assay تأییدشده و nutrient basis/system کامل در حالت عملیاتی اجرا می‌شود. Literature prior و manual entry برای سناریو، نمایش و sensitivity مجازند؛ خروجی آنها production-eligible نیست. ضریب digestibility با سیستم نامشخص را نمی‌توان به SID/AID تبدیل کرد.

### داده ایران
داده‌های واردشده از Evonik/Feedipedia/NASEM، priorهای جهانی/منطقه‌ای‌اند و ماتریس نماینده ایران نیستند. قالب جمع‌آوری COA/NIR و lot assay موجود است؛ آزمایش واقعی ایران طبق برنامه در مرحله پایانی انجام می‌شود.

## 7) فرمولاسیون و تحلیل جیره

LP baseline با scipy HiGHS شامل mass balance، min/max nutrient constraints، inclusion bounds، نسبت AA و الزام denominator مثبت است. همه ingredient prices باید ارز یکسان داشته باشند. هر nutrient باید metadata واحد/basis/system داشته باشد. Solver در حالت OPERATIONAL تنها `APPROVED_LOT_ASSAY` با provenance same-lot را می‌پذیرد. در حالت SCENARIO، داده دستی و prior پذیرفته می‌شوند اما نتیجه `OPTIMAL_SCENARIO` است.

Independent validator جرم، nutrient supply، ratio، inclusion bounds و rounding را جداگانه محاسبه می‌کند. Manufacturing gate نیز batch size، scale increment، micro-dose و mixer CV را کنترل می‌کند. این‌ها محاسبات پایه‌اند و جایگزین اتصال به PLC/تجهیزات یا آزمون واقعی کارخانه نیستند.

## 8) SafeForm و سیاست انتشار

SafeForm فقط وقتی `PASS_WITHIN_CONFIGURED_RULES` می‌دهد که برای تمام آنالیت‌های اجباری:
- قاعده معتبر با حوزه قضایی، منبع، نسخه و تاریخ اثر وجود داشته باشد؛
- قاعده منقضی یا متعارض نباشد؛
- مشاهده آزمایشگاهی با واحد یکسان وجود داشته باشد؛
- مقدار مشاهده‌شده از حداقل/حداکثر تنظیم‌شده خارج نباشد.

این وضعیت فقط در چارچوب قواعد پیکربندی‌شده است و خودبه‌خود گواهی قانونی ایران نیست.

`decision_policy.py`:
- `developer_handoff_decision`: کنترل داخلی کد، داده، provenance، regression و manifest؛
- `production_release_decision`: کنترل آزمایشگاه ایران، فارم، کارخانه، قواعد ایمنی محلی و تأیید متخصص.

## 9) آزمون‌ها و دامنه نتیجه

نسخه 1.1.0 شامل 276 آزمون خودکار موفق است. Coverage در محیط فعلی 92% از 1,595 statement است. `validate_bundle.py` تعداد ردیف‌ها، شناسه منبع، نسخه آرین، کلیدهای یکتا و hash فایل‌ها را کنترل می‌کند. تست‌های مصنوعی اعتبار زیستی ایجاد نمی‌کنند.

## 10) گیت‌های باقی‌مانده پس از تحویل

1. دریافت COA/NIR واقعی مواد اولیه ایران و تأیید واحد/basis/system.
2. آزمون مقایسه‌ای فارم و تنظیم مدل رشد تحقق‌یافته.
3. آزمون بچ، میکرو‌دوزینگ، یکنواختی میکس و پلت در کارخانه.
4. تأیید نهایی دامپزشک/متخصص تغذیه برای اهداف و شرایط محلی.
5. دریافت نسخه جدیدتر/تأیید رسمی کاتالوگ آرین در صورت انتشار revision جدید و رفع ابهام سنی جدول‌ها.
6. دریافت سند عددی vitamin/trace mineral از Hubbard در صورت نیاز به پروفایل اختصاصی کامل.

این موارد در این مرحله به‌عنوان گیت‌های اعتبارسنجی پایانی ثبت شده‌اند و برای شروع کدنویسی مانع نیستند.


## بازبینی v1.3 — اقتصاد چندهدفه و بازار مواد اولیه

- LP تک‌جوابی به چند اجرای LP با objectiveهای مجزا و cost cap گسترش یافت. hard nutrient constraints در تمام گزینه‌ها حفظ می‌شوند.
- هزینه واقعی هر کیلو از objective_value جدا شده تا در گزینه Premium، مقدار تابع هدف منفی/کیفی به‌اشتباه به‌عنوان قیمت گزارش نشود.
- target price/kg و total batch budget به قید سقف هزینه تبدیل می‌شوند؛ infeasible بودن بودجه با گزارش حداقل هزینه feasible پاسخ داده می‌شود و نیازهای پرنده relax نمی‌شوند.
- قیمت‌های دستی، supplier offers و market references از ماتریس nutrient جدا و versioned هستند.
- ITPNews قیمت indicative است؛ برای exact variant، grade، supplier و availability جایگزین COA/quote واقعی نمی‌شود.
- در نبود داده قیمت برای ماده اجباری/فعال، cost optimization block می‌شود؛ قیمت صفر impute نمی‌شود.
- مواد ناموجود از candidate set حذف و کل جیره دوباره حل می‌شود.
- گزینه Premium بدون شاخص کیفیت تأییدشده تولید نمی‌شود؛ «گران‌تر» به‌معنی «کیفیت بهتر» فرض نمی‌شود.
- Stochastic/chance-constrained formulation تا زمان جمع‌آوری توزیع و covariance واقعی مواد اولیه پیاده‌سازی نشده است؛ robustness فعلی deterministic است.
