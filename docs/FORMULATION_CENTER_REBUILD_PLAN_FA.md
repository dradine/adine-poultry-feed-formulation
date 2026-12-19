# بازسازی مرکز فرمولاسیون آدینه — نقشه اجرایی و تحویل بین‌جلسه‌ای

تاریخ: ۱۴۰۵/۰۹/۲۶ (۲۰۲۶-۱۲-۱۷)
دامنه: فقط جوجه گوشتی (Broiler)
شاخه کاری: `feature/formulation-center-workbench-2026-12-17`
PR کاری: #8 — Draft، ادغام‌نشده
مرجع کد: شاخه `integration/v1.6.3-engine` در زمان شروع

## ۱. هدف محصول

مرکز فرمولاسیون باید دو مسیر مستقل و قابل تشخیص داشته باشد:

1. **تحلیل جیره موجود (Analyze Existing Formula):** کاربر مواد و درصدهای واقعی جیره را وارد می‌کند؛ موتور فقط آنالیز می‌کند و هیچ تغییری در درصدها نمی‌دهد.
2. **ساخت جیره جدید (Build New Formula):** کاربر سویه، جنس، سن، وزن هدف، فاز، استاندارد، قیمت/بودجه، مواد مجاز و موجودی را تعیین می‌کند؛ موتور یک یا چند Candidate تولید می‌کند.

هر دو مسیر از رجیستری منابع، نیازمندی‌های سویه، ماتریس مواد اولیه، قیمت، منشأ داده و اعتبارسنج مستقل استفاده می‌کنند، اما قرارداد عملیاتی آن‌ها یکی نیست.

## ۲. اصول غیرقابل مذاکره

- دامنه فعلی فقط جوجه گوشتی است.
- NASEM 2026 نسخه کاری ثبت‌شده در مخزن، مرجع اصلی در جای خالی استاندارد اختصاصی سویه است.
- توصیه رسمی Ross/Cobb/Hubbard/Arbor Acres در دامنه دقیق خودش بر fallback عمومی اولویت دارد؛ تعمیم بین سویه/جنس/سن ممنوع است.
- Analyze Exact Formula نباید درصدها را نرمال، اصلاح یا بهینه کند.
- Re-optimize تنها عملیاتی است که اجازه تغییر درصدها را دارد.
- هر مقدار ماده مغذی باید unit، basis، digestibility/energy system و provenance معتبر داشته باشد.
- ماتریس محموله و قیمت از سرور و lot tenant-scoped حل می‌شود؛ داده client مرجع علمی یا قیمت نهایی نیست.
- سیاست مصرف ماده در تحلیل جیره موجود گزارش می‌شود، اما تحلیل را با تغییر فرمول متوقف یا اصلاح نمی‌کند؛ خروج از محدوده باید آشکار گزارش شود.
- Candidate، حتی با اعتبارسنج موفق، مجوز تولید/تغذیه نیست؛ `production_eligible=false` حفظ می‌شود.
- هیچ پلن پولی، ارتقای پولی یا migration روی Supabase زنده بدون گیت و تأیید جداگانه انجام نمی‌شود.

## ۳. قرارداد مسیر تحلیل جیره موجود

API موجود: `POST /v1/rations/analyze`
مدل ورودی: `RationAnalysisRequest`
موتور: `adineh.engine.analyze`

ورودی اصلی:
- مشخصات سویه/پروفایل و نسخه منبع
- سن، جنس، فاز و وزن هدف/فعلی
- شناسه lot هر ماده
- inclusion fraction برای تمام مواد؛ مجموع باید 1.0 باشد
- requirement rows با provenance و metadata کامل

مرز اعتماد:
- API احراز هویت tenant و نقش owner/nutritionist را الزام می‌کند.
- `resolve_request_requirements` ماتریس آنالیز تأییدشده و قیمت معتبر lot را از backend می‌گیرد.
- داده آزمایشگاهی و قیمت ارسالی از کلاینت به‌عنوان منبع معتبر پذیرفته نمی‌شود.
- inclusionهای تحلیل‌شده ثابت می‌مانند؛ عدم تعادل جرمی رد می‌شود و auto-normalization ممنوع است.
- هزینه هر کیلو و سهم هزینه هر ماده با یک واحد پول مشترک گزارش می‌شود.
- وضعیت سیاست مصرف هر ماده به صورت WITHIN_POLICY / OUTSIDE_POLICY / NO_APPROVED_POLICY / AMBIGUOUS_POLICY گزارش می‌شود؛ خروج از policy به‌صورت هشدار است و مقدار واردشده تغییر نمی‌کند.

