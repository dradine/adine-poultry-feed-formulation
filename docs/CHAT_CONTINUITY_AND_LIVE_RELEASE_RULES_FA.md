# دستورالعمل تداوم کار بین چت‌ها و انتشار قابل مشاهده در برنامه اصلی

## وضعیت معتبر و مرجع شروع چت بعدی — ۱۴۰۵/۱۰/۰۵ (۲۰۲۶-۱۲-۲۶)

این checkpoint تصمیم جدید کاربر و وضعیت زنده پروژه را ثبت می‌کند و بر تمام checkpointهای تاریخی پایین سند مقدم است.

### تصمیم جدید کاربر و دامنه فعال
- کاربر صریحاً دستور داد توسعه «تحلیل جیره‌های موجود» فعلاً متوقف شود و ابتدا قابلیت «ساخت جیره جدید» تکمیل و آزمون شود. بعد از تکمیل واقعی ساخت جیره، کار روی تحلیل جیره‌های موجود از سر گرفته می‌شود.
- صفحه اصلی همچنان دو ورودی «تحلیل جیره موجود» و «ساخت جیره جدید» را حفظ می‌کند؛ فقط اولویت توسعه تغییر کرده است.
- مسیر عملیاتی ساخت جیره باید گیت‌های علمی/عملیاتی را حفظ کند. مسیر پژوهشی باید از کاتالوگ مواد و داده‌های تغذیه‌ای صریحاً کاربر-واردشده/منبع‌دار، قیمت واردشده و resolver نیازهای سویه/جنس/سن استفاده کند و بدون اجبار به lot/COA قابل اجرا باشد؛ خروجی آن فقط Candidate پژوهشی است و هرگز مجوز تولید نیست.
- اگر بخشی از مواد مغذی برای همه مواد منتخب داده معتبر ندارد، آن قید نباید صفر فرض شود یا بی‌صدا حذف شود؛ فقط قیود مشترک قابل‌محاسبه استفاده و فهرست دقیق نیازمندی‌های خارج از پوشش به‌صورت unknown نمایش داده شود. `production_eligible=false` الزامی است.
- هیچ منبع draft یا پروفایل پژوهشی نباید به‌عنوان داده تأییدشده عملیاتی معرفی شود. اگر prior ادبیات در پیش‌نمایش استفاده شد، هویت پروفایل، نسخه منبع، hash و مقادیر باید سمت سرور راستی‌آزمایی شوند.

### مرز پروژه و انتشار
- تنها مخزن مجاز: `dradine/adine-poultry-feed-formulation`.
- شاخه فعال انتشار: `integration/v1.6.3-engine`.
- پروژه Supabase اختصاصی جیره: `rizjpwmyvxvtbyzcnnvr`.
- Railway project/environment/service IDs فقط از `docs/PROJECT_ISOLATION_GUARD_FA.md` خوانده شوند.
- Frontend مستقیم جیره: `https://adineh-frontend-production.up.railway.app/`.
- API مستقیم جیره: `https://adineh-api-production.up.railway.app/`.
- دامنه `app.adinepoultryhealth.ir` قرنطینه است و متعلق به سایت مستقل کلینیک است؛ به آن یا Supabase دیگر آن دست نزن.
- هر تغییر باید نهایتاً روی شاخه انتشار merge شود، CI و بررسی deployment زنده را بگذراند. feature branch یا گزارش به‌تنهایی تکمیل نیست.

### یافته‌های زنده مرتبط با خطای ساخت جیره — ۲۰۲۶-۱۲-۲۶
- خطای اخیر از گیت‌های قبل از حل‌گر در UI ساخته شده است؛ در بازه بررسی‌شده، درخواست به endpoint ساخت چندسناریویی دیده نشد.
- snapshot زنده Supabase پروژه جیره: `ingredient_use_policies=0`، `ingredient_inclusion_guidance=39`، `ingredient_lots=1` (همان یک lot وضعیت unverified)، `ingredient_analyses=0`، `tenant_ingredients=24` و تعداد پروفایل‌های عددی آن‌ها صفر.
- `requirement_profiles`: ۲۷ approved، یک blocked و ۷ draft؛ پروفایل‌های بررسی‌شده پوشش جزئی دارند. تأیید منبع به‌تنهایی به معنی پوشش کامل نیازمندی‌ها نیست.
- `tenant_memberships` یک عضویت فعال در کل پروژه نشان می‌دهد، اما این snapshot به‌تنهایی ثابت نمی‌کند نشست فعلی مرورگر کاربر معتبر است؛ درخواست API ساخت با نشست فعلی هنوز مشاهده نشده است.
- مسیر عملیاتی به‌درستی به session/workspace، requirement source gate، policy، lot assay و price نیاز دارد؛ این پیش‌نیازها نباید حذف شوند.
- مسیر موجود `/v1/rations/formulate/research-preview` در backend قابلیت مستقل پژوهشی دارد، اما UI فعلی آن را به حداقل دو lot انتخاب‌شده، قیمت lot و رکوردهای آنالیز lot وابسته کرده است. بنابراین مسیر کاتالوگ‌محور بدون lot عملاً به آن متصل نشده و باید با استفاده از کاتالوگ موجود، `tenant_ingredients` و ماتریس user-entered تکمیل شود.
- در endpoint پژوهشی، هزینه مثبت و `cost_provenance` لازم است چون حل‌گر هدف MIN_COST دارد؛ قیمت دستی باید روشن و با واحد صحیح ارسال شود. قیمت خالی/صفر یا nutrient ناموجود نباید ساخته شود.
- هیچ policy، source profile یا lot را صرفاً برای سبز کردن دکمه approve نکن.

