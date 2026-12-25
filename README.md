## دستورالعمل دائمی برای چت‌ها و عامل‌های بعدی

**قبل از هر کار،** ابتدا [AGENTS.md](AGENTS.md) را به‌عنوان دستورالعمل اجباری عامل‌ها بخوانید؛ سپس [پروتکل تداوم کار و انتشار در برنامه اصلی](docs/CHAT_CONTINUITY_AND_LIVE_RELEASE_RULES_FA.md) و [معماری مصوب مرکز فرمولاسیون](docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md) را کامل مرور کنید. تغییر فقط وقتی کامل است که پس از CI موفق در شاخه فعال استقرار ادغام شود، Railway نسخه جدید را deploy کند و خود برنامه اصلی از URL عمومی بررسی شود. PR باز یا commit روی شاخه فرعی به معنی اعمال تغییر در برنامه نیست. معماری مصوب دو مسیر «تحلیل جیره موجود» و «ساخت جیره جدید» حفظ شود؛ کنترل‌های علمی و عملیاتی پشت صحنه باقی بمانند و هیچ gate یا تأیید منبعی دور زده نشود.


**قفل محدوده پروژه:** فقط مخزن `dradine/adine-poultry-feed-formulation`، شاخه `integration/v1.6.3-engine`، Supabase با ref `rizjpwmyvxvtbyzcnnvr` و Railway project/environment/service IDs ثبت‌شده در [سند قفل محدوده پروژه](docs/PROJECT_ISOLATION_GUARD_FA.md) مجازند. ورود یا تغییر هر پروژه مستقل دیگر کاربر ممنوع است. این قاعده برای تمام چت‌ها و عامل‌های بعدی لازم‌الاجراست.

## وضعیت معتبر جاری پروژه — ۲۰۲۶-۱۲-۲۵