محدودیت‌های فعلی این مسیر:
- برای گزارش هزینه، lot باید قیمت معتبر و جاری داشته باشد.
- برای ماتریس، lot و COA و cohort آنالیز باید تأیید شده باشد.
- UI در حال حاضر برای آرین از Proxy استفاده نمی‌کند؛ تا زمانی که قرارداد proxy کامل و صریح نشده، آن را مسدود نگه می‌دارد.
- این تحلیل هنوز همه گزارش‌های مشتق‌شده مثل سهم هر ماده در هر nutrient، margin نسبت به حد پایین/بالا، و گزارش اختلاف با استانداردهای چندگانه را در UI نمایش نمی‌دهد.

## ۴. قرارداد مسیر ساخت جیره جدید

مسیر نهایی باید از موتور v1.6.3 استفاده کند، اما تغییر default از Legacy فقط بعد از parity/golden tests مجاز است.

سناریوهای مورد انتظار:
- Economic Least-Cost: کمترین قیمت با حفظ قیود سخت تغذیه‌ای و ingredient-use policy.
- Balanced: هدف تغذیه‌ای/کیفی مشخص و مستند؛ نه صرفاً گران‌تر.
- Premium/Professional: کیفیت مواد با شاخص‌های معتبر و سقف قیمت/افزایش هزینه صریح.
- User Budget: سقف هزینه هر کیلو یا کل بچ؛ اگر infeasible باشد، پاسخ infeasible، نه تضعیف پنهان نیازهای پرنده.
- Availability-aware: حذف ماده ناموجود و حل مجدد کل جیره؛ جایگزینی یک‌به‌یک یا kilogram-for-kilogram ممنوع.

خروجی هر Candidate باید شامل ترکیب، هزینه، nutrient supply، margin، محدودیت‌های فعال، هشدارها، provenance، نسخه solver و نتیجه independent validation باشد.

## ۵. Manual Workbench

عملیات مستقل:
- Analyze Exact Formula: فرمول ثابت، فقط تحلیل.
- Re-optimize Formula: حل مجدد با قیود معتبر.
- Add/Remove/Replace Ingredient: تغییر مجموعه مواد و حل مجدد.
- Lock Inclusion / Force Ingredient / Set Min-Max: با reason، نقش و audit event.
- Manual matrix/price override: فقط SCENARIO تا زمان بازبینی.
- Infeasibility diagnosis: تشخیص تعارض بدون relax خودکار قید.
- مقایسه نسخه اصلی و نسخه ویرایش‌شده، بدون overwrite کردن draft قبلی.

## ۶. ترتیب اجرای اصلاحات

A. مرکز فرمولاسیون دو مسیره و اتصال کامل Analyze Existing Formula.
B. آزمون API، exact inclusion preservation، قیمت و policy assessment؛ رفع هر شکست CI.
C. اتصال ساخت جیره به v1.6.3 پس از parity عددی و golden fixtures.
D. Multi-Scenario اقتصادی/متعادل/حرفه‌ای با داده واقعی server-side.
E. Manual Workbench و re-optimize، lock، remove/replace و infeasibility.
F. گزارش کامل nutrient/margin/cost/price sensitivity.
G. Multi-Blend، Robust، Procurement، Stock Projection و Mixing Sheet به داده‌های نسخه‌دار و عملیاتی.
H. اعتبارسنجی ماتریس‌های سویه/جنس/سن/فاز، کاتالوگ‌های breeder، آزمون گرد کردن و تست end-to-end.
I. بازبینی علمی، امنیتی، موبایل/offline و release gate؛ Stage 9 تا بسته‌شدن گیت‌های Stage 8 آغاز نشود.

## ۷. تغییرات این tranche

