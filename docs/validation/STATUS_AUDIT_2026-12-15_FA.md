# ممیزی وضعیت پروژه آدینه — ۱۵ دسامبر ۲۰۲۶

## مبنای بررسی
- مخزن: `dradine/adine-poultry-feed-formulation`
- شاخه کاری: `fix/precision-aware-batch-validation-2026-12-10`
- HEAD بررسی‌شده پیش از این سند: `bb6af5d9e21f5de036c757d984e221e72e54b173`
- PR: #6، باز و Draft؛ ادغام نشده است.
- Base فعلی PR: `integration/v1.6.3-engine` (نه `main`).
- آخرین Root CI روی HEAD فوق: run `49414559400`، SUCCESS؛ jobهای archive/scientific asset integrity، backend/API image و frontend/PWA/offline browser همگی موفق.
- آخرین Vendor workflow روی همان HEAD: run `49414551180`، SUCCESS؛ jobهای Supabase local migration check و vendor/test موفق.
- CI موفق، فقط آزمون‌های خودکار روی همان commit را تأیید می‌کند؛ تأیید علمی/میدانی یا مجوز production نیست.

## اصلاحات و قابلیت‌های قابل مشاهده در شاخه
- اعتبارسنجی مستقل پس از گردکردن بچ و تفکیک `PASS_MASS_ONLY` از قبولی تغذیه‌ای.
- هم‌راستاسازی تحلیل مواد مغذی و هزینه با inclusion گرد‌شده، همراه با نگهداری خروجی خام برای ردیابی.
- fail-closed برای مبناها و سیستم‌های انرژی/هضم‌پذیری ناسازگار؛ unknown nutrient به‌عنوان صفر فرض نمی‌شود.
- محافظت در برابر پروفایل‌های مکمل `added_supplement_specs` تا زمان پیاده‌سازی دوزدهی premix.
- رجیستری نسخه موتور و preflight برای جلوگیری از اجرای نسخه ثبت‌نشده/blocked.
- اصلاح نگاشت basis و digestibility در مسیر مستقل Indian River با آزمون رگرسیون.
- تفکیک بانک پژوهشی مواد اولیه از مواد واجد شرایط حل‌گر؛ ۹ variant کنجاله سویا و داده‌های پژوهشی همچنان solver-ineligible هستند.
- کنترل manifest، ZIP، overlay و مهاجرت‌ها در CI.

## محدودیت‌ها و موانع باقیمانده
1. داده‌های عملیاتی واقعی lot-level شامل COA/assay معتبر برای مواد و مکمل‌ها هنوز باید ثبت و تأیید شوند؛ fixture مصنوعی جایگزین داده آزمایشگاهی نیست.
2. PriceBook واقعی، تاریخ‌دار و متصل به lot/شرایط تحویل برای تمام مواد منتخب وجود ندارد؛ قیمت‌های عمومی فقط سناریوی حساسیت‌اند.
3. پروفایل‌های نیازمندی سویه × جنس × سن × وزن بازار هنوز کامل و approved نیستند. سناریوهای LP چند سویه از ماتریس مصنوعی استفاده می‌کنند و اعتبار جیره تجاری را اثبات نمی‌کنند.
4. adapter اختصاصی/تأیید basis برای Hubbard Efficiency Plus، Arian و Indian River باید در دامنه‌های مربوط تکمیل و جداگانه اعتبارسنجی شود؛ عدم fallback ضمنی برای Ross 308 AP، Ross 708 و Hubbard EDGE حفظ شود.
5. مدل کامل premix، ویتامین/مینرال/آنزیم، غلظت، دوز، حداقل توزین و اعتبارسنجی پس از گردکردن هنوز مانع تولید است.
6. آزمون واقعی staging با احراز هویت، دو tenant، RLS، persistence، API/UI و outbox/offline sync هنوز باید اجرا شود. CI migration روی Supabase محلی تازه، معادل migration روی پروژه زنده نیست.
7. آزمون کارخانه‌ای با گام باسکول، اندازه بچ، ترتیب افزودن، میکرودوزینگ، یکنواختی اختلاط و نمونه‌برداری لازم است.
8. اعتبارسنجی مستقل فارم با داده طولی و holdout، و تأیید متخصص تغذیه طیور لازم است.
9. آزمون پذیرش روی دستگاه واقعی (به‌ویژه Safari/iOS و Android)، استقرار staging/production، observability و بار واقعی هنوز گیت‌های جداگانه‌اند.

