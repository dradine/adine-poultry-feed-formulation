# بسته تحویل استقرار و ثبت‌نام — ۲۰۲۶-۱۲-۱۷

این سند نقطه شروع قطعی چت بعدی برای رساندن نسخه Preview به دست مالک و ادامه ممیزی است. وضعیت را از روی فایل‌ها و commitهای واقعی بررسی کنید؛ URL را حدس نزنید.

## 1) وضعیت واقعی URL

- **آدرس عمومی Frontend هنوز ایجاد نشده است.**
- **آدرس عمومی Backend هنوز ایجاد نشده است.**
- Supabase API URL پروژه: `https://rizjpwmyvxvtbyzcnnvr.supabase.co`؛ این آدرس اپلیکیشن وب نیست.
- Supabase project ref: `rizjpwmyvxvtbyzcnnvr`، region `eu-central-2`، status در آخرین بررسی `ACTIVE_HEALTHY`.
- هیچ deploy روی Render/Vercel/Cloudflare انجام نشده و هیچ hosting resource در این مرحله ساخته نشده است.

## 2) قابلیت ثبت‌نام و ورود در کد موجود است

کد UI احراز هویت از قبل پیاده‌سازی شده؛ مانع فعلی، نبود deployment و environment configuration است، نه نبود صفحه ورود.

- `frontend/src/AuthGate.tsx`: فرم فارسی ورود و ثبت‌نام، حداقل طول رمز ۸، صفحه ساخت/انتخاب Workspace.
- `frontend/src/lib/auth.tsx`: `signInWithPassword`، `signUp`، مدیریت session، عضویت Workspace و خروج.
- پس از ثبت‌نام با تأیید ایمیل فعال، پیام انتظار تأیید ایمیل نمایش داده می‌شود؛ بعد از تأیید، کاربر وارد می‌شود.
- پس از ورود، اگر عضویت فعال نداشته باشد، UI ساخت فضای کاری را نشان می‌دهد.
- ساخت Workspace از `POST /v1/workspaces` انجام می‌شود و به Backend فعال با `SUPABASE_SERVICE_ROLE_KEY` سمت سرور نیاز دارد.
- هیچ فرم یا مسیر ثبت‌نامی برای ساخت Tenant نباید از مرورگر مستقیماً به service-role دسترسی داشته باشد؛ کلید فقط در Backend می‌ماند.

## 3) تغییرات ثبت‌شده برای Preview

- `supabase/config.toml`: برای Supabase Local، `enable_signup=true` و Site URL/redirectهای `localhost:5173` تنظیم شدند. این فایل **تنظیمات Supabase Local** است و تنظیمات Auth پروژه Hosted را تغییر نداده است.
- `backend/Dockerfile`: API اکنون از متغیر `PORT` پلتفرم میزبانی استفاده می‌کند و healthcheck همان port را بررسی می‌کند.
- `render.yaml`: دو سرویس Preview رایگان در Frankfurt تعریف شده‌اند:
  1. `adineh-feed-api`: Docker/FastAPI، health path `/health`، free plan.
  2. `adineh-feed-formulation-web`: static Vite/PWA، build `npm ci && npm run build`، publish `dist`، free plan.
- در سرویس static، `VITE_API_BASE_URL` از متغیر `RENDER_EXTERNAL_URL` سرویس API خوانده می‌شود.
- `autoDeployTrigger: off` است؛ deployment تا زمان ورود secretها و اقدام دستی شروع نمی‌شود.
- CI اکنون YAML Blueprint و TOML تنظیمات محلی Auth را parse و اعتبارسنجی می‌کند.
- Vercel Hobby برای این کاربرد حرفه‌ای انتخاب نشد، چون شرایط رسمی آن استفاده شخصی/غیرتجاری را محدود می‌کند.

## 4) کارهای لازم برای ساخت URL

### 4.1 اتصال Render و GitHub

