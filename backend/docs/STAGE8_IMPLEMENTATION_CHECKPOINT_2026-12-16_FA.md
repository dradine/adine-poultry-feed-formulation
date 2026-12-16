# checkpoint مرحله ۸ — ۲۰۲۶-۱۲-۱۶

وضعیت: **IN PROGRESS — NOT PASS**

## اصلاح انجام‌شده
- در runtime namespace مستقل `adineh_v163`، تابع `solve_multi_blend()` در حالت `OPERATIONAL` اکنون برای تمام مواد اولیه مصرف‌شده، وجود صریح کلیدهای `stock_kg` و `max_purchase_kg` را الزامی می‌کند.
- کلید مفقود دیگر به‌صورت ظرفیت نامحدود ضمنی تفسیر نمی‌شود.
- مقدار `max_purchase_kg=0` برای اعلام صریح عدم امکان خرید معتبر است.
- چهار حالت رگرسیون برای mapping خالی/ناقص به `backend/tests/test_stage8_multi_blend.py` افزوده شد.
- guard در `backend/scripts/v163_compat.patch` نیز ثبت شد تا در بازسازی runtime از بسته مرجع حفظ شود.
- نسخه اصلی ZIP و محتوای vendor/package تغییر داده نشده‌اند.

## شواهد CI
- Commit کد/آزمون: `ff96479d839fb75c8a837879bad28140db1e8912`.
- Root CI run 2691: مرحله Archive integrity موفق؛ Frontend/PWA موفق؛ Backend tests موفق؛ OpenAPI و Compose موفق؛ ساخت Docker image در آخرین بررسی در حال پایان بود. تا ثبت نتیجه نهایی workflow، کل CI را PASS تلقی نکنید.
- Vendor workflow run 652 در مرحله بازسازی بسته متوقف شد: عدم تطبیق hash فایل `core_engine/tests/test_indian_river.py` با Manifest داخلی ZIP مرجع. این خطا پیش از اعمال patch، نصب، compile و اجرای تست‌های vendor رخ داد. Manifest یا ZIP اصلی دستکاری/دور زده نشده است.

## شکاف‌های اتصال که هنوز باز هستند
- در شاخه `integration/v1.6.3-engine`، `main.py`، `database.py` و `frontend/src/App.tsx` هنوز مسیر/گردش‌کار Multi-Blend، Robust Formulation، Stock Projection، Mixing Sheet و Inventory را ندارند.
- در این شاخه، adapterهای API برای تبدیل درخواست‌های محصولی به DTOهای typed و snapshotهای tenant/site/variant/lot-bound وجود ندارند.
- guard فعلی فقط completeness کلیدهای ظرفیت را کنترل می‌کند؛ تازگی snapshot، tenant/site/variant/lot binding، FEFO و رزرو اتمیک را اثبات نمی‌کند.
- آزمون PostgreSQL دو تراکنش هم‌زمان برای reserve/adjust/consume و آزمون E2E دو tenant هنوز اجرا/اثبات نشده‌اند.
- خروجی‌های SCENARIO باید غیرعملیاتی بمانند؛ هیچ خروجی این مرحله مجوز تولید خوراک نیست.

## گیت‌های باقی‌مانده مرحله ۸
1. حل اختلاف Manifest بسته مرجع بدون تغییر یا دور زدن فایل اصلی.
2. تکمیل DTO/adapter و endpointهای نسخه‌دار برای Multi-Blend، Robust، stock projection، procurement و mixing sheets.
3. اتصال snapshot موجودی معتبر و تازه با محدوده tenant/site/variant/lot و جلوگیری از stale-read.
4. طراحی FEFO و رزرو/مصرف اتمیک مبتنی بر lot و بچ تولید.
5. اتصال UI فارسی RTL به APIها و نمایش سناریو/عملیاتی با تفکیک روشن.
6. آزمون‌های PostgreSQL concurrency، idempotency، tenant isolation، stale snapshot، rounding و combined scenarios.
7. اجرای کامل Root CI و Vendor CI و staging E2E.

## تصمیم
**مرحله ۸ باز است.** اصلاح fail-closed در کد ثبت شده و Backend test job در Root CI موفق گزارش شده، اما Vendor CI به‌علت ناسازگاری Manifest قبل از اجرای تست‌های vendor متوقف شده است. اتصال API/UI، آزمون‌های هم‌زمانی و staging E2E هنوز تکمیل نشده‌اند. هیچ merge یا تغییر در دیتابیس زنده از این checkpoint مجاز نیست.
