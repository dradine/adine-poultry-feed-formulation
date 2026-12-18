# ممیزی آمادگی حل‌گر و داده‌های عملیاتی — 2026-12-18

## خلاصه اجرایی
این نسخه از نظر build و startup قابل استقرار است، اما برای تولید جیره عملیاتی آماده نیست. مانع اصلی صرفاً شبکه یا رابط کاربری نیست؛ رجیستری منبع و داده‌های واقعی مواد اولیه در پایگاه عملیاتی هنوز از گیت‌های علمی/عملیاتی عبور نکرده‌اند.

## شواهد استقرار و زیرساخت
- Commit بررسی‌شده: `dc26b1132cb6a04cc2e962d7771f6081ad3c5745` روی `integration/v1.6.3-engine`.
- GitHub Actions run `50307786109`: Archive/scientific asset integrity، Frontend/PWA و Backend/API image + hardened container smoke test همگی موفق.
- Railway Frontend deployment `b74ffe9d-832d-44da-8017-a0a29db0a71a`: SUCCESS.
- Railway API deployment `55a89d79-e846-4923-a33d-686552ba61a0`: SUCCESS.
- API startup و `GET /ready` با پاسخ 200 و Supabase dependency check موفق ثبت شد.
- API روی Sleep باقی می‌ماند؛ cold-start قبل از آماده‌شدن replica با connection-refused مواجه شد، سپس healthcheck موفق شد. Retryهای کلاینت برای 502/503/504 حفظ شوند.
- هنوز هیچ درخواست کاربرمحور `POST /v1/requirements/resolve` روی deployment جدید ثبت نشده؛ end-to-end با نشست واقعی کاربر هنوز اثبات نشده است.

## شواهد پایگاه داده عملیاتی (read-only audit)
- `source_versions`: 60 رکورد، همگی `draft`.
- `strain_profile_versions`: 10 رکورد، همگی `draft`.
- `requirement_profiles`: 19 رکورد، همگی `draft`.
- `requirement_values`: 2,075 ردیف ثبت شده‌اند، اما وجود مقدار عددی به‌تنهایی به معنی تأیید منبع/نسخه یا مجوز عملیاتی نیست.
- `ingredient_lots`: فقط 1 محموله؛ وضعیت `unverified` و COA `not_submitted`.
- `ingredient_analyses`: صفر رکورد.
- `ingredient_lot_prices`: یک قیمت ثبت شده؛ وجود قیمت بدون محموله تأییدشده و آنالیز هم‌مبنا کافی نیست.
- `source_documents`: 53 سند ثبت شده‌اند؛ ثبت سند به معنی approval نیست.

## موانع قطعی در کد
- Resolver برای سویه‌های متعدد از جمله Indian River، Arian، Cobb 700/800، Ross 308/AP و Arbor Acres Plus اتصال عملیاتی را صریحاً pending اعلام می‌کند؛ کاتالوگ/جداول محلی به‌تنهایی به پروفایل approved تبدیل نمی‌شوند.
- مسیر تحلیل فرمول ثابت نیز قبل از محاسبه، نیازمندی‌ها و ورودی‌های محموله تأییدشده را resolve می‌کند؛ بنابراین با صفر آنالیز تأییدشده و پروفایل‌های draft، تحلیل عملیاتی نیز عملاً مسدود می‌شود.
- API برای candidate عملیاتی، requirement rows تأییدشده، پوشش کامل مواد مغذی، provenance معتبر، lot/COA/assay و قیمت معتبر می‌خواهد. این گیت‌ها نباید با داده ساختگی یا تغییر status انبوه دور زده شوند.
- برای Indian River پیام UI به‌درستی می‌گوید که adapter مستقل به resolver و approval registry متصل نشده است؛ نباید به‌صورت خودکار به Ross نگاشت شود.

## اقدامات انجام‌شده
- اصلاحات retry، timeout، URL normalization، خطای اتصال قابل تشخیص و cache best-effort در Frontend/API روی commit بالا deploy شدند.
- CI کامل موفق و هر دو سرویس روی همان commit مستقر شدند.
- Sleep و محدودیت هزینه‌ای Railway تغییر داده نشد.

