# ممیزی ماتریس پوشش منابع و سویه‌های جوجه گوشتی
تاریخ: ۲۰۲۶-۱۲-۱۹  
مخزن: `dradine/adine-poultry-feed-formulation`  
شاخه: `integration/v1.6.3-engine`  
دامنه: فقط جوجه گوشتی

## خلاصه اجرایی
این گزارش وضعیت واقعی داده‌های عددی breeder و adapter بومی Indian River را از وضعیت نام‌های قابل انتخاب در registry جدا می‌کند. وجود نام سویه یا لینک رسمی محصول، به‌تنهایی به معنی وجود جدول عددی مستقل یا اتصال عملیاتی به Solver نیست.

در فایل عمومی `breeder_nutrition_specs.csv` دقیقاً شش product ID دارای ردیف عددی هستند:
- `ROSS_BROILER_2022`: ۴۴۴ ردیف؛ مشخصات عمومی Ross 2022، سه کلاس وزن زنده، as-hatched.
- `ARBOR_ACRES_BROILER_2022`: ۴۴۴ ردیف؛ مشخصات عمومی Arbor Acres 2022، سه کلاس وزن زنده، as-hatched.
- `COBB_500`: ۲۱۳ ردیف؛ نسخه رسمی 2022، کلاس کوچک و متوسط/بزرگ، AMEn؛ digestible AA به SID تبدیل نشده است.
- `COBB_700`: ۱۸۰ ردیف؛ سند رسمی اختصاصی، نسخه چاپی نامشخص و قفل‌شده به `undated`؛ نسبت‌دادن سال 2024 ممنوع است.
- `HUBBARD_EFFICIENCY_PLUS`: ۱۵۴ ردیف؛ نسخه 2022؛ مقادیر اسیدآمینه/پروتئین/مواد معدنی با مبنای g/1000 kcal ME و ستون‌های total و digestible جدا.
- `ARIAN_BROILER`: ۲۰۸ ردیف؛ راهنمای ارائه‌شده آرین ۱۳۹۹؛ انرژی و digestible AA با سیستم نامشخص نگهداری شده‌اند؛ جنس و کلاس وزن بازار نامعلوم و داده reference-only است.

Indian River عمداً در فایل عمومی بالا alias نشده است؛ چهار پروفایل بومی در adapter و داده مستقل خود نگهداری می‌شوند:
1. استاندارد تا ۲ کیلوگرم
2. استاندارد ۲ تا ۳٫۵ کیلوگرم
3. استاندارد بیش از ۳٫۵ کیلوگرم
4. برنامه All-Plant مستقل، ۱٫۷ تا ۳٫۵ کیلوگرم

برای هر phase/profile، adapter انتظار ۳۷ ردیف nutrient دارد. ساختار فازهای استاندارد و All-Plant جداست و با ordinal مشترک ادغام نمی‌شود.

## محصولاتی که عمداً numeric alias ندارند
این product IDها در registry محصول ثبت‌اند، اما در داده عددی عمومی ادغام نشده‌اند و `proxy_allowed=false` دارند:
- Ross 308، Ross 308 AP و Ross 708
- Arbor Acres Plus و Arbor Acres Plus S
- Cobb800 و Cobb MVx500
- Hubbard EDGE، REDBRO و MINI

برای Ross 308/708 و Arbor Acres Plus/Plus S، لینک‌شدن صفحه رسمی محصول به یک سند عمومی خانواده breeder، مجوز ساخت alias عددی خودکار نیست. دامنه همان سند، نسخه، بازار، variant و انطباق جدول باید جداگانه بررسی و به Resolver متصل شود. Cobb800 نیز فقط با سند اختصاصی 2026 خودش قابل بررسی است و اعداد Cobb500/700 جایگزین آن نیستند. Hubbard EDGE/REDBRO/MINI از Efficiency Plus ارث‌بری نمی‌کنند.

## گیت‌ها و تعارض‌های علمی که عمداً باز مانده‌اند
- Ross و Arbor Acres عمومی: مرز دقیق ۲٫۰ kg بین جدول‌ها مبهم است؛ انتخاب خودکار در همین نقطه ممنوع.
- Cobb500: ناسازگاری واحد feather-protein در منبع/معادله factorial حل نشده؛ معادله مشتق‌شده فعال نیست.
- Cobb700: revision PDF تاریخ‌دار نیست؛ source version برابر `undated` باقی می‌ماند.
- Hubbard EP: مبنای g/1000 kcal ME باید تا تعیین ME density حفظ شود؛ total و digestible AA یکی نیستند. تفاوت revisionهای چاپی مارس/مه 2022 نباید با overwrite یا ادغام خاموش حل شود.
- Arian 1399: digestible AA برابر SID فرض نمی‌شود؛ ME برابر AME/AMEn/ME-WPSA فرض نمی‌شود؛ دامنه‌های جدول 15 و 17 در روزهای هم‌پوشان با source_table حل می‌شوند و برون‌یابی ممنوع است.
- Indian River: تعارض انرژی Table 2 Finisher 2، شکاف نسبت ایده‌آل اسیدآمینه استاندارد در روز 52، و تفاوت schedule جنس‌ها/مدیریت، همگی در release guard باقی می‌مانند. All-Plant نسبت‌های مستقل خود را دارد و gap روز 52 استاندارد به آن سرایت نمی‌کند.
- پروفایل‌های بالا draft/reference-only هستند؛ این گزارش تأیید علمی یا مجوز تولیدی ایجاد نمی‌کند.

