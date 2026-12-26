# ممیزی نهایی انطباق پروژه با نقشه راه و مرجع علمی — ۲۰۲۶-۱۲-۱۷

## نتیجه اجرایی

**وضعیت: ممیزی فنی خودکار سبز؛ پذیرش عملیاتی و انتشار علمی هنوز باز است.**
**Stage 8: IN PROGRESS / NOT PASS برای پذیرش عملیاتی.**
**Stage 9 شروع نشود؛ `production_eligible=false` حفظ شود.**

هدف این بررسی، تطبیق وضعیت فعلی با نقشه راه و تصمیم‌های قبلی است؛ نه طراحی مجدد. هیچ موتور علمی، مدل تغذیه‌ای، solver، migration زنده یا داده عملیاتی در این ممیزی تغییر داده نشده است.

## ۱. مبنای بررسی و شواهد

- Repository: `dradine/adine-poultry-feed-formulation`
- Branch: `integration/v1.6.3-engine`
- PR #4: باز، Draft و merge نشده؛ تا بسته‌شدن گیت‌های عملیاتی Draft بماند.
- Commit مستنداتی بررسی‌شده: `9d1151a5a9fa39fef563ab35174f52113b4d3faa`.
- GitHub Actions روی همین commit:
  - Root CI push `50112411309`: SUCCESS.
  - Vendor v1.6.3 push `50112411413`: SUCCESS.
  - Root CI PR `50112426138`: SUCCESS.
  - Stage 8 DB verification PR `50112426089`: SUCCESS.
- در jobهای Root، نصب وابستگی‌های قفل‌شده، compile، تست backend، OpenAPI، ساخت image و smoke کانتینر، build و بررسی PWA، آزمون مرورگر و بررسی archive/scientific assets موفق شدند.
- در DB workflow، Supabase محلی تازه ساخته شد، همه migrationها و seedها اعمال شدند، pgTAP، آزمون هم‌زمانی دو session مستقل و backup/restore محلی موفق شدند.
- Vendor workflow بسته canonical v1.6.3، manifestها، runtime، تست‌ها، بانک مواد اولیه و ساخت image را با موفقیت اعتبارسنجی کرد.

**مرز شواهد:** CI محلی، جایگزین backup/restore دیتابیس زنده، تست دو tenant واقعی، داده آزمایشگاهی واقعی یا تأیید علمی/میدانی نیست.

## ۲. تصمیم‌های تثبیت‌شده که نباید تغییر کنند

1. دامنه فعلی فقط جوجه گوشتی است؛ توسعه خانواده‌های دیگر طیور خارج از دامنه این نسخه است.
2. بسته مرجع `Adineh_Broiler_Ration_Developer_Package_v1_6_3_CompGrowth_PreStarter_Final.zip` مبنای موتور فعلی است؛ فایل‌های vendor اصلی مدرک مرجع‌اند و patchهای سازگاری باید جدا و قابل ردیابی بمانند.
3. NASEM 2026، نسخه کاری ۷۰۱ صفحه‌ای BooksVets/ConvertAPI، مرجع اصلی علمی پروژه است. منابع معتبر Elsevier/ScienceDirect/Springer/PubMed و کتاب‌های دانشگاهی فقط برای خلأ، عدم انطباق دامنه یا جزئیات ناکافی استفاده می‌شوند؛ دلیل و locator باید ثبت شود.
4. توصیه اختصاصی breeder فقط در دامنه دقیق سویه، جنس، سن، وزن، بازار و مبنای خودش اولویت دارد؛ تعمیم بین سویه‌ها یا میانگین‌گیری خودکار ممنوع است.
5. مقادیر علمی NASEM که قبلاً استخراج و تأیید شده‌اند نباید بدون شاهد خطای مشخص تغییر یا دوباره‌سازی شوند. بررسی فنی nutrient ID، واحد، basis، scope، resolver و provenance از تغییر مقدار علمی جداست.
6. `Analyze Exact Formula` باید درصدهای فرمول دستی را ثابت نگه دارد؛ فقط `Re-optimize Formula` مجاز به تغییر فرمول است.
7. Pre-Starter، Starter، Grower، Finisher، Compensatory Growth و مدل‌های strain-specific باید با قیود و دامنه شواهد خود باقی بمانند. هیچ پارامتر مفقود مانند cmax/tau/BP_actual نباید حدس زده شود.
8. داده آزمایشگاهی/COA/lot، قیمت، منبع علمی، نیازمندی و ingredient-use policy باید provenance، واحد، basis، تاریخ و وضعیت تأیید داشته باشند.
9. synthetic، draft، partial، تخمینی یا license-unknown نباید به داده عملیاتی یا قید مجاز solver تبدیل شود.
10. معماری فعلی PWA/Backend/Supabase، RLS، tenant context، outbox/idempotency و fail-closed حفظ شود؛ برای سبز کردن ظاهری Stage 8 امنیت یا گیت‌های علمی شل نشوند.

