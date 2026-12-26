# وضعیت نهایی ساخت خودکار جیره — ۲۰۲۶-۱۲-۲۶

## خلاصه انتشار و آزمون زنده

- مخزن: `dradine/adine-poultry-feed-formulation`
- شاخه: `integration/v1.6.3-engine`
- HEAD فعلی شاخه: `fab44fdd1fdefc5446c11ed7bc168b5e849773be` (فقط اصلاح گزارش آزمون نسبت به کد مستقرشده)
- SHA کد مستقرشده در Railway: `6566a7b6e6aa0572536f15ec7b58d2bd56041eb7`
- PR #4: Open / Draft / Unmerged؛ عمداً merge نشده است.
- سرویس رابط: `Adineh Ration Frontend`
  - URL: https://adineh-ration-frontend-production.up.railway.app
  - deployment: `dce168e3-5138-469b-925c-99ceb9ed8838`
  - status هنگام راستی‌آزمایی: SUCCESS، یک replica آنلاین
- سرویس API: `Adineh API`
  - URL: https://adineh-api-production.up.railway.app
  - deployment: `5b30c3ed-a3cc-45db-81f9-004523845e84`
  - status هنگام راستی‌آزمایی: SUCCESS، یک replica آنلاین
- هیچ DNS یا دامنه متعلق به وب‌سایت مستقل مرکز تخصصی سلامت طیور آدینه تغییر نکرده است.

## راستی‌آزمایی واقعی Railway

| ادعا | نتیجه | مدرک |
|---|---|---|
| ورود محلی و بازکردن مسیر مستقل ساخت جیره | VERIFIED | verifier `58b95228-7e97-48db-beee-d5331fb5d8c7` |
| نمایش فرم ساخت با ورودی سویه، سن، وزن فعلی و قیمت هدف اختیاری | VERIFIED | verifier `4ad5e640-b42d-482c-a7ee-136a86765ebf` |
| آمادگی API و اتصال Supabase | VERIFIED؛ HTTP 200 | verifier `3adb8e24-c807-40b2-a6fe-f503ed4cfb11`; body: `status=ok`, `supabase=ok` |
| انتشار route ساخت خودکار در OpenAPI | VERIFIED؛ HTTP 200 | verifier `9aa5d405-da68-47b9-a6bb-5e9b78053bd4`; path: `/v1/rations/formulate/auto` |

آزمون مرورگر به‌صورت واقعی صفحه ورود را باز کرد، «ادامه فقط با حافظه محلی» را انتخاب کرد، دکمه «ساخت جیره جدید» را زد و فرم ساخت را دید. این آزمون، نمایش UI و navigation را ثابت می‌کند؛ به‌تنهایی ساخت موفق Candidate را ثابت نمی‌کند.

## CI روی SHA کد مستقرشده

همه workflowهای زیر روی `6566a7b6e6aa0572536f15ec7b58d2bd56041eb7` با conclusion=success خاتمه یافتند:

- Vendor run `51875351556` / job `160381900399`: کل backend runtime 1,153 passed؛ v1.6.3 suite برابر 489 passed؛ بانک مواد اولیه ایران 5 passed.
- Root CI run `51875355956`:
  - backend/API image job `160382229143`: 1,153 passed، OpenAPI export، production image و container smoke test موفق.
  - frontend/PWA job `160382229187`: 110 unit tests، 16 Playwright tests، production build، PWA precache و HiGHS WASM smoke test موفق.
- Supabase local DB run `51875358710` / job `160381922124`: migration replay، pgTAP، race test و backup/restore موفق.
- Vendor re-run `51875355926` / job `160382273850`: موفق.

نسخه موتور `ration_auto_v163 / 1.6.3+auto.2` در Supabase زنده با `approval_status=test_passed` ثبت و با SELECT مجدداً تأیید شده است. این صرفاً وضعیت آزمون نرم‌افزار است، نه مجوز علمی یا تولید خوراک.

## Snapshot فقط‌خواندنی داده عملیاتی زنده

پروژه Supabase: `rizjpwmyvxvtbyzcnnvr`

| گیت داده | وضعیت فعلی |
|---|---:|
| مواد فعال در کاتالوگ | 44 |
| مواد اختصاصی tenant | 24 |
| پروفایل‌های مرجع مواد | 133 |
| مقادیر مرجع مواد | 483 |
| پروفایل مرجع دارای حداقل یک مقدار | 74 |
| پروفایل مرجع approved | 0 |
| پروفایل مرجع partial | 91 |
| پروفایل مرجع missing | 40 |
| پروفایل مرجع ambiguous_variant | 2 |
| واریانت فعال و approved | 0 |
| سیاست مصرف approved | 0 |
| آنالیز ماده approved و فعال | 0 |
| lot موجود | 2 |
| lot verified | 0؛ هر دو unverified |
| COA تأییدشده | 0؛ هر دو not_submitted |
| پروفایل نیازمندی approved | 27 |
| مقدار نیازمندی متصل به پروفایل approved | 2,047 |
| سند منبع | 55 |
| نسخه منبع | 62 |
| نسخه منبع approved | 7 |

