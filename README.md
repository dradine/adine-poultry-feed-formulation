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

## Docker

از ریشه مخزن:

```bash
cp .env.example .env
docker compose --env-file .env -f backend/docker-compose.yml config
docker compose --env-file .env -f backend/docker-compose.yml up --build -d
```

تصویر production از Python 3.11 و lock تولیدی دارای hash استفاده می‌کند. سرویس non-root، read-only و با capabilityهای حذف‌شده اجرا می‌شود. کلید service-role فقط در backend قرار می‌گیرد و هرگز نباید به frontend منتقل یا در Git commit شود.

## کنترل کیفیت آخرین نسخه

گزارش کامل: [CI v0.10.2](docs/validation/CI_2026-12-05_v0.10.2.md)

- Backend: 248 تست موفق.
- Frontend: 19 تست Vitest و 2 تست Playwright موفق.
- pip-audit بدون آسیب‌پذیری شناخته‌شده و npm audit با صفر آسیب‌پذیری.
- آزمون HiGHS WASM، بارگذاری PWA آفلاین، ساخت Docker و smoke test کانتینر موفق.
- 192 ورودی manifest از دو آرشیو اصلی با SHA-256 تأیید شده‌اند.

## محدودیت‌های علمی و انتشار

- تمام 13 پروفایل نیاز غذایی هنوز draft/partial هستند و مجوز منابع تأیید نشده است.
- مقادیر عددی منبع تا تأیید علمی، تأیید نسخه منبع و مجوز تجاری یا public-domain نمایش داده نمی‌شوند.
- 432 مشخصه افزودنی از نیاز کل جیره جدا هستند؛ تا تعیین semantics، ترکیب واقعی premix، COA و تأیید منبع وارد قید LP نمی‌شوند.
- 27 ماده اولیه پایه به معنی وجود داده محموله نیست؛ در حال حاضر lot، COA، آنالیز آزمایشگاهی و قیمت واقعی ثبت نشده است.
- خروجی موتور فقط Candidate است. امکان‌پذیری کارخانه، اعتبارسنجی زیستی، داده واقعی فارم و تأیید متخصص هنوز لازم‌اند.

اسناد مرجع ادامه کار: [HANDOFF](HANDOFF.md)، [TASK TRACKER](TASK_TRACKER.md)، [DATABASE STATUS](DATABASE_STATUS.md)، [PROJECT MASTER](PROJECT_MASTER.md) و [Architecture v0.10](docs/project/ARCHITECTURE_v0.10.md).
