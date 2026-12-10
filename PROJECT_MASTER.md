# سند مادر پروژه — جیره‌نویسی طیور آدینه

## هدف
ساخت سامانه حرفه‌ای طراحی، تنظیم، ارزیابی و بهینه‌سازی جیره طیور برای مرکز تخصصی سلامت طیور آدینه؛ با اولویت صحت علمی، کارکرد پایدار در اینترنت ناپایدار و امکان توسعه و اتصال به سایر سامانه‌ها.

## نیازمندی‌های قطعی
1. Offline-first: ورود اطلاعات، مشاهده داده‌های قبلاً همگام‌شده و اجرای محاسبات اصلی در حالت بدون اینترنت.
2. همگام‌سازی پس از اتصال، همراه با صف عملیات پایدار، شناسه یکتای عملیات، تلاش مجدد کنترل‌شده و تشخیص تعارض.
3. رابط کاملاً فارسی و RTL؛ تقویم شمسی در ورودی/نمایش؛ ساعت ۲۴ ساعته؛ اعداد و قالب‌های فارسی در UI.
4. زمان در لایه ذخیره‌سازی/API با ISO 8601 و UTC یا offset صریح ذخیره شود؛ نمایش بر اساس timezone انتخابی (پیش‌فرض پیشنهادی: Asia/Tehran، قابل تنظیم).
5. API نسخه‌دار، شناسه‌های پایدار و قراردادهای داده مستند برای اتصال آتی به سامانه واکسیناسیون و سامانه پرورشی.
6. قابلیت ثبت منبع، نسخه و تاریخ اعتبار داده‌های مواد اولیه، نیازهای غذایی و استانداردها.
7. عدم ادعای صحت بالینی/تغذیه‌ای بدون اعتبارسنجی علمی و آزمون.

## معماری هدف (موقت تا بررسی ZIP)
- برنامه وب قابل نصب (PWA) با Service Worker برای cache پوسته و دارایی‌های برنامه.
- پایگاه داده محلی مرورگر (ترجیحاً IndexedDB) به‌عنوان لایه کار در حالت آفلاین.
- مخزن همگام‌سازی (Outbox/Inbox) با عملیات idempotent، شناسه UUID، زمان ایجاد/ویرایش، نسخه رکورد و وضعیت همگام‌سازی.
- سرور و Supabase به‌عنوان مرجع همگام‌شده، نه تنها محل نگهداری داده موردنیاز کاربر.
- موتور محاسبات جیره تا حد امکان مستقل از UI و قابل اجرا در دستگاه؛ خروجی محاسبه همراه نسخه موتور و ورودی‌ها ثبت شود.
- API عمومی فقط از طریق قراردادهای نسخه‌دار؛ ارتباط سامانه‌ها با شناسه‌های خارجی و جدول نگاشت انجام شود.

## قواعد تعارض و همگام‌سازی
- حذف‌ها به‌صورت tombstone ثبت شوند تا حذف آفلاین در همگام‌سازی از بین نرود.
- عملیات تکراری با operation_id تکرارپذیر و بی‌اثر (idempotent) باشند.
- برای رکوردهای علمی/فرمول‌های جیره، تعارض با overwrite خاموش حل نشود؛ نسخه‌ها نگهداری و تعارض برای تصمیم کاربر/قواعد دامنه نمایش داده شود.
- زمان دستگاه به‌تنهایی معیار قطعی تقدم تغییرات نباشد؛ از نسخه رکورد و زمان سرور در کنار audit trail استفاده شود.
- همگام‌سازی مرحله‌ای و قابل بازیابی باشد؛ قطع ارتباط در میانه عملیات نباید داده را گم کند.

## تقویم و زمان
- تقویم نمایشی اصلی: هجری شمسی.
- ذخیره‌سازی: تاریخ/زمان استاندارد ISO 8601؛ تاریخ‌های بدون زمان به‌صورت DATE مستقل.
- منطقه زمانی: قابل تنظیم؛ مقدار پیش‌فرض پیشنهادی Asia/Tehran تا زمان تأیید.
- تبدیل شمسی/میلادی باید با کتابخانه معتبر و آزمون مرز سال کبیسه انجام شود؛ از تبدیل دستی و پراکنده در اجزای UI پرهیز شود.
- همه پیام‌ها، گزارش‌ها، نام ماه‌ها، روز هفته، ساعت و انتخابگر تاریخ فارسی باشند.
- داده تبادلی API به قالب استاندارد میلادی/ISO محدود شود و در UI فارسی نمایش داده شود.

## اتصال به سامانه‌های دیگر
- API versioning (برای نمونه /api/v1) و OpenAPI.
- هر موجودیت کلیدی شناسه داخلی UUID و در صورت نیاز external_id + source_system داشته باشد.
- قراردادهای تبادل اولیه: مشخصات گله/دوره پرورش، مواد اولیه و ترکیب تغذیه‌ای، نسخه جیره، برنامه تغذیه و رخدادهای مرتبط.
- اتصال واقعی به سامانه واکسیناسیون و سامانه پرورشی فقط پس از بررسی ساختار و مجوزهای آن سامانه‌ها انجام می‌شود.
- کلیدها و توکن‌های اتصال فقط در Secret/Environment و هرگز در مخزن عمومی قرار نگیرند.