- UI صفحه فرمولاسیون دارای انتخاب روشن بین «تحلیل جیره موجود» و «ساخت جیره جدید» شده است.
- مسیر تحلیل دستی به `/v1/rations/analyze` متصل شده و درصدهای کاربر را بدون normalization ارسال می‌کند.
- کنترل جمع درصدها در UI و موتور انجام می‌شود.
- گزارش هزینه هر کیلو و breakdown هزینه مواد در موتور تحلیل اضافه شده است.
- گزارش policy مصرف ماده به خروجی تحلیل اضافه شده و deviation بدون تغییر inclusion نمایش داده می‌شود.
- endpoint تحلیل به owner/nutritionist محدود شده است.
- آزمون‌های regression برای حفظ inclusion، هزینه و mass-balance اضافه شده‌اند.
- effectهای تغییر سویه/سن/جنس/فاز/وزن، نتیجه و درصدهای تحلیل قبلی را پاک می‌کنند تا داده کهنه نمایش داده نشود.
- CI و Stage 8 database workflow برای شاخه‌های feature/integration توسعه‌ای قابل اجرا شده‌اند.

## ۸. گیت‌های باز

- CI کامل PR #8 هنوز باید PASS شود؛ وضعیت هر run باید از GitHub Actions خوانده شود.
- UI تحلیل هنوز باید در مرورگر/Playwright از نظر RTL، ورود درصدها، جمع ۱۰۰٪، پیام خطا و خروجی واقعی بررسی شود.
- گزارش تحلیل باید به تفکیک مواد مغذی و cost contributions کامل‌تر شود.
- مسیر ساخت جیره هنوز Legacy پیش‌فرض دارد و v1.6.3 فقط preview است؛ این وضعیت تا parity تغییر نمی‌کند.
- API چندسناریویی و robust فعلی در محیط production به‌دلیل ورودی synthetic/client-side مسدود است؛ اتصال server-side و snapshot-based هنوز انجام نشده است.
- جایگزینی مواد و Manual Workbench هنوز در UI کامل نیست.
- داده عملیاتی lot/COA/price/tenant و release approval همچنان شرط استفاده عملیاتی است.

## ۹. منابع canonical داخل مخزن

- `NASEM2026_user_provided_working_copy.pdf`
- `Adineh_RnD_Continuity_v0_8_DOWNLOAD_2.7z`
- `Adineh_Developer_Handoff_v0_8_DOWNLOAD_2.7z`
- `Adineh_Internal_Research_Engine_v1_1_Final.zip`
- `backend/vendor/adineh_v163/package/core_engine/docs/USER_WORKFLOW_V1_6_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/API_CONTRACT_V1_6_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/MULTI_SCENARIO_FORMULATION_SPEC_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/AVAILABILITY_AND_SUBSTITUTION_FA.md`

## ۱۰. تداوم کار

هر جلسه بعدی ابتدا این سند، PR #8، آخرین commit شاخه و GitHub Actions را بررسی کند. از بازگشت به معماری قدیمی، شروع مجدد از صفر، ادغام عجولانه با main، یا ادعای تکمیل بدون CI و تست سرتاسری خودداری شود.


## ۱۱. به‌روزرسانی اجرایی — Multi-Scenario tranche

پس از تکمیل مسیر تحلیل، API ساخت چندسناریویی به‌صورت زیر اضافه شد:

- Endpoint: `POST /v1/rations/formulate/multi-scenario`
- Schema: `MultiScenarioFormulationRequest`
- Engine: `adineh_v163.multi_scenario.generate_multi_scenario_formulations`
- ورودی مواد و قیمت از همان مرز احراز‌شده و lot-resolved سمت سرور عبور می‌کند.
- سقف قیمت هر کیلو و بودجه کل بچ، قید سخت‌اند؛ برای بودجه کل، وزن بچ الزامی است.
- مواد ناموجود به‌صورت صریح از مجموعه مواد حذف می‌شوند و کل جیره از ابتدا حل می‌شود؛ جایگزینی یک‌به‌یک وجود ندارد.
- گزینه اقتصادی کم‌هزینه، گزینه متعادل مبتنی بر تنوع تأمین (در صورت امکان و با سقف premium) و گزینه حرفه‌ای فقط در صورت وجود کیفیت/پروفایل سطح بالاتر تأییدشده گزارش می‌شوند.
- اگر شاخص کیفیت یا پروفایل سطح بالاتر تأییدشده وجود نداشته باشد، گزینه Premium با وضعیت NOT_CONFIGURED گزارش می‌شود؛ موتور کیفیت را حدس نمی‌زند.
- در این نسخه availability به‌صورت پیش‌فرض IGNORE است؛ فقط مواد صریحاً علامت‌خورده به‌عنوان ناموجود حذف می‌شوند. قیمت بازار به‌تنهایی موجودی انبار نیست.
- UI دارای فیلد سقف قیمت، بودجه بچ، وزن بچ و انتخاب مواد ناموجود شده است.
- آزمون schema برای بودجه، وزن بچ، شناسه ماده ناموجود و منع synthetic اضافه شده است.
- آزمون orchestration endpoint با ورودی‌های server-resolved mock اضافه شده است؛ آزمون solver واقعی در بسته v1.6.3 موجود است و باید در CI جاری سبز شود.