## کارهای لازم پیش از اعلام آمادگی عملیاتی
1. اجرای درخواست واقعی `/v1/requirements/resolve` با نشست معتبر و ثبت پاسخ دقیق برای چند سناریوی سویه/جنس/سن/وزن.
2. تهیه ماتریس علمی برای سویه‌های اولویت‌دار؛ بررسی هر source document/hash/version، دامنه سنی/جنسی/وزنی، فاز، واحد، مبنا، SID/total AA، ME/AMEn و پوشش ریزمغذی‌ها؛ سپس approval مستقل و قابل ردیابی.
3. تکمیل adapter مستقل Indian River و Arian و سایر سویه‌ها؛ عدم استفاده از proxy مگر با اعلام و مجوز صریح و علمی.
4. ثبت COA واقعی، آنالیز آزمایشگاهی با واحد/مبنا/سیستم digestibility/energy و تاریخ/آزمایشگاه، بازبینی مستقل و قیمت جاری برای محموله‌های واقعی.
5. ساخت تست‌های end-to-end برای Analyze Exact Formula، least-cost LP، multi-blend، robust، premix و مستقل بودن validator از solver؛ پوشش feasibility/infeasibility، mass balance، nutrient totals، ratio constraints، inclusion bounds، currency و rounding.
6. اجرای مقایسه با جداول استاندارد breeder در سناریوهای نر/ماده/مختلط و سنین/فازها؛ ثبت خطاها و tolerances فقط در حد rounding بی‌اهمیت تغذیه‌ای.
7. فقط پس از عبور از gates و تأیید دامپزشک/متخصص تغذیه، production eligibility فعال شود.

## وضعیت نهایی این ممیزی
- Infrastructure/build/startup: PASS.
- API ready check: PASS.
- Runtime user-authenticated requirement-resolution: NOT YET VERIFIED.
- Scientific source approvals: BLOCKED (all 60 source versions draft).
- Operational strain profile approvals: BLOCKED (all 10 strain profile versions and 19 requirement profiles draft).
- Real ingredient input readiness: BLOCKED (1 unverified lot, 0 analyses).
- Production ration solver readiness: BLOCKED. No claim of production readiness is made.


---

## الحاقیه ممیزی معماری و منشأ داده — 2026-12-18

این الحاقیه، نتیجه بازبینی عمیق‌تر ZIP مرجع، namespace موتور v1.6.3، مسیرهای API/UI و تمایز داده پژوهشی از داده عملیاتی است. برداشت «داده علمی وجود ندارد» دقیق نیست و باید اصلاح شود.

### 1) دارایی علمی و نرم‌افزاری موجود است
- بسته مرجع `Adineh_Broiler_Ration_Developer_Package_v1_6_3_CompGrowth_PreStarter_Final.zip` در مخزن، در مسیر `backend/vendor/adineh_v163/package/` نگهداری شده است.
- `backend/vendor/adineh_v163/package/README_FA.md` وجود هسته Python، solver، independent validator، PriceBook، Multi-Blend، Robust، Manual Workbench، داده‌های بانک مواد اولیه ایران، مستندات و migrations مرجع را تأیید می‌کند.
- `TEST_RESULTS_FA.md` گزارش می‌کند: Core Engine 439 passed، بانک مواد اولیه ایران 5 passed، 84 ردیف انرژی قرنطینه، 12 جیره مطالعه‌ای با موازنه جرم 100%، و آزمون‌های Starter/Pre-Starter با ماتریس مصنوعی.
- داده پژوهشی بسته طبق handoffهای پیشین شامل 41 variant، 35 source و حدود 449 observation است. این داده‌ها research/reference evidence هستند و نباید با lot assay عملیاتی یکی گرفته شوند.
- PDF کاری NASEM 2026 در چرخه vendor CI به‌عنوان دارایی علمی مرجع استفاده شده و جدول‌ها/صفحات کلیدی آن برای ممیزی استخراج/بازبینی شده‌اند. PDF منبع علمی است؛ صرف حضور آن در مخزن، به‌تنهایی runtime profile تأییدشده ایجاد نمی‌کند.