## ۳. یافته‌های علمی و داده‌ای

### ۳.۱ وضعیت رجیستری و داده‌های مرجع

آخرین بازبینی زنده ثبت‌شده در ممیزی Stage 8 این وضعیت را گزارش می‌کند:
- ۵۰ سند منبع و ۵۵ نسخه منبع.
- ۱۴ requirement profile و ۱٬۴۴۰ مقدار requirement.
- ۱۳۳ ingredient reference profiles؛ هیچ‌کدام هنوز کامل/آماده مصرف عملیاتی گزارش نشده‌اند.
- ۴۸۹ added-supplement specifications.
- ۸ strain profiles.
- داده عملیاتی tenant، membership، lot، COA/assay، قیمت lot، inventory، policy، formula candidate و engine run وجود ندارد.

این اعداد وجود و ثبت داده را نشان می‌دهند، نه صحت نهایی یا مجوز مصرف آن‌ها. وضعیت approval و coverage باید برای هر profile و source version مستقل بررسی شود. added-supplement specs نباید با نیاز کل جیره یا composition واقعی یک premix یکی گرفته شوند.

### ۳.۲ گیت‌های علمی باز

- بازبینی محتوایی منبع، نسخه، locator، واحد، basis و scope برای تمام داده‌های seed شده باید در مسیر reviewer مجاز ثبت شود.
- requirement profileهای draft/partial و ingredient referenceهای ناقص نباید به‌صورت خودکار approved شوند.
- ingredient-use policy باید برای هر ماده و دامنه مصرف، منبع و شواهد، حداقل/حداکثر مجاز، سویه/جنس/سن و وضعیت بازبینی داشته باشد. هیچ حد عمومی یا inclusion پیش‌فرضی از جنس ۰ تا ۱ به‌عنوان سقف ایمن تلقی نشود.
- composition واقعی premix، غلظت هر nutrient، واحد/basis، نرخ مصرف، COA و نگاشت دقیق به added-supplement specs لازم است؛ افزودن مستقیم مقدار مکمل به قید نیاز کل ممنوع است.
- داده‌های مقاله یا قیمت فرضی فقط fixture آزمون‌اند؛ جایگزین COA، lot assay یا price snapshot واقعی نیستند.
- تست‌های جیره چهار فاز با ماتریس synthetic، رفتار solver و validator را می‌سنجند؛ تأیید نیازهای تغذیه‌ای واقعی یا توصیه خوراک نیستند.
- بازبینی حاضر استخراج مستقل و صفحه‌به‌صفحه تمام ۷۰۱ صفحه NASEM یا تأیید مجدد تمام ۱٬۴۴۰ مقدار نیست؛ هیچ ادعای جدیدی مبنی بر چنین بازاعتبارسنجی‌ای مطرح نمی‌شود. هدف، حفظ اعداد قبلاً تأییدشده و ممیزی گیت‌های فنی/metadata است.