## ۱۲. وضعیت اعتبارسنجی آخرین تغییرات

آخرین commit توسعه‌ای ثبت‌شده هنگام این یادداشت:
`efd91b0aec9d04d1bc551ec0cb70a2d3ecaa0d66`

مواردی که باید از CI خوانده و تأیید شوند:
- Root CI: backend tests، frontend typecheck/build، browser tests، archive integrity.
- Stage 8: migration replay، pgTAP، inventory race و backup/restore محلی.
- Vendor v1.6.3: package manifest، runtime compile، unit tests، ingredient bank و API image build.

تا پایان این اجراها، هیچ ادعای PASS نهایی ثبت نمی‌شود.


## ۱۳. تکمیل فازهای پرورش بر اساس کاتالوگ‌های رسمی

بازبینی منابع رسمی نشان داد که فازهای خوراک و مرزهای سنی را نباید در کل سویه‌ها یکسان hard-code کرد:

- **Ross 308 Nutrition Specifications 2022:** جدول ۱ برای بازار حداکثر ۲ کیلوگرم، Starter روز ۰–۱۰، Grower روز ۱۱–۲۴ و Finisher از روز ۲۵ تا بازار را تعریف می‌کند. جدول ۲ برای وزن هدف ۲ تا ۳٫۵ کیلوگرم Finisher 1 و Finisher 2 جدا دارد؛ جدول ۳ برای وزن بالاتر از ۳٫۵ کیلوگرم Finisher 3 را نیز تفکیک می‌کند. سند، تفاوت هدف بازار، جنسیت و شرایط تولید را بخشی از انتخاب برنامه می‌داند.
- **Cobb500 Performance & Nutrition Supplement 2022:** برای بازار متوسط/درشت، Starter روز ۰–۱۲، Grower 1 روز ۱۳–۲۸، Grower 2 روز ۲۹–۳۹، Finisher 1 روز ۴۰–۴۹ و Finisher 2 پس از روز ۵۰ تعریف شده است. برای بازار کوچک، دوره‌ها متفاوت‌اند: Starter روز ۰–۸، Grower 1 روز ۹–۱۸، Grower 2 روز ۱۹–۲۸ و Finisher پس از روز ۲۹.
- **Hubbard Efficiency Plus Broiler Guide 2022:** توصیه‌ها بر مبنای g/kg به ازای ۱۰۰۰ kcal ME گزارش شده‌اند. برای وزن کشتار ۱٫۸–۲٫۲ کیلوگرم، Starter روز ۰–۱۰، Grower روز ۱۰–۲۲ و Finisher از روز ۲۲ تعریف شده؛ برای وزن ۲٫۲–۳ کیلوگرم، Finisher 1 روز ۲۲–۳۸ و Finisher 2 از روز ۳۸ به بعد جدا می‌شود.
- **Indian River Broiler Management Handbook 2025** موجود در Personal Library: Starter حداقل ۱۰ روز، Grower معمولاً ۱۰–۱۴ روز و Finisher عموماً پس از ۲۵ روز توصیف شده است. Pre-Starter فقط به‌عنوان گزینه تغذیه‌ای متراکم در شرایط افت وزن ۷ روزه مطرح می‌شود؛ جدول عمومی و مستقل نیازهای Pre-Starter ارائه نشده است.

نتیجه محصولی:
- انتخاب فاز به‌صورت گزینه‌های مستقل Starter، Grower، Grower 1/2، Finisher و Finisher 1/2/3 در UI قابل انتخاب است.
- Pre-Starter قابل انتخاب است اما فقط با profile منبع‌دار و تأییدشده برای همان strain/sex/age/market فعال می‌شود.
- روزهای fed از نام فاز حدس زده نمی‌شوند؛ resolver باید همان profile و دامنه سنی را پیدا کند. اگر پوشش وجود ندارد، fail-closed.
- برای Hubbard باید واحدهای g/kg per 1000 kcal ME و نسبت‌ها با انرژی حفظ شوند؛ تبدیل ضمنی به g/kg جیره ممنوع است.
- این منابع برای ساخت/بازبینی profile و mapping هستند؛ تا زمان ingest، بازبینی منبع، ثبت locator/version/hash و approval، اعداد آن‌ها به‌صورت خودکار وارد دیتابیس عملیاتی نمی‌شوند.