وجود 27 requirement profile با وضعیت approved به معنی پوشش کامل نیست؛ coverage پروفایل‌ها همچنان partial است. تعداد مرجع‌ها و ردیف‌های nutrient نیز به‌تنهایی solver eligibility ایجاد نمی‌کند، چون بسیاری از ردیف‌ها ناقص‌اند و سیستم basis/energy/digestibility/phosphorus و provenance کامل در سطح هر nutrient value ندارند.

## حکم دقیق درباره ساخت جیره

**مسیر نرم‌افزاری موجود و روی Railway مستقر است؛ ساخت عملیاتی در داده زنده هنوز BLOCKED است.**

علت‌های مستقیم:
1. هیچ ingredient variant تأییدشده‌ای وجود ندارد.
2. هیچ ingredient-use policy تأییدشده‌ای وجود ندارد.
3. هیچ آنالیز ماده اولیه تأییدشده‌ای وجود ندارد.
4. هر دو lot فعلی unverified و بدون COA تأییدشده هستند.
5. هیچ ingredient reference profile کامل و approved وجود ندارد؛ پروفایل‌های موجود partial/missing/ambiguous هستند.
6. پوشش نیازمندی سویه‌ها هنوز برای ساخت کامل کافی نیست.

در نتیجه، route `POST /v1/rations/formulate/auto` باید در این وضعیت پاسخ BLOCKED با blockers دقیق بدهد. ساخت جیره با داده صفر، فرضی، synthetic، با تبدیل SID/digestible، یا با ارتقای خودکار داده draft به approved ممنوع است. هیچ candidate تولیدی یا جیره قابل تغذیه‌ای در این نشست ساخته نشده است.

## گام‌های باقی‌مانده برای امکان ساخت واقعی

1. تکمیل و بازبینی مستقل ماتریس مواد برای مواد پایه و افزودنی‌ها با واحد، basis، AMEn/انرژی، digestibility system، phosphorus semantics، source/version و license روشن.
2. تکمیل identity و variantهای واقعی (مثلاً نوع/گرید کنجاله سویا و شکل فرآوری) و ثبت source provenance.
3. ایجاد policyهای مصرف ماده با شواهد و محدودیت‌های نسخه‌دار؛ approval فقط پس از بازبینی واقعی.
4. تکمیل coverage نیازمندی هر سویه/جنس/سن/وزن؛ هر سویه مستقل و بدون proxy نامشخص.
5. برای مسیر lot-based، ثبت و تأیید COA/assay واقعی؛ قیمت اختیاری می‌ماند و نبود آن باید مسیر objective غیر اقتصادی را فعال کند، نه قیمت صفر.
6. آزمون end-to-end با هویت tenant معتبر و داده‌های approved واقعی؛ کنترل mass balance، validator مستقل، nutrient adequacy، provenance و immutable candidate.
7. پس از آن، چندگزینه‌ای، compare/select/edit/revision و customer report/PDF را با داده معتبر تکمیل و E2E کنیم.

**محدودیت ایمنی:** هیچ migration یا write برای تغییر وضعیت علمی/تأیید داده‌ها در این بررسی اجرا نشده است؛ فقط migration ثبت نسخه موتور قبلاً اعمال و تأیید خواندن آن انجام شده است. هیچ داده علمی یا COA ساختگی وارد نشده است.


## پیگیری تکمیلی رجیستری واریانت‌ها — ۲۰۲۶-۱۲-۲۶

برای رفع شکاف «رجیستری واریانت خالی» بدون ایجاد مجوز تولید، ۴۱ تعریف واریانت از فایل نسخه‌دار بانک مواد اولیه به tenant فعال وارد شد:

- فایل مرجع: `backend/vendor/adineh_v163/package/iran_ingredient_bank/data/catalogs/ingredient_variants.csv`
- Blob SHA-1 در GitHub: `265c5f0dc4105f32bac3d94a4b812a35a28c5e66`  
SHA-256 محتوای فایل CSV که در `source_provenance.source_hash` ثبت شد: `f22ac24120bff6569a060957c9117646d3fa7583adcfe389b82b98e299b77a27`
- تعداد واریانت‌ها: ۴۱
- تعداد شناسه ماده پوشش‌داده‌شده: ۲۲
- وضعیت: هر ۴۱ ردیف `approval_status=draft` و `is_active=true` برای ورود به گردش بازبینی؛ هیچ‌کدام approved نیستند.
- `source_provenance` هر ۴۱ ردیف به فایل دقیق و هش آن متصل است و `solver_eligible=false` باقی مانده است.
- نتیجه read-back از Supabase: `total=41, draft=41, approved=0, active=41, active_draft=41, reviewer_unassigned=41, provenance_ok=41`.

فعال بودن این ردیف‌ها فقط به معنی حضور در صف بازبینی است؛ گیت تولید بر مبنای `approval_status=approved` و دیگر شواهد مستقل برقرار می‌ماند.