مالک باید حساب Render را به GitHub repo `dradine/adine-poultry-feed-formulation` متصل کند و Blueprint را از فایل ریشه `render.yaml` با branch `integration/v1.6.3-engine` بسازد.

در ساخت Blueprint، مقدارهای زیر خواسته می‌شوند؛ هیچ‌کدام را در Git commit نکنید:

**Backend**
- `SUPABASE_PUBLISHABLE_KEY`: کلید public/publishable پروژه Supabase.
- `SUPABASE_SERVICE_ROLE_KEY`: secret فقط سمت سرور، از Supabase Dashboard؛ هرگز در مرورگر، GitHub یا چت قرار نگیرد.
- `CORS_ORIGINS`: اگر Render در اولین sync این مقدار را قبل از تخصیص URL می‌خواهد، موقتاً `http://localhost:5173` وارد کنید؛ بلافاصله پس از ساخته شدن Static Site، این مقدار را در Environment سرویس Backend به origin دقیق آن مانند `https://<static-site>.onrender.com` تغییر دهید و Backend را redeploy کنید.

**Frontend**
- `VITE_SUPABASE_ANON_KEY`: می‌تواند همان کلید public/publishable با پیشوند `sb_publishable_` باشد؛ این کلید عمومی است و نباید service-role باشد.

`SUPABASE_URL` و `VITE_SUPABASE_URL` در Blueprint به URL همین پروژه تنظیم شده‌اند. `SUPABASE_JWT_SECRET` فقط اگر access tokenهای پروژه با HS256 امضا می‌شوند لازم است؛ در آن حالت از Dashboard مقدار را در secret env var سمت Backend تنظیم کنید. اگر signing key الگوریتم asymmetric مثل ES256/RS256 دارد، این متغیر لازم نیست.

پس از sync کردن Blueprint:
1. ابتدا Backend را deploy کنید و `https://<api-service>.onrender.com/health` را بررسی کنید.
2. Static Site را deploy کنید.
3. origin واقعی Static Site را در `CORS_ORIGINS` Backend ثبت و Backend را redeploy کنید.
4. در Static Site بررسی کنید `VITE_API_BASE_URL` به URL عمومی API اشاره کند؛ سپس اگر لازم بود redeploy کنید.
5. هرگز `SUPABASE_SERVICE_ROLE_KEY` را در envهای Frontend قرار ندهید.

### 4.2 تنظیم Hosted Supabase Auth پس از دریافت URL واقعی

در Supabase Dashboard پروژه `rizjpwmyvxvtbyzcnnvr`:

- Authentication → URL Configuration:
  - Site URL = origin دقیق Static Site.
  - Redirect URLs = همان origin دقیق؛ wildcard فقط برای previewهای کنترل‌شده و در صورت نیاز.
- Authentication → Providers → Email:
  - Email provider فعال باشد.
  - Signups مجاز باشد.
  - Email confirmation را برای حساب‌های واقعی روشن نگه دارید.
- بعد از deploy، signup واقعی با ایمیل مالک، دریافت/کلیک تأیید ایمیل و ورود مجدد تست شود.
- تنظیمات Hosted Auth در این مرحله هنوز از طریق ابزار بررسی یا تغییر داده نشده‌اند؛ `enable_signup=true` در فایل محلی جایگزین تنظیم Hosted نیست.
- اگر ایمیل تأیید ارسال نمی‌شود، تنظیمات SMTP/Email provider و محدودیت ارسال پروژه بررسی شود؛ تأیید ایمیل را صرفاً برای عبور از تست خاموش نکنید.

## 5) محدودیت Preview رایگان

Render Free web services بعد از ۱۵ دقیقه بدون ترافیک spin down می‌شوند و درخواست بعدی معمولاً حدود یک دقیقه زمان بیدارشدن دارد. خود Render استفاده از Free web services برای اپلیکیشن تولیدی را توصیه نمی‌کند. بنابراین این پیکربندی فقط برای **Preview و آزمون اولیه ثبت‌نام/ورود** است، نه تعهد دسترس‌پذیری تولیدی.

