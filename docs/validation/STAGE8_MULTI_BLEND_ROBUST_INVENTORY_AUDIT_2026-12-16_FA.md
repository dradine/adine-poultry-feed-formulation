# مرحله ۸ — ممیزی چندجیره‌ای، چندمخلوطی، Robust Formulation و مدیریت موجودی

تاریخ: ۲۰۲۶-۱۲-۱۶  
وضعیت: **IN PROGRESS — زیرمرحله 8.1 پیاده‌سازی شده؛ آزمون HTTP/JWT نهایی در حال تکرار است.**

## ۸.۰ ممیزی قابلیت‌های موجود

- موتور v1.6.3 دارای ماژول‌های مستقل `multi_blend.py`, `multi_scenario.py`, `robust_formulation.py`, `stock_projection.py` و `mixing_sheet.py` است.
- آزمون‌های بسته شامل چندفرمولی با موجودی مشترک، robust با بدترین کران مواد مغذی، سنجش داده کهنه/lot ناهماهنگ، محدودیت ظرفیت خرید و reconciliation برگه اختلاط هستند.
- این منطق‌ها هنوز از API فعال به جریان عملیاتی و پایگاه داده موجودی وصل نشده‌اند.
- Robust operational به intervalهای HARD_BOUNDS دارای تأیید آزمایشگاهی، lot/variant دقیق، تاریخ نمونه، تعداد تکرار و تازگی داده نیاز دارد؛ چنین رجیستری در پایگاه فعال هنوز وجود ندارد.
- stock projection نباید موجودی را از ورودی دستی یا از قیمت/lot بدون دفترکل معتبر استنتاج کند.

## ۸.۱ دفترکل موجودی — اجرا و آزمون

### Migration و پایگاه متصل
- Migration canonical: `supabase/migrations/20261215230402_stage8_inventory_ledger.sql`.
- Migration روی پروژه Supabase متصل اعمال شده و نسخه remote با نام فایل migration هم‌تراز است.
- جداول `inventory_sites`, `inventory_movements`, `inventory_reservations` و view `inventory_lot_balances` ایجاد شده‌اند.
- RLS روی هر سه جدول پایه فعال است.
- RPCهای نوشتن فقط برای `service_role` قابل اجرا هستند؛ کنترل مستقیم privilege نشان داد `authenticated` حق اجرای آن‌ها را ندارد.
- دفترکل گردش‌ها immutable است؛ اصلاح با حرکت جبرانی انجام می‌شود.
- رزرو فقط برای lot تأییدشده، COA تأییدشده و منقضی‌نشده انجام می‌شود.
- موجودی منفی و رزرو بیش از موجودی آزاد در RPCهای اتمیک مسدود می‌شوند.
- پایگاه متصل بعد از migration خالی بود: صفر site، صفر movement و صفر reservation؛ هیچ fixture آزمایشی به داده کاربر وارد نشده است.

### API پیاده‌سازی‌شده
- `GET /v1/inventory/snapshot`
- `POST /v1/inventory/sites`
- `POST /v1/inventory/movements` برای receipt، adjustment_in، adjustment_out و return
- `POST /v1/inventory/reservations`
- `POST /v1/inventory/reservations/{id}/release`
- `POST /v1/inventory/reservations/{id}/consume`
- تمام write routeها نیازمند JWT واقعی، tenant فعال، user_id معتبر و نقش owner/nutritionist/farm_manager هستند.
- consumption مستقیم از endpoint movement ممنوع است و فقط از رزرو فعال انجام می‌شود.
- خطاهای SQLSTATE به HTTP 403/404/409/422 امن نگاشت می‌شوند.

### شواهد آزمون تأییدشده
CI run شماره 2662، commit `859998b1b6b434acfdc8aa9a646aac91d7242b51`:
- Backend: 1,045 passed.
- Frontend: 71 passed.
- Playwright: 2 passed.
- تمام migrationها و seedهای deterministic بازپخش شدند.
- pgTAP: 98 تست در 4 مجموعه PASS؛ فایل `stage8_inventory_ledger.test.sql` نیز PASS.
- آزمون JWT/PostgREST/Storage قبلی PASS.
- API container build و health smoke test PASS.