## ۴. تطبیق موتور، API و رابط کاربری

| حوزه | وضعیت فعلی | نتیجه ممیزی |
|---|---|---|
| v1.6.3 core engine | بسته canonical و runtime در workflow مستقل تست و build می‌شود | حفظ شود؛ بازنویسی لازم نیست |
| مسیر اصلی فرمولاسیون | UI مسیر legacy را به‌عنوان اجرای معمول فراخوانی می‌کند؛ v1.6.3 دکمه Preview جداگانه دارد | انتقال کامل مسیر اصلی به v1.6.3 هنوز اثبات نشده؛ parity و golden tests لازم است |
| Requirement resolver | مسیر resolver و source snapshots در backend وجود دارد | بدون approval و داده واجد شرایط، fail-closed بماند |
| Analyze Exact Formula / Re-optimize | قرارداد محصولی تثبیت شده است | تست رگرسیون باید عدم تغییر درصدها در Analyze را تضمین کند |
| Multi-Blend | موتور چندفرمولی موجود؛ API فعلی فقط synthetic scenario در development | API عملیاتی مبتنی بر داده server-side و snapshotهای immutable وجود ندارد |
| Robust Formulation | موتور interval-robust موجود؛ API فعلی preview/synthetic است | lot/COA same-lot و bounds تأییدشده هنوز به گردش عملیاتی متصل نیست |
| Stock projection | منطق موجود است؛ بدون snapshot موجودی معتبر fail-closed | با نبود داده واقعی نباید فعال‌سازی مصنوعی شود |
| Procurement | محاسبات هسته‌ای موجود؛ supplier quote، MOQ، lead time، inbound و purchase order end-to-end ناقص | تکمیل orchestration و UI لازم است |
| Mixing sheet | محاسبه برگه توزین مورد انتظار وجود دارد | actual weight، operator sign-off، variance و reconciliation اتمیک با ledger کامل نیست |
| Inventory/FEFO | migrationها و RPCهای جدید در مسیر زنده/شاخه و آزمون محلی بررسی شده‌اند | تا backup proof و E2E tenant واقعی، پذیرش عملیاتی نهایی نیست |
| Policy review UI | APIهای backend موجود؛ UI کامل ساخت/صف بازبینی/تصویب وجود ندارد | blocker واقعی است |
| Offline/PWA | build و آزمون‌های خودکار PWA/offline موفق | آزمون واقعی Safari/iOS، Android، دو دستگاه و قطع/وصل شبکه باز است |

### نکته مهم درباره v1.6.3

در `frontend/src/App.tsx`، اجرای عادی `handleRunCandidate("legacy")` است و دکمه جداگانه `handleRunCandidate("v163")` با عنوان پیش‌نمایش موتور v1.6.3 وجود دارد. در `frontend/src/lib/api.ts` نیز endpointها جدا تعریف شده‌اند. این جداسازی باید تا زمان parity علمی/عددی و golden tests حفظ شود؛ حذف legacy یا تغییر default صرفاً با سبز بودن CI مجاز نیست.

## ۵. وضعیت زنده زیرساخت و امنیت