### 2) علت قطعی استفاده از موتور قدیمی در تحلیل جیره
- `frontend/src/App.tsx` تابع تحلیل دستی را به `POST /v1/rations/analyze` متصل می‌کند.
- `backend/src/adineh/main.py` در route فوق صریحاً `result = analyze(payload)` را اجرا می‌کند.
- `analyze` از `backend/src/adineh/engine.py` وارد شده است؛ بنابراین تحلیل جیره موجود هنوز موتور legacy است.
- در مقابل، `POST /v1/rations/manual-workbench` (در backend) از `adineh_v163.manual_workbench`، `analyze_manual_formula`، `prepare_manual_workbench` و `optimize_manual_workbench` استفاده می‌کند؛ اما UI تحلیل دستی موجود، این مسیر را برای تحلیل پایه فراخوانی نمی‌کند.
- نتیجه: موتور جدید برای قابلیت Manual Workbench موجود است، اما UI فعلی برای Analyze Existing Formula به آن route متصل نشده است.

### 3) علت قطعی اینکه فرمولاسیون عادی هنوز Legacy است
- `frontend/src/lib/api.ts` نوع `FormulationEngine` را با دو گزینه `legacy | v163` تعریف کرده است.
- `formulationEndpoint(engine = "legacy")` به‌صورت پیش‌فرض `/v1/rations/formulate` را برمی‌گرداند؛ فقط انتخاب صریح `v163` مسیر `/v1/rations/formulate/v1.6.3-preview` را انتخاب می‌کند.
- `frontend/src/App.tsx` نیز `handleRunCandidate(engine = "legacy")` را با پیش‌فرض legacy تعریف کرده و دو دکمه جداگانه «حل‌گر Legacy» و «پیش‌نمایش تک‌جیره v1.6.3» نمایش می‌دهد.
- Backend برای v1.6.3 endpoint مجزای preview دارد و آن را صریحاً isolated candidate preview می‌نامد؛ این endpoint engine id برابر `ration_lp_v163_preview` و result class برابر `candidate_only` دارد.
- بنابراین deployment جدید، engine v1.6.3 را در خود دارد اما آن را به موتور پیش‌فرض کل عملیات تبدیل نکرده است. این یک تصمیم/وضعیت integration است، نه فقدان فایل ZIP یا نبودن کد solver.

### 4) علت توقف هر دو مسیر در داده‌های فعلی
- v1.6.3 preview هم پیش از فراخوانی solver، `resolve_request_requirements(payload, tenant_id)` را اجرا می‌کند.
- این resolver از جداول live Supabase می‌خواند: `fetch_requirement_profiles(include_draft=True)`، lot/assay/price تأییدشده و ingredient-use policies. سپس صریحاً approval وضعیت profile، source version و strain profile را کنترل می‌کند.
- اگر منبع/پروفایل انتخاب‌شده draft باشد، resolver با `SOURCE_PROFILE_NOT_APPROVED` متوقف می‌شود؛ NASEM fallback هم برای دور زدن source breeder معلق استفاده نمی‌شود.
- vendor ZIP و داده‌های NASEM/برویدر در `backend/vendor/adineh_v163/package` نگهداری می‌شوند، اما این داده‌ها به‌صورت خودکار به رکوردهای approved در live Supabase یا به resolver عملیاتی تبدیل نمی‌شوند.
- این جداسازی در طراحی فعلی عمدی بوده تا fixture پژوهشی/داده تست و source archive بدون review وارد تولید نشوند؛ بااین‌حال اتصال لازم میان registry داده مرجع، approval workflow و resolver عملیاتی تکمیل نشده است.

### 5) تمایز سه نوع داده که قبلاً با هم خلط شده‌اند
1. **Scientific/reference data:** جداول NASEM، breeder catalog، بانک 41 variant و مطالعات داخل ZIP؛ موجود در بسته/مخزن، با محدودیت‌های منبع و دامنه.
2. **Approved operational reference records:** source_versions، strain_profile_versions، requirement_profiles و ingredient-use policies در Supabase؛ در snapshot فعلی همه source_versions (60)، strain_profile_versions (10) و requirement_profiles (19) وضعیت draft دارند.
3. **Farm/lot operational evidence:** tenant membership، lot واقعی، COA/assay و price جاری؛ snapshot فعلی یک lot تأییدنشده، صفر ingredient analyses و یک price ثبت‌شده دارد.
- «صفر ingredient_analyses» به معنی نبودن بانک پژوهشی ایران یا نبودن reference observations در ZIP نیست؛ فقط به معنی نبودن assay تأییدشده برای lotهای واقعی در مسیر عملیاتی فعلی است.
- snapshot live فعلی با شمارش‌های تاریخی PR تفاوت دارد؛ برای تصمیم‌گیری باید آخرین query زنده مرجع باشد و تاریخ snapshot ثبت شود.