### وضعیت اصلاح قبلی persistence و CI
- خطای `SUPABASE_RPC_REJECTED / 55000` برای `manual_formula_analysis_v163@0.10.2` با ثبت دقیق engine version در Supabase پروژه مجاز اصلاح شد؛ تست RPC در transaction rollback شد و رکورد تستی باقی نماند.
- commit شاخه انتشار در آخرین بررسی: `e7b9bd207a2747e881633d4f89f28bb1f528b280`.
- Vendor validation، Adineh CI و Stage 8 database verification برای این commit همگی PASS شدند: runs `51843342641`, `51843342636`, `51843342577`.
- این CI سبز، ساخت جیره یا اجرای authenticated آن را اثبات نمی‌کند؛ هیچ درخواست ساخت موفق بعد از اصلاح persistence ثبت نشده است.
- آخرین deployment شناخته‌شده API روی کد سازگار قبلی `f1ecb3ad5f0510a9418e769075eac5419d6299ff` بود؛ deploymentهای جدید را پیش از ادعای انتشار مجدداً بررسی کن.

### ماتریس اقدام بعدی
1. ساخت مسیر پژوهشی کاتالوگ‌محور با انتخاب چند ماده، قیمت دستی، پروفایل تغذیه‌ای user-entered، بدون نیاز به lot/COA؛ حفظ برچسب preview-only.
2. اتصال آن به resolver منبع سویه/جنس/سن و جلوگیری از fallback ساختگی به منبع یا سویه دیگر.
3. ثبت صریح nutrient coverage و نیازمندی‌های خارج از پوشش در درخواست و خروجی قابل audit.
4. نگه‌داشتن مسیر عملیاتی جداگانه با گیت‌های کامل؛ پیام‌های آن باید «موانع Candidate عملیاتی» نامیده شوند، نه مانع عمومی ساخت پژوهشی.
5. آزمون unit، API integration، frontend browser و CI؛ سپس merge به شاخه انتشار و تأیید Railway deployment/URL مستقیم.
6. اجرای authenticated end-to-end فقط با نشست واقعی کاربر در workspace؛ رمز عبور یا token از کاربر در چت درخواست نکن.


### مرز پروژه
- تنها مخزن مجاز: `dradine/adine-poultry-feed-formulation`.
- شاخه فعال انتشار: `integration/v1.6.3-engine`.
- پروژه Supabase اختصاصی جیره: `rizjpwmyvxvtbyzcnnvr`.
- Railway project/environment/service IDs و دامنه‌های مجاز فقط از `docs/PROJECT_ISOLATION_GUARD_FA.md` خوانده شوند.
- Frontend مستقیم و تأییدشده جیره: `https://adineh-frontend-production.up.railway.app/`.
- API مستقیم جیره: `https://adineh-api-production.up.railway.app/`.
- دامنه `app.adinepoultryhealth.ir` فعلاً به سایت مستقل کلینیک و Supabase دیگری پاسخ می‌دهد؛ قرنطینه است. از آن استفاده نکن و DNS/دامنه‌اش را تغییر نده.
- هیچ تغییری در مخزن، Supabase، Railway یا دامنه پروژه‌های مستقل دیگر مجاز نیست.

### تصمیم قطعی رابط کاربری
- صفحه ورود باید دقیقاً دو اقدام اصلی داشته باشد: «تحلیل جیره موجود» و «ساخت جیره جدید».
- دکمه ساخت در داشبورد باقی می‌ماند، اما تا تکمیل و تأیید تحلیل، فقط توسعه تحلیل مجاز است؛ مسیر ساخت را توسعه/بازطراحی نکن.
- داخل صفحه تحلیل هیچ تب ساخت، Candidate، Solver یا Re-optimization نمایش داده نشود.
- «نام جیره / نام گله» الزامی و پیش از جزئیات آکاردئونی قابل مشاهده است.
- انتخاب پیش‌نویس قدیمی و ذخیره ترکیب باید همان draft ID را به‌روزرسانی کند؛ شروع تحلیل تازه از داشبورد باید انتخاب قبلی را پاک کند تا پیش‌نویس قدیمی overwrite نشود.
- پیام ذخیره باید بین «فقط روی این دستگاه» و «در صف همگام‌سازی با فضای کاری» تمایز روشن داشته باشد.

### علت فنی و رفتار جدید تحلیل
- snapshot زنده Supabase در ۲۰۲۶-۱۲-۲۵: ۶۵ ingredient_catalog، یک lot با وضعیت unverified، صفر ingredient_analyses، ۲۴ tenant_ingredients فعال که هر ۲۴ مورد پروفایل عددی ندارند، ۳۵ requirement_profiles (۲۷ approved، یک blocked، ۷ draft)، ۶۲ source_versions (۷ approved، ۵۵ draft)، صفر ingredient_use_policies، ۱۳۳ ingredient_reference_profiles (۹۱ partial، ۴۰ missing، ۲ ambiguous) و ۴۸۳ reference values.
- برای Cobb500، منبع `COBB500_2022` نسخه `2022-01` دارای ۱۶ ردیف متصل و تأییدشده است، اما coverage جزئی است؛ فقط همان ردیف‌ها قابل تحلیل‌اند و مواد مغذی خارج از پوشش unknown می‌مانند.
- علت اصلی توقف قبلی: همه ۲۴ ماده tenant فاقد پروفایل عددی بودند و مسیر تحلیل، نبود پروفایل را blocker کامل می‌گرفت.
- کد PR #70 مسیر exact formula بدون lot را به `RESEARCH_PREVIEW` متصل می‌کند؛ قیمت برای تحلیل مواد مغذی اجباری نیست. پروفایل‌های مرجع فقط با ingredient/profile code دقیق، as-fed basis، شناسه value، source hash و provenance سمت سرور پذیرفته می‌شوند.
- نگاشت محدود: ذرت، کنجاله سویا ۴۶٪، DCP، نمک و روغن سویا/پالمِ مشخص. «روغن گیاهی» عمومی، فرماسید، انزیمیت و مکمل ویتامین تا دریافت هویت دقیق و برچسب/COA unknown می‌مانند.
- گزارش جزئی known subtotal و missing ingredients/nutrients را نشان می‌دهد؛ هیچ داده مفقودی صفر فرض نمی‌شود، درصدهای فرمول ثابت می‌مانند، re-optimization انجام نمی‌شود و `production_eligible=false` است.