- Supabase پروژه `rizjpwmyvxvtbyzcnnvr`: ACTIVE_HEALTHY، PostgreSQL 17.12.
- ۹۵ migration ثبت‌شده؛ آخرین migration زنده `20261217114708_stage8_atomic_stock_snapshot_record_hash`.
- ۴۳/۴۳ جدول public دارای RLS؛ چهار جدول FORCE RLS.
- Security Advisor و Health Advisor در آخرین بازبینی بدون هشدار گزارش شده‌اند.
- چهار FK covering index در migration شاخه `20261217131000_stage8_fk_covering_indexes.sql` تعریف شده‌اند اما هنوز روی live اعمال نشده‌اند. تا backup و restore proof واقعی، این migration اجرا نشود.
- ۴۰ finding اطلاعاتی unused-index دلیل حذف index نیست؛ حذف فقط با query plan و workload واقعی توجیه می‌شود.
- شمار tenant، membership، site، lot، COA/assay، lot price، variant عملیاتی، movement، reservation، policy، formula candidate و engine run برابر صفر گزارش شده است.
- نام متغیر `SUPABASE_SERVICE_ROLE_KEY` در Railway API Variables ثبت شده؛ مقدار secret redacted است. ثبت متغیر به‌تنهایی اثبات عملیات privileged با JWT و membership واقعی نیست.
- Frontend فقط کلید عمومی Supabase دارد؛ service-role نباید به frontend یا GitHub منتقل شود.
- Railway API و Frontend هر دو deployment موفق و online داشته‌اند؛ API health-check داخلی Railway برابر 200 بوده است. این شاهد deploy/health است، نه آزمون کامل مرورگر، login، workspace، tenant isolation یا فرمولاسیون end-to-end.
- محدودیت رایگان حفظ شده؛ هیچ upgrade یا پرداختی نباید انجام شود.

## ۶. اسناد ناسازگار و اصلاح وضعیت مرجع

در repository تعدادی checkpoint تاریخی وجود دارد که وضعیت زمان خود را درست ثبت کرده‌اند، اما نباید به‌عنوان وضعیت امروز خوانده شوند:
- بخش‌های قدیمی README هنوز نسخه 0.10.2، آمار ۳۵۶ تست، ۳۶ جدول و ۷۵ migration را به‌عنوان baseline تاریخی نشان می‌دهند.
- انتهای TASK_TRACKER شامل snapshot قدیمی ۴۲ جدول، Cloudflare Pages/Render و عبارت «Full FastAPI migration not complete» است؛ این بخش قبل از deployment موفق Railway نوشته شده و برای وضعیت جاری باید با گزارش‌های ۱۷ دسامبر و deployment handoff خوانده شود.
- ابتدای برخی گزارش‌های Stage 8 snapshotهای قدیمی‌تر live دارند؛ الحاقیه‌های دارای timestamp جدیدتر همان سند ملاک وضعیت فعلی‌اند.
- فایل `backend/docs/STAGE8_RUNTIME_RECHECK_2026-12-17_FA.md` و بخش ۱۰ گزارش Stage 8 وضعیت پس از deployment Railway و ثبت متغیر service-role را ثبت می‌کنند.
- این گزارش جدید، مرجع تجمیعی انطباق فعلی است؛ تاریخچه اسناد قدیمی حذف یا بازنویسی نشده است.

## ۷. ترتیب اقدام‌های کم‌ریسک و وابستگی‌ها

1. مالک در محیط محلی مجاز `scripts/stage8/backup-live-supabase.sh` را اجرا کند؛ رمز دیتابیس فقط در prompt محلی وارد شود. dump و manifest خارج از Git نگهداری شوند.
2. Restore مستقل backup زنده روی PostgreSQL 17 جداگانه انجام و schema، data counts، functions, triggers, constraints, indexes, RLS, grants و ACL مقایسه شود.
3. پس از اثبات backup/restore، migration چهار FK index بازبینی و کنترل‌شده اعمال شود؛ سپس migration history و Performance Advisor دوباره بررسی شوند.
4. دو حساب واقعی/مجاز و دو tenant آزمایشی ایجاد شوند؛ cross-tenant read/write، Storage، JWT، sync retry، idempotency، conflict و inventory race با مجوز و داده کنترل‌شده E2E شود.
5. source/requirement review و ingredient-use policy را با reviewer مجاز و شواهد منبع تکمیل کنید؛ اعداد علمی تأییدشده را بدون دلیل تغییر ندهید.
6. lot، COA، same-lot assays، آزمایشگاه، قیمت و effective date واقعی وارد و بازبینی شوند.
7. parity مسیر v1.6.3 با golden fixtures و نتایج legacy بررسی شود؛ Analyze/Optimize و rounding gate جداگانه آزموده شوند؛ فقط پس از اثبات parity درباره default engine تصمیم بگیرید.
8. Multi-Blend/Robust/Stock/Procurement را به snapshotهای immutable سمت سرور متصل کنید؛ ورودی synthetic client در production هرگز پذیرفته نشود.
9. mixing actual-weight و reconciliation به ledger متصل شود؛ سپس UI فارسی و E2E با داده واقعی تکمیل شود.
10. Safari/iOS، Android، دستگاه کم‌حافظه، PWA offline، قطع/وصل شبکه و تست فارم/کارخانه خوراک انجام شود.
11. پس از تأیید علمی/فنی/میدانی مالک، release gate جداگانه تصویب شود. Stage 9 قبل از آن شروع نشود.