## تصمیم انتشار
- وضعیت CI/بسته vendor در HEAD بررسی‌شده: PASS.
- وضعیت علمی/داده‌ای و پذیرش میدانی: INCOMPLETE.
- وضعیت انتشار: **RESEARCH/BETA — PRODUCTION NO-GO**.
- `production_eligible=false` باید حفظ شود.
- موتور قدیمی حذف نشود.
- هیچ migration روی Supabase زنده و هیچ ارتقای approval/solver eligibility صرفاً بر اساس CI انجام نشود.
- PR #6 تا بستن گیت‌های علمی، داده‌ای، staging و کارخانه‌ای Draft بماند.

## ترتیب کار بعدی
1. تکمیل و بازبینی مستقل پروفایل‌های breeder برای هر سویه/جنس/فاز/وزن با source locator، واحد، basis، energy system و digestibility system.
2. تکمیل ماتریس مواد و مکمل‌ها با داده هم‌lot و سیاست مصرف منبع‌دار.
3. پیاده‌سازی premix/microdosing و آزمون مستقل حل‌گر و validator.
4. ساخت PriceBook تاریخ‌دار و سناریوهای اقتصادی مبتنی بر داده قابل ردیابی.
5. اجرای staging E2E با دو tenant و آزمون قطع/وصل آفلاین.
6. آزمون کارخانه و holdout فارم، سپس بازبینی مستقل و تصمیم release.

این سند یک checkpoint ممیزی است و ادعای رفع گیت‌های باز را ندارد.


## اصلاح مورد ۱ — خطای دامنه سنی Hubbard Efficiency Plus (2026-12-15)

### منبع مرجع و خطای قطعی
- منبع رسمی: Hubbard Efficiency Plus Broiler Guide and Nutrient Specifications, 2022، صفحه PDF 8، بخش 5.2.
- نشانی رسمی: https://www.hubbardbreeders.com/media/broiler-guide-efficiency-plus-en-20220503-ld.pdf
- جدول رسمی صریحاً دو دامنه جدا دارد:
  - بازار 1.8–2.2 kg: Finisher از روز 22 تا پایان؛ Finisher 2 ندارد.
  - بازار 2.2–3.0 kg: Finisher روزهای 22–38 و Finisher 2 از روز 38 تا پایان.
- نسخه قبلی سازنده داده، دامنه «22-end» را برای هر دو بازار تولید می‌کرد. در نتیجه 22 ردیف بازار سنگین برای 22 ماده مغذی دامنه نادرست داشتند؛ از روز 39 به بعد resolver با دو فاز هم‌پوشان مواجه می‌شد و به‌درستی نمی‌توانست یک فاز یکتا انتخاب کند.

### اصلاح انجام‌شده
- منطق سازنده `build_breeder_specs.py` اصلاح شد: فقط برای بازار 2.2–3.0 kg، فاز FINISHER برابر 22–38 ساخته می‌شود؛ بازار 1.8–2.2 kg همچنان 22-end می‌ماند.
- هر 22 ردیف در `breeder_nutrition_specs.csv` و `breeder_nutrition_specs_generated.csv` اصلاح شد.
- در هر دو فایل، `age_min_day=22` و `age_max_day=38` ثبت شده است.
- آزمون regression برای ME، DIG_LYS، TOTAL_LYS و CRUDE_PROTEIN اضافه شد:
  - روز 37: فقط FINISHER.
  - روز 38: هر دو بازه چاپ‌شده شامل این روزند؛ resolver باید ambiguity را اعلام کند و حدس نزند.
  - روز 39: فقط FINISHER2 در بازار سنگین.
  - روز 39 در بازار سبک: همچنان FINISHER.
- همان regression در تست فعال برنامه و تست بسته مستقل v1.6.3 ثبت شده است.