## اصول علمی موتور جیره
- تفکیک ماده اولیه، آنالیز تغذیه‌ای، واحد، مبنای ماده خشک/As-fed، منبع، روش اندازه‌گیری و عدم‌قطعیت.
- تفکیک انرژی قابل متابولیسم، پروتئین خام، اسیدهای آمینه کل و قابل‌هضم، کلسیم، فسفر قابل‌دسترس/قابل‌هضم، سدیم، کلر، پتاسیم، چربی، فیبر و سایر قیود موردنیاز.
- مشخص بودن گونه/لاین/سن/مرحله تولید/جنس/شرایط محیطی و نسخه استاندارد نیازها.
- بهینه‌سازی فقط با قیود و داده‌های معتبر؛ امکان گزارش محدودیت‌های حل، infeasible و داده ناقص.
- خروجی باید مواد، درصد inclusion، هزینه، nutrient matrix، قیود فعال، slack و نسخه منابع را نشان دهد.
- داده نمونه یا پیش‌فرض نباید به‌عنوان داده واقعی/توصیه قطعی معرفی شود.

## امنیت و حریم خصوصی
- مخزن Public است؛ هیچ داده فارم واقعی، اطلاعات شخصی، رمز، service_role key، access token یا فایل .env واقعی commit نشود.
- فقط publishable/anon key در کلاینت و فقط با RLS صحیح مجاز است؛ کلید محرمانه فقط سمت سرور.
- تمام جداول schema در معرض Data API باید RLS داشته باشند و سیاست‌ها بر اساس نقش و مالکیت واقعی تعریف شوند.
- پیش از استقرار، audit امنیتی و بررسی dependencyها انجام شود.

## وضعیت
- بسته MVP v0.9 و Developer Handoff v0.8 دریافت و بررسی شده‌اند.
- stack اولیه و migration اجرایی در شاخه feature/v0.10-foundation پیاده شده‌اند.
- وضعیت واقعی کد، CI و Supabase در انتهای همین سند و HANDOFF.md نگهداری می‌شود؛ این پروژه دیگر در مرحله انتظار برای دریافت ZIP نیست.

## خانواده محصولات و قابلیت استفاده مجدد
جزئیات معماری در [ARCHITECTURE_PRODUCT_FAMILY.md](ARCHITECTURE_PRODUCT_FAMILY.md) ثبت شده است. سامانه باید از ابتدا امکان استفاده از هسته مشترک برای مرغ گوشتی، پولت، تخم‌گذار، مرغ مادر و شترمرغ را داشته باشد. هسته نرم‌افزاری مشترک است اما Nutrition Domain Pack، استانداردها و آزمون‌های علمی هر گونه/سیستم تولید مستقل و نسخه‌بندی‌شده‌اند. هیچ نیاز غذایی از گونه‌ای به گونه دیگر کپی یا به ارث برده نمی‌شود.

## اصلاح معماری محصولات مستقل
طبق تصمیم کاربر، نرم‌افزارهای گوشتی، پولت، تخم‌گذار، مادر و شترمرغ در صورت نیاز به‌صورت پروژه‌ها و نرم‌افزارهای جداگانه ساخته می‌شوند؛ ادغام همه آن‌ها در یک برنامه واحد هدف نیست. هر محصول چرخه توسعه و استقرار مستقل خواهد داشت. ارتباط میان آن‌ها فقط در صورت نیاز، از طریق قراردادهای API نسخه‌دار یا تبادل فایل استاندارد، با شناسه‌های پایدار، مجوز، ثبت audit و امکان کار در اینترنت ناپایدار برقرار می‌شود. هیچ محصولی برای کارکرد اصلی به محصول دیگر وابسته نیست. جزئیات در ARCHITECTURE_PRODUCT_FAMILY.md.


## وضعیت اجرایی به‌روزشده — 2026-12-04 / v0.10 foundation
- هر دو بسته منبع در GitHub دریافت و به‌صورت غیر اجرایی استخراج/بررسی شده‌اند: MVP v0.9 و Developer Handoff v0.8 به‌همراه Continuity Archive.
- قرارداد توسعه v0.7، نقشه اجرا، رجیستر علمی، گیت‌های باز و manifestها مبنای توسعه هستند. مجوز فازهای زیرساخت، registry، تحلیل محدود و LP candidate برقرار است؛ انتشار جیره تجاری و فعال‌سازی تولیدی مدل‌های زیستی NO-GO است.
- معماری اجرایی در docs/project/ARCHITECTURE_v0.10.md ثبت شده است.
- برنامه وب فارسی RTL/PWA، IndexedDB و حل‌گر HiGHS WASM در شاخه feature/v0.10-foundation قرار دارند.
- Supabase مستقل پروژه با شناسه rizjpwmyvxvtbyzcnnvr انتخاب شده؛ migration اولیه اعمال و 23 جدول از 23 جدول دارای RLS، 31 policy، چهار trigger و دو تابع امنیتی private تأیید شده‌اند.
- CI در commit f217839bf9373632ca7e06233e2349d8c3d1fbe7 موفق شده است (backend tests + frontend typecheck/build/tests).
- هنوز sync API، conflict resolution، ورود کامل مواد اولیه و پروفایل‌های تغذیه‌ای، ذخیره دائمی engine runs و آزمون زنده cross-tenant با دو کاربر واقعی تکمیل نشده‌اند. نسخه فعلی production-ready نیست.

