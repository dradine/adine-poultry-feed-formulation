# آدینه — API و موتور جیره‌نویسی

نسخه توسعه 0.10.2؛ دامنه اجرایی فعلی MVP روی جیره گوشتی است. این سرویس FastAPI، resolver نیاز غذایی، موتور SciPy/HiGHS و اعتبارسنج مستقل خروجی را نگهداری می‌کند.

## وضعیت ایمنی و انتشار

- تمام endpointهای غیرعمومی در production به Supabase JWT معتبر و عضویت فعال tenant نیاز دارند.
- موتور فقط Candidate تولید می‌کند؛ خروجی به‌خودی‌خود مجوز تولید یا خوراک‌دهی نیست.
- پیش از اجرای Candidate، محموله باید verified، آنالیزها approved و فعال، قیمت معتبر و COA در صورت ثبت‌شدن پذیرفته شده باشد.
- Resolver ابتدا توصیه نسخه‌دار شرکت اصلاح‌کننده را در scope دقیق بررسی می‌کند و فقط برای nutrient فاقد مقدار شرکت، NASEM را در دامنه محدود همان جدول بررسی می‌کند.
- NASEM 14-1 فقط Cobb500 early-developing و NASEM 14-3 فقط male pooled Ross/Cobb است؛ تعمیم به variant یا سویه دیگر ممنوع است.
- داده ناشناخته هرگز صفر فرض نمی‌شود؛ interpolation/extrapolation و تبدیل واحد/سیستم انرژی بدون سند مجاز نیست.
- همه 13 پروفایل منبع فعلی draft/partial و مجوز اسناد unknown است؛ اجرای توصیه تولیدی مسدود می‌ماند.
- پیش‌نمایش API مقادیر عددی منابع فاقد approval/license را redacted می‌کند. RLS نیز خواندن مستقیم numeric source rows را تا تأیید نسخه، پروفایل و مجوز تجاری/public-domain مسدود می‌کند.
- 432 added-supplement specs جدا از total dietary requirements هستند و تا ثبت ترکیب واقعی محصول premix، نرخ مصرف، واحد/basis و COA وارد LP نمی‌شوند.

## نصب توسعه با lock

از ریشه مخزن:

```bash
python -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade "pip==26.3" "setuptools>=84.1.0,<85"
python -m pip install --require-hashes -r backend/requirements.lock
python -m pip install --no-deps -e ./backend
```

در PowerShell:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
python -m pip install --upgrade "pip==26.3" "setuptools>=84.1.0,<85"
python -m pip install --require-hashes -r backend/requirements.lock
python -m pip install --no-deps -e ./backend
```

`backend/requirements.lock` وابستگی‌های توسعه و آزمون را با hash قفل می‌کند. `backend/requirements-prod.lock` فقط runtime dependencies را برای Docker قفل می‌کند. `pyproject.toml` منبع اصلی تعریف وابستگی‌ها است؛ `requirements.txt` فایل مرجع قدیمی است و در Docker استفاده نمی‌شود.

اجرای محلی:

```bash
APP_ENV=development API_KEY=local-dev-only uvicorn adineh.main:app --app-dir backend/src --host 127.0.0.1 --port 8000
```

در حالت development، API key فقط برای تست محلی است. در production احراز هویت با Bearer JWT امضاشده Supabase و X-Tenant-ID انجام می‌شود.

## متغیرهای محیطی

فایل نمونه در ریشه مخزن است: `.env.example`.

```bash
cp .env.example .env
```

حداقل متغیرهای production:
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`
- `SUPABASE_SERVICE_ROLE_KEY` — فقط در backend؛ هرگز در frontend قرار نگیرد.
- `SUPABASE_JWT_SECRET` فقط برای توکن‌های legacy با الگوریتم HS256.
- `CORS_ORIGINS` فهرست دقیق originهای رابط وب.

فایل `.env` نباید commit شود.

## اجرای Docker Compose

از ریشه مخزن:

```bash
docker compose --env-file .env -f backend/docker-compose.yml config
docker compose --env-file .env -f backend/docker-compose.yml up --build -d
docker compose --env-file .env -f backend/docker-compose.yml logs -f adineh-api
```

Docker از `python:3.11-slim-bookworm`، نسخه pin شده pip و `requirements-prod.lock` با `--require-hashes` استفاده می‌کند. سرویس non-root، read-only، با tmpfs محدود، capabilityهای حذف‌شده و no-new-privileges اجرا می‌شود. برای دسترسی عمومی، reverse proxy با TLS لازم است؛ پورت API را مستقیماً روی اینترنت منتشر نکنید.

## آزمون‌ها

از پوشه backend:

```bash
pytest -q
python -m compileall -q src tests reference
python scripts/export_openapi.py
pip-audit --skip-editable
```

CI علاوه بر این‌ها، build/typecheck فرانت‌اند، npm audit، HiGHS WASM، تست مرورگر PWA آفلاین، بررسی SHA-256 آرشیوها، build کانتینر و health smoke test را اجرا می‌کند. آخرین گزارش: `docs/validation/CI_2026-12-05_v0.10.2.md`.

## APIهای اصلی

- GET /health
- GET /v1/session/context
- POST /v1/workspaces
- GET /v1/requirements/profiles/review
- POST /v1/requirements/resolve
- POST /v1/requirements/profiles/{id}/review
- POST /v1/ingredients/lots/{id}/coa
- POST /v1/ingredients/lots/{id}/analyses/{analysis_id}/review
- POST /v1/ingredients/lots/{id}/coa/review
- POST /v1/ingredients/lots/{id}/review
- POST /v1/sync/ingredient-analysis
- POST /v1/sync/batch
- POST /v1/rations/analyze
- POST /v1/rations/formulate
- GET /v1/reports

## مرزهای علمی

- Arian پروفایل عددی مستقل تأییدشده ندارد؛ استفاده از Ross 308 proxy فقط با acknowledgement صریح و هشدار آشکار مجاز است.
- Ross 308 و Ross 308 AP دو شناسه مجزا هستند.
- Total، digestible و SID و نیز ME، AME، AMEn و NE بدون تبدیل مستند با هم مخلوط نمی‌شوند.
- داده seed یا میانگین ادبیات جایگزین COA محموله واقعی نیست.
- feed-mill feasibility، هزینه واقعی تولید و اعتبارسنجی زیستی مستقل از حل LP هستند و تا ثبت داده معتبر NOT_ASSESSED می‌مانند.
