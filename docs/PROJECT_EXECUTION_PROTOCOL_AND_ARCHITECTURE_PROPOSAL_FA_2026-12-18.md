# پروپوزال معماری اجرایی و پروتکل تداوم پروژه آدینه
تاریخ بازبینی: ۲۰۲۶-۱۲-۱۸  
مخزن: `dradine/adine-poultry-feed-formulation`  
شاخه مبنای توسعه: `integration/v1.6.3-engine`  
HEAD بررسی‌شده پیش از ثبت این الحاقیه: `be7dad38a193fe21546a1a01a7ad266d7c06e6f7`  
PR اصلی توسعه: [#4](https://github.com/dradine/adine-poultry-feed-formulation/pull/4) — Draft / باز / merge نشده

> این سند مرجع الزامی ادامه کار برای همه نشست‌ها و عامل‌های توسعه است. این سند جایگزین مستندات علمی، قراردادهای API یا گزارش‌های آزمون نیست؛ ترتیب استفاده از آن‌ها و شیوه تحویل بین نشست‌ها را تثبیت می‌کند.

## 1) تصمیم اجرایی

معماری علمی و موتور canonical پروژه از صفر بازطراحی نمی‌شود. بسته v1.6.3، مدل‌های تغذیه‌ای و مستندات موجود حفظ می‌شوند. مسئله اصلی کشف‌شده، **شکاف یکپارچه‌سازی و انتخاب مسیر اجرا** است: موتور جدید در مخزن موجود است، اما همه عملیات اصلی UI/API به آن متصل نشده‌اند؛ داده‌های مرجع واردشده نیز هنوز از workflow بازبینی و تأیید عبور نکرده‌اند تا Resolver عملیاتی بتواند آن‌ها را با مجوز درست مصرف کند.

تصمیم‌های قطعی:
1. دامنه فعلی فقط جوجه گوشتی است.
2. بسته canonical موتور v1.6.3 و مستندات علمی قبلی مرجع باقی می‌مانند؛ بازنویسی موتور یا بازاستخراج بی‌دلیل اعداد علمی ممنوع است.
3. هیچ مقدار ناقص، draft، synthetic، تخمینی یا license-unknown به داده تأییدشده عملیاتی تبدیل نمی‌شود.
4. `production_eligible=false` تا عبور مستقل همه گیت‌های علمی، داده‌ای، مجوزی، امنیتی، کارخانه خوراک و فارم باقی می‌ماند.
5. Railway sleep و محدودیت هزینه حفظ می‌شود؛ هیچ ارتقای پولی یا تغییر هزینه‌زا بدون تأیید مالک انجام نمی‌شود.
6. Legacy فقط برای compatibility، مقایسه parity و rollback حفظ می‌شود؛ حذف آن یا تغییر default مسیرها فقط بعد از آزمون parity و قراردادهای API انجام می‌شود.

## 2) یافته‌های اثبات‌شده در کد

### 2.1 مسیر تحلیل فرمول موجود هنوز Legacy است
- UI در `frontend/src/App.tsx` تابع `handleAnalyzeManualFormula` را اجرا می‌کند.
- این تابع در حال حاضر `POST /v1/rations/analyze` را فراخوانی می‌کند.
- Backend در `backend/src/adineh/main.py` مسیر `/v1/rations/analyze` را با `result = analyze(payload)` اجرا می‌کند؛ این تابع از موتور قدیمی `backend/src/adineh/engine.py` می‌آید.
- بنابراین عنوان «تحلیل دقیق فرمول بدون تغییر» از نظر رفتار UI درست است که درصدها را ثابت نگه می‌دارد، اما backend آن هنوز مسیر تحلیل v1.6.3 Manual Workbench نیست.

### 2.2 مسیرهای v1.6.3 جدا و ناقص از نظر orchestration هستند
- مسیر `/v1/rations/formulate/v1.6.3-preview` برای preview نسخه 1.6.3 وجود دارد.
- مسیر `/v1/rations/manual-workbench/reoptimize` منطق `analyze_manual_formula`، `prepare_manual_workbench` و `optimize_manual_workbench` را در جریان re-optimize استفاده می‌کند.
- در کد بررسی‌شده، مسیر UI تحلیل پایه همچنان `/v1/rations/analyze` است؛ نباید صرف وجود تابع داخلی `analyze_manual_formula` را به معنی اتصال کامل دکمه تحلیل به v1.6.3 تلقی کرد.
- `formulationEndpoint()` در `frontend/src/lib/api.ts` به‌طور پیش‌فرض `legacy` است؛ `handleRunCandidate()` نیز default برابر `legacy` دارد. UI دکمه Legacy و v1.6.3 preview جداگانه نشان می‌دهد.
- این رفتار ریشه‌ای است و با تغییر متن دکمه یا پیام readiness حل نمی‌شود.

### 2.3 خطر ناسازگاری هویت سویه در API تحلیل
در مسیر `POST /v1/rations/analyze` backend مقدار `ARIAN` را برای `RequirementContext` به `ROSS_308` تبدیل می‌کند. UI فعلی برای آرین مانع می‌گذارد، اما این تبدیل در API یک مسیر خطرناک مستقل است. باید در قرارداد جدید حذف یا به proxy صریح، opt-in، دامنه‌دار و قابل ممیزی محدود شود. آرین بومی نباید بی‌اعلان به Ross 308 تبدیل شود.

### 2.4 داده مرجع و داده عملیاتی دو مجموعه متفاوت‌اند
محتوای vendor شامل موتور، مستندات، داده NASEM، کاتالوگ‌های breeder، بانک مواد اولیه و تست‌هاست؛ وجود آن‌ها به معنی approved بودن رکوردهای عملیاتی Supabase نیست.
Snapshot خواندنی SQL در ۲۰۲۶-۱۲-۱۸:
- `source_versions`: تعداد 60، همگی `draft`.
- `requirement_profiles`: تعداد 19، همگی `draft`.
- `strain_profile_versions`: تعداد 10، همگی `draft`.
- `ingredient_lots`: یک محموله، `unverified`.
- `ingredient_analyses`: صفر.
- `ingredient_use_policies`: صفر.
- `ingredient_lot_prices`: یک رکورد قیمت (این عدد به تنهایی اعتبار قیمت/محموله را اثبات نمی‌کند).
این اعداد از query مستقیم شمارش شدند؛ آمار تخمینی `list_tables` جایگزین شمارش SQL نیست.

نتیجه: بانک پژوهشی و منبع علمی در مخزن وجود دارد، اما شواهد عملیاتی lot/assay/policy در فضای کاری حاضر نیست. این دو نباید در گزارش‌ها با هم خلط شوند.

## 3) معماری هدف (بدون بازطراحی علمی)

لایه‌ها باید از هم جدا و با شناسه نسخه‌دار به هم متصل شوند:

1. **Scientific Source Registry**  
   سند، نسخه، hash، مجوز، locator دقیق (صفحه/جدول/ردیف)، تاریخ بازیابی، evidence class و دامنه استفاده.
2. **Reference Data / Import Layer**  
   مقادیر نیازمندی و ترکیب مواد با واحد، basis، سیستم انرژی و digestibility، جنس، سن، فاز، وزن/کلاس بازار، سویه و provenance ردیفی. Import قابل تکرار و idempotent باشد؛ هیچ import به خودی خود approval نیست.
3. **Review & Approval Workflow**  
   بازبینی منبع، پروفایل، ingredient-use policy و مجوز؛ actor/time/reason ثبت شود. نقش reviewer از نقش مالک tenant جداست؛ خودارتقایی مجاز نیست.
4. **Resolver / Policy Engine**  
   حل نیازمندی مستقل از حل lot؛ precedence و fallback صریح و قابل تست باشد. draft اولویت‌دار نباید بی‌دلیل NASEM fallback را قفل کند، اما fallback فقط در scope مجاز، با ثبت علت و بدون proxy بین سویه‌ها مجاز است. نبود داده صفر فرض نشود.
5. **Operational Ingredient Evidence**  
   کاتالوگ مرجع ← variant مشخص ← lot واقعی ← COA/assay همان lot ← قیمت معتبر همان lot. همه با واحد، basis، سیستم انرژی/هضم‌پذیری، زمان اعتبار و provenance سازگار باشند.
6. **Canonical v1.6.3 Engine Adapter**  
   تنها درگاه تبدیل request دامنه‌ای به موتور. تمام عملیات پاسخ دهند: `engine_id`, `engine_version`, source/profile snapshot IDs/hash, resolver decisions, validation report و result_class.
7. **Independent Validator & Release Gate**  
   validator مستقل از solver؛ mass balance، bounds، ratios، units/basis، precision/rounding و eligibility پس از گردکردن دوباره بررسی شود.
8. **Persistence / Audit Trail**  
   نسخه درخواست، ورودی مؤثر، خروجی، provenance، خطا، actor و زمان ذخیره شود؛ نتیجه candidate با توصیه/تولید واقعی اشتباه نشود.
9. **UI / Offline Sync**  
   UI یک action مشخص برای هر عملیات دارد؛ تحلیل دقیق و re-optimize دو action جدا هستند. Offline فقط draft/outbox است و مجوز اجرای عملیاتی یا تأیید علمی نیست.

## 4) ترتیب پیاده‌سازی الزام‌آور

### P0 — تثبیت قرارداد و Engine Registry
- یک registry مرکزی برای engine ID/version/capability/result class بسازید؛ routeها و UI نباید رشته‌های پراکنده و defaultهای متناقض داشته باشند.
- جدول عملیات مشخص کند هر action از کدام adapter و engine استفاده می‌کند.
- تمام routeهای قدیمی با برچسب compatibility/deprecated و policy صریح مشخص شوند.
- ابتدا golden/parity tests برای Legacy و v1.6.3 روی ورودی‌های یکسان ساخته شوند؛ اختلاف‌ها با دامنه و علت ثبت شوند.
- تا پایان parity، default عملیاتی را کورکورانه تغییر ندهید؛ اما مسیر اصلی جدید باید به‌صورت نسخه‌دار و قابل آزمون آماده شود.

### P1 — Manual Workbench درست
- endpoint مستقل `Analyze Exact Formula` با v1.6.3 بسازید که `analyze_manual_formula` را اجرا کند.
- این endpoint نباید درصدهای ورودی را normalize، round یا optimize کند؛ ورودی و خروجی inclusions باید دقیقاً قابل مقایسه باشند.
- endpoint جداگانه `Re-optimize Formula` مجاز به تغییر فرمول است و باید تغییرات، دلیل تغییر و delta را برگرداند.
- persistence و result_class برای analysis و optimized candidate متفاوت باشد.
- UI باید دقیقاً به همین دو endpoint وصل شود؛ تست API + UI + Playwright لازم است.

### P2 — Reference Import و Resolver
- pipeline واردسازی ZIP/vendor/NASEM/breeder را با manifest و hash ایجاد/تکمیل کنید.
- نسخه منبع و هر مقدار ردیفی به source_version مشخص متصل شود.
- source/profile approval workflow و license gate کامل شود.
- Resolver برای سویه/جنس/سن/فاز/وزن/market class و سیستم انرژی/هضم‌پذیری تست ماتریسی داشته باشد.
- Indian River، Arian، Cobb 700/800، Ross 308/AP، Arbor Acres/Plus، Hubbard و سایر خطوط فقط در scope دارای داده مستقل فعال شوند؛ ثبت نام در selector به معنی operational coverage نیست.
- Pre-Starter و Compensatory Growth فقط در دامنه داده و مدل مستندشده فعال باشند.

### P3 — مواد اولیه و lot evidence
- بانک پژوهشی مواد اولیه را از lotهای فارم جدا نگه دارید.
- هیچ `ingredient_id` به `variant_id` به‌صورت حدسی نگاشت نشود.
- COA، assay، price و lot باید هم‌مبنا و تأییدشده باشند.
- ingredient-use policies از guidance خام استخراج خودکار نشوند؛ هر policy نیازمند evidence locator و reviewer مجاز است.

### P4 — عملیات تکمیلی
- Multi-Blend و Robust operational فقط با داده server-sourced و snapshot ثابت فعال شوند؛ ورودی synthetic/client-side فقط research preview.
- Stock/procurement از ledger واقعی و lot/variant/site snapshot استفاده کند؛ موجودی نامعلوم unlimited یا صفر فرض نشود.
- Mixing sheet پیش‌بینی‌شده با actual weighing و reconciliation یکی نیست؛ batch lifecycle، وزن واقعی، variance، tolerance و ledger اتمیک لازم است.

### P5 — Release validation
- CI روی SHA دقیق نهایی: backend، frontend، PWA/offline، vendor archive integrity، local Supabase clean replay/pgTAP، API integration، Playwright، concurrency، idempotency و cross-tenant isolation.
- Golden tests برای تمام strain/sex/age/phaseهای پشتیبانی‌شده و breeder benchmark diets اجرا شوند.
- پس از گردکردن، تمام قیود دوباره validate شوند.
- live DB فقط بعد از backup/restore proof و مجوز rollout؛ production activation فقط با داده واقعی و approvalهای مستند.

## 5) اولویت تست‌های غیرقابل مذاکره
- Analyze Exact Formula: inclusions بدون تغییر حتی در precision.
- Re-optimize: تغییر فقط طبق قیدها و گزارش delta.
- Engine routing: هر action دقیقاً engine_id/version مورد انتظار را فراخوانی کند؛ تستی که فقط label UI را چک کند کافی نیست.
- Provenance: source_version_id/hash/locator در request → resolver → engine → persisted result round-trip حفظ شود؛ client provenance authoritative نباشد.
- Requirements: missing/null/non-finite/negative/inverted bounds، unit/basis mismatch، energy system mismatch، SID vs total AA، age/sex/market scope.
- Formulation: feasible/infeasible، independent validator، mass balance، nutrient totals، ratio bounds، rounding precision و post-rounding validation.
- Strain matrix: هر سویه مستقل؛ no silent proxy؛ fallback فقط با rule و trace.
- Ingredient: lot/variant binding، COA/assay/price freshness، policy inclusion bounds.
- Tenant: دو tenant و دو actor مستقل؛ cross-tenant read/write باید fail شود.
- Offline: outbox idempotency، stale snapshot، conflict resolution و چند دستگاه.
- Operations: Multi-Blend، Robust، stock/procurement، mixing actual reconciliation.

## 6) محدودیت دسترسی و داده‌ای که چت نمی‌تواند جعل کند

اتصال GitHub مخزن را با سطح دسترسی admin گزارش کرده و Supabase متصل امکان خواندن schema و اجرای SQL خواندنی را داده است. اما این دسترسی‌ها جایگزین موارد زیر نیست:
- ورود credential واقعی کاربر/فارم یا داده آزمایشگاه و COA واقعی.
- تأیید مستقل scientific reviewer / platform source reviewer.
- اجرای backup/restore واقعی از دستگاه مالک و اثبات بازیابی کامل Auth/Storage/secrets.
- آزمون واقعی Safari/iOS و Android با حساب و دستگاه مالک.
- مجوز حقوقی NASEM یا هر سندی که وضعیت license آن unknown است.

در این نشست Supabase فقط خوانده شد؛ هیچ migration، DDL، seed، approval، role change یا داده‌ای تغییر نکرد. هیچ live deploy جدیدی انجام نشد.

## 7) پروتکل الزامی برای همه چت‌های بعدی

### پیش از هر تغییر
1. این سند را کامل بخوانید.
2. `HANDOFF.md` و آخرین checkpoint/audit لینک‌شده را بخوانید.
3. از GitHub، HEAD واقعی شاخه `integration/v1.6.3-engine`، PR #4، وضعیت PRها و workflowها را تازه‌سازی کنید؛ SHA قدیمی را فرض نکنید.
4. فقط روی شاخه فعال موجود کار کنید؛ شاخه جدید نسازید مگر دلیل فنی مستند.
5. ابتدا مشخص کنید موضوع در کدام لایه است؛ معماری علمی را دوباره طراحی نکنید.
6. پیش از تغییر فایل، همان فایل و تست‌های مرتبط را بخوانید. تغییرهای هم‌زمان در یک فایل/مسیر را موازی اجرا نکنید.

### حین کار
1. یک تغییر کوچک و قابل برگشت در هر گام.
2. تست failing را قبل از fix بازتولید کنید؛ پس از fix همان تست و regressionهای مرتبط را اجرا کنید.
3. تست یا workflow را فقط وقتی PASS بنویسید که نتیجه واقعی برای همان SHA دیده شده باشد.
4. داده synthetic، draft یا preview را با داده operational اشتباه نگیرید.
5. هیچ live migration، DDL، approval، تغییر نقش، تغییر secret، deploy هزینه‌زا یا production activation بدون گیت و مجوز صریح انجام نشود.
6. تصمیم معماری، دلیل انتخاب، فایل‌های تغییرکرده، commit SHA، تست‌ها و blockers همان روز ثبت شوند.

### هنگام نزدیک‌شدن به انتهای هر چت (الزامی)
پیش از پایان نشست یا رسیدن به محدودیت زمینه:
1. آخرین اصلاحات کد/SQL/docs را commit کنید.
2. همین سند را در بخش «تاریخچه نشست‌ها» به‌روز کنید.
3. `HANDOFF.md` را با SHA جدید و لینک همین سند به‌روز کنید.
4. آخرین commit SHA، branch، PR، workflow run IDs و وضعیت واقعی PASS/FAIL/PENDING را درج کنید.
5. فایل‌ها/توابع/خطوط تغییرکرده، علت تغییر، تصمیم‌های بسته‌شده، موارد حل‌نشده و دستور دقیق گام بعد را بنویسید.
6. هر ادعای تست را به run ID و SHA وصل کنید؛ اگر CI هنوز اجرا نشده، صریحاً PENDING بماند.
7. چت بعدی باید از آخرین commit و همین handoff شروع کند، نه از ابتدا و نه با بازطراحی مجدد.

### قالب حداقلی ثبت تحویل
- تاریخ و زمان:
- Branch / HEAD:
- PR:
- هدف نشست:
- تغییرهای انجام‌شده (path + خلاصه):
- commit SHA:
- تست‌های اجراشده و نتیجه دقیق:
- workflow run IDs:
- وضعیت deploy (اگر انجام شد):
- وضعیت Supabase (read-only / migration / write؛ دقیقاً چه چیزی):
- تصمیم‌های جدید و دلیل:
- موانع واقعی و مالک اقدام:
- گام بعدی دقیق:
- تأیید اینکه `production_eligible=false` حفظ شده یا با مجوز مستقل تغییر کرده است:

## 8) تاریخچه نشست‌ها

### ۲۰۲۶-۱۲-۱۸ — ممیزی مسیر موتور و وضعیت داده
- Branch: `integration/v1.6.3-engine`
- HEAD بررسی‌شده: `dc26b1132cb6a04cc2e962d7771f6081ad3c5745`
- PR #4: Draft، باز و merge نشده.
- تأیید شد: UI exact-analysis → `/v1/rations/analyze` → backend `analyze(payload)` (Legacy).
- تأیید شد: `formulationEndpoint()` و `handleRunCandidate()` default=legacy؛ v1.6.3 preview route جداست.
- تأیید شد: Manual Workbench reoptimize از v1.6.3 استفاده می‌کند، اما action تحلیل دقیق UI هنوز endpoint legacy را صدا می‌زند.
- خطر ثبت‌شده: API تحلیل `ARIAN` را در RequirementContext به `ROSS_308` map می‌کند.
- Supabase SQL read-only: 60 source versions draft، 19 requirement profiles draft، 10 strain profile versions draft، یک lot unverified، صفر analyses و صفر ingredient-use policies.
- دسترسی‌ها: GitHub repo access و Supabase read/query در دسترس بود؛ binary archive/PDF را در این نشست از طریق GitHub text API باز نکردیم، اما extracted vendor package، manifestها و مستندات داخل repo در دسترس‌اند. برای فایل باینری/داده بیرون repo یا اقدام owner-run محدودیت واقعی وجود دارد.
- هیچ کد اجرایی، migration، داده زنده، role یا deployment تغییر نکرد.
- اقدام بعدی: P0/P1 از بخش 4، با contract tests و parity؛ سپس import/resolver pipeline. ابتدا مسیر exact analysis را به v1.6.3 وصل کنید بدون تغییر درصدها؛ re-optimize مستقل بماند.
- Production remains NO-GO.



## 9) اصلاحات اجرایی نشست بعد از ممیزی — ۲۰۲۶-۱۲-۱۸

### پیاده‌سازی انجام‌شده
- مسیر `POST /v1/rations/analyze` از فراخوانی موتور Legacy خارج شد و اکنون به `adineh_v163.manual_workbench.analyze_manual_formula` متصل است.
- مسیر تحلیل دقیق، درصدها را در قالب fraction دریافت می‌کند، جمع ۱۰۰٪ را کنترل می‌کند و هیچ نرمال‌سازی/بهینه‌سازی انجام نمی‌دهد.
- پاسخ تحلیل دارای `engine_id=manual_formula_analysis_v163`، `engine_version=1.6.3`، `result_class=analysis`، `formula_changed=false` و `optimization_performed=false` است.
- ارز صریح به قرارداد `RationAnalysisRequest` اضافه و از UI ارسال می‌شود تا قیمت/محموله با ارز مشخص resolve شود.
- انتخاب پیش‌فرض فرمولاسیون در UI و `formulationEndpoint()` به v1.6.3 تغییر کرد؛ Legacy فقط به‌صورت مسیر سازگاری/مقایسه باقی است.
- دکمه اصلی ساخت جیره اکنون «ساخت جیره با موتور v1.6.3» است و دکمه Legacy جداگانه با برچسب compatibility باقی مانده است.
- تست API برای اتصال تحلیل به v1.6.3، حفظ عین درصدها، عدم بهینه‌سازی و رد mass balance نامعتبر اضافه شد.

### Commit chain
- `2d7feafa9d9ed03ba6197de015d754625666a10b` — اتصال exact analysis به v1.6.3.
- `43fff79c94d7d35161f1b2bd96d89db50cf9e009` — افزودن currency به schema.
- `a5d7f6ca91b04f98bebfc656d4650673ecd62844` — اتصال UI تحلیل و default engine به v1.6.3.
- `bf097964d1a8963ca49babbe0a35d9f3f733ec3a` — default endpoint در api helper.
- `93fcd78a464c98b522ed7aa0e2c42ea9fa7fdf07` — تست API exact analysis.

### وضعیت تست و محدودیت
- تست جدید به مخزن اضافه شده است؛ CI و vendor validation برای SHA نهایی `93fcd78a464c98b522ed7aa0e2c42ea9fa7fdf07` در زمان ثبت این یادداشت هنوز در حال اجرا هستند؛ نتیجه PASS اعلام نشده است.
- هنوز هیچ درخواست واقعی با JWT کاربر/tenant به محیط deploy شده اجرا نشده و Railway deploy جدید انجام نشده است.
- تولید عملیاتی همچنان به profile/sourceهای approved، lot assay معتبر و ingredient-use policies وابسته است. Snapshot زنده قبلی: 60 source versions، 19 requirement profiles و 10 strain profile versions در وضعیت draft؛ یک lot unverified؛ صفر ingredient analyses و صفر ingredient-use policies.
- مسیر research-preview از نظر Backend موجود است، اما برای اجرا نیازمند ترکیب واقعی user-entered/literature/lab، قیمت مشخص و profile/requirement provenance قابل تطبیق است. این مسیر نباید به‌عنوان تولید عملیاتی معرفی شود.
- گام بعد: نتیجه CI را روی SHA بالا بررسی کنید؛ خطاها را رفع کنید. سپس ماتریس data readiness و workflow import/review/approval را تکمیل کنید. تا قبل از ایجاد داده‌های واقعی/مجاز، خروجی operational را با داده ساختگی فعال نکنید.
- `production_eligible=false` حفظ شده است.


## 10) تکمیل مسیر تحلیل و حل‌گر — وضعیت آزمون‌شده ۲۰۲۶-۱۲-۱۸

### Endpoint و سازگاری
- مسیر قبلی `POST /v1/rations/analyze` به‌عنوان Legacy compatibility حفظ شده است.
- مسیر جدید `POST /v1/rations/analyze/v1.6.3` برای تحلیل دقیق فرمول به Manual Workbench v1.6.3 متصل است.
- UI تحلیل دقیق به endpoint جدید متصل است؛ پاسخ آن با قرارداد نمایشی UI شامل `nutrients[]`, `mass_balance`, `cost_per_kg_as_fed`, `currency`, `compliance_status` سازگار است.
- خروجی تحلیل، inclusions اصلی را عیناً بازمی‌گرداند؛ `formula_changed=false` و `optimization_performed=false`.
- درخواست تحلیل ارز صریح می‌فرستد؛ برای سازگاری payloadهای قدیمی، مدل Pydantic مقدار پیش‌فرض IRR دارد.
- مسیر پیش‌فرض فرمولاسیون UI و `formulationEndpoint()` برابر `/v1/rations/formulate/v1.6.3-preview` است؛ Legacy فقط با انتخاب صریح در دسترس است.
- نتیجه LP همچنان `candidate_only` و `production_eligible=false` است؛ پیش‌نمایش، مجوز تولید نیست.

### SHA و CI
- آخرین SHA کد آزموده‌شده: `e03c951088259494dbb908d2e01d032483d76f50`.
- Backend: 1,011 passed؛ compile، dependency audit، OpenAPI export و API image build/smoke test موفق.
- Frontend: 64 passed در 8 فایل تست؛ PWA build، PWA verify، HiGHS WASM smoke و 4 Playwright E2E موفق.
- Stage 8 local Supabase clean migration/seed و inventory concurrency verification موفق.
- Vendor v1.6.3: compile، manifest/SQL validation، core-engine suite، Iranian Ingredient Bank validation و API image build موفق.
- Workflowها:
  - CI: [50317292580](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/50317292580)
  - Stage 8 DB: [50317302560](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/50317302560)
  - Vendor v1.6.3: [50317292571](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/50317292571)

### محدودیت باقی‌مانده برای خروجی واقعی
- تست‌ها، API را در محیط CI و با fixtureهای صریح اثبات می‌کنند؛ هنوز درخواست واقعی با JWT و tenant کاربر در Railway اثبات نشده است.
- در Supabase زنده، 60 source_versions، 19 requirement_profiles و 10 strain_profile_versions هنوز Draft هستند؛ یک lot unverified است؛ صفر ingredient_analyses و صفر ingredient_use_policies ثبت شده‌اند.
- بنابراین operational formulation به‌درستی تا زمان approval منبع/پروفایل، lot assay معتبر، قیمت و policy مصرف متوقف می‌ماند. این گیت‌ها را با داده فرضی دور نزنید.
- Research Preview مسیر جداگانه است و فقط با پروفایل/نیازمندی قابل تطبیق، ترکیب صریح user-entered/literature/lab و قیمت مشخص می‌تواند candidate پژوهشی بدهد؛ خروجی آن operational نیست.
- پس از CI، کد روی Railway باید deploy و با verifier بررسی شود. سپس برای E2E واقعی نیاز به ورود کاربر مجاز و حداقل دو lot با شواهد معتبر است.


## 11) استقرار Railway و سلامت اولیه — ۲۰۲۶-۱۲-۱۸

- دو سرویس API و Frontend از commit آزموده‌شده `e03c951088259494dbb908d2e01d032483d76f50` روی محیط production مستقر شدند:
  - API deployment: `9b7978db-a4b4-447f-b10c-e6f559b93042`
  - Frontend deployment: `ff4a0789-a0ab-441b-a748-8fbf7347ea12`
- API لاگ زنده: startup کامل؛ `GET /ready` پاسخ 200؛ healthcheck موفق؛ اتصال Supabase REST به جدول tenants پاسخ 200.
- Frontend لاگ زنده: سرور شروع به کار کرده و `server running` گزارش شده است.
- Railway sleep mode برای هر دو سرویس فعال باقی مانده؛ API با `sleepApplication=true` و limit همان 1 CPU / 500MB؛ هیچ limit یا هزینه‌ای تغییر نکرده است.
- وضعیت Railway در لحظه بررسی برای هر دو deployment برابر `SLEEPING` (بدون failure) بود؛ این وضعیت با تنظیم serverless/sleep سازگار است و failure گزارش نشده است.
- هنوز درخواست کاربر احراز هویت‌شده به endpoint تحلیل/فرمولاسیون اجرا نشده؛ readiness و Supabase dependency check معادل authenticated end-to-end نیست.
- URLها: `https://adineh-api-production.up.railway.app` و `https://adineh-frontend-production.up.railway.app`.
- آخرین SHA شاخه پس از مستندات استقرار: `89f0329bd0f4b248e6f716c0136a7e6cbd69a8ce`؛ SHA مستقر و آزموده‌شده کد: `e03c951088259494dbb908d2e01d032483d76f50`.
- CIهای مستندات در حال اجرا هستند و باید به‌عنوان PENDING تلقی شوند؛ CI موفق کد همان SHA مستقر، در بخش ۱۰ ثبت شده است.


## 12) ممیزی کاتالوگ‌های breeder و نسخه‌های ۲۰۲۵ — ۲۰۲۶-۱۲-۱۸

### یافته‌های تأییدشده
- اطلاعیه رسمی Aviagen در ۸ آوریل ۲۰۲۵ انتشار handbookهای Ross، Arbor Acres و Indian River و Nutrition Supplementهای جداگانه را اعلام می‌کند. Supplementهای ۲۰۲۵ چارچوب و مبانی توصیه‌های تغذیه‌ای هستند و باید در کنار Nutrition Specifications استفاده شوند؛ انتشار آن‌ها به معنی جایگزینی خودکار جدول‌های عددی ۲۰۲۲ نیست.
- برای Indian River، جدول‌های عددی standard و All-Plant-Protein در نسخه ۲۰۲۲ هستند؛ Nutrition Supplement و Pocket Guide سال ۲۰۲۵ منابع همراه/توضیحی و برنامه مدیریتی‌اند. برنامه Starter روزهای ۰–۱۰ و امکان تمدید کنترل‌شده تا روز ۱۴ نباید به‌صورت Pre-Starter خودکار یا تغییر جدول نیازها تفسیر شود.
- برای Ross و Arbor Acres نیز منبع عددی استخراج‌شده ۲۰۲۲ است؛ هویت عمومی breeder guide به‌تنهایی مجوز معادل‌سازی با Ross 308/AP یا Arbor Acres Plus نیست.
- Cobb500 دارای مکمل عددی ۲۰۲۲ است.
- Cobb700 PDF رسمی فعلی تاریخ revision روشن ندارد. استناد ثانویه در مقاله ۲۰۲۵ به Cobb-Vantress 2020 اشاره می‌کند، اما این citation تاریخ نسخه فایل فعلی را اثبات نمی‌کند. builder، source ID/version، CSVهای numeric/generated، strain registry و تست‌ها اکنون با شناسه/نسخه COBB_700_UNDATED / undated اصلاح شده‌اند؛ manifestها توسط vendor script بازتولید و validate شده‌اند. هیچ مقدار عددی تغییر نکرده است.
- Hubbard Efficiency Plus 2022 و Arian 1399 همچنان منابع مستقل با محدودیت‌های basis/age/product خود هستند؛ parent-stock guides یا سویه‌های دیگر جایگزین آن‌ها نمی‌شوند.

### تغییرات ثبت‌شده
- Commit `d8035ff448a70a86bdf96616a5e27cd63a406237`: source register vendor با منابع مستقل Indian River 2022 standard/all-plant، سه Nutrition Supplement سال 2025 Aviagen، سه Handbook سال 2025 و Cobb700 با تاریخ revision نامشخص تکمیل شد.
- Commit `023c320bb238aed478927400a1bdd220c6a38122`: ممیزی اولیه کاتالوگ‌ها در `docs/research/BREEDER_CATALOGUE_SOURCE_AUDIT_2026-12-18_FA.md`.
- Commit `7ae070b7bc5ac541c68fe1c1315d3406b559ceed`: تصریح ناسازگاری برچسب نسخه Cobb700 و منع تفسیر 2024 به‌عنوان revision year.
- هیچ PDF خارجی به مخزن عمومی کپی نشده و hash بایتی PDFهای خارجی ادعا نشده است. منبع رسمی، URL و نقش آن ثبت شده‌اند؛ hash نسخه بایتی باید پس از دریافت نسخه قطعی ثبت شود.
- owner attestation کاربر برای استفاده داخلی در پروژه به‌عنوان اجازه استفاده داخلی لحاظ می‌شود؛ این attestation به معنی public-domain یا مجوز بازتوزیع عمومی نیست.
- CI روی SHA `023c320bb238aed478927400a1bdd220c6a38122` هنگام بررسی در حال اجرا بود: Vendor run `50333688425` pending و Root CI run `50333688643` in_progress. PASS تا مشاهده نتیجه ثبت نشود.
- هیچ migration، seed، source/profile approval، role change یا تغییر Supabase زنده انجام نشد. Railway sleep و منابع/limits تغییر نکردند. PR #4 همچنان Draft و unmerged است.

### اقدام بعدی
1. اصلاح برچسب Cobb700 در builder، source ID/version و CSV تولیدشده؛ سپس بازسازی hash manifestهای core_engine، package و backend و افزودن regression test که undated بودن revision را assert کند.
2. بازبینی مستقل source locator و صفحه‌های مکمل 2025 در کنار numeric tables 2022 برای هر سه لاین Aviagen؛ اگر supplement تنها تفسیر می‌دهد، آن را به‌عنوان constraint عددی وارد نکنید.
3. تکمیل ماتریس پوشش هر سویه × جنس × سن × وزن هدف × فاز و تست تمام boundaryها؛ نبود پوشش باید unsupported بماند.
4. اتصال requirement resolver و LP فقط برای رکوردهای source-versioned با semantics روشن و گیت approval؛ draft/reference-only همچنان از operational solver خارج بماند.
5. اجرای CI روی آخرین SHA و ثبت run IDs؛ سپس تکمیل API/JWT/tenant end-to-end در محیط مجاز. Production eligibility همچنان false است.


## 13) اصلاح نسخه Cobb700 و آزمون vendor — ۲۰۲۶-۱۲-۱۸

### اصلاحات فنی
- تغییرات در overlayهای version-controlled زیر ثبت شدند تا vendor workflow آن‌ها را بعد از استخراج ZIP canonical اعمال کند: `backend/vendor/adineh_v163/overrides/package/core_engine/`.
- source register overlay در مسیر `data/source_register.csv` اضافه شد؛ در package نهایی ۹ منبع مستقل شامل Indian River 2022 standard/all-plant، سه Aviagen Nutrition Supplement 2025، سه Aviagen Handbook 2025 و Cobb700 undated وجود دارد؛ اطلاعیه رسمی Aviagen نیز جداگانه ثبت شده است.
- در builder، source ID، source_version، فایل عددی و generated، strain product registry و تست‌های benchmark، `COBB_700_2024` به `COBB_700_UNDATED` و نسخه `undated` تغییر یافت. تست منفی، انتخاب source_version=2024 را رد می‌کند.
- ۱۸۰ ردیف Cobb700 بازبرچسب‌گذاری provenance شدند؛ هیچ مقدار تغذیه‌ای، واحد، basis یا فاز عددی تغییر نکرد.
- vendor script manifestهای package و core_engine را مجدداً تولید کرد؛ ZIP canonical و hash اصلی دست‌نخورده باقی ماند.

### آزمون
- Vendor workflow: run `50334900993` SUCCESS.
- Backend suite: 1,012 passed.
- v1.6.3 core engine: 476 passed.
- Iranian Ingredient Bank: 5 passed.
- Package manifest: 275 files PASS؛ core manifest validation و transfer package validation PASS؛ API image build موفق.
- ورودی overlay آزموده‌شده: `a8545b07f3b340df78decdd4c64895ed266097fa`.
- Commit package تولیدشده توسط workflow: `663468e64bb03606113fb24665cd84ea50fb50f3`.
- Root CI `50335134068` و Stage 8 `50335133771` در وضعیت `action_required` هستند؛ PASS محسوب نمی‌شوند و نیازمند مجوز GitHub owner هستند.

### موانع باقیمانده
- Indian River adapter و native source preview وجود دارند؛ اما مسیر operational requirement resolver و LP هنوز آن‌ها را مصرف نمی‌کند. فقط preview source-catalogue در دسترس است.
- release_guard فعلی تعارض انرژی Table 2 Finisher 2، overlap وزن هدف ۲٫۰ kg، gap نسبت‌های ایده‌آل روز ۵۲ و تعارض‌های فازی دیگر را مسدود می‌کند؛ این blockerها نباید دور زده شوند.
- گام بعد: قرارداد واحد برای nutrient IDs و constraint semantics، adapter تبدیل Indian River 37 nutrient rows به requirement decisions، تفکیک hard minimum/target/range/added micronutrient/soft guidance، source snapshot per decision و مستقل‌سازی validator. ابتدا golden tests برای تمام profile×phase×age boundaryها؛ سپس اتصال candidate-only پژوهشی به LP؛ operational فقط پس از approval role-based و release gate.
- هیچ Supabase live migration/approval/role change یا Railway deploy انجام نشده است. Railway sleep و limits حفظ شده‌اند. PR #4 Draft و باز است. `production_eligible=false` حفظ شود.


### 2026-12-19 — Regression matrix for broiler strain/source scope
- Branch tested: `integration/v1.6.3-engine`; tested SHA `7a21d138811c7b8020afaa50d42c02d366b5749a`; vendor-generated branch HEAD `e9210da27f2ed8ac93cdcd61d70aa6bf6dc42599`.
- Added source-scoped coverage tests under the reviewed vendor overlay; generated runtime tests and manifests are committed. The first run exposed a test-only string/int assertion; it was corrected before the successful run. No nutrient values or scientific source records were altered.
- Vendor CI 1383, Root CI 4164 and Stage 8 DB 878 all SUCCESS. Exact counts and scope are in `docs/audit/STRAIN_SOURCE_COVERAGE_MATRIX_2026-12-19_FA.md`.
- Generic breeder numeric rows remain limited to six explicit products; Indian River remains a separate four-profile native adapter. Ten other variants remain protected from implicit aliases. This is a coverage integrity gate, not scientific approval or operational enablement.
- Preserve all Indian River source conflicts, draft statuses and `production_eligible=false`; do not enable operational Solver until independent source/profile approvals, resolver-to-LP integration, real ingredient lot evidence and independent validation pass.


### 2026-12-19 — Hard gate for pending product/source mappings
- Review identified a bypass in the research-preview path: pending product/source warnings were emitted, but `source_gates_passed` did not independently consider the pending-profile registry. The UI's explicit research-preview request could therefore coexist with a READY NASEM fallback.
- `resolve_requirement_set` now includes `pending_profile_selected` in the hard source gate. A READY result for a pending product returns `SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION`; no candidate can pass the frontend's source-gate check. Numeric research values can still be displayed under the explicit preview flag, but never become solver-eligible.
- Arbor Acres Plus S was missing from the pending-profile list and is now included. Regression test parameterizes all 12 selectable non-operational product profiles.
- Final validation: Vendor run 1386, Root CI 4171 and Stage 8 run 883 all SUCCESS; exact counts in the strain coverage report and HANDOFF.
- No nutrient data, migrations, live approvals, Supabase production records, or deployment state changed. Keep PR #4 Draft and `production_eligible=false`.

 
## Continuation checkpoint — 2026-12-19: solver-boundary strain allowlist and selector parity
- A second independent bypass was found below the requirements-preview endpoint: `engine_guard.resolve_request_requirements` trusted profile approval/provenance but did not independently verify the product identity-to-source mapping. If a generic/variant profile were later approved accidentally, the operational LP boundary could accept a strain whose exact mapping was still pending.
- Added a fail-closed operational allowlist at the shared solver guard. Only the current operational resolver identities `COBB500` and `HUBBARD_EFFICIENCY_PLUS` pass this product-identity gate. Every other known registry variant, the legacy `ARIAN` → Ross 308 proxy (even with explicit acknowledgement), and unknown future IDs are rejected before lot lookup or solver work.
- The allowlist is not a production approval: the two allowlisted source profiles still carry partial coverage and remain subject to profile/source approvals, complete mandatory nutrient coverage, same-tenant lot assays, active prices, ingredient-use policy, and independent validation. `production_eligible=false` remains.
- Closed product-ID coverage gaps: both UI alias `COBB700` and canonical registry ID `COBB_700` are handled; added pending records for `HUBBARD_REDBRO`, `HUBBARD_MINI`, and `COBB_MVx500`. The latter remains research-only and does not inherit Cobb500 nutrition targets.
- Added the three unavailable variants to the Persian selector with explicit non-operational labels. Cross-check confirms every non-operational UI option maps to the backend pending registry; the two operational options are the only exceptions.
- Regression coverage includes every non-operational product ID from `strain_product_registry.csv`, the legacy Arian proxy, and an unknown future strain. The product preview route separately returns HTTP 409 for every unavailable catalogue product.
- Successful validation on commit `5a8934418f8d3d61fd501c7d49e8d587b6188a9f`:
  - Vendor run 1398 / 50412638918 SUCCESS: backend 1,084 passed; isolated v1.6.3 core 486 passed; Iranian ingredient bank 5 passed; manifest 278 files PASS / core manifest 202 files PASS; API image build PASS.
  - Root CI run 4191 / 50412638979 SUCCESS: backend 1,084 passed; frontend 64 passed; Playwright 4 passed; PWA build/verify, API image and hardened-container smoke PASS.
  - Stage 8 run 895 / 50412482276 SUCCESS: clean migrations/seeds, pgTAP, independent-session race tests, and local backup/restore round-trip.
  - PR validation: Root CI run 4192 / 50412646831 SUCCESS; Stage 8 run 896 / 50412646820 SUCCESS.
- No nutrient values, breeder source rows, database migrations, live approvals, Supabase production records, Railway deployment, plan/cost settings, or PR merge were changed.
- PR #4 remains Draft/open/unmerged. Continue with scientific completion of source coverage and resolver-to-LP golden diets; do not promote the two allowlisted profiles to production until all gates pass.