CI run شماره 2664 آزمون جدید FastAPI/JWT را اجرا کرد اما harness تست در دریافت tenant از پاسخ آرایه‌ای PostgREST دچار خطای unwrap شد؛ این شکست، شکست API یا موتور نبود. helper آزمون اصلاح شده و migration filename نیز به نسخه canonical اعمال‌شده روی Supabase تغییر یافته است. نتیجه اجرای مجدد هنوز در انتظار است.

### گیت‌های باقی‌مانده برای PASS نهایی 8.1
1. آزمون واقعی FastAPI با JWT برای ایجاد سایت، receipt، reservation، release، consumption و snapshot.
2. اثبات viewer read-only و tenant isolation در مسیر API.
3. آزمون هم‌زمانی رزروهای رقیب روی یک سایت و race بین adjustment/reservation/consumption.
4. کنترل دقت اعشاری quantity در مرز numeric(18,6) و عدم گردکردن خاموش.
5. مرور مجدد RLS و privilege پس از migration canonical.

## ۸.۲ شکاف‌های پیاده‌سازی بعدی

- Offline outbox هنوز inventory operationها را پوشش نمی‌دهد؛ generic upsert/delete نباید برای ledger immutable استفاده شود. باید فرمان‌های append-only و replay-safe جداگانه طراحی شوند.
- انتقال بین دو سایت و تطبیق دو مرحله‌ای transfer هنوز وجود ندارد.
- UI انبار، موجودی قابل مصرف، رزروها و تاریخچه گردش‌ها هنوز پیاده نشده است.
- APIهای multi-ration/multi-blend، robust، stock projection و mixing sheet هنوز ثبت نشده‌اند.
- اتصال multi-blend به موجودی باید بر اساس lot و سایت دقیق باشد؛ یک lot نباید در چند جیره بیش از مقدار آزاد تخصیص یابد.
- mixing sheet باید از Candidate معتبر و snapshot ثابت lot/assay/price تولید شود و به‌تنهایی مجوز تولید نیست.

## ۸.۳ معیار پذیرش ادامه مرحله ۸

| زیرمرحله | دامنه | معیار PASS |
|---|---|---|
| 8.1 | مدل داده موجودی و API | migration، RLS، idempotency، JWT E2E، concurrency و دقت quantity |
| 8.2 | sync آفلاین موجودی | outbox append-only، conflict، replay، tombstone و آزمون دو دستگاه |
| 8.3 | multi-ration / multi-blend | سناریوهای مستقل، قیود مشترک موجودی، mass balance و ذخیره Candidate |
| 8.4 | robust engine | interval registry معتبر، uncertainty provenance، worst-case و validator مستقل |
| 8.5 | allocation و stock projection | رزرو، آزادسازی، مصرف، FEFO و عدم تخصیص بیش از موجودی |
| 8.6 | mixing sheets | batch size، گردکردن، ترتیب اختلاط و reconciliation با وزن واقعی |
| 8.7 | UI فارسی و آفلاین | RTL، تقویم شمسی، موبایل/دسکتاپ و بازیابی reconnect |
| 8.8 | E2E و آزمون فشار | tenant isolation، هم‌زمانی، idempotency، چند فارم و سناریوهای واقعی |

## وضعیت نهایی فعلی

**8.1: پیاده‌سازی شده؛ PASS نهایی هنوز صادر نشده است.**  
**8.2 تا 8.8: شروع/تکمیل نشده‌اند و PASS نیستند.**  
Stage 8 و کل برنامه همچنان Research/Beta هستند؛ هیچ تأییدیه علمی، feed-mill یا مجوز تولید از این آزمون‌های نرم‌افزاری نتیجه نمی‌شود.
