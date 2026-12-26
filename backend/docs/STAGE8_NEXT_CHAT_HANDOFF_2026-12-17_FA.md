# یادداشت تحویل مرحله ۸ برای ادامه در گفت‌وگوی بعدی
تاریخ: ۲۰۲۶-۱۲-۱۷
شاخه: `integration/v1.6.3-engine`
PR: [#4](https://github.com/dradine/adine-poultry-feed-formulation/pull/4)
HEAD مستندات PR: `f4e53ad89b5716617a470cf55413bd625b488872`
آخرین HEAD اجرایی تأییدشده در checkpoint: `cdb67f2ae602b806f10a5ea28a09a1cbdd6e534a`

## دستور شروع برای گفت‌وگوی بعدی
کار را از همین شاخه و PR شماره ۴ ادامه بده؛ پروژه را از صفر نساز، شاخه جدید نساز و به مرحله ۹ نرو. ابتدا HEAD شاخه، PR، workflowها و وضعیت فایل‌های زیر را دوباره از GitHub بخوان؛ سپس موارد باز را به ترتیب اولویت اجرا کن. تمام تغییرات کد، تست و تصمیم‌ها باید commit شوند و این سند به‌روز بماند.

## وضعیت تأییدشده در این بازبینی
- PR #4 باز، Draft، mergeable و merge نشده است.
- CI روی HEAD مستندات `f4e53ad`:
  - Root push run `49907468973`: SUCCESS.
  - Root pull-request run `49907477819`: SUCCESS.
  - Vendor run `49907468963`: SUCCESS.
- شواهد تست ثبت‌شده برای کد اجرایی commit `cdb67f2`:
  - Backend: 938 passed.
  - Frontend/Vitest: 63 passed در ۸ فایل.
  - Playwright: 2 passed.
  - Vendor runtime: 938 passed؛ بانک مواد اولیه ایران: 5 passed.
  - Local Supabase clean replay و pgTAP: 108/108.
  - PWA precache (۸ فایل)، HiGHS WASM، production API image و hardened-container smoke test موفق.
- این شواهد فقط build/test و migration محلی را ثابت می‌کنند؛ به معنی پذیرش عملیاتی یا اجازه تولید خوراک نیستند.

## یافته‌های کد در بازبینی ۲۰۲۶-۱۲-۱۷
### API و انبار
فایل: `backend/src/adineh/main.py`
- مسیرهای inventory شامل site، lot، variant registry، reviewer assignment، review، lot-variant binding، movement، reserve FEFO، release، consume و reservation-batch transition وجود دارند.
- `POST /v1/inventory/stock-projection` عمداً `STOCK_PROJECTION_BLOCKED` برمی‌گرداند و stockout date یا purchase quantity نمی‌سازد. تا زمانی که migration زنده، lot-to-variant binding، موجودی و reservationهای قابل‌تطبیق تأیید نشده‌اند، این fail-closed behavior را حذف نکن.
- `POST /v1/multi-blend/scenario` و `POST /v1/robust-formulation/scenario` فقط در `APP_ENV=development` و با fixtureهای صریحاً synthetic قابل استفاده‌اند؛ برای production باز یا به داده‌های کاربر قابل‌اتصال نکن.

### لایه داده
فایل: `backend/src/adineh/database.py`
- `fetch_inventory_stock_snapshot` به علت نبود schema/داده معتبر live باید fail-closed بماند.
- هیچ mapping از `ingredient_id` به `variant_id` مجاز نیست.
- قبل از تغییرات، قرارداد RPC، tenant identity، grants، SECURITY mode و schema واقعی را دوباره بخوان.

### موتور v1.6.3
مسیرها:
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/multi_blend.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/robust_formulation.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/stock_projection.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/procurement.py`
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/mixing_sheet.py`

موتورهای Multi-Blend، interval-robust، stock projection، procurement و mixing-sheet در بسته v1.6.3 موجودند. وجود موتور به معنی اتصال عملیاتی امن در API/UI نیست. برای حالت OPERATIONAL تمام داده‌های لازم باید explicit، tenant/site/variant/lot-bound، دارای provenance و تازه باشند؛ missing stock/cap/price نباید به‌صورت unlimited یا صفر فرض شود.

### UI
فایل: `frontend/src/components/InventoryWorkspace.tsx`
- UI انبار شامل فهرست site/lot/variant و گردش lifecycle پیش‌نویس، بازبینی مستقل و اتصال lot با provenance است.
- هنگام تغییر tenant، پاسخ‌های دیررس کنار گذاشته می‌شوند و فرم‌ها پاک می‌شوند.
- این UI هنوز جایگزین workflow کامل چندجیره‌ای، robust، procurement، mixing sheet و reconciliation نیست.

## وضعیت Supabase متصل — فقط خواندنی
Project ref: `rizjpwmyvxvtbyzcnnvr`
آخرین migration زنده گزارش‌شده: `20261215233049_stage8_inventory_fk_indexes`
در آخرین بازبینی:
- `tenant_memberships=0`
- `ingredient_lots=0`
- `inventory_sites=0`
- `inventory_movements=0`
- `inventory_reservations=0`
- غایب در live: `ingredient_variants`، `ingredient_lots.variant_id`، `inventory_reservation_batches`، `inventory_reservation_batch_events` و RPCهای FEFO batch.
- Security Advisor: 43 مورد INFO از نوع unused-index؛ هیچ index حذف نشود بدون workload واقعی.
- هیچ DDL، migration، seed، write یا deploy روی پروژه زنده انجام نشده است.

**ممنوعیت ایمنی:** migrationهای عقب‌مانده را کورکورانه روی پروژه متصل اجرا نکن. پیش از هر DDL باید schema-only backup قابل‌بازیابی، snapshot بدون داده حساس، replay روی clone همان schema و برنامه rollback تأییدشده وجود داشته باشد. ابزار/اتصال فعلی snapshot قابل‌بازیابی را ثابت نکرده است.

## کارهای باز به ترتیب اولویت
1. **API قراردادهای عملیاتی:** بررسی schemaهای Pydantic و routeها؛ طراحی endpointهای نسخه‌دار برای Multi-Blend و Robust که فقط از فرمول‌های ذخیره‌شده/معتبر، requirement profile تأییدشده، ingredient-use policy، قیمت معتبر، lot/COA/assay تأییدشده و snapshot ثابت استفاده کنند. درخواست حاوی ماتریس/قیمت/موجودی آزاد از client برای مسیر operational پذیرفته نشود. تا فراهم شدن داده واقعی، API باید 409/423 fail-closed بدهد.
2. **Variant/live migration parity:** migrationهای registry و reservation batch را با schema واقعی تطبیق بده؛ migration drift را مستند کن. ابتدا فقط local clone و تست؛ live deploy بدون backup/restore proof ممنوع.
3. **Stock projection/procurement:** adapter snapshot tenant/site/variant/lot-bound بساز؛ expiry/received FEFO، active reservation، movement ledger، inbound delivery، supplier caps، min order، pack size، lead time، safety stock و currency/price provenance را صریح اعتبارسنجی کن. snapshot stale یا عدم تطابق جمع lotها باید block کند.
4. **Mixing sheet و reconciliation:** endpoint/UI با formula revision و stock snapshot ثابت؛ batch mass، scale increment/tolerance، ترتیب توزین، lot/variant و operator sign-off؛ ثبت وزن واقعی و variance؛ reconciliation اتمیک با رزرو/مصرف lot. هیچ برگه پیش‌بینی‌شده‌ای را «تولید انجام‌شده» معرفی نکن.
5. **UI فارسی RTL:** workflowهای واقعی multi-blend، robust، stock projection/procurement، mixing sheet و reconciliation را به API متصل کن؛ وضعیت preview/blocked/approved/consumed و دلایل block آشکار باشد.
6. **Race و isolation:** تست PostgreSQL با دو session مستقل برای reserve/adjust/consume و transition batch؛ idempotency در race، عدم موجودی منفی، عدم double-consume، lock order و rollback؛ دو tenant مجزا و آزمون cross-tenant read/write.
7. **آزمون نهایی:** Root CI، Vendor CI، clean Supabase local replay، pgTAP، API integration، frontend/Vitest و Playwright روی آخرین SHA؛ log واقعی را بخوان، نه صرفاً conclusion.
8. پس از هر تغییر، همین سند و `STAGE8_IMPLEMENTATION_CHECKPOINT_2026-12-16_FA.md` را به‌روز کن و commit SHA، run IDs، شمارش تست‌ها و گیت‌های باز را ثبت کن.

## معیار PASS مرحله ۸
تمام موارد زیر باید هم‌زمان برقرار باشند:
- Multi-Blend و Robust operational API با داده تأییدشده و traceability؛ نه فقط scenario.
- stock projection و procurement با snapshot معتبر و قیود خرید/تأمین واقعی.
- FEFO multi-lot و reservation batch با migration parity و race safety.
- mixing-sheet generation + actual weigh reconciliation متصل به ledger.
- UI RTL کامل و E2E با tenant واقعی/معتبر.
- آزمون مستقل concurrency، idempotency، stale snapshot و cross-tenant isolation.
- آخرین Root/Vendor/DB CI سبز و migration سازگار با schema زنده.
- بازبینی علمی/عملیاتی مستقل و ورودی‌های واقعی تأییدشده.

تا تحقق کامل:
- وضعیت: **IN PROGRESS — NOT PASS**
- `production_eligible=false`
- مرحله ۹ شروع نشود.
- هیچ خروجی synthetic یا scenario برای تنظیم جیره واقعی فارم استفاده نشود.

## یادداشت این نشست
در این نشست PR/HEAD و workflowهای push/PR/vendor مجدداً بررسی شدند و کدهای API، database adapter، موتورهای v1.6.3 و InventoryWorkspace مرور شدند. تغییر اجرایی یا migration انجام نشد؛ زیرا اتصال عملیاتی بدون داده تأییدشده و schema parity امن نیست. این سند برای جلوگیری از تکرار ممیزی و شروع مستقیم گفت‌وگوی بعدی از گیت‌های مشخص بالا اضافه شده است.


---

## بازبینی تکمیلی و ثبت CI روی HEAD جدید — ۲۰۲۶-۱۲-۱۷

### HEAD و شواهد CI
- آخرین HEAD شاخه: `b780cddcd1acfa66ba183ad9ef69d548b745e4a5`.
- آخرین سند ممیزی: [STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md](STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md)، blob SHA: `7353844aa6f960b230ac3956ab5f6bd733813aa9`.
- Root push run `49918550386`: SUCCESS.
- Root PR run `49918563152`: SUCCESS.
- Vendor run `49918550530`: SUCCESS.
- Root backend: `938 passed`; Vendor runtime: `938 passed`; Iran Ingredient Bank: `5 passed`.
- در هر دو Root push و PR، jobهای archive/scientific assets، backend/API image و frontend/PWA موفق بودند؛ job انتشار bundle به علت عدم نیاز skipped بود.
- اجرای vendor: manifest `275 root / 199 core`، compile و production API image موفق.
- این سه run فقط Root/Vendor CI را پوشش می‌دهند. workflow مستقل local Supabase روی این SHA اجرا نشده است؛ آخرین مدرک DB همچنان clean replay و pgTAP `108/108` در run `49906543679` است و چون SQL/migration بعد از آن تغییر نکرده، به‌عنوان آخرین DB evidence قبلی باقی می‌ماند.

### یافته تکمیلی مهم از کد اجرایی
- `backend/src/adineh/database.py::fetch_inventory_stock_snapshot` صرفاً fail-closed نیست؛ در وضعیت فعلی به‌صورت صریح و بدون مسیر موفقیت، `STOCK_PROJECTION_BLOCKED` پرتاب می‌کند.
- `backend/src/adineh/main.py::POST /v1/inventory/stock-projection` نیز همیشه پاسخ blocked می‌دهد و snapshot را فراخوانی نمی‌کند.
- بنابراین پس از رفع migration drift نیز باید خود adapter و route عملیاتی پیاده‌سازی شوند؛ صرفاً اعمال migration کافی نیست.
- دو route فعلی `/v1/multi-blend/scenario` و `/v1/robust-formulation/scenario` عمداً فقط در `APP_ENV=development` و با داده synthetic کار می‌کنند. نباید آن‌ها را operational نام‌گذاری کرد یا در production باز کرد.
- endpointهای batch transition به RPC واقعی `adineh_transition_inventory_reservation_batch` وابسته‌اند؛ این RPC در live فعلی وجود ندارد.
- این موارد را به‌عنوان gap کدنویسی مستقل از migration/data ثبت کن؛ در برنامه اجرایی نباید تصور شود که فقط با deploy schema، Stage 8 تمام می‌شود.

### ترتیب اجرایی الزام‌آور و کم‌هزینه
1. از همین branch، migrationهای Stage 8 را استخراج و با schema live تطبیق بده؛ هیچ live DDL تا وجود backup/restore proof.
2. تست concurrency دو connection مستقل را به local Supabase workflow اضافه و اجرا کن؛ تست mock یا transaction تک‌session جایگزین آن نیست.
3. طراحی و پیاده‌سازی read-only inventory snapshot از ledger/lot/reservation با کنترل tenant/site/variant، reconciliation مانده و stale snapshot؛ سپس procurement settings/inbound/supplier caps باید schema و provenance مستقل داشته باشند.
4. operational Multi-Blend/Robust باید فقط از snapshotهای server-sourced و requirement/ingredient policies/assay/price approved استفاده کند؛ client-supplied matrix/cost/stock تنها برای preview باقی بماند.
5. mixing batch lifecycle را با immutable formula + stock snapshot، weigh capture، tolerance/variance و transition اتمیک ledger تکمیل کن.
6. UI RTL را به endpointهای operational متصل کن و Playwright را با tenant و lot fixtureهای محلی معتبر توسعه بده.
7. پس از هر کد/SQL change، Root + Vendor + local Supabase clean replay/pgTAP را روی همان SHA اجرا کن.
8. live rollout فقط پس از backup/restore proof، schema replay، مجوز صریح rollout و تأیید مالک داده؛ تا آن زمان production remains NO-GO.

### وضعیت تصمیم
- Stage 8: **IN PROGRESS — NOT PASS**.
- `production_eligible=false`.
- Stage 9 شروع نشود.
- در این بازبینی، live DB فقط خوانده شد؛ هیچ write، DDL، migration، seed، deploy یا تغییر عملیاتی روی پروژه زنده انجام نشد.


### Audit refresh after the latest code-path inspection
- New audit commit: `6eb18aafd9e0e379b6f42b6549af9f03e9a87c85`.
- It records the Root push/PR/Vendor CI results on prior HEAD `b780cdd`, the 938/938/5 test counts, and the newly confirmed hard-coded stock projection gap.
- No workflow run was returned for the docs-only audit commit. Do not copy previous CI conclusions onto this SHA.
- Confirmed stock projection has two independent hard stops: the database adapter always raises `STOCK_PROJECTION_BLOCKED`, and the API route hard-codes a blocked response without calling the adapter. A future implementation needs a new, server-sourced snapshot path; simply applying the missing migrations is insufficient.


---

## ادامه ممیزی و backup gate — ۲۰۲۶-۱۲-۱۷، نشست بعدی

### وضعیت HEAD و CI تأییدشده
- HEAD فعلی شاخه: `3ccbbcab54b1c72668c06275bfd6733f95806cb1`.
- Root push CI: `49920731328` — SUCCESS.
- Root PR CI: `49920744975` — SUCCESS.
- Vendor CI: `49920731345` — SUCCESS.
- هر سه run دقیقاً روی SHA بالا اجرا و موفق شده‌اند. runهای لغوشده روی SHA قبلی را با این نتایج مخلوط نکن.
- PR #4 همچنان Draft و باز است؛ این CIها به‌تنهایی مجوز merge یا تولید نیستند.

### Backup/restore runbook اضافه شد
- اسکریپت backup محلی: [scripts/stage8/backup-live-supabase.sh](../../scripts/stage8/backup-live-supabase.sh)
- راهنمای اجرا و restore drill: [STAGE8_BACKUP_RESTORE_RUNBOOK_2026-12-17_FA.md](STAGE8_BACKUP_RESTORE_RUNBOOK_2026-12-17_FA.md)
- Commit اسکریپت: `3b2a99a561822bf968e9da7703e2f572119c0909`.
- Commit runbook: `3ccbbcab54b1c72668c06275bfd6733f95806cb1`.
- اسکریپت فقط از کامپیوتر مالک، با Supabase CLI و password prompt محلی اجرا می‌شود؛ password هرگز نباید در چت یا GitHub قرار گیرد.
- اسکریپت در این نشست فقط از نظر Bash syntax با `bash -n` بررسی شد. هنوز روی پروژه زنده اجرا نشده و restore drill نیز انجام/اثبات نشده است.
- dump شامل roles و schema/data عمومی اپلیکیشن است؛ backup کامل Auth/Storage/secrets/project settings/Edge Functions محسوب نمی‌شود. این محدودیت در runbook ثبت شده است.
- بنابراین backup/restore gate همچنان **BLOCKED** است. تا ارائه manifest و اثبات restore در محیط دورریختنی، هیچ live migration یا DDL اجرا نشود.

### بازبینی کد Stage 8
- مسیر واقعی کد backend در این branch برابر `backend/src/adineh/` است (نه `backend/src/adine/`).
- `database.fetch_inventory_stock_snapshot` همچنان به‌طور قطعی 409 با کد `STOCK_PROJECTION_BLOCKED` می‌دهد؛ مسیر موفق ندارد.
- `POST /v1/inventory/stock-projection` نیز عمداً پاسخ blocked می‌دهد و snapshot را فراخوانی نمی‌کند. این رفتار فعلاً ایمن است و نباید با داده‌های حدسی جایگزین شود.
- تست‌های موجود قرارداد fail-closed را بررسی می‌کنند. Multi-Blend و Robust همچنان صرفاً development/synthetic scenario هستند.
- migrationهای variant/FEFO و batch lifecycle در branch وجود دارند، اما live schema عقب است و هیچ lot یا movement عملیاتی برای reconcile وجود ندارد.

### اقدام بعدی
1. کاربر اسکریپت را روی دستگاه خودش اجرا کند و restore drill را در محیط جداگانه انجام دهد؛ فقط manifest/migration history و نتیجه restore (بدون dump داده) قابل اشتراک است.
2. در این فاصله توسعه و تست آفلاین adapter موجودی و قراردادهای API ادامه یابد، ولی هیچ write به Supabase زنده انجام نشود.
3. Stage 8 فقط پس از تکمیل variant registry، stock/procurement، operational Multi-Blend/Robust، mixing-sheet actual weighing/reconciliation، UI و concurrency/tenant-isolation tests قابل PASS است.

### تصمیم نهایی این نشست
- Stage 8: **IN PROGRESS — NOT PASS**.
- `production_eligible=false`.
- Stage 9 ممنوع.
- هیچ migration، DDL، seed یا write روی Supabase زنده اجرا نشد.


---

## بازبینی مجدد پس از اعطای اختیار کامل مالک — ۲۰۲۶-۱۲-۱۷

### CI روی آخرین commit قبلی
آخرین commit پیش از این یادداشت: `740dd25510d97f556f4ad6a802309e454d839eed`.
- Root push: `49926163380` — SUCCESS.
- Root PR: `49926172056` — SUCCESS.
- Vendor: `49926163260` — SUCCESS.
هر سه run روی SHA دقیق بالا کامل و موفق شدند.

### Supabase live recheck — فقط خواندنی
Project `rizjpwmyvxvtbyzcnnvr` در region `eu-central-2` و PostgreSQL `17.12`، وضعیت `ACTIVE_HEALTHY`.
آخرین migration زنده همچنان `20261215233049_stage8_inventory_fk_indexes` است.
Query مجدد شمارش‌ها و وجود schema:
- tenant_memberships=0
- inventory_sites=0
- ingredient_lots=0
- inventory_movements=0
- inventory_reservations=0
- ingredient_variants=false
- inventory_reservation_batches=false
- inventory_reservation_batch_events=false
- ingredient_lots.variant_id=false
هیچ write، DDL، seed یا migration روی پروژه زنده اجرا نشده است.

### Supabase Advisors
- Security: بدون lint finding.
- Health: بدون lint finding.
- Performance: 43 مورد INFO از نوع unused_index؛ هیچ index حذف نشود. نبود workload واقعی و صفر بودن داده‌های انبار، حذف index را توجیه نمی‌کند.

### اختیار مالک و مرزهای عملیاتی
مالک اختیار کامل GitHub و Supabase را صریحاً اعلام کرد. این اختیار برای تغییرات مخزن و عملیات مجاز اعمال می‌شود، اما credential محلی/فایل backup در محیط این نشست در دسترس نیست. اسکریپت backup فقط روی دستگاه مالک و با password prompt محلی قابل اجراست؛ restore proof هنوز وجود ندارد. بنابراین هیچ migration زنده‌ای بدون backup قابل‌بازیابی و restore drill اجرا نشود؛ این یک کنترل جلوگیری از از دست رفتن داده است، نه نیاز به تأیید مجدد مالک.
- Backup/restore: **BLOCKED — awaiting local execution and restore proof**.
- Live schema parity: **NOT MET**.
- Stage 8: **IN PROGRESS — NOT PASS**.
- `production_eligible=false`; Stage 9 ممنوع.

---

## اصلاحات پوشش CI و اجرای نهایی روی HEAD مورخ ۲۰۲۶-۱۲-۱۷

### اصلاحات workflow
- workflow دیتابیس مرحله ۸ اکنون هم روی push به شاخه integration و هم روی pull request به `feature/v0.10-foundation` اجرا می‌شود.
- مسیرهای موتور فعال `backend/src/adineh_v163/stock_projection.py`، `procurement.py` و `mixing_sheet.py` و تست یکپارچه مربوط به آن‌ها به فیلترهای push و PR اضافه شدند؛ مسیرهای vendor نیز همچنان پوشش داده می‌شوند.
- تغییرات `backend/tests/test_ci_workflow_contract.py` نیز DB workflow را فعال می‌کند تا اصلاح خود قرارداد CI بدون replay دیتابیس نماند.
- concurrency group ثابت حذف شد: هر GitHub-hosted runner محیط Docker و پورت‌های محلی مستقل دارد؛ گروه سراسری قبلی باعث می‌شد اجرای pending مربوط به push یا PR با رسیدن event دیگر لغو شود. تست قرارداد اکنون نبود این serialization اشتباه را enforce می‌کند.
- فایل‌های تغییرکرده: `.github/workflows/stage8-inventory-db.yml` و `backend/tests/test_ci_workflow_contract.py`.

### شواهد قطعی CI روی commit `48f08d376fc187257a29403a8c87852e9639fc64`
- Stage 8 DB push: run `49933345990` — SUCCESS؛ clean `supabase db reset --local` و اجرای pgTAP.
- Stage 8 DB pull request: run `49933355302` — SUCCESS؛ همان clean replay و pgTAP.
- pgTAP: چهار فایل آزمون، **108/108 PASS**؛ شامل batch lifecycle، inventory behavior/schema و variant FEFO.
- Root push: run `49933346254` — SUCCESS.
- Root pull request: run `49933355557` — SUCCESS.
- Backend: **940 passed** در هر دو اجرای Root.
- Frontend/Vitest: **63 passed** در ۸ فایل؛ Playwright: **2 passed**؛ HiGHS WASM smoke و PWA build موفق.
- Vendor v1.6.3: run `49933346266` — SUCCESS؛ **940 passed**، بانک مواد اولیه ایران **5 passed**، manifest **275 فایل root / 199 فایل core**، compile و production API image موفق.
- هر دو Root jobهای archive/scientific assets، backend/API image و frontend/PWA را با موفقیت گذراندند. مرحله انتشار bundle به علت عدم نیاز skipped بود.
- PR #4 همچنان open و Draft است؛ head روی همین commit، mergeable=true؛ هیچ merge یا deploy انجام نشد.

### وضعیت زنده و تصمیم release
- Supabase زنده فقط‌خواندنی بررسی شد: پروژه ACTIVE_HEALTHY، PostgreSQL 17.12، آخرین migration زنده `20261215233049_stage8_inventory_fk_indexes`.
- query زنده: variant registry، reservation batches، batch events و `ingredient_lots.variant_id` هنوز وجود ندارند؛ tenant memberships، lots، sites، movements و reservations همگی صفر هستند.
- Security و Health Advisors بدون finding؛ 43 مورد INFO از نوع unused_index همچنان صرفاً هشدارند و index حذف نشد.
- هیچ migration، DDL، seed، write یا deploy روی DB زنده اجرا نشده است.
- backup/restore script هنوز فقط static-reviewed است؛ restore drill واقعی انجام نشده.
- آزمون race با دو اتصال مستقل PostgreSQL، داده tenant واقعی، stock count معتبر، supplier/procurement settings واقعی و lifecycle توزین واقعی هنوز اثبات نشده‌اند.
- بنابراین **Stage 8 = IN PROGRESS — NOT PASS**، `production_eligible=false` و Stage 9 ممنوع باقی می‌ماند. موفقیت CI محلی، به‌تنهایی مجوز release یا live migration نیست.

---

## سناریوی آزمون جیره و هزینه بازار — ۲۰۲۶-۱۲-۱۷
- فایل گزارش: `backend/docs/STAGE8_ROSS308_MARKET_COST_SCENARIO_2026-12-17_FA.md`.
- جیره مرجع: سه فاز Ross 308 از Hashemi et al. (2024)، جدول ۱؛ ۳۶ ردیف، هر فاز جمع جرمی ۱۰۰٪. فرمول مقاله برای آزمون benchmark است، نه توصیه تولید.
- قیمت پایه بازار ۲۴ آذر ۱۴۰۵ با واحد نرمال‌شده تومان/کیلو؛ چهار قیمت روغن، نمک و premix فرض سناریو هستند. سویا grade-unspecified، «فسفات» غیرمختص DCP، لیزین generic و premix فاقد guaranteed analysis هستند. همه quoteها PENDING_REVIEW و غیرتولیدی‌اند.
- هزینه پایه محاسبه‌شده (تومان/کیلو): Starter=85,362.83؛ Grower=82,988.795؛ Finisher=80,613.65. دامنه stress با low/high قیمت‌ها در گزارش ثبت شده است.
- تست جدید در `backend/tests/test_stage8_ross308_market_cost.py`: محاسبه هزینه، unit conversion با Price Book واقعی، ساخت mixing sheet یک‌تنی برای هر فاز، reconcile توزین منطبق و رد انحراف عمدی ۱ کیلوگرمی.
- فرمول منتشرشده به solver operational ارتقا داده نشده؛ مقاله AME و total AA دارد، نه ME-WPSA و SID، و variant/premix evidence کامل نیست.
- نتیجه CI روی آخرین SHA باید جداگانه بررسی شود. این سناریو Stage 8 را PASS نمی‌کند؛ `production_eligible=false` و Stage 9 متوقف باقی می‌ماند.


---

## نتایج نهایی آزمون سناریوی Ross 308 و CI — HEAD مورخ ۲۰۲۶-۱۲-۱۷
- آخرین SHA آزموده‌شده: `2cf384bf9304698ecd0c7cf0da76e0b4d606224f`.
- Root Push `50034874168`: SUCCESS؛ Backend `941 passed`؛ Vitest `63 passed` در ۸ فایل؛ Playwright `2 passed`؛ API image و smoke test موفق.
- Root PR `50034883542`: SUCCESS؛ همان شمارش.
- Vendor v1.6.3 `50034874189`: SUCCESS؛ `941 passed`؛ Iran Ingredient Bank `5 passed`؛ manifest `275 root / 199 core`؛ production API image موفق.
- DB Push `50034874048` و DB PR `50034884289`: هر دو SUCCESS؛ clean Supabase local replay و pgTAP `108/108` در ۴ فایل.
- تست هزینه و mixing سناریوی Ross 308 در فایل مستقل `backend/tests/test_stage8_ross308_market_cost.py` قرار دارد؛ fixture قیمت در `backend/tests/fixtures/ross308_iran_zinc_2024_price_scenario_1405-09-24.csv` است و هر دو مسیر push/PR workflow دیتابیس آن را پایش می‌کنند.
- CI موفق، release عملیاتی را مجاز نمی‌کند. Live DB هنوز فاقد variant registry و reservation batch schema است و داده‌های tenant/site/lot/reservation همگی صفرند؛ backup/restore proof و live migration parity همچنان بازند.
- Stage 8: **IN PROGRESS — NOT PASS**؛ `production_eligible=false`؛ Stage 9 ممنوع.


---

## ادامه اجرایی در ۲۰۲۶-۱۲-۱۷ — وضعیت تازه

### انجام‌شده در این نشست
- پنج migration مرحله ۸ روی Supabase زنده اعمال شد.
- تاریخچه live اکنون تا 20261217113217_stage8_batch_consume_variant_gate پیش رفته است.
- فایل‌های migration در GitHub به همان versionهای live تغییر نام داده شدند تا local/remote migration history هم‌تراز بماند.
- جدول‌های ingredient_variants، ingredient_variant_events، inventory_reservation_batches و inventory_reservation_batch_events در live ایجاد شدند.
- ستون‌های ingredient_lots.variant_id و ingredient_lots.variant_binding_provenance و inventory_reservations.batch_id ایجاد شدند.
- RLS/FORCE RLS و ACL هفت RPC بررسی شد؛ مجوز RPCهای حساس فقط postgres/service_role است.
- یک سناریوی کامل تراکنشی روی live اجرا شد: independent review، COA، lot verification، binding، FEFO دو محموله، insufficient-stock rejection، idempotent retry، atomic consumption و cross-tenant rejection.
- fixture با ROLLBACK پایان یافت. شمار tenants/memberships/lots/sites/movements/reservations/variants/batches/events همگی صفر باقی ماند.
- داده علمی موجود حفظ شد: added_supplement_specs=489 و requirement_values=1440.
- Security و Health Advisor پس از migration بدون finding هستند.

### CI پس از هم‌ترازی
HEAD مهاجرت‌ها: 26c081ea84ef90da99ec60b0aff4f0a6502c2537
- DB run 50043302288
- Root run 50043301919
- Vendor run 50043302082
این اجراها هنگام ثبت این handoff هنوز در حال اجرا/pending بودند؛ قبل از اعلام PASS باید نتیجه نهایی‌شان خوانده شود.

### ادامه بعدی — اولویت اصلاحات
1. تکمیل و تست server-side stock snapshot با variant/site/lot balances و active reservations؛ تا زمان وجود procurement settings معتبر، خرید پیشنهادی باید مسدود بماند.
2. طراحی و پیاده‌سازی تنظیمات تأمین معتبر (lead time، safety stock، MOQ، pack size، supplier cap، price approval/provenance) با migration و RLS مستقل.
3. اتصال core stock projection و procurement به snapshotهای immutable سمت سرور؛ بدون اعتماد به stock/price ارسالی client.
4. طراحی operational Multi-Blend و Robust با requirement/profile/ingredient/price/lot evidence سمت سرور؛ synthetic scenario endpointها همچنان فقط development.
5. تکمیل mixing batch lifecycle شامل formula revision، expected sheet، actual weights، variance gate و atomic consumption/reconciliation.
6. آزمون race با دو session مستقل و دو tenant، سپس E2E رابط فارسی RTL.
7. backup/export و restore drill مستقل، بازبینی علمی و عملیاتی، و اجرای نهایی Root/Vendor/DB CI.

**Stage 8 همچنان IN PROGRESS — NOT PASS؛ production_eligible=false؛ Stage 9 ممنوع.**


### Migration-history reconciliation — COMPLETE
A fresh comparison found six older remote-only migration versions. Their exact original SQL was recovered from the live Supabase migration ledger's statements column and restored under exact version/name filenames in GitHub; no guessed SQL was used. The six restored files are:
- 20261215212703_register_adineh_engine_versions_0_10_3_v163_preview.sql
- 20261215212707_sync_ingredient_catalog_with_v163_bank.sql
- 20261215212710_enrich_evonik_2025_soybean_46_statistics.sql
- 20261215212714_cobb800_and_aviagen_2025_source_corrections.sql
- 20261215212718_harden_engine_candidate_tenant_lot_guards.sql
- 20261215223727_stage7_manual_workbench_engine_test_passed.sql

Manifest comparison now proves local=93, remote=93, missing remote=0, unapplied local=0, name mismatches=0. The restored SQL had no DROP TABLE/COLUMN/SCHEMA, TRUNCATE or DELETE FROM statements.

Latest code/migration head at recovery: 1c25c5860907387ee715b2a2007c1dc25a82097f. Clean local DB replay and Root/Vendor CI are pending on this updated migration tree.


### Atomic stock snapshot — implemented and live-tested
Migrations now include 20261217114510_stage8_atomic_stock_snapshot and 20261217114708_stage8_atomic_stock_snapshot_record_hash. The live RPC public.adineh_get_inventory_stock_snapshot is STABLE, SECURITY DEFINER, pinned to pg_catalog, and executable only by postgres/service_role. It verifies active tenant membership and site, site-local date, active approved variant selection, verified COA-approved lots, received/expiry dates, movement ledger, active reservations and FEFO order within one MVCC snapshot. It rejects ambiguous variants, inconsistent balances and invalid lot evidence.

Backend adapter now calls the atomic RPC and verifies response tenant/actor/site, snapshot hash/version, variant UUID, lot dates/order and stock-to-lot mass balance. Stock coverage/day-of-cover is returned by API, but purchase suggestions and production release remain blocked until reviewed procurement settings and supplier price evidence exist.

Live transaction fixture passed: 8 kg receipt less 2 kg active reservation returned 6 kg; variant identity and per-record/top-level hash/version reconciled. The transaction was rolled back. Post-rollback operational counts remain zero; 489 supplement specs and 1,440 requirement values remain intact. Security and Health Advisor are clean.

Migration manifest now local=95, remote=95, zero missing/unapplied/name mismatch.

Latest recorded CI at head e51ea566ad480f91503beeaeabd0c1f0a7171422:
- DB 50045570700 in progress
- Root 50045570659 in progress
- Vendor 50045570685 pending

### Remaining blockers
- Approved supplier procurement settings/price quote lifecycle and operational purchasing.
- Operational server-sourced Multi-Blend/Robust APIs and connected UI.
- Actual weigh capture, mixing variance approval and atomic production reconciliation.
- Independent PostgreSQL-session race tests.
- Real tenant/site/lot E2E and Persian RTL workflow tests.
- Independently proven backup/restore drill.
- Final CI and independent scientific/operational review.

Stage 8 remains IN PROGRESS — NOT PASS; production_eligible=false; Stage 9 blocked.


### UI stock-coverage panel added
InventoryWorkspace now receives the latest Candidate inclusion map from App.tsx and exposes a guarded coverage form: active site selection, daily feed production, horizon, explicit variant choice when multiple approved variants exist, and per-ingredient stock/daily-use/days-cover/stockout-day output. Offline Candidate is visibly labeled. No procurement recommendation or production release is enabled. Vitest coverage was added for the panel's presence and guard copy.


### New CI gates added (not yet passed)
- `backend/scripts/stage8_inventory_race_test.sh` runs independent PostgreSQL sessions that race two 7 kg FEFO reservations against 10 kg stock, then race two batch-consume calls. It requires exactly one successful contender per race and reconciled ledger totals.
- `backend/scripts/stage8_local_backup_restore_test.sh` dumps the local CI database, restores into a separate database using the same Postgres container binaries, then compares reference-data/inventory/migration counts and atomic RPC presence.
Both are now syntax-checked and executed by `.github/workflows/stage8-inventory-db.yml`. Await the final CI logs before treating either gate as passed. The local round-trip is not a substitute for a live-project backup/restore drill.


---

## دستورالعمل محصول ساخت جیره و خروجی مشتری — ۲۰۲۶-۱۲-۲۶

**مرجع الزامی برای همه گفت‌وگوهای بعدی:** [BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md](../../frontend/docs/BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md)

پیش از هر تغییر در بخش ساخت، UI، API، موتور، مدل داده، draft یا گزارش مشتری، سند بالا را کامل بخوان و با HEAD و پیاده‌سازی واقعی تطبیق بده. این الزام شامل گفت‌وگوهای بعدی و ادامه همین مرحله است؛ از روی خلاصه چت یا حافظه به‌تنهایی تغییر نده.

خلاصه الزام‌ها:
- ساخت جیره از مشخصات گله آغاز می‌شود؛ سویه، سن، وزن و قیمت هدف اختیاری هر تن. کاربر در مسیر عادی مواد اولیه/درصد/محموله انتخاب نمی‌کند؛ موتور از بانک معتبر انتخاب می‌کند.
- چند گزینه واقعی و معتبر تولید شود؛ امکان مقایسه، انتخاب، ویرایش دستی، نسخه‌بندی، بازگشت و refresh سریع قیمت/مواد مغذی/قیود پس از هر تغییر لازم است.
- قیمت هدف نباید باعث تضعیف پنهان نیازهای تغذیه‌ای یا محدودیت‌های فنی شود.
- خروجی نهایی گزینه منتخب باید گزارش مستقل، شیک و مدرن فارسی RTL و جدول‌محور برای مشتری باشد: جدول ترکیب مواد (درصد و kg/ton)، جدول ارزش غذایی و انطباق، هزینه هر تن، قیمت هدف/اختلاف، مشخصات گله، نسخه و provenance؛ همراه پیش‌نمایش و چاپ/PDF.
- تحلیل جیره و ساخت جیره کاملاً مستقل بمانند؛ هیچ draft یا نتیجه‌ای بین آن‌ها نشت نکند.
- پیش از ساخت موتور جدید، موتورهای موجود و endpointهای واقعی بررسی شوند. Multi-Blend/Robust scenarioهای synthetic را operational فرض نکن؛ handoff و سند محصول، وضعیت و گیت‌های عملیاتی را شرح می‌دهند.
- قابلیت‌های تعریف‌شده را پیاده‌سازی‌شده اعلام نکن. تغییرات اجرایی باید در همین شاخه متصل به اپ باشند، CI همان SHA بررسی شود و deployment/نمایش واقعی راستی‌آزمایی شود.

Commit ثبت سند نیازمندی: `30ec510813edb009f4ebc9908f9f5e4198a48386`.


---

## ممیزی معماری ساخت جیره — ۲۰۲۶-۱۲-۲۶

**سند ممیزی الزامی:** [BUILD_MODE_ARCHITECTURE_AUDIT_2026-12-26_FA.md](BUILD_MODE_ARCHITECTURE_AUDIT_2026-12-26_FA.md)

پیش از هر تغییر در workflow ساخت جیره، این سند را همراه با [BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md](../../frontend/docs/BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md) بخوان و وضعیت زنده را دوباره بررسی کن.

یافته‌های قطعی:
- UI ساخت هنوز به `candidateIngredientRows` برای research preview و `selectedCandidateLots` برای operational candidate متکی است؛ انتخاب دستی مواد/lot با قرارداد محصول مغایر است.
- `MultiScenarioFormulationRequest` هنوز `FormulationRequest` را به ارث می‌برد و ورودی ingredients می‌خواهد؛ endpoint خودکار فقط با مشخصات گله وجود ندارد.
- `target_price_per_kg` در Multi-Scenario فعلی سقف هزینه است، نه هدف نزدیک‌شونده. برای قیمت هدف باید objective مستقل و سازگار با نسخه‌های قبلی اضافه شود.
- `OPERATIONAL_STRAIN_PROFILE_IDS` فعلاً فقط COBB500 و HUBBARD_EFFICIENCY_PLUS است؛ برای سویه دیگر alias یا fallback اضافه نکن.
- Multi-Blend/Robust scenarioهای development/synthetic هستند و operational نیستند.
- مدل `Ingredient` هنوز variant_id ندارد؛ Stage 8 variant-bound lot identity را لازم می‌داند.
- ممیزی read-only پروژه live `rizjpwmyvxvtbyzcnnvr` در تاریخ فوق: ۲ lot (هر دو unverified و COA not_submitted)، صفر approved assay، دو quote قیمت IRR، صفر approved ingredient variant، صفر approved ingredient-use policy، ۲۷ approved requirement profiles و ۳۲۹۵ requirement values. هیچ DDL/write/migration اجرا نشد.
- نتیجه: در وضعیت فعلی هیچ ورودی lot واجد شرایط برای ساخت عملیاتی وجود ندارد. این block را دور نزن و از داده فرضی/synthetic/reference-only جیره قابل ارائه نساز.

CI روی HEAD ممیزی پیشین `4ce3e2d341f6946403222294a555dc73876cc0cd`: Root PR run `51858669570` SUCCESS، Vendor `51858662817` SUCCESS، DB `51858669563` SUCCESS؛ Root push `51858662810` در آخرین poll هنوز frontend job در حال اجرا بود. این شواهد به commitهای بعدی منتقل نمی‌شوند.

در این ممیزی فقط مستندات به‌روزرسانی شد؛ هیچ کد اجرایی ساخت جیره، migration یا داده زنده تغییر نکرد.


## آزمون پذیرش ساخت خودکار و تطبیق کاتالوگ — ۲۰۲۶-۱۲-۲۶

HEAD پیش از ثبت این یادداشت: `dcf3290831c3e6185c622eb7d3209b3cdb0e90a5`.
- آزمون workflow «فقط سویه/سن/وزن، قیمت و مواد اختیاری» انجام شد: FAIL / NOT IMPLEMENTED.
- هیچ `AutoFormulationRequest` یا route خودکار مبتنی بر مشخصات گله وجود ندارد.
- `MultiScenarioFormulationRequest` از `FormulationRequest` ارث می‌برد؛ ingredients و requirements اجباری‌اند. route چندسناریو مواد client را به adapter می‌دهد.
- `fetch_approved_lot_inputs` ورودی خالی را رد می‌کند و lotهای supplied می‌خواهد.
- UI هنوز Research Preview و Candidate عملیاتی نیازمند lot/محموله را نشان می‌دهد.
- هدف قیمت هنوز در موتور Multi-Scenario سقف سخت است، نه objective نزدیک‌شدن به هدف.
- سویه‌های عملیاتی فعلی فقط COBB500 و HUBBARD_EFFICIENCY_PLUS هستند.
- recheck زنده فقط‌خواندنی: ۲ lot، صفر assay تأییدشده، صفر variant تأییدشده، صفر policy مصرف تأییدشده، ۲۷ requirement profile تأییدشده، ۳۲۹۵ requirement value و ۲ quote قیمت.
- CI روی HEAD قبلی: Root run `51859813654` SUCCESS؛ Vendor run `51859813771` SUCCESS. لاگ Vendor: ۱۱۳۰ تست core engine، ۴۸۶ تست v1.6.3 و ۵ تست بانک مواد اولیه همگی PASS.
- suite کاتالوگ، round-trip ۱٬۶۴۳ ردیف BreederSpecResolver و golden testهای Ross/Arbor Acres/Cobb 500 را اجرا می‌کند. این صحت داده مرجع را تأیید می‌کند، نه مقایسه یک جیره خودکار واقعی.
- نمونه goldenهای Cobb 500 Medium/Large: Starter: AMEn 2900، digestible Lys 1.26%، Met 0.48%، Met+Cys 0.94%، Thr 0.86%، Arg 1.36%، Ca 0.96%، Available P منبع‌نامشخص 0.58%. Grower 1: AMEn 2950، Lys 1.16%، Met 0.47%، Met+Cys 0.88%، Thr 0.78%، Arg 1.25%، Ca 0.80%، Available P منبع‌نامشخص 0.40%.
- این مقادیر استاندارد مرجع هستند، نه خروجی جیره؛ تا زمان ساخت جیره واقعی، گزارش انطباق خروجی با کاتالوگ ممکن نیست.

**گام بعدی اجباری:** طراحی و پیاده‌سازی قرارداد AutoFormulation مستقل، resolver سویه/فاز از ورودی حداقلی گله، انتخاب server-side از مواد و lotهای variant-bound و تأییدشده، سپس تولید چند گزینه با solver موجود و validator مستقل. هیچ گیت علمی/داده‌ای حذف نشود. پس از تأیید داده زنده، آزمون end-to-end باید بدون ارسال ingredients/requirements/price انجام شود و همه nutrientها با همان سویه/جنس/سن/وزن و همان سیستم انرژی/هضم‌پذیری کاتالوگ مقایسه شوند. PR #4 Draft و unmerged باقی بماند.

این commit صرفاً handoff و گزارش آزمون را ثبت می‌کند؛ کد اجرایی یا داده زنده تغییر نکرده است.


## پیشرفت پیاده‌سازی قرارداد ورودی حداقلی — ۲۰۲۶-۱۲-۲۶

روی شاخه `integration/v1.6.3-engine`:
- در `backend/src/adineh/schemas.py` مدل `AutoFormulationRequest` اضافه شد.
- ورودی اجباری: `strain_profile_id`، `age_day`، `live_weight_g`.
- پیش‌فرض جنس `as_hatched` است و تعداد قطعه اختیاری است.
- `target_price_per_kg` اختیاری است.
- `preferred_ingredient_ids` و `ingredient_price_hints_per_kg` اختیاری‌اند؛ preferenceها نباید به allow-list تبدیل شوند.
- تست‌های `backend/tests/test_auto_formulation_request.py` افزوده شدند تا درخواست حداقلی بدون ingredients/requirements/price، ورودی‌های اختیاری و رد قیمت‌های نامعتبر را بررسی کنند.
- Commit کد/تست: `20b556e2188bb64189303d6c53282e4184ba3210` (در این نقطه HEAD شاخه).

**وضعیت اتصال:** این مرحله فقط قرارداد و تست مدل است. هنوز endpoint خودکار، resolver سمت سرور برای requirements، pool انتخاب lot/variant، objective غیرقیمتی برای حالت بدون قیمت، تولید گزینه‌های قابل مقایسه، قیمت هدف به‌عنوان objective، یا UI این مسیر اضافه نشده‌اند. تا تکمیل این موارد نباید ادعای ساخت جیره خودکار شود.

**CI این commit:** Root CI run `51861468718` هنگام ثبت handoff هنوز در حال اجرا بود؛ Vendor run `51861468812` pending گزارش شد. تا دریافت conclusion نهایی، PASS/FAIL اعلام نشود.

### ادامه اجباری
1. نتیجه CI همین SHA را poll کن و تست `test_auto_formulation_request.py` را در لاگ pytest پیدا و تأیید کن.
2. AutoFormulation API را با ورودی حداقلی به requirement resolver سمت سرور متصل کن؛ profile/source/version/sex/age/weight band و پوشش کامل باید از داده ثبت‌شده استخراج شوند، نه از client.
3. انتخاب مواد باید tenant-scoped و server-side از lotهای verified، COA-approved، variant-bound به variant تأییدشده، assay کامل و policy مصرف منطبق با سویه/سن باشد. هیچ fallback به ingredient_id به‌عنوان variant_id مجاز نیست.
4. چون قیمت اختیاری است، موتور باید مسیر non-price objective مستقل و علمی/فنی تعریف‌شده داشته باشد؛ مقدار صفر یا قیمت مصنوعی را به LP تحمیل نکن. قیمت‌های user hint نیز تا زمان اعتبارسنجی، نباید جایگزین quote فعال شوند.
5. برای target price، objective نزدیک‌شدن به هدف مستقل از cap فعلی `target_price_per_kg` طراحی شود؛ backward compatibility حفظ شود.
6. بعد از ساخت هر گزینه، validator مستقل، mass balance، inclusion bounds، nutrient compatibility و source provenance اجرا شود.
7. تست E2E با درخواست فقط سویه/سن/وزن اجرا شود؛ ابتدا fixtureهای دارای provenance واقعی و معتبر، سپس داده زنده. وقتی pool زنده خالی است، API باید دلیل دقیق را برگرداند و fail-closed بماند.
8. تطبیق کاتالوگ فقط برای همان سویه/جنس/سن/وزن و همان energy/digestibility system انجام شود؛ برای تمام nutrientهای required، جدول requirement/supply/delta/pass ارائه شود.
9. UI خلوت فارسی RTL برای ورودی حداقلی، گزینه‌ها، مقایسه، انتخاب، ویرایش و گزارش مشتری ساخته شود.
10. PR #4 همچنان Draft و unmerged باقی بماند؛ deploy و UI smoke test فقط پس از تکمیل endpoint و CI انجام شود.


## Solver price-optional update (2026-12-26)

- Commits: `d81109a8314494a9b0b43b727cf81a178d0781bd` (solver overlay), `3816c1aa31672940e8de27a2e6eea95de4dc8f08` (regression tests), `d7839f82da1e683b062877cae01d3c5f027297da` (patch notes), `9a031bae57586ededfb39e17672b5635598fe626` (product rule), `88588fe21d3e2b131f7d9f385e338dcd2677490a` (architecture note).
- The LP core now has an explicit `price_available` flag. Entirely unpriced pools require an explicit non-economic objective; mixed priced/unpriced pools and cost caps without prices are rejected; output cost/currency are null, not zero.
- Added regression coverage for feasible unpriced optimization, missing objective/cost-cap rejection and mixed-pool rejection.
- This is a solver foundation only. Active API schema, route, adapter and UI are not yet wired to auto-build from flock details. The live tenant still has zero approved assays, variants and ingredient-use policies; no operational formula can be generated yet.
- CI must finish on the current HEAD before this change is accepted. Next: connect price-optional schema/adapter, implement server-side requirement and variant-bound ingredient pool, define an auditable nutrition-first objective, then run real API/catalogue parity tests. PR #4 remains Draft and unmerged.


## نتیجه نهایی آزمون solver بدون قیمت — ۲۰۲۶-۱۲-۲۶

- Overlay و testها در مسیرهای version-controlled ثبت شدند و Vendor workflow run `51862886210` با SUCCESS پایان یافت.
- CI در محیط Python 3.11: core engine برابر ۱۱۴۲ PASS؛ suite اختصاصی v1.6.3 برابر ۴۸۹ PASS؛ بانک مواد اولیه ایران ۵ PASS.
- Backend root tests و OpenAPI generation در اجرای root CI موفق بودند؛ Frontend/PWA و offline browser نیز موفق شدند.
- Production API image در Vendor workflow پس از انتقال base image رسمی Python از Public ECR به Docker Hub ساخته شد؛ Public ECR قبلاً به‌علت HTTP 429/Data limit exceeded مانع build شده بود.
- Vendor workflow روی commit `a399c3bb09ff8faa8e63cd877b32b3c647e84b27` خروجی isolated package را در commit `fb0a7143a46b990e0c0d73be7b25ceed95978559` ثبت کرد. Runtime `backend/src/adineh_v163/formulation.py` شامل `price_available` و ratio scaling است.
- این موفقیت‌ها آزمون هسته و ساخت تصویر را ثابت می‌کنند؛ هنوز API auto-build و انتخاب server-side مواد از وضعیت گله پیاده نشده است. هیچ جیره واقعی فارم ساخته نشده و هیچ خروجی کاتالوگ-به-جیره برای مشتری قابل ارائه نیست.
- recheck زنده فقط‌خواندنی: ۲ lot؛ صفر assay تأییدشده؛ صفر variant تأییدشده؛ صفر policy مصرف تأییدشده؛ ۲۷ requirement profile تأییدشده؛ ۳۲۹۵ requirement value؛ ۲ قیمت. بنابراین ساخت عملیاتی با داده فعلی همچنان مسدود است.
- PR #4 همچنان Open/Draft/unmerged است. پیش از هر ادغام یا انتشار، root CI را روی HEAD نهایی بعد از vendor commit نیز تکمیل کن.


## اصلاح یافته schema و اتصال adapter — ۲۰۲۶-۱۲-۲۶

- `AutoFormulationRequest` از قبل در `backend/src/adineh/schemas.py` وجود دارد و تست‌های آن در `backend/tests/test_auto_formulation_request.py` هستند. بنابراین schema را دوباره نساز؛ آن را به route اجرایی متصل کن.
- شکاف فعلی: route auto-build، resolver نیازمندی server-side، pool مواد variant-bound و تأییدشده، و orchestration چند گزینه‌ای هنوز پیاده نشده‌اند.
- `backend/src/adineh/engine_v163_adapter.py` اکنون `price_available=has_price` را به Ingredient داخلی موتور می‌دهد. تست جدید adapter در `backend/tests/test_engine_v163_adapter.py` رفتار lot دارای assay و بدون قیمت را بررسی می‌کند.
- این adapter change به‌تنهایی endpoint auto-build یا جیره واقعی تولید نمی‌کند. داده زنده همچنان صفر approved assay/variant/use-policy دارد.


## تأیید نهایی adapter و CI روی HEAD — ۲۰۲۶-۱۲-۲۶

- تغییر adapter: `backend/src/adineh/engine_v163_adapter.py` فیلد `price_available=has_price` را به Ingredient داخلی می‌فرستد.
- تست جدید `test_adapter_marks_verified_unpriced_lot_matrix_without_inventing_currency` با lot assay معتبر و بدون price، حالت `price_available=False`، مقدار داخلی ۰ به‌عنوان sentinel و currency برابر null را بررسی می‌کند؛ sentinel قیمت واقعی نیست.
- Root workflow run `51863329201` روی HEAD `c204463849922e25a84cba621614df4c1fa72861`: SUCCESS؛ Backend ۱۱۴۲ PASS، OpenAPI، Compose، production API image و smoke test موفق؛ Frontend/PWA و offline browser نیز موفق.
- Vendor workflow run `51863329206`: SUCCESS؛ Core ۱۱۴۲ PASS، v1.6.3 suite برابر ۴۸۹ PASS، بانک مواد اولیه ۵ PASS، compile/manifest validation و Docker image موفق.
- PR #4 باز و Draft باقی مانده است. هیچ deploy به Railway انجام نشده؛ آخرین deploymentهای Railway همچنان از commitهای قدیمی‌تر هستند.


## بازبینی مجدد پس از CI و تطبیق کد/داده زنده — ۲۰۲۶-۱۲-۲۶

- Commit مرجع این بازبینی: `f781d90f9768647b77afe88738f5d0591ada9db0`.
- Root workflow run `51863637396` و Vendor workflow run `51863637392` هر دو برای این commit با وضعیت SUCCESS پایان یافته‌اند.
- تصحیح مسیرهای واقعی مخزن: کد backend در `backend/src/adineh/` قرار دارد، نه `backend/src/adine/`. فایل‌های اصلی بررسی‌شده: `main.py`, `schemas.py`, `database.py`, `engine_guard.py`, `engine_v163_adapter.py`.
- `AutoFormulationRequest` در `backend/src/adineh/schemas.py` (حدود خط ۷۹۲) تعریف شده، اما در `main.py` import یا استفاده نشده و route `/v1/rations/formulate/auto` وجود ندارد. route چندسناریویی موجود همچنان `MultiScenarioFormulationRequest` را می‌گیرد که از `FormulationRequest` ارث می‌برد و ingredients/requirements را از client می‌خواهد.
- `fetch_approved_lot_inputs` در `database.py` فقط lotهای ارسالی client را می‌پذیرد؛ ورودی خالی را رد می‌کند، قیمت فعال را اجباری می‌داند و اتصال variant را در ماتریس خروجی بررسی نمی‌کند. بنابراین هنوز server-side auto-pool با variant/lot/assay/policy و قیمت اختیاری نداریم. نباید صرفاً این تابع را به endpoint وصل کرد و آن را auto-build نامید.
- داده زنده Supabase در بازبینی فقط‌خواندنی: ۲ lot، صفر assay تأییدشده و فعال، صفر variant تأییدشده، صفر policy مصرف تأییدشده، ۲۷ requirement profile تأییدشده، ۳۲۹۵ requirement value و ۲ قیمت. هیچ write یا migration اجرا نشد.
- Railway production: آخرین Frontend deployment موفق روی commit قدیمی‌تر `e74b82be45bf273b3548827087b1197b599f1345` است؛ آخرین API deployment موفق روی commit قدیمی‌تر `62e2d9bc91f081af7f404eba51253ae27d26f338` است. هیچ‌یک `f781d90...` را اجرا نمی‌کنند؛ deploy جدید انجام نشد.
- نتیجه: CI سبز است اما قابلیت «ساخت خودکار از مشخصات گله» هنوز NOT IMPLEMENTED و ساخت عملیاتی با داده زنده BLOCKED است. گام بعدی باید طراحی/پیاده‌سازی pool مستقل سمت سرور با هویت variant دقیق و resolver نیازمندی server-side باشد؛ قیمت باید optional بماند و در نبود قیمت از objective غیر اقتصادی مستند و نسخه‌دار استفاده شود، نه از sentinel صفر به‌عنوان قیمت.
- PR #4 باید Open/Draft/unmerged باقی بماند. هیچ تغییری روی دامنه `app.adinepoultryhealth.ir` انجام نشود.


## اتصال هویت همه سویه‌های دارای پروفایل مصوب — بازبینی ۲۰۲۶-۱۲-۲۶

- درخواست کاربر: گیت هویت سویه نباید فقط Cobb500 و Hubbard Efficiency Plus را بشناسد؛ تمام سویه‌هایی که پروفایل دقیق و نسخه‌دارشان از قبل در رجیستری موجود است باید به resolver متصل شوند.
- بررسی read-only رجیستری requirement در Supabase نشان داد ۱۱ شناسه دقیق جوجه گوشتی دارای profile/source version مصوب هستند: `ARBOR_ACRES_BROILER_2022`, `ARBOR_ACRES_PLUS`, `ARBOR_ACRES_PLUS_S`, `COBB_700`, `COBB_800`, `COBB500`, `HUBBARD_EFFICIENCY_PLUS`, `ROSS_308`, `ROSS_308_AP`, `ROSS_708`, `ROSS_BROILER_2022`.
- تغییر `backend/src/adineh/engine_guard.py`: این ۱۱ هویت دقیق اکنون از گیت allowlist هویت عبور می‌کنند تا resolver منبع دقیق همان سویه را بررسی کند. هیچ alias بین سویه‌ها اضافه نشده است.
- تست `backend/tests/test_engine_guard.py` به‌روزرسانی شد تا هر ۱۱ شناسه رجیسترشده را پوشش دهد و شناسه‌های فاقد منبع دقیق (از جمله `INDIAN_RIVER`, `ARIAN_BROILER`, `COBB_MVx500`, `HUBBARD_EDGE`, `HUBBARD_REDBRO`, `HUBBARD_MINI`) همچنان fail-closed بمانند. Arian proxy مسیر مجزای explicit acknowledgement است و به‌عنوان پروفایل بومی تأییدشده معرفی نمی‌شود.
- **محدودیت علمی مهم:** عبور از گیت هویت به معنی آماده‌بودن حل‌گر نیست. بازبینی رجیستری زنده نشان داد تمام پروفایل‌های breeder مصوب فعلی `coverage_status=partial` دارند. تعداد مواد مغذی یکتا در هر منبع: Arbor Acres 19، Cobb700 16، Cobb800 18، Cobb500 17، Hubbard Efficiency Plus 12، Ross 308 / 308 AP / 708 / Ross Broiler 19. نسخه‌های Ross فعلی `ROSS_NUTRITION_2022` هستند. این شمارش‌ها تعداد nutrient ID یکتا در پروفایل است، نه تضمین پوشش کامل همه نیازهای تولید.
- برای Ross، وجود ۱۹ شناسه در کل profile و نمایش ۱۶ ردیف متصل در سن انتخابی تناقض نیست: ردیف‌های requirement بر اساس سن/وزن/جنس/سیستم digestibility فیلتر می‌شوند؛ فقط ردیف‌های واقعاً منطبق متصل می‌شوند. مقادیر خارج از دامنه یا مواد مغذی فاقد ردیف باید unknown بمانند.
- بنابراین هیچ profileای صرفاً به‌خاطر داشتن ۱۶/۱۹ ردیف یا status=approved به `coverage_status=complete` ارتقا داده نشود. گیت `validate_formulation_coverage` حفظ شود تا وقتی coverage هر منبع با ماتریس الزامات ضروری و مستندات breeder کامل نشده باشد.
- Indian River و Hubbard Edge/Redbro/Mini و Cobb MVx500 در رجیستری requirement مصوب بررسی‌شده منبع دقیق نداشتند؛ صرف وجود نام در فهرست UI یا جدول سویه‌ها کافی نیست. برای هرکدام باید پروفایل نیازمندی مستقل، source version/hash، دامنه سن/جنس، سیستم انرژی و digestibility و پوشش کامل وارد و بازبینی شود.
- تغییرات کد در commitهای متوالی همین شاخه: `8143c2034aa36a14d417c06b0a47aa2ff960a838` و تست `e636c930444483180a76bc92d6b593a9ef0d8b14`. وضعیت CI باید روی آخرین commit دوباره بررسی شود.

- اصلاح تکمیلی: شناسه `ARIAN` نیز به گیت هویت resolver متصل شد، چون کد از قبل مسیر proxy صریح Ross 308 را پیاده کرده بود اما allowlist مانع رسیدن درخواست به کنترل acknowledgement می‌شد. تست جدید تضمین می‌کند بدون acknowledgement صریح، درخواست Arian رد شود. این کار Arian-specific nutrition profile ایجاد نمی‌کند و به معنی تأیید جیره بومی Arian نیست.
- آخرین commit تست/کد در این اصلاح: `23d70d8b648222e8566d287f6a83563e13141aae`. به‌علت نبود run متناظر برای pushهای ثبت‌شده با GitHub Contents API، CI این تغییر هنوز تأیید نشده و deploy انجام نشده است.

- Test fixture correction: تست Arian باید `proxy_declaration=None` را صریحاً در fixture قرار دهد؛ این اصلاح در commit `f66eddc2103a9199eb7b2179552e98d92742ee13` ثبت شد. هنوز CI متناظر در GitHub برای commitهای ساخته‌شده با Contents API ظاهر نشده است؛ نتیجه تست اجراشده اعلام نمی‌شود.


## تکمیل ممیزی منبع Indian River — ۲۰۲۶-۱۲-۲۶

اصلاح ثبت‌شده: Indian River در مخزن از قبل داده مرجع بومی و adapter مستقل دارد؛ مسئله «نبود کاتالوگ» نبود، بلکه اتصال آن به resolver/گیت‌های عملیاتی و وضعیت draft/reference-only بود.
- منبع عددی اصلی: Aviagen *Indian River Broiler Nutrition Specifications* (2022)، با سه جدول بر اساس وزن هدف و یک پروفایل جداگانه all-plant (2022).
- سند همراه: *Indian River Broiler Nutrition Supplement* (2025)، منبع توضیحی درباره AMEn، پروتئین متعادل، SID AA، مواد معدنی، افزودنی‌ها و feed program؛ سند عددی جایگزین 2022 نیست.
- Pocket Guide 2025: Starter روز 0–10؛ در صورت نرسیدن به وزن هدف، تمدید صریح Starter تا روز 14 مجاز؛ برنامه استاندارد Grower روز 11–24 است. بنابراین روز 11–14 در حالت عادی Grower است و فقط با override ثبت‌شده Starter می‌ماند. روز 15 پس از override تا 14 به بازبینی انتقال نیاز دارد؛ تمدید خودکار ممنوع.
- فایل‌های منبع: `backend/vendor/adineh_v163/package/core_engine/data/indian_river/{Nutrient_Data_Long.csv,Phase_Map.csv,Profile_Registry.csv,AA_Ratios.csv,Source_Register.csv,QA_Findings.csv}`.
- adapter: `backend/src/adineh_v163/indian_river.py`; آزمون: `backend/tests/v1_6_3/test_v163_indian_river.py`.
- آزمون‌های افزوده‌شده، تفاوت source role سال 2022/2025 و مرز Starter extension را قفل می‌کنند.

**محدودیت پابرجا:** Indian River هنوز مجوز ساخت/تولید عملیاتی ندارد. profile/source rows در رجیستری به‌صورت draft/reference-only هستند و coverage/solver/API integration کامل اثبات نشده است. به همین علت عمداً به `OPERATIONAL_STRAIN_PROFILE_IDS` اضافه نشد؛ اضافه‌کردن هویت بدون منبع approved و coverage کامل می‌تواند گیت تولید را باز کند. هیچ migration زنده، تغییر Supabase یا deploy در این اصلاح انجام نشد.
---

## 2026-12-26 — اتصال تحلیل مرجع Indian River به مسیر واقعی تحلیل

### تغییرات ثبت‌شده در شاخه
- ماژول `backend/src/adineh/indian_river_analysis.py` با استفاده از آداپتر بومی `adineh_v163.indian_river` اضافه شد؛ موتور/solver موازی ساخته نشده است.
- endpoint مستقل: `POST /v1/rations/analyze/indian-river-reference`
- صفحه تحلیل جیره برای `INDIAN_RIVER` مستقیماً به همین endpoint متصل شد و دیگر برای این مسیر به Requirement Preview عملیاتی یا allowlist تولید وابسته نیست.
- در UI انتخاب نوع منبع Standard Corn/Wheat/Soy یا All-Plant و کلاس وزن مرجع افزوده شد؛ وزن هدف دقیق ۲٫۰ کیلوگرم بدون انتخاب صریح کلاس پذیرفته نمی‌شود.
- نگاشت مواد مغذی فقط با تطبیق دقیق شناسه، واحد، مبنای as-fed و سیستم تحلیلی انجام می‌شود. برای فسفر، `available_classical` لازم است و سیستم عمومی `available` جایگزین آن نمی‌شود.
- مقدار ناموجود، نامشخص باقی می‌ماند؛ مقدار جزئی مواد دارای داده به‌عنوان supply کل گزارش نمی‌شود.
- `CRUDE_PROTEIN` در منبع Indian River به‌عنوان guidance و نه requirement نمایش داده می‌شود. `ADDED_AMOUNT` از غلظت کل مواد اولیه استنتاج نمی‌شود. تعارض‌های ثبت‌شده منبع به‌صورت `SOURCE_CONFLICT` حفظ می‌شوند.
- برای روز ۱۱ تا ۱۴، Starter فقط با override صریح قابل انتخاب است؛ در روز بعد از پایان override، هشدار بازبینی انتقال باقی می‌ماند.
- مبنای منبع As-hatched و SID است؛ تفکیک عددی نر/ماده از این جداول استنتاج نمی‌شود.
- مکمل ۲۰۲۵ فقط سند راهنمای تفسیری است؛ جدول عددی همچنان نسخه ۲۰۲۲ است.

### مرزهای ایمنی و وضعیت عملیاتی
- این endpoint فقط تحلیل/مقایسه مرجع یک فرمول ثابت است؛ فرمول را تغییر نمی‌دهد، بهینه‌سازی نمی‌کند، قیمت‌گذاری یا lot verification انجام نمی‌دهد و نتیجه را به‌عنوان engine run عملیاتی ذخیره نمی‌کند.
- خروجی صریحاً `preview_only=true`, `production_eligible=false`, `solver_eligible=false` و `compliance_status=REFERENCE_COMPARISON_ONLY` دارد.
- مسیر ساخت جیره و مجوز تولید Indian River همچنان fail-closed است؛ این اتصال، تأیید عملیاتی یا جایگزینی منبع سویه‌های دیگر نیست.
- اصلاح `engine_guard` باعث می‌شود نبود mapping دقیق هویت سویه با خطای `STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED` گزارش شود، نه اینکه به‌اشتباه به‌عنوان صرفاً provenance mismatch طبقه‌بندی شود.

### تست و CI
- تست‌های جدید: `backend/tests/test_indian_river_reference_analysis.py`؛ شامل API، موازنه جرمی، داده ناقص، سیستم فسفر کلاسیک، All-Plant، فاز Starter و انتقال روز بعد از override.
- برای commit `243bb9e77a4e80bddb4fdbd247a38ceec63939da`:
  - Vendor and validate Adineh v1.6.3: run `51867594268` — success.
  - Adineh CI (push): run `51867594261` — success؛ شامل backend tests، OpenAPI، ساخت image و smoke test، و frontend/PWA.
  - Adineh CI (pull request): run `51867599631` — success.
  - Stage 8 inventory database verification: run `51867599718` — success؛ فقط محیط local CI.
- PR #4 همچنان Draft و unmerged است. هیچ deploy به Railway، migration، write یا تغییر داده‌ای در Supabase زنده انجام نشده است.

---

## 2026-12-26 — پیاده‌سازی مسیر ساخت خودکار از مشخصات گله

### تغییرات کد
- درخواست جدید `POST /v1/rations/formulate/auto` از `AutoFormulationRequest` استفاده می‌کند؛ ورودی اصلی سویه، سن، وزن زنده و جنس است. وزن هدف/کلاس بازار، تعداد قطعه و قیمت هدف اختیاری‌اند و فقط وقتی دامنه منبع به آن‌ها نیاز داشته باشد، روی resolve اثر می‌گذارند.
- انتخاب مواد اولیه و محموله‌ها در سرور انجام می‌شود؛ کلاینت فهرست مواد را به موتور تحمیل نمی‌کند.
- بانک مواد فقط lotهای tenant-scoped با وضعیت verified، اتصال دقیق به یک variant فعال و approved، provenance اتصال، COA قابل قبول، گروه آنالیز هم‌محموله تأییدشده و منبع نسخه‌دار تأییدشده را می‌پذیرد.
- برای هر ماده فقط یک lot انتخاب می‌شود: ابتدا پوشش آنالیز بیشتر، سپس جدیدترین تاریخ نمونه‌گیری؛ variant_id و lot_id در متغیر حل‌گر حفظ می‌شوند.
- قیمت اختیاری است. اگر کل pool یک قیمت فعال، معتبر و هم‌ارز داشته باشد، حل‌گر از کمینه‌سازی هزینه استفاده می‌کند. در غیر این صورت تمام قیمت‌ها کنار گذاشته می‌شوند و هیچ مقدار صفر/ساختگی به‌عنوان قیمت وارد نمی‌شود؛ هدف غیر‌اقتصادی صریح `MIN_NORMALIZED_NUTRIENT_SUPPLY` اجرا می‌شود.
- هدف قیمت در صورت وجود قیمت کامل، به‌صورت کمینه‌سازی فاصله مطلق از قیمت هدف پیاده‌سازی شده است؛ target price سقف سخت نیست. اگر قیمت کامل موجود نباشد، هدف قیمت ارزیابی‌نشده اعلام می‌شود.
- مسیر ساخت فقط پس از resolve کامل و تأییدشده نیازمندی‌ها، ماتریس کامل همه مواد مغذی برای تمام مواد، سیاست مصرف تأییدشده و موازنه/اعتبارسنجی مستقل اجازه اجرای LP می‌دهد.
- رابط Build یک دکمه «ساخت جیره خودکار» بر اساس مشخصات گله دارد؛ انتخاب مواد و lot دستی در بخش اختیاری/پیشرفته باقی می‌ماند.
- خروجی فعلی candidate-only است و `production_eligible=false`؛ تأیید متخصص تغذیه، نسخه‌بندی و ذخیره نهایی draft هنوز به مسیر مستقل نیاز دارند.

### وضعیت زنده Supabase در 2026-12-26
- tenant مواد اولیه: 24 رکورد، همگی `nutrient_profile_missing`.
- محموله‌ها: 2 مورد، هر دو `unverified`.
- آنالیزها: 0؛ آنالیز تأییدشده: 0.
- variantها: 0؛ variant فعال و تأییدشده: 0.
- سیاست‌های مصرف تأییدشده: 0.
- قیمت‌ها: 2؛ قیمت به‌تنهایی جایگزین آنالیز هم‌محموله، variant و سیاست مصرف نیست.
- پروفایل نیازمندی: 27 مورد approved اما همگی partial؛ 1 blocked/partial، 2 draft/partial و 5 draft/unknown نیز وجود دارد.
- بنابراین endpoint ساخت خودکار در وضعیت زنده باید fail-closed برگرداند و هنوز هیچ جیره واقعی/کامل قابل تولید نیست. هیچ آنالیز آزمایشگاهی، تأیید علمی، variant، policy یا lot به‌صورت ساختگی ایجاد نشود.

### وضعیت آزمون و انتشار
- تست‌های جدید schema، مسیر API fail-closed، variant-bound unpriced adapter، solver بدون قیمت و هدف قیمت نرم افزوده شده‌اند.
- CI نهایی باید روی آخرین SHA همین شاخه بررسی شود؛ نتیجه اجراهای لغوشده یا در حال اجرا، موفقیت محسوب نمی‌شود.
- پس از CI موفق، می‌توان کد را روی Railway منتشر کرد تا دکمه و دلایل انسداد در رابط دیده شوند؛ این انتشار به معنی آماده بودن جیره تولیدی نیست.
- PR #4 باید Draft و unmerged بماند. هیچ migration یا write در Supabase زنده برای این تغییرات انجام نشده است.

### تکمیل persistence ساخت خودکار
- در مسیر موفق `/v1/rations/formulate/auto`، ورودی کامل، source manifest، خروجی، objective و نتیجه validator مستقل با `persist_engine_run` در `engine_runs` به‌صورت immutable ذخیره می‌شوند.
- شناسه موتور مورد استفاده: `ration_auto_v163`، نسخه معنایی `1.6.3+auto.1`؛ پیش از فعال شدن persistence باید همین هویت نرم‌افزاری پس از CI در `engine_versions` با وضعیت `test_passed` ثبت شود.
- ثبت engine version صرفاً تأیید تست نرم‌افزار است و تأیید منبع علمی، مواد اولیه یا مجوز تولید نیست.

---

## 2026-12-26 — ثبت engine version و انتشار رابط ساخت خودکار

### CI نهایی
- Code commit آزمون‌شده: `bb00b46fd738ad7afdfe4b581d06b3a7a8ae0af2`
- Vendor and validate: run `51870981718` — SUCCESS؛ موتور v1.6.3: 1149 passed، بانک مواد ایران: 489 passed، یکپارچگی مستقل: 5 passed.
- Adineh CI PR: run `51870985794` — SUCCESS؛ backend، API image/smoke، frontend/PWA/browser.
- Stage 8 local database: run `51870985820` — SUCCESS؛ migration/seed، pgTAP، race و backup/restore.
- گزارش قابل ممیزی: `backend/docs/CI_TEST_REPORT_AUTO_FORMULATION_2026-12-26_FA.md`.
- migration `20261226020000_register_ration_auto_v163_after_ci.sql` با موفقیت روی Supabase زنده اعمال شد. رجیستری `engine_versions` اکنون `ration_auto_v163 / 1.6.3+auto.1` را با `approval_status=test_passed`، code commit بالا و test report hash ثبت می‌کند. این فقط تأیید نرم‌افزار است، نه تأیید علمی یا مجوز تولید.

### انتشار Railway
- سرویس جدید `Adineh Ration Frontend` با شناسه `2cc63af0-b3c9-4a4c-9897-61aeac331e84` ساخته شد؛ source روی commit `b753ca19d2106b6f6d2dab49c88931ca91c36ed4` pin شده است.
- URL: `https://adineh-ration-frontend-production.up.railway.app`
- Deployment: `541cd05d-d52c-4c91-9bbf-41bdb26e782f` — SLEEPING (successful deployment; sleep enabled)؛ Caddy log: server running.
- API موجود `Adineh API` با deployment `a6b9aa2b-44cb-48ae-ad9c-89d7c8dd8f33` روی همان commit — SLEEPING (successful deployment; sleep enabled)؛ لاگ‌های API درخواست‌های Supabase را با HTTP 200 نشان دادند.
- CORS برای domain جدید تنظیم شد. Frontend جدید از Supabase project `rizjpwmyvxvtbyzcnnvr` استفاده می‌کند.
- سرویس قبلی `Adineh Frontend` و custom domain `app.adinepoultryhealth.ir` دست‌نخورده باقی ماندند؛ هیچ DNS یا custom-domain تغییری انجام نشد.
- Railway روی trial/free allowance است؛ currentBill و projectedBill هر دو صفر، balance credit برابر 5 USD. سرویس جدید sleep-enabled است؛ هیچ plan upgrade انجام نشد.

### مانع داده زنده — پس از انتشار دوباره راستی‌آزمایی شد
- tenant ingredients: 24، همگی `nutrient_profile_missing`.
- lots: 2، verified: 0.
- ingredient analyses: 0؛ variants: 0؛ approved use policies: 0.
- approved ingredient reference profiles: 0.
- requirement profiles approved: 27؛ complete approved: 0؛ همگی coverage partial.
- بنابراین دکمه ساخت خودکار در API زنده باید BLOCKED برگرداند و هیچ فرمولی تولید یا ذخیره نکند. Candidate موفق فقط پس از تکمیل requirement coverage، reference/lot matrix، variant و policy gates ساخته و immutable ذخیره می‌شود.
- در source scope بعضی breeder profiles صریحاً AA digestible (نه SID) و phosphorus source-specific (نه classical availability) دارند؛ این‌ها نباید با تبدیل یا alias به سیستم دیگری تبدیل شوند.
- NASEM Table 14-1/14-3 هنوز draft/blocked هستند؛ Table 14-3 نیز research diet ME و BW lookup محدود دارد. منبع ناقص یا حل‌نشده نباید برای دور زدن coverage استفاده شود.

### وضعیت PR
- PR #4 همچنان Draft و unmerged؛ حفظ شود.

### یادداشت تکمیلی ممیزی داده
- ممیزی جزئی بانک مرجع و مجوز منابع در `backend/docs/AUTO_FORMULATION_DATA_GAP_AUDIT_2026-12-26_FA.md` ثبت شد.
- شمارش زنده دقیق بانک مرجع: 133 پروفایل، 48 شناسه ماده، 483 observation؛ approved=0، partial=91، missing=40.
- 55 source documents و 62 source versions؛ فقط 7 نسخه منبع approved و 55 نسخه draft؛ 47 سند با license_status=unknown.
- آخرین HEAD مستندات شاخه پس از این یادداشت‌ها: `c9e42f109c8f5929e83c3973adbe3e72783aba0f`. کد منتشرشده همچنان commit `b753ca19d2106b6f6d2dab49c88931ca91c36ed4` است؛ این تغییرات فقط مستندات‌اند.
- مانع محصولی باقی‌مانده: auto builder هنوز fallback خودکار از tenant verified lots به global reference profiles ندارد؛ قبل از فعال‌سازی، باید ماتریس مرجع کامل و source-approved موجود باشد. با وضعیت فعلی، ساخت کامل باید BLOCKED بماند.