### اعتبارسنجی
- بازبینی مستقل CSV اصلاح‌شده: 22 از 22 ردیف بازار سنگین FINISHER دارای 22–38 و حد بالای 38 هستند.
- آزمون منطقی دامنه‌های سن روی داده اصلاح‌شده: هر چهار حالت روز/بازار مطابق دامنه مرجع.
- Vendor CI run `49510840910`: **SUCCESS**.
  - Active isolated runtime: **960 passed**.
  - Core engine: **484 passed**.
  - Iran ingredient bank: **5 passed**.
  - Bundle validator و manifest: **PASS**؛ 277 فایل در manifest هسته.
  - Docker production API image: **PASS**.
  - تمام migrationها و seedها روی Supabase محلی تازه: **PASS**؛ این آزمون، migration روی پروژه زنده نیست.
- Vendor-generated package و runtime در commit `d46b89c89a18570402834d3771241a0bef68e2aa` ثبت شده‌اند.

### مرز اصلاح
این اصلاح خطای جدول Hubbard را برطرف می‌کند و اتصال resolver به داده اصلاح‌شده را در تست‌های vendor پوشش می‌دهد. روز 38 عمداً مبهم باقی می‌ماند، چون منبع رسمی هر دو بازه را شامل 38 چاپ کرده و بدون سند تکمیلی نباید مرز را به‌صورت قراردادی به یکی از فازها نسبت داد. این اصلاح به‌تنهایی تأیید پروفایل، دوز مکمل‌ها، مجوز تولید یا Production GO ایجاد نمی‌کند.


## اصلاح مورد ۲ — سخت‌سازی دستور زبان واحد نسبت مواد مغذی به انرژی (2026-12-15)

### یافته ممیزی
- در مسیر backend/src/adineh/engine_v163_adapter.py تابع _ratio_scale، واحد نسبت به‌صورت پیشوندی بررسی می‌شد: وجود g/1000kcal و تطبیق احتمالی پسوند شناخته‌شده کافی بود.
- در نتیجه واحدهایی با پسوند یا مخرج اضافه، مانند g/1000 kcal ME/kg یا متن اضافی پس از ME، می‌توانستند از بررسی اولیه عبور کنند؛ این رفتار با اصل fail-closed برای واحدهای علمی سازگار نبود.
- این نقص به معنی اثبات جیره اشتباه در خروجی‌های فعلی نیست؛ اما یک ورودی بدساختار می‌توانست به مرحله ساخت قیود برسد و باید پیش از LP رد شود.

### اصلاح
- دستور زبان واحد اکنون دقیق و بسته است: نماد جرم/1000kcal و در صورت درج برچسب، فقط سیستم انرژی متناظر از مجموعه ME، AME، AMEn یا NE پذیرفته می‌شود.
- فاصله و زیرخط فقط جداکننده ظاهری‌اند و پیش از تطبیق حذف می‌شوند؛ هر متن اضافی، مخرج دوم، پسوند ناشناخته یا برچسب متناقض رد می‌شود.
- برچسب انرژی همچنان باید با energy_system و فراداده مخرج انرژی در هر ماده اولیه سازگار باشد.
- آزمون‌های رگرسیون برای چهار واحد بدساختار و سه نمایش معتبر (با فاصله، زیرخط و بدون پسوند چاپی) اضافه شدند.

### اعتبارسنجی
- Root CI روی Commit b71292f9192391583e4bf84b7ed19d8de3989c67: SUCCESS؛ Backend tests، OpenAPI، Docker production API image و smoke test کانتینر، Frontend/PWA و offline browser و archive/scientific asset integrity موفق شدند.
- Vendor workflow run 49515658175: SUCCESS.
  - Active isolated runtime: 968 passed.
  - Core engine: 484 passed.
  - Iran ingredient bank: 5 passed.
  - Manifest: 277 files PASS؛ bundle/transfer validation PASS.
  - Docker production API image: PASS.
  - تمام migrationها و seedها روی Supabase محلی تازه: PASS.
- تغییرات کد و آزمون در Commitهای 58f23271c72cd97775e38cded20d38b97e235e36 و b71292f9192391583e4bf84b7ed19d8de3989c67 ثبت شدند.