- محصول فقط جیره مرغ گوشتی است. صفحه ورود دقیقاً دو گزینه دارد: «تحلیل جیره موجود» و «ساخت جیره جدید». گزینه ساخت باقی می‌ماند، اما تا تکمیل تحلیل هیچ توسعه‌ای روی آن انجام نمی‌شود.
- مرجع UI و قرارداد تحلیل: [دامنه اجرایی تحلیل جیره موجود](docs/EXISTING_RATION_ANALYSIS_FOCUS_FA.md). دستور اجباری عامل‌ها: [AGENTS.md](AGENTS.md).
- Frontend مستقیم و تأییدشده جیره: [adineh-frontend-production.up.railway.app](https://adineh-frontend-production.up.railway.app/). API: [adineh-api-production.up.railway.app](https://adineh-api-production.up.railway.app/).
- دامنه `app.adinepoultryhealth.ir` فعلاً به سایت مستقل کلینیک و Supabase دیگری پاسخ می‌دهد؛ قرنطینه است و نباید برای جیره استفاده یا DNS آن تغییر داده شود. جزئیات در [سند قفل محدوده پروژه](docs/PROJECT_ISOLATION_GUARD_FA.md).
- علت توقف تحلیل قبلی: ۲۴ ماده tenant فعال در Supabase هیچ‌کدام پروفایل عددی قابل استفاده نداشتند. برای Cobb500، منبع `COBB500_2022` نسخه `2022-01` با ۱۶ ردیف تأییدشده اما پوشش جزئی متصل است.
- مسیر تحلیل دقیق بدون Lot در حالت `RESEARCH_PREVIEW` اجرا می‌شود؛ قیمت برای تحلیل مواد مغذی اجباری نیست. داده ناقص گزارش جزئی با known subtotal و missing items می‌دهد؛ مقدار مفقود صفر نمی‌شود، درصدهای فرمول ثابت می‌مانند، re-optimization انجام نمی‌شود و `production_eligible=false` است.
- مرجع‌های as-fed محدود فعلی: ذرت، کنجاله سویا ۴۶٪، DCP، نمک و روغن سویا/پالمِ مشخص. روغن گیاهی عمومی، فرماسید، انزیمیت و مکمل ویتامین تا دریافت هویت دقیق و برچسب/COA unknown می‌مانند.
- PR #70 در شاخه اصلاحی `fix/existing-ration-analysis-guardrails-2026-12-25` کد اجرایی آخرین بار روی commit `59dd5ced73247415ab08fcbd607d99b17f3b4a32` آزموده شد؛ commitهای بعدی فقط مستندات/پروتکل را تغییر داده‌اند؛ SHA فعلی PR باید در GitHub زنده بررسی شود تمام آزمون‌ها را گذرانده اما هنوز merge/deploy نشده است: ۱۱۲۴ تست بک‌اند، ۱۵ تست Playwright، typecheck/unit/build/PWA، archive integrity و Stage 8 database verification موفق.
- پس از merge باید vendor v1.6.3، deployment هر دو سرویس و verifierهای زنده بررسی شوند؛ تا آن زمان این تغییرات را در برنامه اصلی منتشرشده اعلام نکنید.


# Snapshot تاریخی پروژه — ۲۰۲۶-۱۲-۱۸ (برای سابقه؛ وضعیت زنده در بخش بالای README است)

**مرجع واحد اسناد سویه‌های گوشتی:** [رجیستری رسمی منابع و نسخه‌ها](docs/BROILER_BREEDER_SOURCE_REGISTRY_2026-12-18_FA.md) · [ممیزی تطبیق با Supabase زنده](docs/BREEDER_SOURCE_AUDIT_2026-12-18_FA.md). پیش از افزودن یا اصلاح هر پروفایل سویه، ابتدا این دو سند و سپس فایل PDF رسمی را بررسی کنید. منابع قبلی حذف نشوند؛ خطاها با provenance و وضعیت superseded/invalidated ثبت شوند.

**ممیزی استخراج جداول تغذیه‌ای سویه‌ها:** [گزارش استخراج و تطبیق صفحات/مراحل/مبنای مواد مغذی](docs/BROILER_NUTRIENT_TABLE_EXTRACTION_AUDIT_2026-12-18_FA.md). این گزارش برای Cobb500 (دو بازار وزنی)، Cobb700، Cobb800، Ross، Arbor Acres، Indian River و Hubbard Efficiency Plus شواهد صفحه‌ای و قواعد جلوگیری از اختلاط پروفایل‌ها را ثبت می‌کند. استخراج هنوز draft است؛ فایل‌های PDF باینری و SHA-256 واقعی، بازبینی مستقل و مجوز فعال‌سازی Solver باقی مانده‌اند.

**استخراج مستقل Cobb800 2026:** [گزارش محدودیت‌ها و تطبیق جداول صفحات 20–21](docs/COBB800_2026_SOURCE_EXTRACT_AUDIT_FA.md) · [CSV مرجع 140 ردیفی](backend/vendor/adineh_v163/overrides/package/core_engine/data/cobb800_2026_reference_extract.csv). این داده‌ها reference-only هستند و به Resolver/LP وصل نشده‌اند؛ روز 50 و چند مبنای تغذیه‌ای همچنان مسدودند.

**استخراج مستقل All-Plant 2022:** [گزارش Ross و Arbor Acres](docs/AVIAGEN_ALL_PLANT_2022_SOURCE_EXTRACT_AUDIT_FA.md) · [CSV مرجع 512 ردیفی](backend/vendor/adineh_v163/overrides/package/core_engine/data/aviagen_allplant_2022_reference_extract.csv). مبانی SID، ME-WPSA، Total Ca و classical avP حفظ شده‌اند؛ تمام ردیف‌ها reference-only و solver_eligible=false هستند.

**ثبت پایدار منابع All-Plant در بسته:** شناسه‌های `ROSS_ALL_PLANT_2022` و `ARBOR_ACRES_ALL_PLANT_2022` در `source_register.csv` بسته اصلی و Override ثبت شده‌اند؛ لینک‌های رسمی به `ross-na.aviagen.com` و `aa-intl.aviagen.com` پین شده‌اند. اصلاحات در [PR #17](https://github.com/dradine/adine-poultry-feed-formulation/pull/17) ادغام شده‌اند (merge `f8587ef0616b18a4a9bac23278fc0ed5ff1aa50d`). CI این PR: Backend **1035 passed**، Frontend/PWA موفق، archive integrity موفق؛ Vendor v1.6.3 پس از ادغام نیز موفق اجرا شد. هر 512 ردیف All-Plant همچنان `solver_eligible=false` است؛ هیچ Supabase approval یا Solver activation انجام نشده است.

**اتصال رسمی واریانت‌های Aviagen:** صفحات محصول Ross 308، Ross 708 و Arbor Acres Plus / Plus S مستقیماً اسناد تغذیه‌ای Broiler و نسخه‌های All-Plant را لینک می‌کنند. این اتصال در رجیستری به‌صورت صریح و بدون proxy ثبت شده؛ هنوز alias خودکار Resolver فعال نشده است.

**اصلاح مبنای منابع Aviagen:** در PDFهای Ross 2022 و Arbor Acres 2022، روش SID برای اسیدهای آمینه و classical availability برای avP صریح است. مرز دقیق وزن 2.0 kg در مقدمه و عنوان Table 1 تعارض دارد؛ انتخاب خودکار کلاس برای 2.0 kg ممنوع است. جزئیات در رجیستری منابع ثبت شده است.

**شاخه توسعه فعال:** `integration/v1.6.3-engine` · **PR:** [#4](https://github.com/dradine/adine-poultry-feed-formulation/pull/4) · **وضعیت:** Research / Candidate-only

- محدوده فعلی محصول فقط جیره گوشتی است. نسخه اصلی موتور v1.6.3 و معماری فعلی حفظ می‌شوند؛ بازنویسی موتور یا تغییر خودسرانه نیازهای تغذیه‌ای مجاز نیست.
- آخرین CI کامل روی commit مستنداتی `9d1151a5a9fa39fef563ab35174f52113b4d3faa` با Root push `50112411309` و PR `50112426138`، Vendor `50112411413` و Stage 8 DB PR `50112426089` همگی SUCCESS است. Backend/Frontend build، تست‌ها، PWA/Playwright، archive integrity، OpenAPI/Docker smoke، clean migration replay، pgTAP، race test دو session و backup/restore محلی موفق‌اند. این CIها گیت‌های زنده و علمی/میدانی را جایگزین نمی‌کنند.
- DB verification run `50094469256` موفق است: clean migration replay، pgTAP، آزمون race با دو session مستقل و local backup/restore round-trip.
- Supabase زنده: ۹۵ migration، ۴۳/۴۳ جدول public با RLS، آخرین migration `20261217114708_stage8_atomic_stock_snapshot_record_hash`. چهار FK index در migration شاخه موجودند اما هنوز در live اعمال نشده‌اند.
- داده‌های عملیاتی واقعی (tenant، lot، COA/assay، قیمت، inventory، use-policy و formula run) هنوز صفرند؛ داده‌های مرجع به معنی داده تأییدشده برای تولید نیستند.
- **`production_eligible=false`** باقی می‌ماند. PR #4 عمداً Draft و unmerged است؛ Stage 9 آغاز نشود.
- **استقرار Railway واقعی — ۲۰۲۶-۱۲-۱۷:** پروژه `Adineh Broiler Feed Formulation` در workspace موجود ساخته شد؛ هر دو سرویس Frontend و API از شاخه `integration/v1.6.3-engine` با وضعیت Railway `online` و deployment موفق در منطقهٔ Amsterdam اجرا هستند. Frontend: https://adineh-frontend-production.up.railway.app ؛ API: https://adineh-api-production.up.railway.app (health route: `/health`). این Frontend فعلاً یک سرویس عادی Railpack با فایل‌های static است، نه Website/CDN صفر-container؛ بنابراین هر دو سرویس از اعتبار مصرف منابع استفاده می‌کنند و در Free plan می‌توانند هنگام idle بخوابند.
- **هزینه و محدودیت حساب:** Railway فعلاً Trial با اعتبار یک‌بارهٔ $5 است؛ آخرین قرائت bill برابر currentBill=$0 و credit balance=$5 بود. هزینهٔ منابع از زمان استقرار تا ۱۶:۳۲ UTC در قیمت فهرست فقط حدود $0.00059 بوده است. هر دو سرویس به سقف Free یعنی 1 vCPU و 0.5GB RAM محدود و `sleepApplication=true` شده‌اند؛ اوج حافظهٔ اندازه‌گیری‌شده API حدود 224MB و Frontend حدود 75MB است. پس از Trial روی Free ($0 اشتراک، $5 اعتبار ماهانه، بدون کارت) بماند؛ سرویس‌های container در idle می‌خوابند و در صورت اتمام اعتبار متوقف می‌شوند. هیچ upgrade یا پرداختی انجام نشود.
- **به‌روزرسانی اتصال امن پس از بازبینی زنده ۱۷:۱۹ UTC:** نام متغیرهای `SUPABASE_URL`، `SUPABASE_PUBLISHABLE_KEY` و `SUPABASE_SERVICE_ROLE_KEY` در Railway → Adineh API → Variables مشاهده شد و deployment بعدی موفق است. مقدار secret به‌صورت redacted باقی ماند و در GitHub/Frontend ثبت نشده است. این امر ثبت متغیر را تأیید می‌کند، نه موفقیت یک عملیات privileged تحت حساب واقعی؛ برای آن هنوز tenant و membership واقعی و آزمون authenticated لازم است. `SUPABASE_JWT_SECRET` فقط در صورت اثبات HS256 لازم است؛ برای ES256/RS256 از JWKS استفاده می‌شود.
- بازبینی زنده پس از ثبت کلید، شامل وضعیت Railway، schema/RLS و شمارش داده‌های عملیاتی: [گزارش بازبینی runtime مرحله ۸](backend/docs/STAGE8_RUNTIME_RECHECK_2026-12-17_FA.md).
- جزئیات کامل تنظیمات، deployment IDs، محدودیت‌ها و گیت‌های باقی‌مانده: [تصمیم میزبانی و تحویل Railway مرحله ۸](backend/docs/STAGE8_ZERO_COST_HOSTING_DECISION_2026-12-17_FA.md) و [ممیزی نهایی مرحله ۸](backend/docs/STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md).
- Blueprint رایگان Render با شناسه `exs-dci0c6ivcj2c73df31j0` فقط به‌صورت metadata ثبت شده؛ برنامه‌ریزی اولیه با `need_payment_info` متوقف شد. هیچ سرویس، deploy، URL یا هزینه‌ای ایجاد نشده است.
- ممیزی تجمیعی نقشه راه، مرجع علمی، معماری، اتصال موتور و گیت‌های انتشار: [FINAL PROJECT CONFORMANCE AUDIT](backend/docs/FINAL_PROJECT_CONFORMANCE_AUDIT_2026-12-17_FA.md). این گزارش وضعیت فعلی را از checkpointهای قدیمی جدا می‌کند؛ Stage 8 عملیاتی هنوز NOT PASS است.
- برای وضعیت زنده، گیت‌های باقی‌مانده و جزئیات دقیق، ابتدا [ممیزی نهایی مرحله ۸](backend/docs/STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md)، [راهنمای Backup/Restore](backend/docs/STAGE8_BACKUP_RESTORE_RUNBOOK_2026-12-17_FA.md)، [TASK_TRACKER](TASK_TRACKER.md) و [DATABASE_STATUS](DATABASE_STATUS.md) را بخوانید.

> یادداشت: checkpointها و آمار قدیمی‌تر پایین این README تاریخچه توسعه‌اند و ممکن است با وضعیت جاری بالا تفاوت داشته باشند. در صورت تعارض، ممیزی نهایی مرحله ۸ و نتایج CI جدیدتر ملاک‌اند.

---

# آدینه | سامانه تخصصی تحلیل و فرمولاسیون جیره طیور

نسخه توسعه فعلی: **0.10.2**  
شاخه توسعه: `feature/v0.10-foundation`  
وضعیت: **Research / Candidate-only — غیرمجاز برای توصیه تولیدی**

این مخزن شامل API پایتون، موتور تحلیل و بهینه‌سازی جیره، رابط فارسی PWA با قابلیت آفلاین، مدل داده Supabase و رجیستری منابع علمی است. دامنه اجرایی فعلی MVP روی جیره گوشتی متمرکز است؛ سایر خانواده‌های طیور تا زمان تکمیل مدل و داده اختصاصی فعال نیستند.

## معماری

- `backend/`: FastAPI، resolver نیاز غذایی، SciPy/HiGHS، اعتبارسنج مستقل و کنترل provenance.
- `frontend/`: رابط RTL فارسی، PWA، صف آفلاین و HiGHS WebAssembly در Worker.
- `supabase/`: migrationها، RLS، جدول‌های منبع، مواد اولیه، محموله و گزارش.
- `backend/reference/`: کدهای مرجع و آزمون‌های مقایسه‌ای؛ مرجع تاریخی جایگزین موتور فعال نیست.
- `docs/`: معماری، تصمیم‌ها، handoff، وضعیت دیتابیس و گزارش‌های آزمون.

## نصب و اجرای توسعه

Backend از ریشه مخزن:

```bash
python -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade "pip==26.3" "setuptools>=84.1.0,<85"
python -m pip install --require-hashes -r backend/requirements.lock
python -m pip install --no-deps -e ./backend
cd backend
pytest -q
```

Frontend:

```bash
cd frontend
npm ci
npm run build
npm run test
```

فایل‌های lock مرجع نصب هستند: `backend/requirements.lock` برای توسعه/آزمون، `backend/requirements-prod.lock` برای runtime و `frontend/package-lock.json` برای وب.

## راه‌اندازی دیتابیس محلی

نسخه PostgreSQL محلی با پروژه زنده روی 17 تنظیم شده است. پس از نصب Supabase CLI و Docker، برای ساخت محیط محلی تازه:

```bash
supabase start
supabase db reset
supabase migration list
```

`db reset` تمام migrationها را روی دیتابیس محلی تازه اعمال می‌کند و دو seed ثبت‌شده در `supabase/config.toml` را به ترتیب بارگذاری می‌کند: پروفایل‌های breeder و سپس NASEM. این دستور دیتابیس محلی را بازسازی می‌کند؛ روی پروژه Remote اجرا نکنید.

## Docker

از ریشه مخزن:

```bash
cp .env.example .env
docker compose --env-file .env -f backend/docker-compose.yml config
docker compose --env-file .env -f backend/docker-compose.yml up --build -d
```

تصویر production از Python 3.11 و lock تولیدی دارای hash استفاده می‌کند. سرویس non-root، read-only و با capabilityهای حذف‌شده اجرا می‌شود. کلید service-role فقط در backend قرار می‌گیرد و هرگز نباید به frontend منتقل یا در Git commit شود.

## کنترل کیفیت آخرین نسخه

گزارش کامل: [CI v0.10.2 final](docs/validation/CI_2026-12-05_final.md)

- Backend: 356 تست موفق.
- Frontend: 58 تست Vitest و 2 تست Playwright موفق.
- pip-audit بدون آسیب‌پذیری شناخته‌شده و npm audit با صفر آسیب‌پذیری.
- آزمون HiGHS WASM، بارگذاری PWA آفلاین، ساخت Docker و smoke test کانتینر موفق.
- 192 ورودی manifest از دو آرشیو اصلی با SHA-256 تأیید شده‌اند؛ manifest نسخه 0.9 در مخزن با نسخه داخل ZIP اصلی byte-for-byte تطبیق دارد.
- آخرین تطبیق زنده ثبت‌شده 75/75 migration بود؛ branch فعلی یک migration جدید `20261206130000_serialize_assay_cohort_review.sql` دارد که هنوز روی Supabase زنده اعمال نشده است.

## محدودیت‌های علمی و انتشار

- تمام 13 پروفایل نیاز غذایی هنوز draft/partial هستند و مجوز هر شش سند منبع unknown است؛ هیچ داده عددی برای استفاده تجاری تأیید نشده است.
- مقادیر عددی منبع تا تأیید علمی، تأیید نسخه منبع و مجوز تجاری یا public-domain نمایش داده نمی‌شوند.
- 432 مشخصه افزودنی از نیاز کل جیره جدا هستند؛ تا تعیین semantics، ترکیب واقعی premix، COA و تأیید منبع وارد قید LP نمی‌شوند.
- 27 ماده اولیه پایه به معنی وجود داده محموله نیست؛ در حال حاضر lot، COA، آنالیز آزمایشگاهی و قیمت واقعی ثبت نشده است.
- حدود inclusion فعلی از ورودی کاربر می‌آیند (در UI فعلاً 0 تا 1) و policy علمیِ منبع‌دار و تأییدشده برای سقف/کف مصرف هر ماده در سرور وجود ندارد؛ این مانع جدی انتشار است.
- سری وزن بدن روزانه در جدول NASEM 14-1 در CSV مرجع وجود دارد، اما هنوز به‌صورت داده reference جداگانه در Supabase ذخیره نشده است.
- خروجی موتور فقط Candidate است. امکان‌پذیری کارخانه، اعتبارسنجی زیستی، داده واقعی فارم و تأیید متخصص هنوز لازم‌اند.

اسناد مرجع ادامه کار: [HANDOFF](HANDOFF.md)، [TASK TRACKER](TASK_TRACKER.md)، [DATABASE STATUS](DATABASE_STATUS.md)، [PROJECT MASTER](PROJECT_MASTER.md) و [Architecture v0.10](docs/project/ARCHITECTURE_v0.10.md).


## سیاست مرجع علمی

**مرجع اصلی علمی پروژه: NASEM 2026، نسخه کاری ۷۰۱ صفحه‌ای BooksVets/ConvertAPI.** ابتدا این کتاب بررسی می‌شود؛ تنها در صورت نبود پوشش/جزئیات کافی یا عدم انطباق دامنه، از مقالات داوری‌شده معتبر Elsevier، ScienceDirect، Springer، PubMed و کتاب‌های دانشگاهی معتبر تغذیه و بیماری‌های طیور استفاده می‌شود. منبع و محل دقیق هر داده باید ثبت شود. این سیاست برای همه توسعه‌دهندگان و عامل‌های هوش مصنوعی پروژه لازم‌الاتباع است.

سند کامل: [سیاست مرجعیت علمی پروژه](docs/SCIENCE_REFERENCE_POLICY.md) — همچنین در [HANDOFF](HANDOFF.md)، [PROJECT MASTER](PROJECT_MASTER.md) و [DECISIONS](DECISIONS.md) ثبت شده است.


## Current audit and handoff

- Architecture, engine integration, live Supabase and migration-history audit: [docs/audit/ARCHITECTURE_AND_ENGINE_AUDIT_2026-12-05.md](docs/audit/ARCHITECTURE_AND_ENGINE_AUDIT_2026-12-05.md)
- v1.1 engine/database contract gaps: [docs/research/ENGINE_V1_1_INTEGRATION_GAP_ANALYSIS.md](docs/research/ENGINE_V1_1_INTEGRATION_GAP_ANALYSIS.md)
- Live database status: [DATABASE_STATUS.md](DATABASE_STATUS.md)
- Handoff: [HANDOFF.md](HANDOFF.md)

Release remains research/candidate-only. The latest live audit confirms 75/75 local/remote migration versions match; do not treat solver candidates as approved feed instructions.


## Latest implementation checkpoint — 2026-12-05

Latest fully tested code baseline: `c338e45df376115b1b1283dfc0b157aaafa064d7`; PR #2 remains Draft. [Green PR CI](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/47592401165).

- Backend: 356 tests passed. Frontend: 58 Vitest tests and 2 Playwright tests passed. The independently tested v1.1 research bundle: 279 tests passed.
- Production Docker build and container smoke test, OpenAPI export, Compose validation, archive integrity, dependency audits, and offline PWA reload all passed.
- The patched v1.1 review bundle is at [backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip](backend/vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip); SHA-256: `42854c2c3822561d3545df0c3de4d986a6853edefee8220a3d1101b26a24c1f7`. Original ZIP preserved unchanged.
- NASEM 2026 Tables 14-1/14-2/14-3/14-5 have authenticated, owner/nutritionist-only research preview endpoints. These outputs are draft, license-unknown, preview-only and are not used by the optimizer.
- Authenticated frontend requests now include `X-Tenant-ID`; zero/negative ingredient prices are rejected by the database and application.
- Supabase: last verified live snapshot had 75/75 migration versions and 36/36 public tables with RLS; the new assay-cohort serialization migration is pending live application. The positive-price CHECK was validated.

The application remains Research / Candidate-only. Live data still contains 0 complete ingredient profiles, 52 draft source versions, 13 draft requirement profiles, and no real lots, prices, analyses, formula candidates or engine runs. The v1.1 package is bundled for preview/research but its full database adapter and optimizer integration remain unfinished. **Do not use the system for production feeding recommendations.**


## Implementation continuation — 2026-12-05 22:25 UTC

- Current branch head: 8885fdfb4b32cf01dcf8eda573c9c259619971be; the full audited v0.10.2 tree is preserved.
- Frontend ingredient-use policy handling now matches the backend: license classification is retained as provenance metadata and is not an independent policy execution gate. Approval, exact scope, source-version approval, provenance, uniqueness and valid inclusion bounds remain enforced.
- Added frontend regression tests for unknown, research-only, non-commercial, commercial-permitted and public-domain license classifications.
- The complete v1.1 review artifact was independently rebuilt in CI; the test output records 279 passed, with dependency installation via generated SHA-256 lock and pip --require-hashes.
- Removed the obsolete bootstrap workflow after it rewrote the active branch from a stale v0.9 archive snapshot. Do not run that bootstrap process again; the maintained v0.10.2 tree is the source of truth.
- CI for the restored branch head is running. No live Supabase schema or scientific data were changed in this patch.
- The v1.1 database adapter and optimizer integration remain open; the system remains candidate-only / production NO-GO.


## v1.1 lot-matrix preview integration — 2026-12-05 22:45 UTC

- Added a strict database-to-v1.1 assay adapter using the live nutrient ontology. It preserves analysis IDs, source-version IDs and row SHA-256 hashes in a sidecar manifest.
- The adapter executes the actual v1.1 LotMatrixBuilder in read-only preview mode. Golden tests build a complete synthetic Arian matrix and confirm that mismatched Ross ME systems are not silently coerced.
- Added tenant-scoped endpoint GET /v1/research/v1-1/lot-matrix-preview. It reads a verified lot, active approved assays and exactly one current positive price. Only owners/nutritionists may call it.
- Added Persian UI in the ingredient workspace: choose a v1.1 matrix profile, preview a synced lot, inspect normalized nutrients/missing analytes/excluded nutrient IDs, and see an explicit non-production notice.
- This is a matrix preview only: it does not evaluate requirement profiles or ingredient-use policies, invoke the optimizer, persist a formula, or authorize production.
- Full CI on commit 6b0ae553f903f1d73876bcb1dba3c0f1e68b0279 passed: backend 335 tests, frontend 42 tests, Playwright 2 tests, independent v1.1 package 279 tests, Docker build/smoke, OpenAPI, Compose, PWA/offline and dependency audits.
- Live Supabase was not changed. It still has 75/75 migrations matched and 36/36 RLS-enabled public tables, but no operational lots, prices or laboratory analyses. The system remains production NO-GO.


## Source-rights audit — 2026-12-06

- NASEM 2026 source records remain license_status=unknown and all associated source versions remain draft. The NASEM Table 20-2 ingredient list is not itself a complete numerical nutrient-composition database; do not infer missing composition values from the ingredient list.
- Registered the official NANP Feed Composition Database in Supabase as source_id=NANP_FEED_COMPOSITION_DATABASE, license_status=non_commercial (source_document_id 276f5300-1668-42e1-9c68-59af2988acc7). No NANP data rows or source version were imported. The official live database terms restrict use to non-commercial purposes; do not embed its values in a commercial release without permission.
- A separate 2026 curated feed-ingredient dataset is described in its article as CC BY 4.0 (DOI 10.57760/sciencedb.46393; article DOI 10.3724/dea-20260006). The actual data package has not yet been downloaded, hash-verified or inspected, so it remains a candidate source only and no values were imported.
- The older NLM catalog entry describes a website pointer to NANP, not a copy of the live underlying database; it is not treated as a commercial reuse grant.
- Live source registry snapshot after the NANP metadata record: 47 source_documents, 1 non_commercial source, 52 source_versions, 0 approved source_versions. No scientific source data was changed.


## Active solver data-integrity gate — 2026-12-06

The shared v1.1 assay-cohort validator is now enforced in the active solver's database.fetch_approved_lot_inputs path as well as the matrix preview API. A lot must be verified, non-deleted and have an approved/accepted COA. Every analysis must match the tenant and lot, be active/approved, have analysis and nutrient IDs, reviewer and review timestamp, method, sample date and lab; approval cannot precede sampling; the entire lot cohort must use one sample date and one laboratory. Superseded rows are explicitly selected and rejected. Latest full CI head 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7 passed: 337 backend, 42 frontend, 2 Playwright; Docker build/smoke, OpenAPI, Compose, PWA/offline and audits passed.


## Deep audit — 2026-12-06

- Canonical assay nutrient IDs and legacy SID/digestible IDs are now distinguished in the UI; compatible assay systems and dimension-appropriate units are preselected.
- Total amino-acid assays are never converted to SID implicitly. They remain excluded from v1.1 LotMatrixBuilder preview until a real runtime golden test proves that contract.
- The v1.1 crosswalk uses actual runtime analyte IDs, including `TOTAL_CA`, `AVAILABLE_P`, `NA`, and `CL`. Golden tests confirm K and linoleic acid survive the builder; EE, CF, NDF, total phosphorus, Mg and total-AA are excluded because the current runtime silently drops them.
- Concurrent assay-cohort approvals are serialized by locking the parent lot row. Migration `20261206130000_serialize_assay_cohort_review.sql` is committed but not yet applied to live Supabase.
- The latest green CI run passed 354 backend, 50 frontend, and 2 Playwright tests, plus archive, PWA, Docker, OpenAPI and smoke checks.
- Bidirectional sync now hydrates tenant-scoped lots, price history, assays (including superseded) and ration drafts into IndexedDB on startup/manual sync/after push; pending/conflict local work is preserved. Private COA download is implemented with tenant/lot path validation and Storage RLS. Remaining blockers: ingredient-use policy authoring/review UI and empty reviewer allowlist, all requirement/source approvals still draft, real two-device/two-tenant acceptance, independently optimized formulation alternatives, live Supabase migration application, real-device COA retrieval validation and real-farm acceptance.
- NASEM 2026 numeric values already extracted and scientifically validated must be preserved unchanged; only technical use in the application is to be checked. User-entered lot-specific analysis and price data must not be blocked by reference-source license metadata.



## Deployment readiness — 2026-12-10

- No public URL is configured or verified on this branch. `vercel.json`, `frontend/vercel.json`, `render.yaml`, `fly.toml`, and `frontend/.env.production` are absent.
- Frontend build-time configuration required: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`. Backend secrets must be set only on the host: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, optional JWT secret, and exact `CORS_ORIGINS`.
- Free-tier deployment proposal and release checks: `docs/DEPLOYMENT_STATUS_2026-12-10.md`. No hosting service has been provisioned and no cost incurred.
- The unrelated poultry-health app domain must not be presented as the ration app URL.
