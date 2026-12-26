# ممیزی معماری و گیت‌های عملیاتی بخش ساخت جیره
تاریخ ممیزی: ۲۰۲۶-۱۲-۲۶
شاخه بررسی‌شده: `integration/v1.6.3-engine`
PR: #4 — Draft / Open
HEAD بررسی‌شده: `4ce3e2d341f6946403222294a555dc73876cc0cd`

## ۱) اسناد و پروتکل‌های الزامی که بررسی شدند
- `frontend/docs/BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md` — قرارداد محصول ساخت چندگزینه‌ای و گزارش مشتری.
- `backend/docs/STAGE8_NEXT_CHAT_HANDOFF_2026-12-17_FA.md` — وضعیت Stage 8، محدودیت API/DB و پروتکل‌های ایمنی.
- `frontend/src/App.tsx` — workflow فعلی UI و handler ساخت.
- `backend/src/adineh/main.py` — routeها و گیت‌های API.
- `backend/src/adineh/schemas.py` — قراردادهای Pydantic.
- `backend/src/adineh/database.py` — دریافت lot، آنالیز، قیمت و snapshot.
- `backend/src/adineh/engine_guard.py` — resolver نیازمندی‌ها و سیاست مصرف مواد.
- `backend/src/adineh/engine_v163_adapter.py` — اتصال solver v1.6.3 و اعتبارسنج مستقل.
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/multi_scenario.py` و `formulation.py` — موتورهای موجود.

## ۲) وضعیت شاخه و CI
- HEAD بررسی‌شده در PR #4: `4ce3e2d341f6946403222294a555dc73876cc0cd`.
- PR #4 باز و Draft است؛ merge نشده.
- Root PR run `51858669570`: SUCCESS.
- Vendor run `51858662817`: SUCCESS.
- Local Supabase DB run `51858669563`: SUCCESS.
- Root push run `51858662810`: Backend و archive/scientific assets موفق؛ Frontend/PWA هنگام آخرین poll هنوز in progress بود. تا تکمیل آن، Root push را کامل سبز اعلام نکن.
- این runها روی سند/commit ممیزی‌اند و هیچ‌کدام پیاده‌سازی قابلیت ساخت خودکار را ثابت نمی‌کنند.

## ۳) یافته‌های واقعی در UI و API
### UI فعلی
- در `frontend/src/App.tsx` بخش ساخت هنوز دو مسیر ناسازگار با قرارداد محصول دارد:
  - research preview به `candidateIngredientRows` متکی است و کاربر باید مواد و قیمت دستی انتخاب/ثبت کند.
  - مسیر multi/operational به `selectedCandidateLots` متکی است و کاربر باید lotها را دستی انتخاب کند.
- دکمه‌های فعلی: «ساخت جیره پیشنهادی (پیش‌نمایش پژوهشی)» و «Candidate عملیاتی (نیازمند محموله و تأیید کامل)».
- این workflow باید با فرم مختصر مشخصات گله و قیمت هدف اختیاری جایگزین شود؛ انتخاب مواد و lot باید server-side باشد، نه در مرورگر.

### API و موتور
- `MultiScenarioFormulationRequest` از `FormulationRequest` ارث می‌برد؛ بنابراین فعلاً آرایه مواد و نیازمندی‌ها را از درخواست می‌گیرد. قرارداد مستقل «فقط مشخصات گله + قیمت هدف» وجود ندارد.
- `resolve_request_requirements` منبع، نسخه، پوشش و مجموعه کامل نیازمندی‌ها را بررسی می‌کند و برای فرمولاسیون lotهای تأییدشده را server-side resolve می‌کند؛ این گیت‌ها نباید حذف شوند.
- `fetch_approved_lot_inputs` lot را فقط در صورت verified بودن، آنالیزهای approved و قیمت فعال معتبر می‌پذیرد. واحد قیمت باید currency/per-kg/as-fed سازگار داشته باشد.
- `engine_guard.py` مقدار `OPERATIONAL_STRAIN_PROFILE_IDS` را فعلاً فقط `COBB500` و `HUBBARD_EFFICIENCY_PLUS` تعریف کرده است. سویه‌های دیگر، حتی اگر در کاتالوگ/پیش‌نمایش دیده شوند، خودکار مجاز به ساخت عملیاتی نیستند. هیچ fallback سویه‌ای نباید اضافه شود مگر source-to-product mapping مستقل، کامل و تأییدشده باشد.
- Multi-Blend و Robust scenario endpointهای موجود در handoff مرحله ۸، development-only و synthetic هستند؛ برای خروجی واقعی فارم استفاده نشوند.
- Multi-Scenario core موجود است و چند گزینه اقتصادی/متنوع‌سازی/کیفی را می‌تواند بسازد؛ گزینه‌ها در `_option` با `production_eligible=false` برمی‌گردند و candidate محسوب می‌شوند، نه تأیید تولید.
- نکته قیمت هدف: در `multi_scenario.py` پارامتر `target_price_per_kg` و `total_budget` صراحتاً سقف سخت هزینه‌اند، نه هدفی که solver باید به آن نزدیک شود. قرارداد محصول می‌خواهد قیمت هدف اختیاری به‌عنوان هدف نزدیک‌شونده تفسیر شود. این باید با objective مستقل و قیود تغذیه‌ای ثابت پیاده شود؛ تغییر معنای پارامتر فعلی بدون سازگاری عقب‌رو ممنوع است.
- مدل ورودی `Ingredient` در `schemas.py` فعلاً فیلد variant_id ندارد، در حالی که Stage 8 الزام variant-bound بودن داده عملیاتی را ثبت کرده است. پیش از auto-selection باید اتصال variant/lot در قرارداد و adapter به‌طور کامل ممیزی و تکمیل شود؛ mapping از ingredient_id به variant_id ممنوع است.

## ۴) راستی‌آزمایی فقط‌خواندنی پروژه زنده Supabase
پروژه شناسایی‌شده از طریق اتصال «Feed Dradinehvand$»:
- Project ref: `rizjpwmyvxvtbyzcnnvr`
- وضعیت: `ACTIVE_HEALTHY`
- PostgreSQL: 17.12.0.002
- هیچ DDL، migration، seed، write یا تغییر داده‌ای در این ممیزی اجرا نشد.

شمارش‌های خوانده‌شده در زمان ممیزی:
| جدول/گیت | تعداد |
|---|---:|
| tenant_memberships | 1 |
| ingredient_lots | 2 |
| ingredient_analyses با review_status=approved و superseded_at خالی | 0 |
| ingredient_lot_prices | 2 |
| ingredient_variants با approval_status=approved | 0 |
| ingredient_use_policies با approval_status=approved | 0 |
| requirement_profiles با approval_status=approved | 27 |
| requirement_values | 3295 |
| engine_runs | 2 |

توزیع وضعیت lotها:
- هر دو lot: `status=unverified`
- هر دو lot: `coa_review_status=not_submitted`
- قیمت‌های ثبت‌شده با currency برابر IRR هستند، اما وجود quote به‌تنهایی به معنی lot یا آنالیز واجد شرایط نیست.

**نتیجه قطعی:** در لحظه ممیزی هیچ lot واجد شرایط با آنالیز تأییدشده و هیچ سیاست مصرف علمی تأییدشده‌ای وجود ندارد. بنابراین موتور نباید اکنون از داده زنده جیره عملیاتی بسازد. این block باید در UI با علت دقیق نمایش داده شود، نه اینکه با داده مرجع، صفر، synthetic یا قیمت فرضی دور زده شود.

## ۵) پیامدها و ترتیب اجرایی
1. ساخت قرارداد نسخه‌دار `AutoFormulationRequest` که فقط مشخصات گله، پروفایل/منبع انتخاب‌شده توسط resolver، ارز و قیمت هدف اختیاری را می‌پذیرد؛ مواد و lotها از client دریافت نشوند.
2. پیاده‌سازی server-side ingredient pool از lotهای همان tenant که verified، COA-approved، دارای variant دقیق و تأییدشده، cohort آنالیز کامل و قیمت معتبر/فعال باشند.
3. اعمال سیاست مصرف تأییدشده و source scope روی هر ماده؛ مواد بدون policy یا با policy مبهم حذف/مسدود شوند و علت در پاسخ ثبت شود.
4. requirement resolver باید برای سویه/جنس/سن منبع دقیق، coverage کامل، نسخه و digestibility/energy system سازگار فراهم کند. تا آن زمان ساخت مسدود بماند.
5. استفاده از solver و Multi-Scenario موجود برای تولید گزینه‌های feasible؛ افزودن گزینه نزدیک‌ترین هزینه به قیمت هدف با objective مستقل. هدف قیمت نباید قید تغذیه‌ای را تضعیف کند.
6. اتصال compare/select/edit/recalculate به نسخه‌های immutable؛ محاسبه سریع UI با اعتبارسنج مستقل سرور اشتباه گرفته نشود.
7. ساخت customer report جدولی فارسی RTL با جدول ترکیب در kg/ton و درصد، جدول نیاز/تأمین/اختلاف، اقتصاد، provenance، نسخه و print/PDF.
8. تفکیک کامل analysis/build draftها و تست cross-mode، tenant isolation، version history، rounding/mass balance، target-price infeasible، report/print و E2E.
9. اجرای CI کامل روی SHA نهایی و تأیید deploy همان SHA روی سرویس متصل به branch.

## ۶) معیار توقف و عدم‌ادعا
- تا وقتی داده واقعی lot/COA/assay/price/policy و requirement profile واجد شرایط وجود ندارد، نتیجه قابل ارائه به مشتری یا production-eligible ساخته نشود.
- وجود 27 پروفایل approved به معنی operational بودن همه سویه‌ها نیست.
- دو قیمت موجود، بدون آنالیز تأییدشده و policy، برای LP کافی نیستند.
- Stage 8 و release gateها را فقط بر اساس CI سبز PASS اعلام نکن.
- این سند ممیزی است، نه ادعای تکمیل feature. در این نشست هیچ کد اجرایی ساخت جیره یا schema زنده تغییر نکرد.

## ۷) دستور برای گفت‌وگوی بعدی
قبل از هر کد:
1. این سند و `BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md` را بخوان.
2. HEAD، PR و CI را تازه‌سازی کن؛ SHAهای این گزارش را به‌عنوان وضعیت دائمی فرض نکن.
3. وضعیت داده زنده را دوباره فقط‌خواندنی بررسی کن.
4. از همان موتورهای موجود توسعه بده و ابتدا قرارداد auto ingredient resolution و variant identity را تکمیل کن.
5. خروجی candidate را هرگز به‌عنوان جیره تأییدشده مشتری نمایش نده تا گیت‌های مستقل عبور کنند.


## ۸) آزمون واقعی امکان ساخت خودکار و تطبیق کاتالوگ — بازبینی تکمیلی ۲۰۲۶-۱۲-۲۶

### نتیجه آزمون workflow ساخت خودکار
- HEAD بررسی‌شده: `dcf3290831c3e6185c622eb7d3209b3cdb0e90a5`؛ PR #4 همچنان Open/Draft و unmerged.
- schema نسخه‌دار `AutoFormulationRequest` در `backend/src/adineh/schemas.py` وجود دارد و تست‌های آن در `backend/tests/test_auto_formulation_request.py` هستند؛ اما route اجرایی که این schema را بپذیرد، نیازمندی‌ها را server-side resolve کند و مواد را خودکار انتخاب کند هنوز وجود ندارد.
- تنها endpoint چندگزینه‌ای فعال `POST /v1/rations/formulate/multi-scenario` است؛ ورودی آن `MultiScenarioFormulationRequest` بوده و این schema از `FormulationRequest` ارث می‌برد.
- `FormulationRequest` الزاماً `ingredients`، `requirements`، `profile_version`، `profile_provenance`، `phase_code`، `sex_basis`، `requirement_policy` و `currency` را از درخواست می‌خواهد. بنابراین قرارداد «فقط سویه/سن/وزن و قیمت اختیاری» هنوز پیاده نشده است.
- handler چندسناریو همان مواد ارسالی را به `_v163_build_ingredients` می‌دهد؛ انتخاب خودکار مواد از بانک/lotهای سمت سرور در این route وجود ندارد.
- `fetch_approved_lot_inputs` فعلی ورودی خالی را صریحاً با خطای «At least one ingredient lot is required» رد می‌کند و lot_idهای supplied را می‌خواهد؛ پس هنوز auto-pool مستقل ندارد.
- `OPERATIONAL_STRAIN_PROFILE_IDS` فقط `COBB500` و `HUBBARD_EFFICIENCY_PLUS` را می‌پذیرد.
- پارامتر `target_price_per_kg` در Multi-Scenario همچنان سقف سخت هزینه است، نه objective نزدیک‌شدن به قیمت هدف.
- UI در `frontend/src/App.tsx` همچنان دکمه «ساخت جیره پیشنهادی (پیش‌نمایش پژوهشی)» و «Candidate عملیاتی (نیازمند محموله و تأیید کامل)» را دارد و مسیر عادی auto-build مشخصات‌گله‌محور را ارائه نمی‌کند.

**حکم آزمون:** ساخت جیره به‌صورت خودکار از مشخصات گله در نسخه بررسی‌شده انجام نمی‌شود. آزمون پذیرش این قابلیت FAIL / NOT IMPLEMENTED است؛ این نتیجه با سبز بودن CI تغییر نمی‌کند.

### داده عملیاتی زنده — recheck فقط‌خواندنی
پروژه `rizjpwmyvxvtbyzcnnvr` با SQL فقط‌خواندنی دوباره بررسی شد:
| گیت | تعداد |
|---|---:|
| ingredient_lots | 2 |
| approved active ingredient assays | 0 |
| approved ingredient variants | 0 |
| approved ingredient-use policies | 0 |
| approved requirement profiles | 27 |
| requirement_values | 3295 |
| ingredient_lot_prices | 2 |

بنابراین حتی پس از تکمیل API، انتخاب مواد عملیاتی در حال حاضر باید به‌دلیل نبود variant/assay/policy تأییدشده متوقف شود. قیمت‌های quote به‌تنهایی ماتریس مواد یا مجوز مصرف ایجاد نمی‌کنند.

### آنچه واقعاً با کاتالوگ آزموده شد
Workflow اجراشده روی همان HEAD:
- Root CI run `51859813654`: SUCCESS؛ Backend tests، Frontend/PWA، build و API image smoke test موفق.
- Vendor run `51859813771`: SUCCESS.
- لاگ job موتور v1.6.3: `1130 passed` در core-engine، `486 passed` در مجموعه اختصاصی v1.6.3، و `5 passed` در اعتبارسنج بانک مواد اولیه ایران.
- مجموعه آزمون کاتالوگ، round-trip تعداد 1,643 ردیف منبع‌دار BreederSpecResolver را بررسی می‌کند و شناسه منبع، locator، مقدار، متادیتا و وضعیت `production_eligible=false` را تطبیق می‌دهد. آزمون‌های golden جداگانه برای فازها/بازارهای Ross و Arbor Acres و فازهای Cobb 500 نیز در suite وجود دارند.
- این تست‌ها صحت استخراج/resolve ردیف‌های مرجع و رفتار موتور را می‌سنجند؛ **هیچ‌کدام خروجی یک جیره خودکار واقعی را با کاتالوگ مقایسه نکرده‌اند**، چون workflow auto-build و داده عملیاتی لازم موجود نیست.

### نمونه مقادیر مرجع آزموده‌شده — صرفاً برای کنترل استخراج کاتالوگ
- Cobb 500، بازار Medium/Large، Starter: AMEn = 2,900 kcal/kg؛ digestible Lys = 1.26%؛ Met = 0.48%؛ Met+Cys = 0.94%؛ Thr = 0.86%؛ Arg = 1.36%؛ Ca = 0.96%؛ Available P با سیستم نامشخص منبع = 0.58%.
- Cobb 500، بازار Medium/Large، Grower 1: AMEn = 2,950 kcal/kg؛ digestible Lys = 1.16%؛ Met = 0.47%؛ Met+Cys = 0.88%؛ Thr = 0.78%؛ Arg = 1.25%؛ Ca = 0.80%؛ Available P با سیستم نامشخص منبع = 0.40%.
- این اعداد فقط ردیف‌های نیاز مرجع کاتالوگ هستند، نه آنالیز یا خروجی جیره ساخته‌شده. Available P نباید به classical یا digestible P تبدیل/تعبیر شود.

### تصمیم اجرایی
1. تا زمان تکمیل route خودکار، server-side pool و اتصال variant/lot/policy، ادعای ساخت خودکار ممنوع است.
2. پس از پیاده‌سازی، آزمون end-to-end باید با ورودی فقط سویه/سن/وزن و بدون ingredients/requirements/price اجرا شود؛ سپس همه nutrientهای پوشش‌داده‌شده با همان strain/sex/age/weight band و همان سیستم انرژی و digestibility کاتالوگ مقایسه شوند.
3. برای هر گزینه باید مجموع جرمی 1000 kg، قیود مواد، نیازهای کامل، مستقل بودن validator و provenance کنترل شود.
4. خروجی واقعی مشتری تا عبور از گیت‌های علمی و lot/assay/policy قابل انتشار نیست.

**نتیجه تکمیلی:** موتور v1.6.3 و آزمون‌های مرجع آن سبز هستند؛ قابلیت محصولی «ساخت خودکار جیره از وضعیت گله» هنوز پیاده‌سازی نشده و در داده زنده نیز فعلاً امکان ساخت عملیاتی وجود ندارد.


## ۹) توسعه انجام‌شده در ادامه ممیزی — پشتیبانی پایه solver از ساخت بدون قیمت

در ادامه درخواست کاربر، یک تغییر محدود و آزمون‌پذیر در هسته LP انجام شد:
- overlay نسخه‌دار در `backend/vendor/adineh_v163/overrides/package/core_engine/src/adineh/formulation.py` اضافه شد؛ فایل آرشیو اصلی vendor دست‌نخورده باقی مانده است.
- فیلد صریح `price_available` به مدل داخلی Ingredient افزوده شد.
- در حالت بدون قیمت، solver فقط با objective_coefficients صریح و نام objective غیر اقتصادی اجرا می‌شود.
- قیمت‌های ناقص/ترکیبی در یک pool رد می‌شوند؛ cost cap بدون قیمت رد می‌شود.
- خروجی هزینه و currency در حالت بدون قیمت `null` است؛ هیچ قیمت صفر یا فرضی گزارش نمی‌شود.
- آزمون‌های جدید در `backend/vendor/adineh_v163/overrides/package/core_engine/tests/test_unpriced_objective.py` سه حالت را پوشش می‌دهند: جواب feasible بدون قیمت، رد نبود objective/cost cap و رد pool مختلط قیمت‌دار/بی‌قیمت.
- این تغییر فقط قابلیت پایه solver را آماده می‌کند. schema ورودی خودکار وجود دارد، اما route ساخت خودکار از مشخصات گله هنوز وجود ندارد. adapter اکنون `price_available` را از وجود قیمت به solver منتقل می‌کند؛ بااین‌حال اتصال این حالت به endpoint ساخت خودکار و pool سمت سرور هنوز انجام نشده است. بنابراین نباید آن را ساخت خودکار end-to-end تلقی کرد.
- objective غیر اقتصادی باید در لایه محصول به شکل علمی، شفاف و نسخه‌دار تعریف شود؛ صرفاً برابر قراردادن وزن‌ها یا استفاده از مقدار ساختگی مجاز نیست.

**گام‌های باز برای تکمیل واقعی:** اتصال schema/API حداقلی، requirement resolver سمت سرور، server-side variant-bound pool، اتصال price-optional به adapter، چندگزینه‌ای کردن objectiveها، UI، customer report و E2E. در وضعیت live فعلی نیز نبود variant/assay/policy approved مانع ساخت عملیاتی است.


## ۱۰) نتیجه CI نهایی overlay بدون قیمت — ۲۰۲۶-۱۲-۲۶

Vendor workflow `51862886210` موفق شد:
- compileall و source/vendor manifest validation: PASS
- core engine: ۱۱۴۱ PASS
- v1.6.3 regression suite: ۴۸۹ PASS
- Iranian ingredient bank: ۵ PASS
- production API Docker image: PASS پس از استفاده از image رسمی `python:3.11-slim-bookworm` به‌جای Public ECR که HTTP 429/Data limit exceeded می‌داد.
- commit تولیدشده توسط Vendor workflow: `fb0a7143a46b990e0c0d73be7b25ceed95978559`.
- Root CI پیش از ثبت مستندات نهایی روی commit قبلی: Backend tests/OpenAPI موفق و Frontend/PWA/offline browser موفق؛ root run کامل روی HEAD جدید باید جداگانه تأیید شود.

**حدود نتیجه:** این CI، رفتار solver در fixtureهای کنترل‌شده را ثابت می‌کند، نه ساخت جیره واقعی با داده زنده. route ساخت خودکار از ورودی حداقلی گله هنوز وجود ندارد. پایگاه داده زنده همچنان صفر approved assay/variant/use-policy دارد؛ بنابراین production auto-build باید fail-closed بماند.


## ۱۱) اصلاح ممیزی و اتصال adapter به حالت بدون قیمت — ۲۰۲۶-۱۲-۲۶

بازبینی مجدد فایل‌های جاری نشان داد schema `AutoFormulationRequest` از قبل در `backend/src/adineh/schemas.py` وجود دارد و تست‌های قرارداد آن در `backend/tests/test_auto_formulation_request.py` ثبت شده‌اند. شکاف واقعی، نبود route اجرایی و pool انتخاب server-side است، نه نبود schema. متن بخش‌های قبلی این سند بر همین اساس اصلاح شد.

همچنین در `backend/src/adineh/engine_v163_adapter.py` مقدار `price_available=has_price` به Ingredient داخلی موتور منتقل شد؛ بنابراین وضعیت «بدون قیمت» دیگر به‌اشتباه به‌عنوان قیمت صفر/دارای قیمت تفسیر نمی‌شود. تست API-adapter جدید در `backend/tests/test_engine_v163_adapter.py` این رفتار را برای یک lot دارای assay تأییدشده و بدون price بررسی می‌کند. این حالت فقط تحلیل/ساخت غیر اقتصادی را آماده می‌کند و هنوز endpoint auto-build یا pool عملیاتی را ایجاد نمی‌کند.

---

## الحاقیه 2026-12-26 — مسیر Auto Build

- endpoint سروری `/v1/rations/formulate/auto` و دکمه رابط «ساخت جیره خودکار» به شاخه متصل به Railway افزوده شد.
- موتور موجود v1.6.3 و LP موجود استفاده می‌شوند؛ solver موازی ایجاد نشده است.
- lot pool به‌صورت server-side و tenant-scoped از lotهای verified با variant دقیق approved، assay هم‌محموله approved، source-version approved و policy مصرف approved تشکیل می‌شود.
- قیمت اجباری نیست: در pool بدون قیمت، LP با objective نام‌دار `MIN_NORMALIZED_NUTRIENT_SUPPLY` اجرا می‌شود؛ قیمت ساختگی یا صفر به‌عنوان داده اقتصادی استفاده نمی‌شود. اگر قیمت کامل موجود باشد، هدف قیمت با کمینه‌سازی فاصله مطلق از target اجرا می‌شود و سقف سخت نیست.
- گیت پوشش کامل نیازمندی‌ها و ماتریس مواد مغذی بدون تغییر باقی مانده است. داده ناقص صفر فرض نمی‌شود.
- وضعیت زنده فعلی اجازه ساخت جیره نمی‌دهد: 27 پروفایل approved نیازمندی همگی partial؛ 2 lot غیر verified؛ 0 assay؛ 0 variant؛ 0 policy تأییدشده؛ 24 tenant ingredient بدون nutrient profile. قیمت‌های ثبت‌شده به‌تنهایی کافی نیستند.
- در نتیجه، endpoint باید با فهرست blockers پاسخ دهد؛ هرگونه پرکردن داده‌های آزمایشگاهی یا تأیید علمی ساختگی ممنوع است. Candidate خروجی نیز تا زمان تکمیل همه گیت‌ها و تأیید نهایی، production-eligible نیست.
- آزمون نهایی و deploy فقط پس از مشاهده CI موفق آخرین SHA انجام شود.

### الحاقیه persistence
- مسیر موفق ساخت خودکار، ورودی/خروجی و source manifest را به‌صورت immutable در `engine_runs` ذخیره می‌کند؛ ذخیره فقط پس از عبور از تمام گیت‌های علمی/ماتریس/سیاست و validator مستقل انجام می‌شود.
- هویت نرم‌افزاری `ration_auto_v163 / 1.6.3+auto.1` باید پس از CI به‌عنوان `test_passed` در `engine_versions` ثبت شود. این وضعیت به معنی تأیید علمی یا production eligibility نیست.

