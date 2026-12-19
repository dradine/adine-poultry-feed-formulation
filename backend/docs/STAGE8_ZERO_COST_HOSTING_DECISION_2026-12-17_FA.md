# تصمیم استقرار رایگان مرحله ۸ — ۲۰۲۶-۱۲-۱۷

## تصمیم معماری

برای انتشار اولیه، معماری فعلی حفظ می‌شود و هیچ بازنویسی موتور یا انتقال منطق علمی انجام نمی‌شود:

- **Frontend:** Railway service عادی با Railpack؛ خروجی Vite در `frontend/dist` به‌صورت static file serving. این resource در deploy فعلی Website/CDN بدون container نیست و از اعتبار مصرف منابع استفاده می‌کند.
- **Backend:** Railway Service با Dockerfile موجود `backend/Dockerfile`؛ همان FastAPI، Python 3.11، NumPy/SciPy و موتورهای فعلی اجرا می‌شوند.
- **Database/Auth/Storage:** همان پروژهٔ Supabase Free موجود؛ هیچ دیتابیس جدید یا مهاجرت پلتفرمی ایجاد نمی‌شود.
- **Offline solver:** همان HiGHS WebAssembly در مرورگر؛ کد solver دست‌نخورده می‌ماند.
- **Source of truth:** GitHub branch `integration/v1.6.3-engine` و PR #4؛ انتشار فقط پس از build و smoke test.

این تصمیم از کوچک‌ترین سطح تغییر استفاده می‌کند: دو سرویس از یک مخزن monorepo، هر کدام با root directory مستقل، بدون تغییر در منطق محاسباتی یا schema دیتابیس.

## چرا Railway برای این برنامه مناسب‌تر است؟

مستند رسمی Railway در زمان بررسی اعلام می‌کند:
- Free plan برابر $0 در ماه و بدون نیاز به کارت بانکی است.
- هر workspace در Free plan ماهانه $5 اعتبار مصرف منابع دارد؛ اعتبار استفاده‌نشده منتقل نمی‌شود.
- Static Websites روی CDN رایگان، با bandwidth و request نامحدود و بدون container اجرا می‌شوند.
- سرویس‌های container در Free plan پس از ۵ تا ۱۰ دقیقه بدون ترافیک خروجی sleep می‌شوند و با درخواست بعدی بیدار می‌شوند.
- اگر اعتبار ماهانه تمام شود، سرویس‌ها تا دورهٔ بعد متوقف می‌شوند؛ برای ادامه نباید به پلن پولی ارتقا داد.

منابع رسمی:
- https://docs.railway.com/pricing/free-plan
- https://docs.railway.com/websites
- https://docs.railway.com/deployments/monorepo
- https://docs.railway.com/platform/best-practices
- https://docs.railway.com/variables/reference

**قید هزینه:** این معماری برای شروع رایگان است، اما API یک container مصرف‌کنندهٔ اعتبار ماهانه است. مقدار مصرف واقعی باید پس از deploy و استفادهٔ محدود اندازه‌گیری شود. اگر اعتبار Free تمام شود، API ممکن است تا reset ماه بعد در دسترس نباشد؛ این وضعیت باید به‌جای پرداخت خودکار، با توقف سرویس پذیرفته شود. هیچ پلن پولی، کارت بانکی، auto-upgrade یا resource اضافی مجاز نیست.

## چرا Cloudflare Python Workers انتخاب اصلی Backend نیست؟

Cloudflare مستندات پشتیبانی FastAPI و Python Workers را دارد، اما Free Workers در حال حاضر محدودیت ۱۰ ms CPU برای هر درخواست و ۱۲۸ MB حافظه دارد. Backend فعلی از `scipy.optimize.linprog` و `scipy.optimize.milp` برای بهینه‌سازی و ترمیم گردکردن استفاده می‌کند. انتقال مستقیم این مسیرها به Worker رایگان می‌تواند باعث timeout/resource-limit و تغییر رفتار solver شود. بنابراین Cloudflare Pages می‌تواند میزبان Static باشد، ولی Python Worker رایگان بدون benchmark و اثبات parity جایگزین مناسبی برای کل API نیست.