### وضعیت PR و آزمون‌ها
- PR #70: `https://github.com/dradine/adine-poultry-feed-formulation/pull/70`.
- شاخه اصلاحی: `fix/existing-ration-analysis-guardrails-2026-12-25`.
- آخرین commit کد که آزمون شده: `59dd5ced73247415ab08fcbd607d99b17f3b4a32`. commitهای بعدی نسبت به این commit کد، فقط مستندات/پروتکل را تغییر داده‌اند؛ head فعلی PR را در GitHub زنده بررسی کن و SHA تاریخی را به‌عنوان head فعلی فرض نکن.
- وضعیت: همه آزمون‌های PR PASS، اما PR هنوز merge و deploy نشده است.
- Existing ration analysis PR validation: run `51814653133` (pull_request) و `51814647682` (push) موفق؛ ۱۱۲۴ تست بک‌اند و ۱۵ تست Playwright، به‌علاوه typecheck، unit، build و PWA موفق.
- Adineh CI: run `51814653178` موفق؛ archive/scientific asset integrity، backend tests/API image و frontend/PWA/offline browser tests همگی موفق.
- Stage 8 database verification: run `51814653124` موفق؛ migration/seed clean database، pgTAP، race harness و backup/restore round-trip موفق.
- این موفقیت‌ها هنوز deployment جدید را ثابت نمی‌کنند. بعد از merge باید workflowهای vendor v1.6.3، deploymentهای واقعی هر دو سرویس و verifierهای زنده دوباره بررسی شوند.

### وضعیت زنده پیش از PR #70
- Frontend deployment: `8f45fe95-d374-4f98-87bb-b5909894aa1e` روی commit `762c76165d90366f557921bde9a4f84b542980b6`.
- API deployment: `f3ea5864-2d6f-4596-8da5-122fadaf6697` روی commit `35e53da602d36781b578fc3796b8947f97ee153d`. مقایسه tree نشان داد فایل‌های backend بین این دو commit یکسان‌اند؛ اختلاف SHA به‌تنهایی علت تحلیل نیست.
- API قبل از درخواست در حالت sleeping بود، اما verifier پس از بیدارشدن `/ready` را با HTTP 200 و `supabase: ok` تأیید کرد.
- verifier روی bundle مستقیم Frontend تأیید کرد که Supabase ref برابر پروژه جیره و API base URL برابر سرویس API جیره است.
- صفحه تحلیل در مرورگر با مسیر «ادامه فقط با حافظه محلی» باز شد؛ اجرای authenticated analysis بدون نشست کاربر در اختیار عامل نیست و نباید با credential جعلی تست شود.

### گام‌های اجباری بعدی
1. PR #70 را فقط پس از تأیید mergeability و سبز بودن تمام checkها به `integration/v1.6.3-engine` ادغام کن (squash مناسب است).
2. منتظر اجرای vendor/CI پس از merge بمان؛ مطمئن شو canonical v1.6.3 package تغییر ناخواسته نکرده است.
3. Railway deploymentهای Frontend و API را بررسی کن؛ هر دو باید از شاخه فعال و commit مورد انتظار باشند.
4. روی deploymentهای جدید verifier بساز: API `/ready`، bundle مستقیم Frontend برای Supabase/API ref، و browser UI در local-only mode برای نام اجباری و فرم تحلیل.
5. برای اجرای authenticated analysis، کاربر باید با حساب خودش وارد workspace شود؛ بدون session او ادعای اجرای زنده نکن.
6. پس از انتشار، این سند و handoff را با commit، deployment IDs، verifier IDs و نتیجه واقعی به‌روز کن.


آخرین بازبینی: ۱۴۰۵/۱۰/۰۴ (۲۰۲۶-۱۲-۲۵)

این سند دستورالعمل اجرایی دائمی برای هر دستیار، عامل یا جلسه جدیدی است که روی مخزن آدینه کار می‌کند. این قواعد بر گزارش‌های قدیمی‌تر و فرضیات جلسه‌ای مقدم‌اند؛ مگر آنکه کاربر صریحاً تصمیم جدیدی ثبت کند.

## ۱. الزام اصلی: تغییر باید در برنامه اصلی دیده شود

هدف صرفاً تغییر فایل در GitHub نیست. هر اصلاحی که قرار است کاربر استفاده کند باید در نهایت به نسخه‌ای برسد که Frontend/API برنامه اصلی از آن ساخته و منتشر می‌شوند و نتیجه‌اش در URL برنامه قابل مشاهده یا قابل آزمون باشد.

ترتیب الزامی:
1. ابتدا شاخه فعال استقرار و deploymentهای واقعی Railway را از وضعیت زنده بررسی کن؛ به README یا یک handoff قدیمی اکتفا نکن.
2. معماری مصوب و قراردادهای canonical موتور را بخوان؛ معماری تازه، جریان کار یا صفحه جدید از خودت اختراع نکن.
3. شاخه کاری کوتاه‌عمر از شاخه فعال استقرار بساز و تغییر محدود و قابل بازبینی انجام بده.
4. آزمون مرتبط و کل CI لازم را اجرا کن؛ وضعیت runها و jobها را تا پایان پیگیری کن.
5. تغییر را فقط پس از PASS شدن gateها در شاخه فعال استقرار ادغام کن. merge به main به‌تنهایی انتشار این برنامه محسوب نمی‌شود.
6. وضعیت deployment هر سرویس را بررسی کن؛ commit مستقرشده باید با commit مورد انتظار تطبیق داشته باشد.
7. برنامه اصلی را از URL عمومی بررسی کن؛ برای UI از مرورگر/Playwright و برای API از health/readiness و تست endpoint مرتبط استفاده کن.
8. نتیجه، commit، PR، runهای CI، deployment ID، URL و نتیجه آزمون زنده را در همین مخزن ثبت کن.

