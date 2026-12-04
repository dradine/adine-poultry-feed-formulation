# آدینه — API و موتور جیره‌نویسی

این پوشه سرویس FastAPI و موتور تحلیل/فرمولاسیون جیره را نگهداری می‌کند. نسخه فعلی 0.10.2 است.

## وضعیت و محدودیت ایمنی

- API فقط با Supabase JWT معتبر و عضویت فعال tenant در محیط production کار می‌کند.
- موتور LP از SciPy/HiGHS برای تولید Candidate استفاده می‌کند؛ خروجی به‌خودی‌خود مجوز تولید یا خوراک‌دهی نیست.
- قبل از اجرای موتور، محموله باید verified، آنالیزها approved و فعال، قیمت معتبر و COA در صورت ثبت‌شدن پذیرفته شده باشد.
- مقادیر نیاز غذایی باید از پروفایل منبع نسخه‌دار و تأییدشده بیایند. سیاست auto ابتدا توصیه شرکت اصلاح‌کننده را بررسی می‌کند و فقط برای nutrient فاقد مقدار شرکت، NASEM را در scope محدود خودش بررسی می‌کند.
- انتخاب مستقیم NASEM_minimum فقط NASEM را بررسی می‌کند؛ این سیاست به معنی تعمیم Table 14-1 یا 14-3 به همه سویه‌ها نیست.
- پروفایل‌های seed فعلی هنوز draft/partial هستند و مجوز منابع نیز تا زمان بررسی مستند unknown است؛ بنابراین موتور تولیدی باید تا بسته‌شدن گیت‌های علمی/حقوقی مسدود بماند.
- خوراک‌سازی کارخانه، محدودیت‌های میکسر/پلت، هزینه‌های واقعی تولید و اعتبارسنجی زیستی مستقل از حل LP هستند و تا ثبت داده و آزمون معتبر NOT_ASSESSED باقی می‌مانند.

## اجرای محلی

از ریشه مخزن:

    python -m venv backend/.venv
    source backend/.venv/bin/activate
    python -m pip install --upgrade pip "setuptools>=84.1.0,<85"
    python -m pip install -e "backend/.[dev]"
    APP_ENV=development API_KEY=local-dev-only uvicorn adineh.main:app --app-dir backend/src --host 127.0.0.1 --port 8000

در PowerShell متغیرهای محیطی را با $env:APP_ENV="development" و $env:API_KEY="local-dev-only" تنظیم کنید.

در حالت development، API key فقط برای تست محلی است. در production احراز هویت با Bearer JWT امضاشده Supabase و X-Tenant-ID انجام می‌شود.

## متغیرهای محیطی

فایل نمونه در ریشه مخزن است: .env.example

    cp .env.example .env

حداقل متغیرهای production:
- SUPABASE_URL
- SUPABASE_PUBLISHABLE_KEY
- SUPABASE_SERVICE_ROLE_KEY — فقط در backend؛ هرگز در frontend قرار نگیرد.
- SUPABASE_JWT_SECRET فقط در صورتی که پروژه هنوز از توکن‌های legacy با الگوریتم HS256 استفاده کند.
- CORS_ORIGINS فهرست دقیق originهای رابط وب.

API_KEY فقط برای مسیر development/test است و در production جایگزین JWT نیست. فایل .env نباید commit شود.

## اجرای Docker Compose

از ریشه مخزن:

    cp .env.example .env
    # مقادیر Supabase و origin فرانت‌اند را در .env وارد کنید.
    docker compose --env-file .env -f backend/docker-compose.yml config
    docker compose --env-file .env -f backend/docker-compose.yml up --build -d
    docker compose --env-file .env -f backend/docker-compose.yml logs -f adineh-api

سرویس به‌صورت non-root، read-only و با capabilityهای حذف‌شده اجرا می‌شود و پورت فقط روی loopback میزبان bind می‌شود. برای دسترسی عمومی، آن را پشت reverse proxy با TLS قرار دهید؛ پورت API را مستقیماً روی اینترنت منتشر نکنید.

## آزمون‌ها

از پوشه backend:

    pytest -q
    python -m compileall -q src tests reference
    python scripts/export_openapi.py

CI علاوه بر این‌ها، dependency audit، build/typecheck فرانت‌اند، تست HiGHS WASM و تست مرورگر را اجرا می‌کند.

## APIهای اصلی

- GET /health
- GET /v1/session/context
- POST /v1/workspaces
- GET /v1/requirements/profiles/review (owner)
- POST /v1/requirements/resolve (پیش‌نمایش انتخاب منبع)
- POST /v1/requirements/profiles/{id}/review (owner)
- POST /v1/ingredients/lots/{id}/coa
- POST /v1/ingredients/lots/{id}/analyses/{analysis_id}/review
- POST /v1/ingredients/lots/{id}/coa/review
- POST /v1/ingredients/lots/{id}/review
- POST /v1/sync/ingredient-analysis
- POST /v1/sync/batch
- POST /v1/rations/analyze
- POST /v1/rations/formulate
- GET /v1/reports

تمام endpointهای غیرعمومی به JWT معتبر و عضویت فعال workspace نیاز دارند.

## مرزهای علمی

- Arian پروفایل عددی مستقل تأییدشده ندارد؛ استفاده از Ross 308 proxy فقط با acknowledgement صریح و هشدار آشکار مجاز است.
- Ross 308 و Ross 308 AP دو شناسه مجزا هستند.
- داده ناشناخته هرگز صفر فرض نمی‌شود.
- Total، digestible و SID و نیز ME، AME، AMEn و NE بدون تبدیل مستند با هم مخلوط نمی‌شوند.
- NASEM Table 14-1 و 14-3 فقط در scopeهای نسخه‌دار خودشان قابل استفاده‌اند.
- مشخصات 432 افزودنی/ویتامین/عنصر کم‌مقدار جدا از ترکیب premix هستند؛ تا ثبت ترکیب واقعی محصول premix و تأیید منبع، به‌صورت مصنوعی به LP وارد نمی‌شوند.