Static Site رایگان از CDN سرو می‌شود. برای بهره‌برداری تجاری پایدار، پس از QA باید گزینه میزبانی Backend با منابع، پشتیبان‌گیری، SLA و محدودیت هزینه روشن انتخاب شود. هیچ هزینه‌ای بدون تأیید صریح مالک پذیرفته نشود.

## 6) آزمون پذیرش بعد از deploy

- [ ] Frontend URL با HTTPS باز می‌شود و manifest/service worker/WASM با status مناسب بارگذاری می‌شوند.
- [ ] Backend `GET /health` پاسخ سالم می‌دهد.
- [ ] `/openapi.json` در دسترس است و endpointها درست ثبت شده‌اند.
- [ ] صفحه ورود/ثبت‌نام فارسی دیده می‌شود.
- [ ] ثبت‌نام با ایمیل واقعی انجام می‌شود و پیام تأیید قابل دریافت است.
- [ ] لینک تأیید به Frontend واقعی برمی‌گردد؛ redirect localhost یا origin نامعتبر رخ نمی‌دهد.
- [ ] ورود با رمز صحیح موفق و رمز اشتباه رد می‌شود.
- [ ] ایجاد Workspace از API موفق است؛ membership با نقش owner ثبت می‌شود.
- [ ] پس از refresh، session و Workspace بازیابی می‌شوند.
- [ ] `GET /v1/session/context` و sync snapshot با Tenant واقعی کار می‌کنند.
- [ ] دو حساب/دو Tenant و cross-tenant access denial تست می‌شوند.
- [ ] sign out، password reset، session expiry و offline restart بررسی می‌شوند.
- [ ] iOS Safari و Android واقعی تست می‌شوند.

**تا زمان عبور از این چک‌لیست، ثبت‌نام/ورود را فقط QA بدانید و `production_eligible=false` باقی بماند.**

## 7) آخرین وضعیت CI و نقطه ادامه

آخرین commit قبل از این سند: `8ff6d69b1b0f81c660e8adeda932bfb9c08f98a7`؛ CI جدید باید پس از commitهای deployment دوباره بررسی شود. PR #4 در آخرین snapshot قبلی open/Draft و unmerged بود. پیش از هر merge، وضعیت جدید PR و workflowها را دوباره بخوانید.

مراجع:
- `TASK_TRACKER.md`
- `docs/DEPLOYMENT_STATUS_2026-12-10.md` (بخش latest status را بخوانید؛ بخش اولیه تاریخی است)
- `backend/docs/STAGE8_FINAL_RECONCILIATION_AUDIT_2026-12-17_FA.md`
- `backend/docs/STAGE8_BACKUP_RESTORE_RUNBOOK_2026-12-17_FA.md`

## 8) اولویت چت بعدی

1. ابتدا آخرین branch HEAD، PR #4 و تمام CIهای push/PR را بخواند.
2. فایل حاضر را کامل بخواند و از گام 4.1 استقرار Preview را ادامه دهد.
3. هیچ URL فرضی نسازد؛ فقط URL واقعی Render پس از deploy را ثبت کند.
4. پس از اینکه مالک توانست حساب بسازد و وارد شود، آزمون tenant/auth را با دو حساب واقعی اجرا کند.
5. سپس طبق TASK_TRACKER گیت‌های علمی، مواد اولیه، قیمت/COA/Lot، procurement، manufacturing، دستگاه واقعی و release را ادامه دهد.


---

## Latest execution record — ۲۰۲۶-۱۲-۱۷، ۱۴:۲۵ UTC