### مرز اصلاح
این اصلاح فقط دستور زبان واحد نسبت انرژی را سخت‌گیرانه می‌کند. هنوز باید ماتریس LP و اعتبارسنج مستقل را با آزمون‌های خصمانه، نسبت‌های حداقل/حداکثر، داده‌های با واحدهای متفاوت و اثر گردکردن بررسی کرد. CI موفق به‌تنهایی مجوز production یا تأیید علمی همه پروفایل‌ها نیست.


## اصلاح مورد ۳ — یکپارچگی بانک مواد اولیه و provenance داده‌های پژوهشی (2026-12-15)

### یافته‌های ممیزی و اصلاحات داده
1. **سیستم انرژی برای Gross Energy:** در 13 مشاهده GE، تعریف analyte الزام به ثبت سیستم داشت اما energy_system خالی بود. مقدار سیستم به‌صورت صریح GE ثبت شد؛ هیچ‌یک از این رکوردها به داده قابل استفاده برای Solver تبدیل نشد.
2. **شناسه نمونه پودر ضایعات طیور:** شناسه PBM_HIGH_OIL_2024 تاریخ mirror متن کامل را با سال مطالعه اشتباه می‌گرفت. شناسه و نام فارسی/انگلیسی به PBM_HIGH_OIL_IRAN_2011 اصلاح شد. سال 2024 فقط به‌عنوان تاریخ mirror در provenance منبع باقی ماند.
3. **مطالعه قابلیت هضم 2015 — خروس بالغ:** 12 ردیف bioassay مربوط به خروس بالغ با n=12 و 6 تکرار ثبت شده بودند؛ این metadata از گروه جوجه گوشتی منتقل شده بود. هر 12 ردیف به n=16 و 4 تکرار اصلاح شدند. جمعیت، سن/جنس و روش آزمون نیز تفکیک شد:
   - 6 ردیف خروس بالغ intact با برچسب APPARENT/TRUE_INTACT_COCKEREL.
   - 6 ردیف خروس بالغ caecectomized با برچسب مستقل APPARENT/TRUE_CAECECTOMIZED_COCKEREL.
   - جمعیت و روش هر گروه صریحاً از هم جدا شد؛ داده caecectomized دیگر به‌عنوان excreta گروه عمومی یا broiler ثبت نمی‌شود.
4. **تعارض چکیده و Table 2 مقاله 2015:** برای apparent digestibility کنجاله آفتابگردان، چکیده 74.48% و ردیف تفصیلی Table 2 B4 مقدار 74.28% گزارش می‌کند. مقدار تفصیلی Table 2 حفظ شد و اختلاف 0.20 واحد درصد در source_issues.csv ثبت شد؛ دو مقدار با هم میانگین‌گیری یا بی‌صدا جایگزین نشدند.
5. **قفل‌کردن source priors:** در هفت فایل prior شامل Evonik، Feedipedia و NASEM، مجموعاً 447 ردیف، ستون machine-readable solver_eligible=false کنترل می‌شود. برای سه جدول NASEM که این ستون را نداشتند (Appendix C-3 energy، Table 3-1 digestibility و Table 6-1 mineral sources)، evidence_class و solver_eligible=false اضافه شد. نسخه‌های override و package هم‌زمان نگهداری شدند.
6. **سخت‌سازی validator بانک:** کنترل وجود تعریف analyte، system_required، تفکیک گروه ENERGY از AMINO_ACID/DIGESTIBILITY، جلوگیری از duplicate semantic observation، صحت metadata خروس بالغ مطالعه 2015 و غیرعملیاتی‌بودن هر هفت فایل source_priors اضافه شد.

### وضعیت داده پس از اصلاح
- 41 ماده مرجع و 41 variant؛ همه همچنان غیرمجاز برای ورود مستقیم به Solver.
- 35 منبع ثبت‌شده.
- 445 مشاهده پژوهشی؛ هیچ مشاهده‌ای صرفاً به‌خاطر اصلاح metadata واجد شرایط Solver نشد.
- 84 ردیف انرژی حل‌نشده مطالعه 2015 همچنان در قرنطینه باقی ماندند.
- 13 ردیف تعارض/ابهام در source_issues.csv ثبت شده‌اند.
- تمام داده‌های تحقیقاتی، global prior، NIRS و source-prior همچنان solver-ineligible هستند؛ آنالیز lot-level و COA واقعی شرط جداگانه باقی می‌ماند.