## ۸. کارهای انجام‌نشده در این ممیزی

- هیچ کد موتور، solver، API، UI یا migration تغییر نکرد.
- هیچ migration روی Supabase زنده اجرا نشد.
- هیچ داده tenant، lot، assay، COA، قیمت یا جیره مصنوعی در live ساخته نشد.
- backup/restore زنده اجرا نشد؛ این کار به رمز دیتابیس مالک و محیط محلی مجاز نیاز دارد.
- هیچ ادعایی مبنی بر تأیید نهایی علمی تمام requirementها یا آمادگی تولید مطرح نمی‌شود.

## تصمیم نهایی

پایه نرم‌افزاری و CI در این commitها سبز است و بسیاری از موتورهای تخصصی در بسته v1.6.3 موجودند. بااین‌حال اتصال عملیاتی کامل برخی قابلیت‌های Stage 8، approval داده‌های علمی و policyها، backup/restore زنده، دو tenant واقعی و پذیرش میدانی هنوز باز است.

**Stage 8: IN PROGRESS / NOT PASS برای پذیرش عملیاتی.**
**Research / Candidate-only؛ `production_eligible=false`.**
**PR #4 Draft بماند؛ Stage 9 شروع نشود.**


## الحاقیه تکمیلی — تطبیق دقیق Workbench و قابلیت‌های رابط کاربری

بررسی مستقیم `backend/src/adineh/main.py`، `frontend/src/App.tsx` و سند canonical داخل vendor با عنوان `MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE_FA.md` شکاف‌های زیر را روشن کرد:

1. Backend مسیر `POST /v1/rations/analyze` را دارد؛ اما در `App.tsx` هیچ درخواست frontend به این مسیر پیدا نشد. در نتیجه Analyze Exact Formula در API موجود است، ولی مسیر قابل استفاده و کامل آن در UI اثبات نشده است.
2. مسیر مستقل و کامل API برای عملیات manual workbench شامل add/remove/replace ingredient، اصلاح ماتریس و قیمت، bounds، locked inclusions، forced minimums، constraint overrides، ثبت علت تغییر و اجرای re-optimize در routeهای فعال `main.py` پیدا نشد.
3. سند vendor برای این Workbench قرارداد علمی روشنی دارد: تحلیل دستی بدون Solver و بدون normalize خودکار؛ Re-optimize به‌عنوان عملیات مستقل؛ تغییرات دستی به SCENARIO تنزل می‌کنند؛ expert override باید در Backend از نقش معتبر استخراج شود؛ عدم انطباق با acknowledgment به PASS تبدیل نمی‌شود. این قرارداد باید حفظ شود، اما اتصال محصولی آن کامل نیست.
4. در رابط فعلی صفحات Dashboard، Formulation، Ingredients، Profiles، Reports، Inventory و Settings دیده می‌شوند؛ صفحه/جریان مستقل مدیریت فارم/گله، Workbench کامل متخصص، مدیریت سناریوهای Multi-Blend/Robust، خرید end-to-end و ثبت وزن واقعی کارخانه در UI کامل نیستند.
5. کد backend دارای routeهای تحلیل و preview فرمولاسیون و endpointهای توسعه‌ای Multi-Blend/Robust است؛ وجود route یا سند vendor به معنی اتصال کامل UI نیست.
6. مدل‌های رشد جبرانی و Pre-Starter در بسته مرجع و مستندات علمی تعریف شده‌اند؛ در route list و جریان فعال UI، صفحه/endpoint محصولی مستقل و قابل پذیرش برای این دو قابلیت احراز نشد. باید در ادامه، بدون بازنویسی معادلات، صرفاً اتصال و وضعیت BLOCKED/SCENARIO آن‌ها بررسی شود.
7. Footer رابط نسخه برنامه `0.10.2` را نمایش می‌دهد؛ در package.json و backend نیز همین نسخه برنامه ثبت شده است. v1.6.3 نسخه موتور جیره است (`1.6.3+adapter.1`)، نه نسخه محصول/Frontend. بنابراین این دو شماره ذاتاً متناقض نیستند؛ فقط باید در مستندات تفاوت نسخه برنامه و نسخه موتور صریح باقی بماند.