### Code and CI
- Code HEAD verified: `bdd62384a0f4a83f714ee5f635bd18b9a8dc2f4b`.
- Root CI push `50074483906`: SUCCESS.
- Root CI PR `50074496315`: SUCCESS.
- Vendor push `50074670662`: SUCCESS.
- Stage 8 DB PR `50074496280`: SUCCESS.
- Backend: **946 passed**.
- Frontend/Vitest: **64 passed in 8 files**.
- Playwright: **2 passed** (HiGHS WASM worker and offline PWA reload).
- PWA precache: 8 assets verified; HiGHS WASM smoke passed.
- Production API Docker image build passed.
- Vendor isolated runtime workflow passed.
- Stage 8 DB workflow passed: clean local migrations, race test (exactly one 7 kg reservation and one consumption movement under concurrent contenders), and local backup/restore reconciliation.
- CI validated the Render YAML and Supabase Local TOML. The Supabase CLI accepted the local signup setting and redirects.
- GitHub Actions runners were pinned to Ubuntu 24.04 after the ubuntu-latest image hit an unrelated Microsoft apt repository HTTP 403. The pinned runner completed successfully.

### Signup UX improvement
- `signUp` now returns whether Supabase issued a session.
- If email confirmation is required, the UI shows an informational success/status message rather than displaying a successful registration request as a red error.
- The message is intentionally generic so the UI does not reveal whether an email address already has an account.
- This change was included in the passing Frontend CI above.

### Warnings retained for maintenance
- Node 20 deprecation notices from GitHub Actions dependencies.
- Legacy Node `punycode` and `url.parse()` deprecation notices.
- pip root-install warnings inside the Docker build.
- These did not fail the current tests; schedule dependency/action cleanup separately.

### Current PR
- PR #4 remains open, Draft, mergeable, and unmerged.
- Snapshot: 683 commits, 472 changed files. Do not merge as one large change without scope/review planning.
- No Render resources have been created, no deployment URL exists, and no secret values were added to Git.


## اجرای Render متصل — نتیجه واقعی ۲۰۲۶-۱۲-۱۷، ۱۴:۵۵ UTC

- [x] اتصال Render MCP فعال و workspace تأیید شد: My Workspace.
- [x] در فهرست سرویس‌ها، هیچ سرویس قبلی وجود نداشت؛ بنابراین نام یا URL موجودی بازنویسی نشد.
- [x] Blueprint با نام Adineh Broiler Feed Formulation ساخته شد: ID exs-dchvjmetlv9c7394m490، repo dradine/adine-poultry-feed-formulation، branch integration/v1.6.3-engine، path render.yaml، autoSync=true، existingResources=create_new.
- [x] Render فایل remote render.yaml را خواند. ساختار شامل دو سرویس Free در Frankfurt است: API با Docker و health path /health، و Static Site با Vite.
- [ ] **اولین Blueprint plan با خطای need_payment_info متوقف شد**؛ خطا برای هر دو سرویس گزارش شد. این خطا ناشی از کد یا YAML نیست؛ Render در این workspace پیش از ساخت منابع، اطلاعات پرداخت/تأیید حساب می‌خواهد.
- [x] هیچ سرویس، deploy یا URL عمومی ساخته نشده و هیچ منبع پولی/پلن پولی انتخاب یا تأیید نشده است. Blueprint فعلاً بدون resources و در وضعیت created است.
- [ ] مالک باید در Render Dashboard، بخش Billing/Account verification پیام دقیق را بررسی کند. اگر Render روش پرداخت می‌خواهد، پیش از افزودن آن شرایط مصرف و spend limit را بررسی کند؛ افزودن کارت می‌تواند امکان هزینهٔ مصرف مازاد را فعال کند. برای حفظ سیاست بدون هزینه، هیچ پرداخت یا ارتقای پلنی بدون موافقت صریح انجام نشود. در صورت نخواستن افزودن روش پرداخت، از Render Support درباره راه جایگزین تأیید حساب سؤال شود.
- [ ] پس از رفع مانع حساب، plan دوباره اجرا و تغییرات پیشنهادی قبل از approve به مالک نمایش داده شود. مقادیر SUPABASE_SERVICE_ROLE_KEY و سایر secrets فقط مستقیم در Render Dashboard وارد شوند، نه در چت یا Git.