## وضعیت توسعه تکمیلی v0.10 — 2026-12-04
- شش محور اصلی از حالت طرح به پیاده‌سازی رسیده‌اند: sync و conflict flow، lot/COA/analysis/price، source registry، source-aware resolver، engine persistence/report و رابط RTL/PWA.
- سیاست انتخاب منبع: breeder recommendation تأییدشده برای strain/sex/age/target market weight/basis دقیق اولویت دارد؛ فقط nutrientهای فاقد مقدار شرکت می‌توانند از NASEM fallback بگیرند، آن هم فقط در scope مجاز Table 14-1 یا 14-3.
- NASEM 14-1 عمومی نیست: محدود به Cobb500 early-developing و دامنه/جنسیت مندرج در منبع. NASEM 14-3 عمومی نیست: male pooled Ross/Cobb و بازه live BW مندرج در جدول.
- market-weight bands شرکت در دیتابیس به‌صورت عددی و تست‌شده اعمال شدند؛ market weight از live weight جدا است.
- HiGHS WASM Worker برای offline Candidate به UI متصل شد؛ source preview فقط در صورت approved و license-cleared بودن cache می‌شود و cache پس از 7 روز منقضی است. Offline output فقط local candidate است و قبل از تولید باید آنلاین بازاعتبارسنجی شود.
- تعداد live DB: 26 جدول، 26 RLS، 35 policy و 6 trigger؛ 16 migration در فایل و remote هم‌ترازند.
- بانک علمی: 6 سند، 6 نسخه، 7 سویه، 13 پروفایل، 1,362 مقدار و 432 added-supplement spec. همه پروفایل‌ها فعلاً draft/partial و مجوزها unknown هستند؛ از این رو Candidate تجاری مسدود است.
- داده واقعی tenant هنوز وجود ندارد: صفر عضویت tenant، صفر lot/analysis/price، صفر engine run/candidate. آزمون واقعی دو tenant و فارم هنوز لازم است.
- آخرین وضعیت جزئیات و گیت‌ها در TASK_TRACKER.md و DATABASE_STATUS.md ثبت شده است.


## بازبینی انتها‌به‌انتها — 2026-12-04
- هر دو archive ورودی از GitHub قابل بررسی بودند: بسته Developer Handoff v0.8 (7z، شامل ZIP داخلی و Continuity Archive تو در تو) و MVP Engineering v0.9. فایل‌های استخراج‌شده در شاخه `intake/archive-inspection` موجودند؛ گزارش manifest برای 227 ورودی وضعیت OK دارد و هیچ FAIL/ERROR/MISSING ثبت نشده است.
- Supabase: 18 migration local/remote؛ 26/26 جدول public با RLS؛ 35 policy؛ Security Advisor بدون finding.
- کشف و رفع مجوزهای اضافی inherited: anon/authenticated قبلاً روی برخی/بسیاری از جداول TRUNCATE/MAINTAIN و مجوزهای غیرضروری داشتند. Migration least-privilege اجرا شد؛ audit زنده اکنون 0 جدول client با TRUNCATE و 0 جدول client با MAINTAIN نشان می‌دهد.
- مجوزهای SELECT افزودنی‌ها و SELECT/INSERT قیمت lot نیز با policyهای RLS هم‌تراز شدند.
- CI جدید ناسازگاری FastAPI telemetry با OpenTelemetry API 1.46 را آشکار کرد؛ وابستگی OpenTelemetry به بازه سازگار محدود شد. Regression test امنیتی اضافه شد؛ CI نهایی commit باید پیش از تحویل سبز شود.
- مهم‌ترین گیت‌های واقعی هنوز بازند: 13/13 profile draft/partial، license status ناشناخته، 432 مشخصه مکمل هنوز به قید مستقل premix در LP وصل نشده، داده lot/COA/price و tenant واقعی صفر، آزمون cross-tenant و دستگاه واقعی انجام نشده است.
- بنابراین زیرساخت و حفاظت داده بهبود یافته‌اند، اما محصول هنوز برای جیره تجاری/تولیدی مجاز نیست.