## آزمون‌های افزوده‌شده
فایل `backend/vendor/adineh_v163/overrides/package/core_engine/tests/test_strain_coverage_matrix.py` و نسخه runtime آن در `backend/tests/v1_6_3/test_v163_strain_coverage_matrix.py` اضافه شدند. آزمون‌ها:
- مجموعه product IDهای عددی را به شش محصول دقیق محدود می‌کنند.
- از ورود alias خاموش برای ده variant فاقد داده جلوگیری می‌کنند.
- نسخه Cobb700 را `undated` و آرین را 1399 قفل می‌کنند.
- جدایی adapter بومی Indian River از فایل breeder عمومی را کنترل می‌کنند.
- پوشش سنی فازها و ۳۷ ردیف هر profile/phase را تا روز 56 بررسی می‌کنند.
- مرزهای فازی Standard و All-Plant و عدم انتقال gap روز 52 را کنترل می‌کنند.

## شواهد CI روی تغییرات
- Vendor workflow run **1383 / 50406077058** روی SHA آزموده‌شده `7a21d138811c7b8020afaa50d42c02d366b5749a`: SUCCESS.
  - Backend suite: 1,048 passed
  - v1.6.3 isolated core: 486 passed
  - Iranian Ingredient Bank: 5 passed
  - package manifest: 278 files PASS؛ core manifest: 202 files PASS
  - API image build موفق
- Root CI run **4164 / 50406083235** روی همان SHA: SUCCESS.
  - Backend: 1,038 passed
  - Frontend: 64 passed
  - Playwright: 4 passed
  - PWA build/verify، API image و hardened-container smoke موفق
- Stage 8 DB run **878 / 50406083245** روی همان SHA: SUCCESS.
  - اجرای migration و seed روی دیتابیس تمیز
  - pgTAP
  - race test نشست‌های مستقل
  - backup/restore round-trip محلی

Commit بازتولید خودکار vendor package پس از workflow: `e9210da27f2ed8ac93cdcd61d70aa6bf6dc42599`. این commit تعداد فایل‌های manifest را به 278 در package و 202 در core رسانده و تست matrix را در runtime/package ثبت کرده است.

## وضعیت انتشار و اقدامات باقی‌مانده
- PR #4 همچنان Draft/open و merge نشده است.
- `production_eligible=false` حفظ می‌شود.
- هیچ Supabase زنده migration/seed/approval/role change، هیچ Railway deployment و هیچ تغییر هزینه/پلن در این مرحله انجام نشده است.
- Indian River هنوز به operational requirement resolver و LP متصل نشده؛ preview/reference-only باقی می‌ماند.
- source/profileها نیازمند hash باینری PDF، تطبیق صفحه‌به‌صفحه، تعیین مجوز و reviewer مستقل هستند.
- داده lot واقعی، COA/assay، قیمت معتبر و ingredient-use policy تأییدشده برای مسیر عملیاتی موجود نیست.
- گام بعد: اتصال هر product فقط با source-scope mapping دقیق؛ سپس resolver-to-LP adapter، independent validator و golden diets برای هر product × market class × sex basis × age/phase boundary. هیچ missing value با صفر، interpolation یا proxy پنهان پر نشود.


## اصلاح مهم گیت عملیاتی — ۲۰۲۶-۱۲-۱۹
بازبینی مسیر `/v1/requirements/resolve` یک bypass منطقی را آشکار کرد: وقتی `include_research_preview_values=true` بود، pending-profile فقط warning می‌داد و در محاسبه `source_gates_passed` لحاظ نمی‌شد. بنابراین در صورت بازگشت NASEM fallback با وضعیت READY و metadata ظاهراً approved، امکان عبور از گیت frontend وجود داشت؛ حتی اگر محصول هنوز source mapping عملیاتی نداشت.

اصلاح انجام‌شده:
- `pending_profile_selected` اکنون شرط مستقل و لازم برای عبور از source gate است.
- READY response برای پروفایل pending وضعیت `SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION` می‌گیرد.
- در این حالت `source_gates_passed=false` و `production_eligible=false` باقی می‌ماند؛ مقادیر فقط با درخواست صریح research preview قابل مشاهده‌اند.
- `ARBOR_ACRES_PLUS_S` که در فهرست pending جا افتاده بود اضافه شد.
- آزمون پارامتری ۱۲ شناسه قابل انتخاب ولی غیرعملیاتی، با فرض سخت‌گیرانه «resolver کاملاً READY و approved» اجرا می‌شود تا مستقل‌بودن گیت محصول/منبع را اثبات کند.

## شواهد نهایی پس از اصلاح
- Commit کد و آزمون: `51b58ceee9fb0c697b8d99de7654429ed7d76b4c`.
- Vendor run 1386 / 50406941542: SUCCESS — backend 1,060؛ isolated core 486؛ ingredient bank 5؛ manifest 278 و core manifest 202؛ image build موفق.
- Root CI run 4171 / 50406947701: SUCCESS — backend 1,060؛ frontend/PWA/browser tests موفق؛ API image و hardened smoke موفق.
- Stage 8 run 883 / 50406947656: SUCCESS — migration/seed تمیز، pgTAP، race test و backup/restore round-trip موفق.
- این اصلاح هیچ مقدار تغذیه‌ای، منبع عددی، migration، رکورد زنده یا مجوز تولیدی را تغییر نداده است.

 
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