**تصمیم:** این موارد نقص‌های اتصال محصولی و UI/API parity هستند، نه دلیل بازنویسی موتور علمی. پیش از هر فعال‌سازی باید contract test، golden fixtures، استقلال Analyze/Optimize و ثبت provenance حفظ شوند. تا آن زمان قابلیت‌ها ناقص یا Preview اعلام شوند.


## الحاقیه تکمیلی — کنترل علمی مدل رشد، Pre-Starter و Indian River

مستندات canonical داخل vendor package بررسی شدند: `RELEASE_STATUS_FA.md`، `FINAL_AUDIT_REPORT_FA.md`، `COMPENSATORY_PRESTARTER_INTEGRATION_v1_6_3_FA.md`، `PRESTARTER_COMPENSATORY_GROWTH_SCIENCE_FA.md`، `COMPENSATORY_MODEL_V0_2_RECOVERED_SPEC.json`، `TEST_RESULTS_FA.md` و `INDIAN_RIVER_INTEGRATION_FA.md`.

- مدل مکانیکی رشد جبرانی C03/C05 از نظر ساختار و مسیر کدنویسی بازیابی شده است؛ اما `cmax`، `tau_on` و سقف‌های BPD هنوز کالیبره نشده‌اند. `BP_actual` باید اندازه‌گیری یا با روش معتبر ترکیب بدن برآورد شود؛ وزن زنده به‌تنهایی کافی نیست. نبود این داده‌ها باید BLOCKED/SCENARIO بماند.
- مدل تجربی Solka 2026 محدود به Ross 308 نر و دامنه همان مطالعه (محدودیت ۵ یا ۱۰ روزه و شدت ۲۲٫۵ تا ۳۰ درصد) است. نتایج cross-validation درون مطالعه، اعتبارسنجی خارجی یا اثبات عملکرد در فارم ایران نیست.
- Pre-Starter در آدینه یک فاز سفارشی/اختیاری است و هدف عددی پیش‌فرض ندارد. مطالعه Ivanovich 2017 مربوط به Cobb 500 مخلوط‌الجنس است و نباید به Indian River یا سویه‌های دیگر تعمیم داده شود.
- Indian River Starter روز ۰ تا ۱۰ است؛ تمدید تا روز ۱۴ فقط با override ثبت‌شده و در صورت نرسیدن به وزن هدف. بعد از روز ۱۴ تمدید خودکار ممنوع است. راهنمای Indian River فاز استاندارد مستقل Pre-Starter را تعریف نمی‌کند.
- مقادیر `ADDED_AMOUNT` از مسیر premix مدیریت می‌شوند و نباید به‌عنوان ماده خام یا حداقل نیاز کل جیره وارد LP شوند.
- Indian River adapter دارای رجیستری و داده/فاز نسخه‌دار است، اما سند integration تصریح می‌کند اتصال کامل به ماتریس مواد اولیه معتبر و عملکرد کامل LP هنوز اثبات نشده؛ تعارض انرژی Finisher 2 و شکاف نسبت ایده‌آل AA در روز ۵۲ باید blocked باقی بمانند. Growth engine برای Indian River فعال نیست و هیچ proxy از سویه دیگر مجاز نیست.
- بانک مواد اولیه بسته v1.6.3 در تست‌ها ۸۴ رکورد انرژی قرنطینه‌شده دارد؛ داده پژوهشی/مطالعه‌ای نباید به داده عملیاتی solver تبدیل شود.
- Core package در manifest و Vendor CI معتبر است؛ تست‌های Core/Bank و تست‌های گسترده runtime نرم‌افزار، صحت نرم‌افزاری را نشان می‌دهند، نه کالیبراسیون زیستی یا تأیید جیره تجاری.