### CI روی آخرین مستندات شاخه
- HEAD مستندات بررسی‌شده: 0122d6ad176a526c724569acb91488f89ca7b31b.
- Root CI push 50075236697: SUCCESS.
- Root CI PR 50075252594: SUCCESS.
- Vendor push 50075236429: SUCCESS.
- Stage 8 DB PR 50075252677: SUCCESS.
- این چهار workflow روی HEAD فوق کامل شده‌اند؛ این مدرک CI است، نه مجوز production یا تأیید علمی/میدانی.

### ادامه دقیق
1. مالک در Render Dashboard بررسی کند چرا این workspace برای ساخت سرویس Free به payment information نیاز دارد؛ قبل از افزودن کارت، spend limit و ریسک overage را بررسی کند.
2. بعد از رفع مانع، plan را دوباره اجرا و diff منابع را بازبینی کن؛ فقط پس از تأیید مالک approve کن.
3. secrets را مستقیم در Render وارد کن؛ هرگز از مالک نخواه در چت ارسال کند.
4. deploy را تا وضعیت live دنبال کن؛ /health، /openapi.json، Frontend، CORS و Auth را بررسی کن.
5. URLهای واقعی و نتایج signup/confirmation/sign-in/workspace creation/two-tenant را ثبت کن.

**وضعیت نهایی این نوبت: Render متصل است اما deploy متوقف بر need_payment_info؛ public URL وجود ندارد؛ هیچ هزینه یا منبعی ایجاد نشده است.**


## ممیزی فقط‌خواندنی Supabase زنده — ۲۰۲۶-۱۲-۱۷، ۱۵:۰۵ UTC

پروژه صحیح با ref `rizjpwmyvxvtbyzcnnvr` از اتصال Supabase با نام Feed Dradinehvand شناسایی شد؛ status=`ACTIVE_HEALTHY`، PostgreSQL 17.12.0.002، region=`eu-central-2`. هیچ DDL یا داده‌ای در این ممیزی تغییر نکرد.

### Migration history
- آخرین migration ثبت‌شده روی دیتابیس زنده: `20261217114708_stage8_atomic_stock_snapshot_record_hash`.
- Migrationهای Stage 8 شامل FEFO، variant registry، atomic batch lifecycle و stock snapshot تا `20261217114708` روی دیتابیس زنده ثبت شده‌اند.
- Migration شاخه `20261217131000_stage8_fk_covering_indexes` هنوز روی دیتابیس زنده اعمال نشده است.

### Supabase Advisor / row inventory
- تمام checks در security/performance/health وضعیت `complete` داشتند؛ در خروجی advisory هیچ finding امنیتی مشاهده نشد.
- ۴ FK بدون covering index گزارش شد و دقیقاً با migration `20261217131000_stage8_fk_covering_indexes.sql` مطابقت دارد: ingredient_lots(tenant_id,variant_id,ingredient_id)، ingredient_variants(ingredient_id)، inventory_reservation_batches(tenant_id,site_id)، inventory_reservation_batches(tenant_id,variant_id,ingredient_id).
- ۴۲ index در وضعیت unused نیز گزارش شد؛ فعلاً حذف نشوند، چون دیتابیس تازه و بدون بار عملیاتی است و آمار usage برای تصمیم حذف کافی نیست.
- همه ۴۲ جدول public که در فهرست آمده‌اند RLS enabled دارند.
- row inventory مهم: tenants=0، tenant_memberships=0، ingredient_lots=0، ingredient_analyses=0، ingredient_lot_prices=0، inventory_sites=0، inventory_movements=0، inventory_reservations=0، ingredient_variants=0، inventory_reservation_batches=0، ingredient_use_policies=0.
- داده مرجع زنده محدود است: source_documents=3، source_versions=3، requirement_profiles=1، requirement_values=78، ingredient_catalog=17، added_supplement_specs=489، strain_profiles=1، strain_profile_versions=1.