## ممیزی نهایی انتها‌به‌انتها — 2026-12-04 (آخرین snapshot)
- آخرین commit شاخه feature/v0.10-foundation: `43ab000b52134a533ee3c26967165c06c5e9b0fe`; PR #2 Draft و merge نشده.
- CI همین commit در دو run موفق است: Backend 196 pytest، compileall و OpenAPI؛ Frontend 10 تست، TypeScript و PWA build.
- archive inspection: 227 مورد manifest OK؛ هیچ FAIL/ERROR/MISSING در فهرست بررسی‌شده.
- Supabase: 18 migrations، 26/26 RLS، 35 policy، 6 trigger، Security Advisor بدون finding.
- کشف و اصلاح privilege escalation از طریق TRUNCATE/MAINTAIN؛ default ACL owner=postgres با probe زنده تأیید شد.
- صف review منبع owner-only و خروجی metadata-only اضافه شد.
- NASEM fallback priority-aware شد: 14-1 برای Cobb500 early-developing با priority 10؛ 14-3 فقط برای male pooled Ross/Cobb و weight scope با priority 20؛ ties/overlap به ambiguity block می‌شوند.
- گیت‌های علمی/حقوقی و premix همچنان بازند: 13 profile draft/partial، license unknown، 432 supplement spec بدون composition واقعی premix برای قید مستقل LP.
- هیچ داده واقعی tenant، lot، analysis، price یا engine run وجود ندارد؛ بنابراین cross-tenant و end-to-end live هنوز انجام نشده است. Production recommendation ممنوع باقی می‌ماند.


## آخرین وضعیت v0.10.1 — 2026-12-04
- CI روی code commit `d170be0dd8ac210c206c59180e9c5004e0320811` سبز: backend 195 tests، frontend 10 tests، typecheck/build/OpenAPI.
- Dependency audit: pip-audit بدون vulnerability؛ npm audit صفر vulnerability.
- Workbox حذف و service worker اختصاصی اضافه شد؛ cache فقط app shell/assetها و HiGHS را پوشش می‌دهد و API/Auth/Storage را cache نمی‌کند.
- 18 migration local/remote؛ engine versions برای analysis و LP نسخه 0.10.1 با وضعیت test_passed و CI hash ثبت شدند.
- هشدارهای غیرمسدودکننده و تست‌های واقعی browser/device در handoff ثبت شده‌اند.
- Production/scientific gates همچنان باز و صریح‌اند؛ source license، complete coverage، premix integration و داده واقعی فارم هنوز وجود ندارد.


## CI نهایی پس از engine registry
- Commit `43ab000b52134a533ee3c26967165c06c5e9b0fe`، runهای `47394959551` و `47394948853`: Backend 196، Frontend 10، همه سبز.
- npm audit صفر vulnerability؛ pip-audit بدون vulnerability.
- 18/18 migration محلی و remote؛ engine versions 0.10.1 با test_passed ثبت شده‌اند.


- گزارش CI پس از migration registry و تست 196تایی: `docs/validation/CI_2026-12-04_post_registry.md`; SHA-256: `ff7ad3657b4eb86b09fea891af86d8befabf90e6c72e2cd689c7a9015063663b`.


- Remaining reproducibility gate: frontend/backend lockfiles are not yet committed. Direct frontend dependencies are pinned and CI audits dependencies, but transitive resolution is not fully deterministic until lockfiles are added.


## ممیزی زنده و ادامه توسعه — 2026-12-04 / آخرین وضعیت قابل اتکا
این بخش بر وضعیت زنده GitHub و Supabase استوار است و بر snapshotهای تاریخی بالاتر اولویت دارد.
- شاخه توسعه: `feature/v0.10-foundation`؛ PR #2 همچنان Draft و merge نشده است.
- هر دو ورودی اصلی (MVP Engineering v0.9 و Developer Handoff v0.8 با ZIPهای تو‌در‌تو) در شاخه `intake/archive-inspection` استخراج و بررسی شده‌اند؛ manifest شامل 227 مورد OK و صفر مورد FAIL/ERROR/MISSING است.
- فایل‌های migration محلی و تاریخچه Supabase اکنون دقیقاً 34/34 و از نظر version/name هم‌تراز هستند؛ آخرین نسخه remote برابر `20261204203138` است.
- وضعیت زنده DB: 26/26 جدول public دارای RLS، 32 policy و 6 trigger در schema public. پروژه Supabase در وضعیت ACTIVE_HEALTHY و PostgreSQL 17.12.0.002 است.
- Supabase Issues checks کامل‌اند؛ finding امنیتی گزارش نشده است. 28 unused-index فقط INFO عملکردی‌اند و تا ایجاد workload واقعی حذف نمی‌شوند.
- بانک علمی فعلی: 6 سند، 6 نسخه، 7 سویه، 13 پروفایل، 1,362 مقدار نیازمندی، 432 مشخصه افزودنی و 27 قلم catalog. هر 13 پروفایل draft/partial و مجوز همه اسناد unknown است؛ اجرای تجاری مسدود می‌ماند.
- NASEM 14-1 فقط Cobb500 early-developing و محدوده/جنسیت جدول؛ NASEM 14-3 فقط نرهای pooled Ross/Cobb و جدول BW تا 4,300 g است. دامنه 108–4,306 g مربوط به رگرسیون مجزاست و پیاده‌سازی نشده. هیچ‌کدام عمومی برای همه سویه‌ها نیستند.
- بازبینی منبع جهانی نیازمند عضویت فعال workspace owner به‌علاوه platform_source_reviewer است؛ در حال حاضر allowlist خالی است. هیچ‌کس به‌صورت خودکار reviewer نشده است.
- tenant membership، lot، analysis، price، engine run و formula candidate واقعی همگی صفرند. تست دو tenant، داده آزمایشگاهی واقعی، موبایل/iOS و مجوز منابع هنوز باز هستند.
- آخرین CI سبزِ مشاهده‌شده پیش از اصلاحات اخیر: 230 تست Backend، 12 تست Vitest و 2 تست Playwright؛ smoke test حل‌گر HiGHS WASM و تست PWA offline نیز موفق. CI commitهای بعدی پس از اصلاحات در حال اجرا/انتظارند و نباید تا پایان آن‌ها «سبز نهایی» اعلام شود.
- محصول برای ادامه توسعه و ورود کنترل‌شده داده آماده است؛ برای توصیه جیره تجاری/تولیدی production-ready نیست.