منابع رسمی:
- Ross: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf
- Cobb: https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf
- Hubbard: https://www.hubbardbreeders.com/media/broiler_guide_efficiency_plus_en_20220325_ld.pdf
- Indian River Handbook: Personal Library file `Aviagen-IR-Broiler-Handbook-EN.pdf`


## ۱۴. نتیجه CI و Stage 8 — ۲۰۲۶-۱۲-۱۷

آخرین commit تأییدشده برای این tranche:
`e8d7c7fcc2cb6accd1dbdba474c73c50a558769a`

نتایج GitHub Actions:
- Adineh CI / push run 3594: **SUCCESS**
  - Archive and scientific asset integrity: PASS
  - Backend tests: PASS
  - OpenAPI export and verification: PASS
  - Compose validation: PASS
  - Production API image build: PASS
  - Hardened API container smoke test: PASS
  - Frontend dependency audit: PASS
  - PWA build and browser verification: PASS
- Vendor v1.6.3 validation / push run 1140: **SUCCESS**
- Stage 8 inventory DB verification / push run 528: **SUCCESS**
- Stage 8 inventory DB verification / PR run 532: **SUCCESS**
  - Local Supabase migration replay and pgTAP: PASS
  - Independent-session inventory reservation/consumption race checks: PASS
  - Local PostgreSQL backup/restore round-trip: PASS

این نتایج فقط CI و محیط محلی تازه را تأیید می‌کنند؛ جایگزین backup/restore دیتابیس زنده، تست tenant واقعی، تأیید COA/lot واقعی، بازبینی محتوایی تمام منابع یا release approval نیستند. بنابراین Stage 8 پذیرش عملیاتی نهایی نشده و `production_eligible=false` باقی می‌ماند.

## ۱۵. گام بعدی مصوب

مرحله بعدی، ساخت API و UI کامل Manual Workbench است:
- انتخاب نسخه پایه و نگهداری immutable؛
- حذف/افزودن/جایگزینی مواد با lot-resolved inputs؛
- lock inclusion و ingredient bounds؛
- Analyze Exact Formula و Re-optimize مستقل؛
- reason و role-based authorization برای هر override؛
- audit log و مقایسه نسخه اصلی/ویرایش‌شده؛
- infeasibility diagnosis بدون relax خودکار قید؛
- ثبت هر اجرای جدید به‌صورت engine-run snapshot مستقل.

سپس باید گزارش تفصیلی nutrient margins/ratio/cost contribution، price sensitivity و actual availability/stock integration تکمیل شود.


## ۱۰. الزام تداوم کار و انتشار قابل مشاهده در برنامه اصلی

این نقشه معماری، همراه با `docs/CHAT_CONTINUITY_AND_LIVE_RELEASE_RULES_FA.md` و فایل ریشه `AGENTS.md`، مرجع الزام‌آور تمام چت‌ها و عامل‌های بعدی است. پیش از هر تغییر باید هر سه سند خوانده شوند.

- معماری محصول فقط دو مسیر اصلی دارد: «تحلیل جیره موجود» و «ساخت جیره جدید». جزئیات موتور، provenance، منابع، کنترل‌های علمی، inventory و اعتبارسنجی پشت صحنه می‌مانند؛ ساده‌سازی UI به معنی حذف هیچ gate نیست.
- هیچ عامل مجاز نیست از خود معماری، جریان کار، صفحه اصلی یا مدل علمی جایگزین بسازد. توسعه قابلیت‌ها فقط در چارچوب مراحل A تا I و قراردادهای canonical موتور انجام می‌شود.
- تغییر فقط وقتی تکمیل است که در شاخه فعال استقرار ادغام، در سرویس‌های اصلی deploy و از URL عمومی برنامه با آزمون مرتبط تأیید شده باشد. PR باز، CI در حال اجرا یا commit در شاخه feature به معنی انتشار نیست.
- هر جلسه باید handoff تازه شامل commit، PR، CI، deployment و نتیجه آزمون زنده ثبت کند و وضعیت قدیمی را به‌عنوان وضعیت جاری بازگو نکند.