### تصمیم ایمنی
- هیچ migration زنده‌ای اجرا نشد. پیش از اجرای FK-index migration، backup/export واقعی و restore مستقل باید اثبات و مستند شود؛ سپس migration افزایشی با بررسی lock/performance اعمال و Advisor دوباره اجرا شود.
- تا ایجاد tenant و membership واقعی، lot/COA/analysis/price واقعی، policyهای تأییدشده و آزمون دو-tenant، Auth/tenant E2E و صلاحیت تولید اثبات نشده است.
- عدم وجود findings امنیتی در Advisor به معنی تأیید کامل امنیت برنامه نیست؛ فقط نتیجه checks فعلی Supabase است.


## معماری رایگان جایگزین Render — ۲۰۲۶-۱۲-۱۷

### تصمیم هزینه و ارائه‌دهنده
- الزام مالک: کل سامانه باید با هزینه صفر اجرا شود؛ هیچ کارت بانکی، پلن پولی، آزمایش رایگان با تبدیل خودکار به پولی، یا سرویس دارای overage مجاز نیست.
- سازمان Supabase متصل با ID `atxadfjjtimcwbewvblx` رسماً روی پلن `free` تأیید شد. پروژه `rizjpwmyvxvtbyzcnnvr` در منطقه `eu-central-2` فعال است. توجه: پروژه‌های Free Supabase پس از یک هفته عدم فعالیت ممکن است pause شوند؛ باید پایش شود. منابع رسمی: https://supabase.com/pricing و https://supabase.com/docs/guides/platform/billing-on-supabase
- Render Blueprint قبلی هیچ resource ندارد و هیچ هزینه‌ای ایجاد نکرده است. به دلیل `need_payment_info` و الزام مالک به هزینه صفر، Render کنار گذاشته شد و نباید روش پرداخت اضافه شود.
- GitHub Pages انتخاب نشد؛ محدودیت‌های رسمی GitHub Pages استفاده از آن به‌عنوان میزبانی SaaS/نرم‌افزار تجاری را منع می‌کند.
- میزبان پیشنهادی فرانت‌اند: Cloudflare Pages Free. طبق مستندات رسمی، 500 build در ماه، 20,000 فایل در هر سایت، و درخواست‌های static asset رایگان و نامحدود است. اگر Pages Functions استفاده شود، سهمیه Workers Free (100,000 درخواست روزانه و 10ms CPU هر invocation) اعمال می‌شود. هیچ طرح Paid یا Workers Paid فعال نشود. منابع: https://developers.cloudflare.com/pages/platform/limits/ و https://developers.cloudflare.com/pages/functions/pricing/ و https://developers.cloudflare.com/workers/platform/limits/

### پیاده‌سازی انجام‌شده
- [x] فایل `frontend/wrangler.toml` برای Cloudflare Pages اضافه شد؛ نام پیشنهادی پروژه `adineh-broiler-feed-formulation` و خروجی `./dist` است.
- [x] `frontend/public/_headers` برای امنیت پاسخ‌های static و cache فایل‌های hashدار/HiGHS اضافه شد.
- [x] Edge Function واقعی Supabase با نام `create-workspace` در پروژه `rizjpwmyvxvtbyzcnnvr` با وضعیت ACTIVE و `verify_jwt=true` deploy شد. Function JWT را با Supabase Auth اعتبارسنجی می‌کند و سپس RPC موجود `adineh_create_tenant` را با service-role فقط سمت سرور اجرا می‌کند. Service role key در کد یا چت ذخیره نشده است.
- [x] `frontend/src/lib/auth.tsx` اصلاح شد: اگر API کامل Python پیکربندی شده باشد از همان API استفاده می‌کند؛ در غیر این صورت ایجاد workspace از Edge Function رایگان Supabase انجام می‌شود.
- [x] `supabase/config.toml` برای function، `verify_jwt=true` را مشخص می‌کند.
- [x] CI اکنون Cloudflare TOML و Edge Function را با Deno type-check می‌کند.