**تعریف تکمیل:** اصلاح فقط وقتی «در برنامه اصلی اعمال شد» محسوب می‌شود که merge، deployment موفق و بررسی نسخه زنده اثبات شده باشد. PR باز، commit در feature branch، CI در حال اجرا یا deployment صرفاً queued، تکمیل نیست.

اگر ابزار یا دسترسی لازم برای انتشار/بررسی زنده موجود نیست، صریحاً بگو چه چیزی انجام نشده؛ هرگز ادعا نکن کاربر تغییر را در برنامه می‌بیند.

## ۲. شاخه و سرویس‌های اصلی

- مخزن: `dradine/adine-poultry-feed-formulation`
- شاخه فعال استقرار که باید در هر جلسه مجدداً راستی‌آزمایی شود: `integration/v1.6.3-engine`
- Railway Frontend: https://adine-frontend-production.up.railway.app
- Railway API: https://adine-api-production.up.railway.app
- API readiness: `/ready`؛ health route نیز `/health` است.
- Railway project/environment/service identifiers و deployment IDها را از ابزار زنده بگیر؛ شناسه‌های تاریخی را بدون بررسی مجدد استفاده نکن.
- تغییرات روی Supabase زنده، ارتقای پلن، هزینه، secret، source/profile approval یا production eligibility نیازمند gate و مجوز صریح مربوطه است.

## ۳. معماری محصول غیرقابل تغییر خودسرانه

برنامه فعلاً فقط برای جوجه گوشتی است و صفحه اصلی باید دقیقاً دو دکمه روشن داشته باشد. گزینه ساخت در داشبورد می‌ماند، اما تا تأیید تکمیل تحلیل توسعه داده نمی‌شود:
1. **تحلیل جیره موجود:** درصدهای ورودی دقیقاً ثابت؛ فقط تحلیل و گزارش. normalization، اصلاح خودکار و بهینه‌سازی ممنوع.
2. **ساخت جیره جدید:** ورودی دوم داشبورد؛ مسیر موجود حفظ می‌شود اما فعلاً توسعه/بازطراحی نمی‌شود.

پیچیدگی موتور و زیرساخت باید پشت صحنه بماند، نه اینکه به معنای حذف کنترل علمی باشد. سناریوهای اقتصادی/متعادل/حرفه‌ای، Workbench، جایگزینی مواد، موجودی، Robust و Multi-Blend طبق نقشه راه و قراردادهای موتور تکمیل شوند. پیش‌نمایش پژوهشی از Candidate عملیاتی جدا بماند.

منابع و قراردادهای اصلی:
- `docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/USER_WORKFLOW_V1_6_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/API_CONTRACT_V1_6_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/MULTI_SCENARIO_FORMULATION_SPEC_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE_FA.md`
- `backend/vendor/adineh_v163/package/core_engine/docs/AVAILABILITY_AND_SUBSTITUTION_FA.md`

## ۴. گیت‌های علمی و عملیاتی

- هیچ عدد نیاز، آنالیز ماده، قیمت یا مشخصه سویه را حدس نزن.
- داده draft، ناقص، ambiguous، proxy یا research-only به داده عملیاتی تبدیل نشود.
- منبع، نسخه، hash، locator، unit، basis، digestibility/energy system و provenance حفظ شود.
- هیچ پروفایل/منبعی خودکار approve نشود.
- `production_eligible=false` تا بسته شدن gateهای مستقل حفظ شود؛ Candidate معتبر نرم‌افزاری مجوز تغذیه/تولید نیست.
- اگر داده معتبر کافی نیست، علت دقیق توقف را برای کاربر نمایش بده؛ گیت را برای تولید خروجی ظاهری دور نزن.
- Analyze Exact Formula با Re-optimize یکی نیست؛ فقط عملیات صریح Re-optimize مجاز به تغییر inclusion است.

## ۵. روش کار و تحویل بین چت‌ها

در شروع هر چت:
1. این سند و README را بخوان.
2. `docs/DEPLOYMENT_HANDOFF_2026-12-18_FA.md` و آخرین handoff/audit جدیدتر را بخوان.
3. `docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md` و قراردادهای موتور را بخوان.
4. آخرین commit شاخه فعال، PRهای باز/ادغام‌شده، GitHub Actions، deploymentهای Railway و وضعیت runtime را از منبع زنده بررسی کن.
5. TASK_TRACKER، auditها و تغییرات پس از آخرین handoff را مرور کن تا کاری دوباره از ابتدا انجام نشود.

در پایان هر tranche:
- یک handoff فارسی با تاریخ، هدف، تصمیم، فایل‌های تغییرکرده، commit/PR، نتایج دقیق تست، CI run/job، merge status، deployment status و تست زنده بنویس.
- کارهای باقی‌مانده را با اولویت و وابستگی‌ها ثبت کن.
- اسناد قدیمی را بی‌صدا بازنویسی نکن؛ snapshot تاریخی را تاریخ‌دار نگه دار و وضعیت جدید را در بخش جدید ثبت کن.
- secret، token، کلید یا داده شخصی را در سند/commit/log قرار نده.

## ۶. سابقه تاریخی UI (برای اطلاع؛ وضعیت فعلی در بخش معتبر ابتدای سند است)

- PR #23: https://github.com/dradine/adine-poultry-feed-formulation/pull/23
- شاخه: `fix/formulation-center-single-action-v2-2026-12-19`
- commit: `75a37e4b983e6133863b4a4d4ea396457dea93df`
- تغییر: حذف پنل تکراری اجرای تحلیل/ساخت از پایین صفحه و حفظ تنها کنترل اجرای اصلی در هر حالت؛ تست Playwright نیز برای یکتا بودن کنترل‌ها اصلاح شده است.
- CI مرتبط: Adineh CI run `50414951649` و Stage 8 database run `50414951842`؛ آخرین وضعیت مشاهده‌شده در ۲۰۲۶-۱۲-۱۹ در حال اجرا بود.
- PR هنوز ادغام‌نشده است و هیچ deployment یا آزمون زنده‌ای برای این commit اثبات نشده است.
- جلسه بعد باید وضعیت runها و PR را زنده بررسی کند؛ پس از PASS، merge، deployment و آزمون URL نتیجه را ثبت کند. تا آن زمان این تغییر را در برنامه اصلی اعمال‌شده اعلام نکند.