منابع رسمی:
- https://developers.cloudflare.com/workers/languages/python/packages/fastapi/
- https://developers.cloudflare.com/workers/platform/limits/

## تنظیمات دقیق دو سرویس

### 1. Backend API

- Repository: `dradine/adine-poultry-feed-formulation`
- Branch: `integration/v1.6.3-engine`
- Root directory: `/backend`
- Builder: Dockerfile موجود در `/backend/Dockerfile`
- Health check: `/health`
- Port: متغیر `PORT` که Railway به container تزریق می‌کند؛ Dockerfile فعلی آن را پشتیبانی می‌کند.
- Watch paths پیشنهادی: `/backend/**` و `/supabase/**` فقط اگر کد API به قرارداد schema وابسته تغییر کرد.

متغیرهای محیطی:
- `APP_ENV=production`
- `LOG_LEVEL=INFO`
- `SUPABASE_URL=https://rizjpwmyvxvtbyzcnnvr.supabase.co`
- `SUPABASE_PUBLISHABLE_KEY`: کلید publishable فعلی پروژه.
- `SUPABASE_SERVICE_ROLE_KEY`: فقط در متغیر محرمانهٔ backend؛ هرگز در GitHub، frontend یا build artifact قرار نگیرد.
- `CORS_ORIGINS=https://<frontend-domain>`
- `SUPABASE_JWT_SECRET`: فقط اگر الگوریتم واقعی JWT پروژه HS256 باشد؛ در صورت استفاده از ES256/RS256، backend از JWKS استفاده می‌کند و secret نباید بی‌دلیل اضافه شود.

### 2. Frontend Service (static output)

- Repository: همان مخزن و branch بالا.
- Root directory: `/frontend`
- Build command نهایی: `npm run build`؛ Railpack مرحلهٔ نصب dependencyها را جداگانه انجام می‌دهد. اجرای دوبارهٔ `npm ci` در build step با cache-mounted `node_modules` می‌تواند EBUSY ایجاد کند.
- Output directory: `dist`
- SPA fallback: `index.html`
- نوع resource در deploy فعلی: service عادی Railpack (نه Railway Website/CDN).

متغیرهای build:
- `VITE_SUPABASE_URL=https://rizjpwmyvxvtbyzcnnvr.supabase.co`
- `VITE_SUPABASE_ANON_KEY`: کلید publishable/anon فعلی؛ فقط کلید عمومی مجاز است.
- `VITE_API_BASE_URL=https://${{API.RAILWAY_PUBLIC_DOMAIN}}`

در این الگو `API` نام سرویس Backend در Railway است. مقدار `VITE_API_BASE_URL` هنگام build در bundle قرار می‌گیرد؛ پس هر تغییر دامنهٔ API باید با rebuild فرانت‌اند همراه باشد.

در سرویس Backend نیز مقدار CORS با reference variable به دامنهٔ Frontend تنظیم می‌شود:
`CORS_ORIGINS=https://${{Frontend.RAILWAY_PUBLIC_DOMAIN}}`

نام سرویس‌ها باید دقیقاً `API` و `Frontend` باشد یا reference variableها با نام واقعی سرویس‌ها تطبیق داده شوند.

## امنیت و Supabase

- service-role key فقط در Backend secret store نگهداری می‌شود.
- هیچ service-role key یا JWT secret در Vite env یا frontend build مجاز نیست.
- API در production باید `APP_ENV=production` داشته باشد تا مسیر development API key فعال نشود.
- JWT باید با issuer/audience/signature معتبر بررسی شود و عضویت tenant از جدول `tenant_memberships` با RLS تأیید شود.
- پس از ایجاد دامنهٔ واقعی Frontend، URL آن باید در Supabase Auth Site URL / Additional Redirect URLs ثبت و login/logout/callback آزمون شود.
- هیچ migration یا seed زنده در جریان استقرار اجرا نمی‌شود.
- هیچ tenant، user، lot، COA یا دادهٔ علمی آزمایشی در Supabase زنده ساخته نمی‌شود.