## تأیید نهایی CI و capability منبع — 2026-12-04
- آخرین commit کد تست‌شده: `4e23adc5d97f364be57ae8336378724d4505287b`؛ GitHub Actions run `47419943382` موفق.
- Backend: 230 تست passed، compileall، OpenAPI export، production Compose validation و Docker image build موفق؛ pip-audit بدون آسیب‌پذیری شناخته‌شده.
- Frontend: 12 تست Vitest و 2 تست Playwright passed؛ TypeScript/PWA build، HiGHS WASM smoke و offline shell reload موفق؛ npm audit صفر vulnerability.
- Migrationها 34/34 دقیقاً با Supabase هم‌ترازند. Migration `20261204203138_platform_reviewer_capability_rpc` قابلیت reviewer را فقط برای service_role قابل خواندن می‌کند؛ UI دکمه‌های review را برای owner فاقد این نقش پنهان می‌کند.
- بررسی permission زنده: anon/authenticated قادر به فراخوانی capability RPC یا خواندن جدول reviewer نیستند؛ service_role مجاز است. allowlist فعلاً صفر است.


## Verified project snapshot — 2026-12-05

- Current dev version 0.10.2, branch `feature/v0.10-foundation`, source commit `1402b2316772ae3bd4147d16ada014417dc96125`; PR #2 remains open Draft and main is not merged.
- Final CI run 47426024296 passed: 248 backend, 19 Vitest, 2 Playwright; dependency audits clear; HiGHS WASM/PWA offline, Docker build and hardened container health smoke passed.
- Both original archives were verified in CI: 55 MVP v0.9 and 137 v0.8 continuity SHA-256 entries (192 total).
- Supabase is live and synchronized at 36/36 migrations; 26/26 public tables RLS, 32 policies, 6 triggers, no Security Advisor findings. Numeric source reads are approval/license-gated.
- Engine registry has `ration_analysis@0.10.2` and `ration_lp@0.10.2` at `test_passed`, not approved.
- Product remains broiler MVP / candidate-only. All 13 source requirement profiles are draft/partial and licenses unknown; no live lots, COAs, lab analyses, prices, tenants, engine runs or candidates exist.
- Open release gates: scientific/legal source approval, platform reviewer identity, premix composition/COA and semantics, real ingredient data, live tenant isolation, offline sync/device tests, feed-mill/biological validation, additional poultry product families and production deployment.