## ۷. قاعده ارتباط با کاربر

کاربر ترجیح می‌دهد دستیار تصمیم‌های فنی معمول را مستقل بگیرد، مشکلات را یکی‌یکی حل کند و گزارش نهایی جامع را پس از اتمام کار بدهد. برای موانع واقعی و اقداماتی که نیاز به مجوز یا داده اختصاصی کاربر دارند سؤال کن؛ برای کارهای تکراری و قابل تصمیم‌گیری سؤال غیرضروری نپرس. گزارش پیشرفت را جایگزین اصلاح واقعی نکن.


## ۸. الزام اجرایی برای عامل‌ها و چت‌های بعدی

- فایل ریشه `AGENTS.md` دستورالعمل ورودی اجباری عامل‌هاست؛ تمام عامل‌ها باید پیش از تغییر کد آن را بخوانند.
- `README.md`، این سند و `docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md` باید هم‌زمان رعایت شوند؛ این اسناد مکمل‌اند و هیچ‌کدام مجوز تغییر معماری مصوب را نمی‌دهند.
- اگر بین یک checkpoint قدیمی و وضعیت زنده GitHub/Railway تعارض بود، وضعیت زنده و commitهای جدیدتر ملاک‌اند و snapshot قدیمی باید با تاریخ مشخص بماند.
- هیچ چت یا عامل بعدی حق ندارد معماری دو مسیره، جدایی تحلیل از بهینه‌سازی، یا گیت‌های علمی/عملیاتی را بدون تصمیم صریح کاربر تغییر دهد.

## پروتکل اجباری «ایده از کاربر، بررسی از مخزن و موتور» — جلوگیری از دوباره‌کاری

کاربر نیاز، ایده یا نتیجه مطلوب را بیان می‌کند؛ این بیان به‌تنهایی مجوز ساخت موتور، endpoint، schema، محاسبه یا صفحه موازی نیست. پیش از هر طراحی یا کدنویسی، عامل/چت بعدی موظف است:

1. صورت مسئله کاربر را به قابلیت‌ها و خروجی‌های مورد انتظار تبدیل کند؛ سپس در GitHub کل مخزن را برای پیاده‌سازی‌ها و تصمیم‌های مرتبط جست‌وجو کند (نه فقط فایل‌های UI).
2. قراردادهای canonical موتور، APIها، schemaها، مدل‌های دامنه، validatorها، سرویس‌ها، adapterها، migrationها، تست‌ها، مستندات علمی، golden fixtures و handoffهای قبلی را بخواند.
3. مشخص کند هر قابلیت در کدام لایه وجود دارد: موتور، backend/API، پایگاه داده، frontend یا مستندات؛ وضعیت آن را به‌صورت موجود و تست‌شده، موجود ولی ناقص، موجود ولی متصل‌نشده، یا واقعاً غایب دسته‌بندی کند.
4. پیش از تغییر، یک ماتریس «نیاز کاربر ← قابلیت موجود ← شکاف واقعی ← اقدام حداقلی» تهیه کند. اگر قابلیت موجود است، همان را reuse/integrate کند؛ اگر ناقص است، همان را تکمیل کند؛ فقط برای شکاف اثبات‌شده قابلیت جدید بسازد.
5. پیش از افزودن endpoint، schema، الگوریتم، مدل داده، جدول، migration، مؤلفه UI یا مسیر کاربری جدید، جست‌وجوی تکراری‌بودن و سازگاری با معماری مصوب را مستند کند.
6. هیچ موتور علمی یا محاسبه موازی صرفاً برای راحتی UI نسازد. Frontend باید قرارداد canonical را مصرف کند و منطق علمی مرجع در موتور/backend موجود بماند.
7. اگر سند یا کد موجود با ایده جدید ناسازگار بود، ابتدا تعارض و گزینه کم‌تغییر را تحلیل کند؛ معماری را خودسرانه عوض نکند. فقط اگر تصمیم محصولی واقعاً لازم و خارج از اختیار است، سؤال مشخص بپرسد.
8. قبل از commit، تست regression برای قابلیت موجود و تست جدید برای شکاف واقعی اضافه کند؛ در پایان، محل قابلیت reuseشده، شکاف بسته‌شده و موارد عمداً ساخته‌نشده را در handoff ثبت کند.

**اصل کار:** کاربر ایده می‌دهد؛ دستیار ابتدا موتور و کل سامانه موجود را بررسی می‌کند، بعد فقط شکاف واقعی را تکمیل می‌کند. دوباره‌سازی قابلیت موجود، ساخت موتور موازی و تغییر معماری بدون ضرورت ممنوع است.

## وضعیت handoff — ۱۴۰۵/۰۹/۲۸ (۲۰۲۶-۱۲-۱۹)

### دامنه فعال
- توسعه محصول فقط روی «تحلیل جیره موجود» ادامه یابد؛ مسیر ساخت/solver خارج از دامنه است تا کاربر تکمیل تحلیل را تأیید کند.
- سند جزئیات دامنه و اولویت‌ها: `docs/EXISTING_RATION_ANALYSIS_FOCUS_FA.md`.
- دستورالعمل عامل‌ها: `AGENTS.md`؛ قبل از هر تغییر باید خوانده شود.