## دروازه‌های آزمون قبل از اعلام URL

1. Build کامل Backend با Dockerfile فعلی و hash-locked dependencies.
2. Health check پاسخ `200` از `/health` با نسخهٔ صحیح.
3. Frontend build، TypeScript، Vitest، Playwright، PWA precache و HiGHS WASM tests.
4. بررسی network calls فرانت‌اند و اطمینان از اینکه تمام API calls به دامنهٔ Backend جدید اشاره می‌کنند.
5. Auth: login/logout/session refresh و callback در دامنهٔ واقعی.
6. Tenant isolation: درخواست بدون JWT، tenant نامعتبر و membership نامعتبر باید fail closed باشند.
7. Supabase Storage COA و مسیر sync، retry/idempotency و conflict behavior.
8. Golden fixtures برای تحلیل/فرمولاسیون و بررسی parity عددی با موتور فعلی؛ هیچ تغییر solver یا tolerance بدون شواهد مجاز نیست.
9. API cold start، زمان پاسخ، مصرف RAM/CPU و اعتبار ماهانه Railway ثبت شود.
10. فقط پس از عبور همه موارد، URL به‌عنوان نسخهٔ قابل استفاده اعلام شود.

## وضعیت در زمان ثبت این تصمیم

- بررسی کد، Dockerfile، Vite build، Supabase project و مستندات رسمی انجام شد.
- در مخزن، `frontend/wrangler.toml` از قبل وجود دارد؛ Cloudflare Pages configuration حفظ می‌شود.
- اتصال Railway تأیید و پروژه ساخته شده است؛ هر دو سرویس Frontend و API در production با deployment موفق و domain فعال هستند.
- برای استقرار اولیه فقط تنظیمات میزبان و متغیرهای عمومی تغییر کرده‌اند؛ هیچ تغییر در موتور علمی، migrationها یا دادهٔ زنده ایجاد نشده است.
- PR #4 همچنان Draft و unmerged است.
- `production_eligible=false` حفظ می‌شود؛ Stage 9 شروع نمی‌شود.


## وضعیت اجرای واقعی — ۲۰۲۶-۱۲-۱۷ (به‌روزرسانی)

- Railway project `afae9922-0f41-439d-80d8-25cc52f574c0`، environment `production`.
- API: `https://adineh-api-production.up.railway.app` — deployment `697c53be-83d1-4f20-8744-bd78828a7826` SUCCESS، service online.
- Frontend: `https://adineh-frontend-production.up.railway.app` — deployment `96795b75-eb8b-4e41-9028-71147d2d63dd` SUCCESS، service online.
- هر دو service از branch `integration/v1.6.3-engine` و در منطقهٔ `ams` اجرا می‌شوند. Frontend در حال حاضر generic Railpack service است، نه Website resource بدون container؛ این تفاوت برای مصرف اعتبار مهم است.
- Workspace فعلاً Trial است: اعتبار یک‌باره $5، usage=$0، currentBill=$0، بدون paid plan و بدون invoice. Free plan پس از Trial $5 اعتبار ماهانه و بدون کارت دارد؛ سرویس‌های container پس از idle می‌خوابند و با اتمام اعتبار متوقف می‌شوند. هیچ upgrade پولی مجاز نیست.
- `SUPABASE_SERVICE_ROLE_KEY` هنوز تنظیم نشده است. تا افزودن آن به‌صورت secret در Railway API Variables، عملیات privileged دیتابیس از Backend قابل استفاده نیست. این مقدار نباید در chat/GitHub/Frontend قرار گیرد.
- Frontend envها و API URL و CORS تنظیم شده‌اند. هیچ Supabase migration، seed، tenant یا دادهٔ عملیاتی در live تغییر نکرد.
- URLها فعلاً deployment-online هستند، نه محصول عملیاتی تأییدشده: Auth، tenant isolation دو حساب، Storage، offline sync و golden formulation هنوز نیاز به E2E دارند. `production_eligible=false` باقی می‌ماند.