### اعتبارسنجی
- Root CI run 49519619421: **SUCCESS**؛ Backend tests، OpenAPI، production API image، smoke test، Frontend/PWA، offline browser و archive/scientific asset integrity موفق شدند.
- Vendor workflow run 49519612837: **SUCCESS**.
  - Active isolated runtime: **968 passed**.
  - Core engine: **484 passed**.
  - Iran ingredient bank: **7 passed**.
  - Manifest: **277 files PASS**؛ bundle/transfer validation PASS.
  - Bank validator: **PASS**؛ 41 ingredient، 445 observation و priorهای NASEM/Evonik/Feedipedia بررسی شدند.
  - Production API image: **PASS**.
  - تمام migrationها و seedها روی Supabase محلی تازه: **PASS**.
  - Vendor-generated package/runtime در commit 41c0c105dc05258c77b7a4592848080e65bab159 ثبت شد.

### مرز اصلاح
این مرحله provenance، طبقه‌بندی و وضعیت غیرعملیاتی داده‌های بانک را سخت‌گیرانه‌تر کرد؛ اما کیفیت واقعی هر lot را اثبات نمی‌کند. داده‌های پژوهشی و priorها هنوز جای COA/assay معتبر همان محموله را نمی‌گیرند و هیچ رکوردی production_eligible نشده است.


## مرحله ۵-الف — هم‌ارزی مرز نسبت در Solver و Validator (2026-12-15)

### یافته
در قید نسبت، LP شرط مخرج را به‌شکل (D \ge D_{min}) اعمال می‌کرد، اما یک مسیر اعتبارسنج مستقل مقدار دقیقاً برابر حداقل را رد می‌کرد. این اختلاف در نقطه مرزی می‌توانست جواب مجاز Solver را در Validator رد کند.

### اصلاح
- شرط مخرج در Validator مستقل و Validator موتور به (D < D_{min}) برای رد تبدیل شد؛ بنابراین برابری با حداقل مجاز پذیرفته می‌شود.
- حداقل و حداکثر نسبت به‌صورت جداگانه حفظ شدند.
- نسخه Core Engine و نسخه Override همگام شدند تا بازسازی خودکار بسته اصلاح را از بین نبرد.
- آزمون‌های مرزی به فایل آزمون مستقل منتقل شدند تا Patch سازگاری runtime با انتهای فایل آزمون تعارض نکند.
- گردش اعمال Patch در CI idempotent شد: Patch فقط وقتی اعمال می‌شود که هنوز اعمال نشده باشد؛ در غیر این صورت وجود امضاهای کد و آزمون‌های لازم بررسی می‌شود.

### آزمون و شواهد
- Runtime test suite: **972 passed**.
- Core Engine test suite: **486 passed**.
- Iran ingredient bank test suite: **7 passed**.
- SQL static validator: PASS.
- Manifest: **278 files PASS**.
- Transfer package validator: PASS.
- Production API Docker image: PASS.
- اجرای تمام migrationها و seedها روی Supabase محلی تازه: PASS.
- Vendor workflow run **49525611038**: SUCCESS.
- Root CI run **49525620021**: SUCCESS.

### محدودیت مرحله
این زیرمرحله فقط هم‌ارزی مرز نسبت و آزمون‌های رگرسیون آن را می‌بندد. ممیزی تابع هدف LP، واحد و ارز قیمت، قیود خطی/غیرخطی، کران‌های مواد، ماتریس تراز جرم، وضعیت‌های infeasible/unbounded، و اعتبارسنجی تغذیه‌ای پس از گردکردن هنوز باید جداگانه تکمیل شوند. بنابراین مرحله پنجم کلی هنوز باز است و این نتیجه به معنی تأیید نهایی موتور یا Production GO نیست.