### ادغام‌های ثبت‌شده در شاخه استقرار
- PR #25: پروتکل تداوم کار و معماری، merged.
- PR #27: صفحه ورود دو اقدام اصلی و اصلاح selectorهای E2E، merged.
- PR #29: آکاردئون گروه‌های مواد، ورود وزن/درصد همگام، تبدیل kg/% و همگام‌سازی ingredient_group، merged در commit `515d37fb7c08b4b86cdea706c7d2ff03ab8b9dfc`.
- PR #30: تحلیل دقیق server-resolved با قیمت اختیاری و گزارش margin/coverage/contribution/suggestions، merged در commit `5d404f2c4124e5fb0fec36ab3186b423846c5b39`.
- PR #37: بازگردانی صفحه ورودی واقعاً مینیمال (بدون sidebar/topbar/آمار) و حفظ مسیر تحلیل، merged در commit `1633f16fae5066c5eba78826d2e2f545c445dafd`.

### آزمون‌های تأییدشده
- PR #37 Adineh CI run `50420278452`: success؛ شامل backend compile/tests، OpenAPI، build و smoke-test image API، frontend/PWA و Playwright.
- PR #37 Stage 8 database verification run `50420278462`: success؛ migrations/seeds، pgTAP، race harness و backup/restore round-trip.
- PR #30 Adineh CI run `50418036626`: success؛ Stage 8 run `50418036625`: success.
- تست Playwright صفحه ورود باید در هر تغییر بعدی حفظ شود: دقیقاً دو دکمه، بدون sidebar در desktop/mobile.

### رفتار رابط فعلی
- صفحه اولیه `dashboard` است و فقط دو اقدام «تحلیل جیره موجود» و «ساخت جیره جدید» دارد؛ sidebar و topbar در این صفحه مخفی‌اند.
- مسیر داخلی به‌صورت پیش‌فرض روی Analyze قرار دارد؛ انتخاب هر دکمه mode متناظر را تنظیم می‌کند.
- هر گروه canonical ingredient_group به آکاردئون فارسی تبدیل می‌شود؛ وزن بچ پیش‌فرض ۱۰۰۰ kg است؛ وزن و درصد دو ورودی همگام‌اند و inclusion بدون normalization/rounding پنهان حفظ می‌شود.
- واحد وزن، kg محصول as-fed است؛ افزودنی‌های دوزمحور بدون specification و چگالی معتبر تبدیل نمی‌شوند.

### وضعیت علمی و شکاف بعدی
- تحلیل تغذیه‌ای اکنون بدون قیمت معتبر قابل اجراست؛ هزینه فقط در صورت داده قیمت معتبر و هم‌ارز محاسبه می‌شود، وگرنه incomplete است.
- گیت lot، COA و cohort آنالیز آزمایشگاهی معتبر حفظ شده‌اند؛ کلاینت مرجع ترکیب/قیمت نیست.
- شکاف اولویت بعدی: انتخاب مواد از catalog بدون الزام به lot و استفاده از reference profile دقیق، معتبر، نسخه‌دار و قابل‌ردیابی؛ عدم‌قطعیت/داده ناقص باید صریح بماند. سند focus جزئیات دارد.

### انتشار زنده
- آخرین commit شاخه استقرار: `1633f16fae5066c5eba78826d2e2f545c445dafd`.
- وضعیت deployment Railway و مشاهده بصری نسخه عمومی هنوز در این handoff تأیید نشده است؛ تا دریافت شواهد deployment و بررسی live، ادعای انتشار/تغییر زنده نکنید.
### تکمیل بعدی handoff — PR #45
- PR #45 merged در commit `9801b3cb6231838375f6b2264fca62abedecf060`.
- صفحه ورودی دوباره دقیقاً دو اقدام اصلی دارد؛ sidebar/topbar/mobile navigation و آمار در صفحه ورودی مخفی‌اند. مسیرهای داخلی حفظ شده‌اند.
- تحلیل فقط inclusionهای مثبت و متناهی را به API می‌فرستد؛ مقدار صفر/خالی/منفی/NaN باعث فعال شدن ماده یا الزام COA/assay آن نمی‌شود. مجموع inclusionهای مثبت باید ۱۰۰٪ باشد؛ هیچ normalization انجام نمی‌شود.
- گزارش status=`MISSING` را «داده ناکافی/محاسبه‌نشده» نشان می‌دهد و coverage_issue را نمایش می‌دهد؛ مقدار مفقود صفر یا کمبود قطعی تلقی نمی‌شود.
- cohort فعال بر اساس status تأییدشده است؛ superseded وارد محاسبه نمی‌شود.
- PR #45 Adineh CI run `50421516856`: success؛ Stage 8 database verification run `50421516925`: success.
- PR #42 و #43 بسته شدند و در PR #45 یکپارچه شدند؛ PR #38 نیز بسته شد چون حذف دکمه ساخت با تصمیم دو‌دکمه‌ای کاربر سازگار نبود.

### وضعیت فعلی بعد از PR #45
- شاخه استقرار: `integration/v1.6.3-engine`، commit `9801b3cb6231838375f6b2264fca62abedecf060`.
- مرحله فعال بعدی همچنان catalog-first material selection و reference-profile fallback معتبر است؛ مسیر فعلی برای هر ماده فعال هنوز lot/COA/cohort آنالیز تأییدشده می‌خواهد.
- انتشار زنده Railway هنوز از طریق ابزار دسترسی موجود قابل تأیید نشده است؛ تا زمان مشاهده deployment commit و بررسی نسخه عمومی، live deployment را قطعی اعلام نکنید.
### یادداشت تکمیلی handoff — آخرین همگام‌سازی اسناد
- commit عملکردی PR #45: `9801b3cb6231838375f6b2264fca62abedecf060`.
- سند focus پس از ادغام با وضعیت قیمت اختیاری، MISSING، inclusion مثبت و شکاف catalog-first در commit `6e410f48ab8f8ba8e1f76dc49c1844da9e79f455` همگام شد.
- شناسه `1633f16...` در بخش‌های قبلی، وضعیت تاریخی قبل از PR #45 است و دیگر آخرین commit عملکردی نیست.
- Railway connector در این نشست دسترسی خواندن deployment نداد و URL عمومی Frontend نیز از ابزار مرور قابل دسترس نبود؛ بنابراین deployment زنده هنوز تأیید نشده است. CI/Stage 8 موفق به معنی تأیید deployment نیست.