**نتیجه علمی:** در اسناد بررسی‌شده، محدودیت‌های مهم علمی به‌درستی ثبت و fail-closed شده‌اند؛ خطر اصلی فعلی، فعال‌سازی زودهنگام داده‌های draft/partial یا نمایش قابلیت‌های متصل‌نشده به‌عنوان قابلیت عملیاتی است. هیچ عدد یا معادله علمی در این ممیزی تغییر نکرده است.


## Incident addendum — workspace creation 502 / Railway port mismatch — 2026-12-17

### Evidence

- Supabase Auth login succeeded and reads of `tenant_memberships` returned HTTP 200 for the user's active session.
- The frontend's `createWorkspace()` chooses the Railway API path whenever `VITE_API_BASE_URL` is configured; it POSTs to `/v1/workspaces`. It does not invoke the Supabase Edge Function in this deployed configuration.
- Railway HTTP logs recorded the actual iPhone POST requests to `/v1/workspaces` returning HTTP 502. `upstream_errors` repeatedly reported `connection refused` against the API replica.
- The API runtime log for the live deployment explicitly reported Uvicorn listening on `0.0.0.0:8080`.
- The Railway API service domain was configured to route to container port `8000`. This was a concrete listener/target mismatch; it explains the 502 before FastAPI route execution.
- The API service itself was otherwise Online with one running replica and successful `/health` internal health checks.

### Corrective action applied

- Updated the existing Railway API service domain `adineh-api-production.up.railway.app` target port from `8000` to `8080`.
- This was a live routing configuration change; no app source, Docker image, database, migration, key or tenant data was changed.
- Post-change Railway configuration confirms targetPort `8080`; API and Frontend both report Online, one running replica each, zero recent failed deployments, and no pending Railway work.
- No new user workspace was created by this investigation.

### Remaining verification

- External web fetch from this environment cannot reach the Railway health URL, and no post-change user POST has yet been observed. Therefore the root cause is identified and routing is corrected, but successful end-to-end workspace creation must be confirmed by one retry in the app.
- If the retry still fails, inspect the new HTTP status and API log for `/v1/workspaces`. At that point the request should reach FastAPI; any Supabase RPC or JWT error will appear as an application response rather than an upstream connection refusal.


## Incident addendum — workspace creation 503 / Supabase opaque secret key header — 2026-12-17

### Evidence and root cause

- After the Railway API domain target was corrected to port 8080, the user's POST requests reached FastAPI and `/v1/workspaces` invoked `adineh_create_tenant`.
- Railway API logs recorded Supabase PostgREST returning HTTP 401 for `POST /rest/v1/rpc/adineh_create_tenant`; the backend correctly surfaced this dependency failure as HTTP 503.
- `backend/src/adineh/database.py::_admin_headers()` sent the configured key in both `apikey` and `Authorization: Bearer` headers.
- Supabase's modern opaque `sb_secret_...` API keys are not JWTs and must be sent only in the `apikey` header. Sending the same opaque key as a Bearer JWT causes authentication rejection. Legacy JWT-based `service_role` keys continue to use both headers.
- The live Railway secret value is sealed/redacted from this integration, so its exact value/prefix was not read. The code now safely supports both documented formats and rejects publishable/unknown key formats without logging the key.