## Follow-up branch integration CI — 2026-12-05
- After the engine registry migration, report-hash test and documentation commit, branch head `c2eb067a97f6c0f7920d0dd06170cb32c84b7556` passed GitHub Actions run `47426688781`.
- This integration run includes the registry/report SHA-256 assertion: Backend **249 passed**, Frontend **19 passed**, Playwright **2 passed**; archive integrity 192 entries, pip-audit, npm audit, Docker build and hardened container health smoke all passed.
- The engine registry evidence remains anchored to engine source commit `1402b2316772ae3bd4147d16ada014417dc96125` and report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`; the later commit adds registry/report integration and documentation, not engine logic.


## Independent audit follow-up — 2026-12-05

- Code hardening: UI labels now show 0.10.2; backend ration analysis enforces declared ingredient min/max bounds and has below/above-bound regression tests.
- GitHub Actions run 47430406985 on commit 63bddc46e448b95ea0bb0838dcff5525f436b127 passed: Backend 251, Vitest 19, Playwright 2; npm audit 0 vulnerabilities; pip-audit no known vulnerabilities; HiGHS WASM smoke passed; PWA offline test passed; Docker build/hardened health smoke passed.
- The same CI run verified the checked-in v0.9 SHA manifest is byte-identical to the manifest inside the original ZIP and all 55 entries pass SHA-256; original 7z/nested ZIP and 137 continuity entries also pass. This is archive integrity and manifest-copy verification, not a complete semantic crosswalk of every historical file to current source modules.
- Live Supabase audit: 36 migrations aligned at audit start; 26/26 public tables RLS; 32 policies; six non-internal public triggers; no public SECURITY DEFINER functions. All six source licenses unknown; 13 requirement profiles and 432 supplement specs remain draft/partial; 27 catalog ingredients with one premix; no real tenant/lot/COA/analysis/price/run/candidate records.
- Critical unresolved product-safety gate: UI currently supplies 0..1 bounds for every ingredient and server code accepts these client-declared bounds. A source-backed, approved, license-cleared ingredient-use policy model is required before production optimization. Current analysis validation only checks declared bounds, not scientific legitimacy.
- NASEM 2026 Table 14-1 CSV includes daily body-weight values; the live normalized requirement table currently stores four other series per sex/day and omits the body-weight reference series. Preserve it separately as reference data; do not make it an LP nutrient or hard weight filter.
- Official scientific benchmark references: NASEM 10th edition (2026), official Ross 2022 and Cobb 2022 specifications, Hubbard Efficiency Plus 2022, UGA WUFFDA RB 438 (reviewed 2024), and Pesti et al. UffdAu (Poultry Science 103, 103636, 2024; DOI 10.1016/j.psj.2024.103636). Energy/digestibility systems remain distinct; no implicit conversion.

**Release decision remains NO-GO.** CI verifies software behavior, not source licensing, biological/nutritional validity, feed-mill feasibility, real-lot data quality, tenant isolation acceptance or production readiness.


## Reproducibility and scientific data audit — 2026-12-05

### Data/seed corrections completed
- NASEM 2026 Table 14-3: corrected all 33 first-band normalized rows to the printed 0–600 g interval; corrected profile table scope to 0–4,300 g; retained the separate 108–4,306 g SID-lysine regression midpoint domain as research-only/not implemented. The source JSON and SQL seed now match the applied migrations, including the regression-domain metadata and selection notes.
- Refreshed the draft NASEM14_3 normalized-extract SHA-256 from the prior value to `24ab91d2ddb0526df0930f997f815c8de19291dfe8cb164ebcb185d2bada7bb4`; NASEM14_1 hash remained unchanged. A live seed dry-run returned zero new profiles/values, confirming the seed hash now matches live normalized data.
- Added source-data regression tests: all 56 daily NASEM14_1 rows for both sexes are checked against the four normalized series; all 55 NASEM14_3 source rows are checked against 165 normalized values, including nutrient roles and BW bands. The NASEM14_1 BW reference series is still absent from the normalized DB and remains a tracked non-constraint data-fidelity task.
- Added the missing reproducible breeder seed from `data/requirements/breeder_profiles_v1.json` (10 profiles, 749 requirement values, 432 added-supplement rows) and configured both seed files in `supabase/config.toml`; local PostgreSQL major version now matches live PostgreSQL 17.
- Fixed breeder seed idempotency: a unique source-row identity index plus profile-derived scope reconstruction now matches existing normalized rows. A live transaction/rollback seed probe returned 0 inserted profiles, 0 requirement values and 0 supplement rows; the existing 432 rows were not duplicated.
- Live migrations now **39/39 exact match** between GitHub and Supabase. Security Advisor still has no findings; 28 unused-index notices remain informational pending real workload measurements.

### Latest full CI
- Run [47432724820](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47432724820), commit `332028bca8d4687d5bce0b5ea77bca948379258b`: Backend **258 passed**; Vitest **19 passed**; Playwright **2 passed**.
- Archive integrity: 55 original v0.9 entries and 137 v0.8 continuity entries (192 total) passed SHA-256/CRC; checked-in v0.9 manifest matches original ZIP manifest byte-for-byte.
- npm audit: 0 vulnerabilities; pip-audit: no known vulnerabilities; HiGHS WASM smoke, PWA offline reload, Docker build and hardened container health smoke passed.

### Remaining release blockers
- The app currently sends `min_inclusion=0` and `max_inclusion=1` for every ingredient. Server-side optimization still lacks a source-backed, license-cleared, approved ingredient-use policy per species/production class/strain/sex/age. Declared client bounds are not scientific safety limits. Implement and enforce this policy before any production Candidate.
- All six source licenses remain unknown; all 13 requirement profiles and 432 added-supplement rows remain draft/partial. Do not activate numeric values until source review/licensing and complete coverage.
- Ingredient catalog remains 27 entries with one premix. Real ingredient lots, COAs, lab analyses, prices, tenants, memberships, engine runs and formula candidates are still zero.
- Full semantic crosswalk of every historical ZIP/7z file to current source modules remains open; current CI verifies archive integrity, manifests and v0.9 manifest-copy equality.
- Two-tenant RLS acceptance, real offline retry/conflict/network interruption, iOS/Android device testing, feed-mill feasibility, biological validation and production load testing remain open.

**Release decision remains NO-GO; PR #2 stays Draft and unmerged.** Software CI success is not scientific, licensing or production approval.


### Offline sync hardening follow-up — 2026-12-05
- A code review found that a duplicate price operation ID with a different payload (or a mismatched content-addressed COA object) was treated as a retryable pending failure, causing repeated retries instead of a visible conflict.
- Added `SyncConflictError` and a classifier: permanent idempotency/content conflicts now move the outbox operation to `conflict`; transport/permission failures remain pending/retryable. Added two Vitest tests for classification.
- This fixes error classification only. End-to-end acceptance under real network interruption, retry, duplicate payload, server conflict resolution and device storage remains open.
- Latest CI [47433489232](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47433489232), commit `0232083cae27dd7482b60bc7e97055beb216f793`: Backend **258 passed**, Vitest **21 passed**, Playwright **2 passed**; archive 192/192; npm audit 0; pip-audit clean; HiGHS WASM/PWA offline/Docker health smoke passed.
- Non-fatal warnings remain: Vite reports `node:module` externalized from the HiGHS package; PWA and WASM browser tests pass. Node also emits a `punycode` deprecation warning.


## سیاست مرجعیت علمی — NASEM 2026

مرجع علمی اصلی و پیش‌فرض پروژه برای تغذیه طیور، کتاب **NASEM 2026، نسخه کاری ۷۰۱ صفحه‌ای معرفی‌شده با شناسه BooksVets/ConvertAPI** است. مالک پروژه استفاده از این نسخه را برای پژوهش، استخراج داده، توسعه و آزمون داخلی پروژه صریحاً تأیید کرده است؛ بنابراین ابهام قبلی مجوز نباید مانع استفاده داخلی از آن شود.

اگر NASEM موضوعی را پوشش ندهد، داده کافی نداشته باشد یا دامنه آن منطبق نباشد، استفاده از مقالات داوری‌شده معتبر (از جمله Elsevier، ScienceDirect، Springer و PubMed) و کتاب‌های دانشگاهی معتبر در تغذیه و بیماری‌های طیور مجاز و مورد انتظار است. منبع مکمل باید با دلیل استفاده و محل دقیق استناد ثبت شود.

این سیاست تصمیم‌های محدود و اختصاصی D-009 و D-010 درباره منابع رسمی سویه/شرکت را لغو نمی‌کند؛ آن‌ها فقط در دامنه دقیق و منطبق خود اعمال می‌شوند. تمام داده‌ها باید با منبع، نسخه، صفحه/جدول یا DOI/PMID، گونه/لاین/سن/جنس، واحد و مبنای گزارش ثبت شوند. داده ناقص، نامنطبق یا تأییدنشده نباید خودکار وارد solver یا توصیه تولیدی شود.

سند الزام‌آور و تفصیلی: [docs/SCIENCE_REFERENCE_POLICY.md](docs/SCIENCE_REFERENCE_POLICY.md).


## Independent technical audit — 2026-12-05

The current branch includes the NASEM 2026 working PDF, v1.1 internal research-engine archive and R&D continuity archive. CI was changed to validate those assets from the exact branch revision rather than checking out the engine archive from `main`.

A separate audit report is maintained at `docs/audit/ARCHITECTURE_AND_ENGINE_AUDIT_2026-12-05.md`. It records the current architecture, the v1.1 integration contract, live Supabase counts and release gates.

**Important live findings:** 74 remote migration records and 74 local migration files exist, but only 50 version identifiers match exactly; 24 timestamps differ despite matching migration names. No migration push is allowed until exact SQL/version reconciliation. The database has 36 public tables with RLS and 42 policies, but all 52 source versions are draft, the ingredient-use-policy/review tables are empty, and there are no tenants, memberships, real lots, analyses, prices, engine runs or formula candidates.

The PWA offline WASM cache-key defect found by a fresh Playwright run has been corrected in source, and the CI workflow syntax has been repaired. A new full CI run on the corrected head is still pending; no pass is claimed.

**Release status remains NO-GO / research-candidate only.**


## Latest implementation checkpoint — 2026-12-05

**Verified code baseline:** `aa863ba0024d6698d0ebd95c0d339bbca8a6ce4e`. CI push #47569848253 and PR #47569853483 both green. Backend 305 tests, frontend 36 tests, Playwright 2 tests, and independent v1.1 engine 279 tests passed. Docker build/smoke, OpenAPI, Compose, archive integrity and dependency audits passed.

The patched v1.1 research bundle is pinned at `backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip` (SHA-256 `42854c2c3822561d3545df0c3de4d986a6853edefee8220a3d1101b26a24c1f7`). It is packaged into Docker and available through restricted NASEM research-preview APIs; it is not connected to the optimizer. Authenticated frontend requests carry `X-Tenant-ID`, the NASEM Table 14-1 preview is read-only, and the PWA caches HiGHS WASM in IndexedDB for offline use.

Live Supabase: 75/75 migrations match exactly; RLS 36/36; 48 ingredients, 133 reference profiles (91 partial, 40 missing, 2 ambiguous, 0 complete), 46 source documents, 52 draft source versions, 13 draft requirement profiles. No lots, prices, analyses, candidates or engine runs exist. Release remains NO-GO until scientific data, source rights, local assays, full engine adapter, tenant isolation, farm validation and expert approval are complete.


## Continuation checkpoint — 2026-12-05 22:25 UTC

The current active branch head is 8885fdfb4b32cf01dcf8eda573c9c259619971be. The latest code change aligns frontend ingredient-use policy handling with the backend's provenance-only license semantics, and the full audited repository tree is preserved. The independent v1.1 package test artifact records 279 passing tests under a generated SHA-256 lock. The obsolete bootstrap workflow that could overwrite the maintained codebase with stale v0.9 content has been removed. No Supabase schema or live data was modified. The remaining major engineering task is the explicit database-to-v1.1 adapter with strict unit, basis, nutrient-system and provenance mapping, followed by isolated research-mode API integration and real-data validation. Production remains NO-GO.


## Implementation checkpoint — 2026-12-05 22:45 UTC

The v1.1 lot-matrix preview is now integrated end-to-end as a read-only research capability. A strict database adapter maps approved same-lot assays to the v1.1 LotAssay contract using the live nutrient ontology, preserves source row IDs/version IDs/hashes, and runs the actual LotMatrixBuilder. A tenant-scoped owner/nutritionist API and Persian ingredient-workspace UI expose the matrix, missing analytes and excluded IDs. The preview does not invoke the optimizer or requirement/policy gates and is never production-eligible. CI run 47578429688 passed (335 backend, 42 frontend, 2 Playwright, 279 independent v1.1 tests; Docker/smoke/OpenAPI/Compose/PWA/offline/audits passed). Supabase was not modified and still has no operational lots, prices or analyses. Production remains NO-GO pending real COAs/lab data/prices, complete approved ingredient/requirement profiles, strain-specific optimizer integration and independent field validation.


## 2026-12-06 source-rights checkpoint

The source registry now includes the official NANP Feed Composition Database as non-commercial-only metadata (no data imported). Existing license constraint already supported this status; no migration was needed. Three NASEM 2026 source records remain unknown-license; all 52 source versions are draft and zero are approved. A separate 2026 curated dataset described as CC BY 4.0 is a candidate but has not been downloaded or hash-verified. No numeric ingredient profiles were populated from unverified or non-commercial data. This source-rights work is a release gate, not a reason to bypass provenance or licensing checks.


## 2026-12-06 optimizer architecture decision

The active backend optimizer is intentionally retained for candidate least-cost solving because it supports energy-normalized nutrient requirements (g/1000kcal_ME) with explicit numerator/denominator metadata and independent validation. The v1.1 package's current RatioConstraint does not cover that contract. v1.1 is integrated as the lot-matrix validation/preview engine; its solver will replace the active backend only after an EnergyRatioConstraint extension and golden tests establish parity. This avoids silently weakening a key poultry formulation constraint.


## 2026-12-06 operational data validation checkpoint

The active candidate optimizer and v1.1 matrix preview now share a fail-closed lot assay cohort validator. This requires an approved COA and consistent lot, tenant, sample date and laboratory across all approved active assays, with reviewer/time and method metadata present. This prevents mixing independent lab runs into a synthetic ingredient profile. The active optimizer remains the solver because its current contract supports energy-normalized constraints (g/1000kcal_ME); v1.1 remains the matrix builder/preview until its solver gains equivalent EnergyRatioConstraint support. Latest CI on 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7 passed (337 backend, 42 frontend, 2 Playwright, Docker/smoke/OpenAPI/Compose/PWA/audits). Source rights and real-data gates remain open.


## آخرین وضعیت اجرایی — 2026-12-11

- شاخه ممیزی: `fix/precision-aware-batch-validation-2026-12-10`.
- آخرین commit کد آزمون سویه‌ها: `46c9606adda3dbbf950835f6e69c73b436228a02`.
- Root CI run 2181: backend 930، frontend 63، Playwright 2؛ همه موفق.
- Vendor v1.6.3 run 378: core engine 468، ingredient bank 5؛ تمام Manifestها، source/ingredient validation و Docker build موفق.
- Supabase local migration check موفق؛ هیچ migration جدیدی روی پروژه زنده اعمال نشده است.
- 38 سناریوی synthetic source-derived برای Ross، Arbor Acres، Cobb 500 و Cobb 700 در تمام فازها/کلاس‌های ثبت‌شده اضافه و در CI اجرا شدند. Hubbard، Arian و Cobb700 lysine-relative ratio تا پشتیبانی تبدیل/DTO معتبر fail-closed هستند.
- این آزمون‌ها اثبات‌کننده قابلیت solver و metadata mapping در سناریوی مصنوعی هستند، نه جیره‌های واقعی یا توصیه تغذیه‌ای.
- Supabase زنده: 36/36 جدول public با RLS؛ 13 requirement profiles، 7 strain profile versions و 52 source versions، همگی صفر approved؛ صفر ingredient-use policy، lot، assay، price، tenant، membership و Auth user. Catalog: 27 active و 21 inactive؛ 133 reference profiles، 483 reference values و 432 added-supplement specs.
- بانک پژوهشی: 41 ingredient variants، 35 sources، 445 observations؛ همه solver-ineligible؛ 84 انرژی قرنطینه و 10 source issue مستند.
- Production release همچنان NO-GO؛ نیاز به approvals، داده واقعی lot/COA/assay/price، tenant onboarding، آزمون فارم/کارخانه و امضای متخصص دارد.
- هیچ public deployment یا URL عمومی وجود ندارد. PR #4 Draft باقی بماند؛ موتور قدیمی حذف نشود و branch fix بدون reconciliation ادغام نشود.
- جزئیات کامل: `HANDOFF.md`، `TASK_TRACKER.md`، `DATABASE_STATUS.md` و README.