## Checkpoint تازه — PR #47 جایگزین الزام دو‌دکمه‌ای شد (۲۰۲۶-۱۲-۱۹)

این تصمیم جدیدتر از checkpointهای قبلی است: کاربر صریحاً اعلام کرده تا تکمیل تحلیل جیره، فقط روی تحلیل کار شود؛ بنابراین صفحه دو‌دکمه‌ای قبلی دیگر الزام فعلی نیست.
- شاخه کاری: `fix/analysis-only-entry-screen-v4-2026-12-19`
- PR جاری: #47 — https://github.com/dradine/adine-poultry-feed-formulation/pull/47
- head فعلی: `dbf255f2fbe52059ec35cfd2159575c99d60dad9`؛ base: `1590d5a1d8e750a26bd596080fc6a87115b2b098`.
- صفحه آغازین مستقیم `formulation` با حالت `analyze` است؛ dashboard، launcher دو‌دکمه‌ای، انتخاب ساخت، sidebar و mobile navigation در صفحه تحلیل نمایش داده نمی‌شوند.
- `AGENTS.md` و سند focus با این تصمیم هماهنگ شده‌اند؛ در هر چت بعدی ابتدا این اسناد را از شاخه `integration/v1.6.3-engine` بخوانید و از checkpointهای قدیمی‌تر که دو‌دکمه‌ای را الزام می‌کردند پیروی نکنید.
- اصلاحات exact-analysis موجود در integration حفظ شده‌اند: فقط inclusion مثبت، blank/zero غیرفعال، گزارش MISSING، قیمت اختیاری و گیت‌های lot/COA/assay.
- CI run `50422487973` و Stage 8 run `50422487949` برای head PR #47 در حال اجرا هستند؛ نتیجه فقط برای head نهایی معتبر است.
- ادغام موازی PR #45 صفحه دو‌دکمه‌ای را به integration برگردانده بود؛ PR #47 آن را روی آخرین base اصلاح می‌کند. PR #44 stale و بسته شده است.
- انتشار زنده هنوز تأیید نشده است. ابزار Railway در این نشست دسترسی viewer-only داد و درخواست دسترسی deployment ناموفق بود. پس از merge، دسترسی Railway صاحب/دارای مجوز لازم است تا deployment و ظاهر زنده desktop/mobile بررسی شود.

- تکمیل آکاردئون در همین PR: گروه‌های ثابت «مواد اصلی»، «مکمل‌ها»، «افزودنی‌ها» و «سایر مواد اولیه» با ترتیب ثابت؛ جمع درصد هر گروه در سربرگ؛ تعداد مواد؛ و دکمه تحلیل در انتهای بخش ترکیب جیره. helper و unit tests در `frontend/src/lib/rationIngredientGroups.ts` و `.test.ts` قرار دارند.
- گام بعد از تثبیت UI همچنان فقط تحلیل است: انتخاب ۱۵ تا ۲۰ ماده از catalog canonical مستقل از lot، resolver امن برای lot assay یا reference profile تأییدشده، و گزارش جزئی کمبود/مازاد/MISSING. هیچ توسعه‌ای روی ساخت جیره تا تأیید صریح کاربر انجام نشود.

## وضعیت نهایی پس از ادغام PR #47 — ۲۰۲۶-۱۲-۱۹

- PR #47 با موفقیت به شاخه `integration/v1.6.3-engine` ادغام شد: merge commit `bd1cd360cd307be0fc49fbb25f0ac050a10b8a39`.
- وضعیت integration پس از ادغام: ورود مستقیم به «تحلیل جیره موجود»؛ داشبورد دو‌دکمه‌ای و دکمه ساخت در UI پیش‌فرض نمایش داده نمی‌شوند؛ sidebar و mobile navigation در صفحه تحلیل مخفی‌اند.
- آکاردئون‌ها با ترتیب ثابت «مواد اصلی»، «مکمل‌ها»، «افزودنی‌ها»، «سایر مواد اولیه» هستند؛ تعداد مواد و جمع درصد هر گروه نمایش داده می‌شود. وزن و درصد دوطرفه همگام‌اند و دکمه تحلیل در انتهای ترکیب جیره قرار دارد.
- Adineh CI روی head PR `c96c322f8d1bd1f72832bf6a69872b25dcbad2eb` موفق شد: run `50422648074`.
- Stage 8 روی همان head موفق شد: run `50422648060`.
- آزمون‌های شاخه integration روی merge commit نیز موفق شدند: Adineh CI run `50423038677` و Stage 8 run `50423044908` هر دو PASS؛ vendor/core-engine validation run `50423038650` نیز PASS.
- دامنه همچنان فقط تحلیل است. گام بعدی: جداکردن انتخاب ماده canonical از lot و استفاده امن از lot assay یا reference profile تأییدشده برای تحلیل ۱۵ تا ۲۰ ماده؛ تا تأیید کاربر هیچ توسعه‌ای روی ساخت جیره انجام نشود.
- انتشار زنده هنوز تأیید نشده است: ابزار Railway برای پروژه خطای `You don't have the required role (viewer) on this resource` می‌دهد و URL عمومی از ابزار مرور این نشست قابل دسترسی نیست. merge به integration را نباید معادل deploy تلقی کرد. برای تأیید deployment و آزمون ظاهر زنده، دسترسی Railway با نقش Editor/Administrator لازم است.
- چت بعدی باید پیش از هر تغییر، همین سند، `AGENTS.md`، `docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md` و `docs/EXISTING_RATION_ANALYSIS_FOCUS_FA.md` را از شاخه integration بخواند؛ checkpointهای قدیمی‌تر که دو‌دکمه‌ای را الزام می‌کردند با تصمیم جدید جایگزین شده‌اند.