### محدودیت مهم و مرز ادعای آمادگی
- این Function فقط مرحله ایجاد workspace را پوشش می‌دهد؛ جایگزین کامل FastAPI نیست.
- Backend فعلی Python/FastAPI وابسته به SciPy، موتورهای v1.6.3، resolver، provenance، sync و inventory دارد. انتقال تمام API به Edge Function صرفاً با تغییر URL ممکن نیست و نباید یک proxy سطحی یا mock را به‌عنوان backend کامل جا زد.
- تا زمانی که API کامل با حفظ validation، tenant isolation، persistence، source provenance، inventory atomicity و تمام تست‌ها منتقل یا روی یک runtime رایگان سازگار اجرا نشده، sync ابری، resolver نیازمندی، تحلیل و formulation آنلاین، v1.6.3 preview و مسیرهای انبار را فعال یا production-ready اعلام نکن.
- فرانت‌اند فعلاً می‌تواند به‌صورت static preview با Supabase Auth و workspace onboarding بالا بیاید؛ local-only UI نیز قابل استفاده است، اما Candidate علمی تا دریافت requirement preview تأییدشده و lotهای واقعی واجد شرایط قابل اجرا نیست.

### یک اقدام لازم برای ساخت URL عمومی
Cloudflare account/plugin در ابزارهای متصل این جلسه وجود ندارد؛ بنابراین امکان ساخت پروژه Pages یا استخراج URL واقعی از سمت ChatGPT فراهم نیست. مالک باید فقط یک‌بار در داشبورد Cloudflare (پلن Free، بدون افزودن روش پرداخت) پروژه Pages را از GitHub متصل کند:
1. Create application → Pages → Connect to Git.
2. Repository: `dradine/adine-poultry-feed-formulation`.
3. Production branch: `integration/v1.6.3-engine`.
4. Root directory: `frontend`.
5. Build command: `npm ci && npm run build`.
6. Build output directory: `dist`.
7. Build environment: `VITE_SUPABASE_URL=https://rizjpwmyvxvtbyzcnnvr.supabase.co` و `VITE_SUPABASE_ANON_KEY=sb_publishable_86AEA-xzCskjfQIGKembPw_-FlFKPDW`. این publishable key عمومی است و نباید با service-role secret اشتباه شود.
8. `VITE_API_BASE_URL` را فعلاً خالی/تعریف‌نشده بگذار؛ API کامل هنوز منتقل نشده است.
9. پس از ساخت URL واقعی `*.pages.dev`، در Supabase Auth، Site URL و Redirect URLs را دقیقاً با origin واقعی Pages و مسیر callback لازم تنظیم کن؛ تا آن زمان ایمیل confirmation و redirect نهایی را end-to-end تأییدشده ندان.

### بعد از دریافت URL
- URL Pages و وضعیت build را ثبت کن.
- Supabase Auth Site URL و Redirect URLs را با دامنه واقعی هماهنگ کن.
- ثبت‌نام، ایمیل confirmation، ورود، ایجاد workspace از Edge Function و بارگذاری membership را با حساب آزمایشی واقعی تست کن.
- سپس API کامل را با حفظ تمام تست‌های Python/TS و مسیرهای علمی به Edge Functions/WASM یا runtime رایگان سازگار مهاجرت بده؛ در این مرحله formulation آنلاین و sync همچنان BLOCKED بمانند.

**وضعیت: Supabase Free + Edge Function onboarding آماده؛ Cloudflare Pages config آماده؛ URL عمومی هنوز ساخته نشده؛ API کامل هنوز نیازمند مهاجرت است؛ هیچ هزینه‌ای مجاز یا ایجاد نشده است.**