### Corrective action and deployment

- Updated `_admin_headers()` to send modern `sb_secret_...` keys only as `apikey`; legacy JWT keys retain `apikey` plus `Authorization: Bearer`.
- Added fail-closed rejection for unknown/publishable key formats. No key was copied into source control, logs, or this report.
- Commit: `83f884c7ce5d18b2d46349a08cfb8146bbe515d9` (`fix(supabase): support opaque secret API keys`).
- Railway API deployment `ca818e7e-1cc7-451e-91f7-8ee860bb0e32` completed SUCCESS. Runtime logs confirm Uvicorn listening on `0.0.0.0:8080` and Railway `/health` check succeeded with HTTP 200.
- No database migration, RLS policy, tenant data, or secret value was changed.

### Remaining verification

- The API is deployed and healthy, but a successful authenticated `POST /v1/workspaces` has not yet been observed after this fix. The owner must retry workspace creation in the app; then inspect the resulting request and verify tenant/membership creation before declaring the workflow fixed.
- If 503 persists, inspect the new Supabase response. A 401 would then suggest the configured key itself is wrong, disabled, from another project, or not a valid secret/service-role key; do not expose the key in chat or logs.
- The fix preserves RLS and the existing server-side tenant authorization model; do not replace the server key with a publishable key or weaken policies.

## Diagnostic addendum — repeated workspace 503 after secret-key header change — 2026-12-17

### New production evidence

- Four iPhone POST requests to `/v1/workspaces` on deployment `ca818e7e-1cc7-451e-91f7-8ee860bb0e32` returned application HTTP 503 between 18:14:36Z and 18:15:18Z. They reached the FastAPI replica; this was not a Railway ingress connection refusal.
- Supabase Auth JWKS retrieval returned HTTP 200, and the user's RLS-filtered `tenant_memberships` read returned HTTP 200. This supports that the frontend session was active and the API's ES256/JWKS verification path was functioning at that time.
- A targeted Supabase edge-log query for `/rest/v1/rpc/*` returned no matching RPC requests during the failed attempts after deployment `ca818e7e...`. Thus the latest 503s are not yet evidence of a PostgREST 401; the request appears to fail before the RPC reaches Supabase.
- Live database inspection confirms `public.adineh_create_tenant(p_user_id uuid, p_tenant_name text)` exists, returns UUID, and is executable by `service_role`. `service_role` also has INSERT privileges on `tenants` and `tenant_memberships`. No schema or RLS change is justified by current evidence.

### Diagnostic instrumentation deployed

- Commit `8acc403f168e982457bd3e798d9417a146e8aebd`: trim whitespace around `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`; preserve safe handling for modern `sb_secret_` and legacy JWT service-role formats; add non-secret key-format classification logs; log RPC start/success/rejection/transport errors without logging credentials or request payloads.
- Commit `61f3bdefe836ff3757ff698f6f30ecc71e6e0b80`: add safe stage markers around workspace token verification and tenant RPC invocation.
- Railway API deployment `ff8ade0d-e466-4ce8-bef5-2ad116a9d5c5` for commit `61f3bdef...` completed SUCCESS; API and Frontend each report one running replica, zero crashed replicas, and no Railway warnings/critical issues.
- CI runs for Stage 8 database verification, Vendor v1.6.3 validation, and Adineh CI were still in progress at the time of this report; no passing conclusion is asserted.

### Required next observation

- A new owner-initiated workspace-create attempt after deployment `ff8ade0d...` is required to capture the stage logs. If token verification succeeds but `supabase_admin_key_invalid_format` appears, inspect the Railway variable configuration (never copy the key into chat). If `supabase_rpc_request_started` appears, correlate with Supabase edge logs and use the recorded upstream status/code to identify authentication, grant, constraint, or function failure.
- No tenant rows were created during this investigation. No production data, keys, RLS policies, or migrations were changed.