## ۹. قفل دائمی محدوده پروژه — ممنوعیت ورود به پروژه‌های مستقل

**این بند بر تمام یادداشت‌های قدیمی‌تر، نام‌های مشابه و حدس‌های جلسه‌ای مقدم است.**

تنها محصول مجاز برای تغییر در این کار «جیره آدینه» است و فقط منابع زیر اجازه عملیات تغییردهنده دارند:

- GitHub: `dradine/adine-poultry-feed-formulation`
- شاخه انتشار: `integration/v1.6.3-engine`
- Supabase project ref: `rizjpwmyvxvtbyzcnnvr`
- Railway project ID: `afae9922-0f41-439d-80d8-25cc52f574c0`
- Railway environment ID: `ac4f520f-fb45-473b-be44-5b98a471d06c`
- Railway Frontend service ID: `3cd84d7d-208e-4e03-864a-e533e1aa37a8`
- Railway API service ID: `32221026-d016-4f18-9e65-cd24358d6b34`
- Frontend: `https://adineh-frontend-production.up.railway.app`
- API: `https://adineh-api-production.up.railway.app`
- Frontend مستقیم و تأییدشده جیره: `https://adineh-frontend-production.up.railway.app`
- دامنه `app.adinepoultryhealth.ir` فعلاً سایت مستقل مرکز سلامت طیور را نمایش می‌دهد و به Supabase با ref متفاوت `vzcczkavlopznljnnehp` متصل است؛ این دامنه خارج از محدوده عملیات جیره است و هیچ DNS/دامنه‌ای روی آن تغییر ندهید.

هیچ repository، branch، Supabase project، Railway project/service/environment، domain، DNS، secret، storage یا workflow متعلق به سایر برنامه‌های مستقل کاربر نباید برای بررسی یا تغییر انتخاب شود. شناسه مشابه یا حساب مشترک، مجوز ورود به پروژه دیگر نیست.

پیش از هر write، شناسه‌های دقیق GitHub، Supabase و Railway را دوباره با جدول بالا تطبیق بده. اگر شناسه نامعلوم یا متفاوت بود، عملیات write را متوقف کن و فقط read-only بررسی انجام بده. هر تغییر اجرایی باید در همین مخزن و نهایتاً در شاخه انتشار فوق ادغام و در سرویس‌های مجاز راستی‌آزمایی شود.

این سند و `AGENTS.md` در شروع تمام چت‌ها/عامل‌های بعدی باید خوانده شوند. فایل مرجع کامل و به‌روز: `docs/PROJECT_ISOLATION_GUARD_FA.md`. این پروتکل guardrail اجرایی است و نباید برای «قفل کردن» سایر پروژه‌ها، تنظیمات آن پروژه‌ها را تغییر داد.


## Checkpoint جدید — تغییر اولویت به ساخت جیره جدید (۲۰۲۶-۱۲-۲۶)

این تصمیم صریح کاربر، تمام checkpointهای قدیمی‌تر این سند را درباره «تحلیل اول، ساخت بعداً» از نظر اولویت توسعه جایگزین می‌کند:

- از این تاریخ توسعه قابلیت **تحلیل جیره‌های موجود متوقف** است؛ ابتدا مسیر **ساخت جیره جدید** باید کامل، آزمون و در نسخه زنده راستی‌آزمایی شود. پس از تکمیل ساخت، کاربر دوباره به تحلیل جیره‌های موجود برمی‌گردد.
- مخزن و شاخه انتشار همچنان `dradine/adine-poultry-feed-formulation` و `integration/v1.6.3-engine` هستند؛ PR کاری #71 با شاخه `feat/broiler-ration-builder-research-preview-2026-12-26` مسیر ساخت را اضافه می‌کند.
- مسیر پژوهشی ساخت: انتخاب مواد از کاتالوگ، ورود قیمت تومان/kg به شکل خریداری‌شده (As-fed)، اتصال پروفایل عددی As-fed هر ماده، بدون الزام lot/COA. حل‌گر فقط قیود عددی مشترک بین همه مواد منتخب را به کار می‌برد؛ نیازمندی خارج از پوشش باید با شناسه و منبع ثبت و unknown بماند، نه صفر.
- پیش‌نمایش پژوهشی هرگز Candidate عملیاتی یا مجوز تولید نیست و `production_eligible=false` باقی می‌ماند. گیت‌های عملیاتی session/workspace، منبع سویه/جنس/سن، policy نسخه‌دار مواد، lot/assay و قیمت معتبر دست‌نخورده می‌مانند.
- داده عددی tenant ingredient در پایگاه زنده هنوز کامل نیست؛ تا ورود/تأیید پروفایل‌های As-fed، ساخت پژوهشی برای مواد فاقد انرژی/پروتئین عددی مشترک متوقف می‌شود. هیچ داده مفقودی صفر یا تخمین تأییدشده فرض نمی‌شود.
- موتور پژوهشی `ration_lp_research_preview` با نسخه backend `0.10.2` برای persistence به ثبت دقیق در `engine_versions` نیاز دارد. migration آن فقط پس از CI موفق ساخته و روی Supabase مجاز `rizjpwmyvxvtbyzcnnvr` اعمال می‌شود؛ وضعیت آن صرفاً `test_passed` است و به‌هیچ‌وجه منبع علمی یا مجوز تولید را تأیید نمی‌کند.
- وضعیت هنگام ثبت این checkpoint: PR #71 هنوز merge/deploy نشده؛ CI و Stage 8 در حال اجرا هستند. تا merge، migration، deployment و آزمون زنده موفق، قابلیت را منتشرشده یا تکمیل‌شده تلقی نکن.
- پس از تکمیل واقعی مسیر ساخت و تأیید کاربر، توسعه تحلیل جیره موجود از همین نقطه ادامه می‌یابد. هیچ پروژه، Supabase، Railway، دامنه یا سرویس مستقل دیگری مجاز به تغییر نیست.