### 6) سایر نشانه‌های integration ناقص
- Backend علاوه بر v1.6.3 preview، برخی adapterها را import می‌کند (Indian River و BreederSpecResolver)؛ اما وجود import/preview route معادل اتصال کامل همه پروفایل‌ها به requirement resolver و LP نیست.
- API routeهای Manual Workbench/Multi-Scenario/Robust و stock/mixing در بخش‌هایی وجود دارند، اما وجود route به معنی UI orchestration کامل، منبع داده server-side، و end-to-end pass نیست.
- package README خودش تصریح می‌کند اتصال Frontend، migration در staging، RBAC، COA واقعی، آزمون کارخانه/فارم و تأیید متخصص gateهای بیرونی‌اند.
- تست‌های 439/5 بسته و CIهای vendor، صحت همان هسته و fixtureها را نشان می‌دهند؛ آن‌ها اثبات اتصال برنامه زنده یا صحت جیره واقعی نیستند.

### 7) اصلاحات معماری لازم — بدون بازنویسی از صفر
1. ساخت یک Engine Registry واحد با انتخاب نسخه صریح، default کنترل‌شده و engine/version در هر نتیجه؛ هیچ route خاموش یا دکمه legacy نباید ناخواسته در مسیر اصلی باقی بماند.
2. انتقال Analyze Existing Formula به v1.6.3 Manual Workbench: `analyze_manual_formula` باید بدون normalize/تغییر درصدها، نتیجه مستقل و قابل ردیابی تولید کند؛ سپس همان formula بهینه‌سازی فقط با اقدام جداگانه کاربر انجام شود.
3. اتصال UI فرمولاسیون اصلی به v1.6.3 adapter؛ endpoint preview فعلی پس از تکمیل parity/contract و release gate باید به endpoint اصلی نسخه‌دار تبدیل شود، نه اینکه صرفاً label دکمه عوض شود.
4. طراحی یک Reference Data Import/Sync pipeline نسخه‌دار از vendor ZIP/NASEM/breeder assets به DB: hash، locator، page/table، unit، basis، digestibility/energy system، sex/age/phase scope، evidence class، approval actor/time و source lineage حفظ شود.
5. ساخت adapterهای مستقل برای سویه‌ها و mappingهای nutrient/system؛ عدم proxy خودکار برای Arian/Indian River یا تبدیل بدون مستندات.
6. تفکیک profile reference approval از lot assay approval: بانک علمی برای ساخت/تحلیل سناریوهای research/reference قابل استفاده باشد؛ فرمول عملیاتی فقط با lot/COA/assay/price و سیاست مصرف معتبر مجاز شود.
7. افزودن تست contract و end-to-end که ثابت کند UI هر عملیات به engine مورد انتظار می‌رسد؛ پاسخ باید `engine_id`، `engine_version`، source/profile snapshot و validation report را برگرداند.
8. اجرای parity suite میان Legacy و v1.6.3 برای موارد قابل مقایسه؛ اختلاف‌ها با منشأ ریاضی/علمی triage شوند. بعد از تأیید، legacy فقط در مسیر compatibility/rollback باقی بماند و default مسیر اصلی نباشد.

### حکم اصلاح‌شده
- Scientific assets and v1.6.3 core engine: **EXIST / retained / vendor-tested**.
- v1.6.3 solver deployed as explicit preview: **YES**.
- Default formulation engine: **LEGACY**.
- Existing-ration analysis engine: **LEGACY**.
- v1.6.3 manual workbench UI integration: **INCOMPLETE**.
- Vendor scientific/reference data -> live approved resolver pipeline: **INCOMPLETE**.
- Live lot/COA/assay/price readiness: **BLOCKED**.
- Production release: **NO-GO**, without discarding the existing scientific assets or rebuilding the engine from scratch.