### محدودیت گردش بازبینی مستقل

در tenant فعلی فقط یک عضویت فعال با نقش owner وجود دارد. تابع دیتابیس به‌درستی اجازه نمی‌دهد نویسنده، واریانت خودش را بازبینی/تأیید کند و تأیید را به reviewer مستقلِ اختصاص‌یافته محدود کرده است. بنابراین هیچ‌یک از ۴۱ واریانت را تأیید نکردم و reviewer صوری نساختم.

### دو محموله فعلی

- ذرت، lot `1`: `unverified`، COA `not_submitted`، `variant_id=NULL`.
- کنجاله سویا ۴۶٪، lot `Bb`: `unverified`، COA `not_submitted`، `variant_id=NULL`.

هیچ واریانتی به این lotها bind نشد؛ RPC اتصال فقط واریانت approved و فعال، lot تأییدشده و COA تأییدشده را می‌پذیرد. هویت دقیق دو محموله نیز از داده موجود قابل اثبات نیست.

### وضعیت گیت‌ها پس از این اصلاح

| گیت | قبل | بعد |
|---|---:|---:|
| واریانت ثبت‌شده در tenant | ۰ | ۴۱ draft |
| واریانت approved | ۰ | ۰ |
| واریانت با reviewer مستقل | ۰ | ۰ |
| lot متصل به variant | ۰ | ۰ |
| lot verified + COA approved | ۰ | ۰ |
| ingredient-use policy approved | ۰ | ۰ |

این تغییر یک نقص واقعی در رجیستری را برطرف کرد، اما وضعیت `production_eligible=false` را تغییر نمی‌دهد.


## تکمیل گردش منبع و رابط رجیستری — ۲۰۲۶-۱۲-۲۶

### ثبت منبع نسخه‌دار برای واریانت‌ها

برای اینکه provenance واریانت‌ها به یک رکورد منبع قابل ردیابی متصل باشد، منبع زیر به‌صورت draft در Supabase ثبت شد:

- `source_id=ADINEH_IRAN_INGREDIENT_BANK`
- نسخه: `v1.1 · 2026-12-26`
- مجوز: `unknown`
- وضعیت نسخه: `draft`
- `hash_scope=normalized_extract`
- SHA-256: `f22ac24120bff6569a060957c9117646d3fa7583adcfe389b82b98e299b77a27`
- هر ۴۱ واریانت به همین source_version_id متصل شد.
- هر ۴۱ ردیف در `ingredient_variant_events` رویداد ایجاد دارند.

هیچ منبع یا واریانتی به‌دلیل ثبت metadata به وضعیت approved ارتقا نیافت.

### رابط نرم‌افزار

- پنل خواندنی «رجیستری واریانت مواد اولیه» به صفحه بانک مواد اولیه اضافه شد.
- پنل از مسیر موجود `GET /v1/inventory/variants` استفاده می‌کند و کد، ماده، تعریف فرآوری، وضعیت بازبینی و تخصیص بازبین را نشان می‌دهد.
- این تغییر روی SHA `f7371669e6f9325af70926f0f654e30fcc429bce` در Frontend Railway مستقر شد (deployment `75804489-eba0-4565-b23b-1db44ce81877`, SUCCESS).
- منبع Frontend مجدداً به شاخه `integration/v1.6.3-engine` متصل شد؛ چون همان SHA قبلاً deploy شده بود، deploy دوم شاخه به‌صورت SKIPPED ثبت شد.
- API readiness: HTTP 200؛ Supabase dependency=ok (verifier `8aca0ae8-807a-4d73-aa70-2a1ebf957cad`).
- OpenAPI route `/v1/inventory/variants`: HTTP 200 و verifier موفق `e96a64b6-de5b-4c56-894d-64af808ddf34`.
- Browser regression برای دو مسیر صفحه اصلی و فرم ساخت جیره: VERIFIED (verifier `01f19750-26e5-41a3-9e16-d4723a84f999`).
- CI روی SHA `f7371669e6f9325af70926f0f654e30fcc429bce`: vendor، backend/API، frontend/PWA و local Supabase/pgTAP/race/backup-restore همگی SUCCESS.
- خود پنل بانک مواد اولیه در مرورگر با نشست authenticated tenant بررسی نشد؛ verifier در حالت local-only به نمای دو دکمه صفحه اصلی محدود بود و navigation workspace در آن حالت وجود ندارد. build و آزمون CI موفق است، اما تأیید UI پنل در نشست authenticated هنوز باز است.

### مانع مستقل باقی‌مانده

تنها یک عضو فعال tenant وجود دارد و او نویسنده هر ۴۱ واریانت است. گردش دیتابیس به‌درستی self-approval را رد می‌کند؛ بنابراین برای بازبینی و تأیید این واریانت‌ها یک عضو دوم مستقل با نقش مناسب باید به tenant افزوده و به‌عنوان reviewer تخصیص داده شود. این کار با ساخت reviewer صوری یا تضعیف قاعده استقلال انجام نشده است.
