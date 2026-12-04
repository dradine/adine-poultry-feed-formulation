# معماری اجرایی آدینه — v0.10 foundation

## 1. اصل طراحی

رابط کاربری باید ساده، راست‌چین و کم‌مرحله باشد؛ پیچیدگی علمی در لایه سرویس و موتور محاسباتی باقی می‌ماند. هیچ نتیجه‌ای صرفاً به‌دلیل حل‌شدن توسط optimizer، توصیه تولیدی تلقی نمی‌شود.

## 2. لایه‌های حافظه و ذخیره‌سازی

### حافظه ساختاریافته دستگاه: IndexedDB
- دیتابیس محلی از طریق Dexie در مرورگر/ PWA نگهداری می‌شود.
- مواد اولیه، پیش‌نویس جیره‌ها، snapshotها، تنظیمات سبک و صف عملیات در IndexedDB ذخیره می‌شوند.
- این داده‌ها با بسته‌شدن مرورگر از بین نمی‌روند و برای کار آفلاین طراحی شده‌اند.
- localStorage برای ذخیره جداول تغذیه‌ای، COA یا داده حجیم استفاده نمی‌شود.

### حافظه فایل‌های برنامه: Cache Storage / Service Worker
- فقط پوسته برنامه، فایل‌های ثابت، فونت/آیکون‌های محلی و فایل HiGHS WebAssembly cache می‌شوند.
- داده کاربر و توکن‌های احراز هویت وارد cache عمومی Service Worker نمی‌شوند.
- درخواست‌های API و Supabase در نسخه فعلی cache عمومی ندارند.

### صف همگام‌سازی: Outbox
- هر تغییر محلی یک operation دارای UUID مستقل، entity، payload، base_version و زمان ثبت دارد.
- ارسال تکراری باید idempotent باشد.
- در تعارض نسخه، داده نباید بی‌صدا overwrite شود؛ باید conflict ثبت و برای تصمیم کاربر/سرویس نگهداری شود.
- در نسخه فعلی ذخیره محلی و صف Outbox ایجاد شده است؛ پیش‌نویس جیره در workspace محلی قابل ذخیره و فهرست‌کردن است. endpoint همگام‌سازی سرور هنوز پیاده‌سازی نشده و عملیات queued نباید synced علامت بخورد.
- کلیدهای فضای کاری cache‌شده با user_id احراز‌شده namespace می‌شوند؛ داده محلی نیز با tenant_id جدا است. داده‌های قدیمی فاقد tenant به فضای local-only مهاجرت می‌کنند.

### مرجع ابری: Supabase Postgres
- پس از پیاده‌سازی sync، PostgreSQL مرجع canonical داده‌های تأییدشده خواهد بود.
- جداسازی tenant و RLS الزامی است.
- کلیدهای service-role/secret هرگز در مرورگر قرار نمی‌گیرند.
- Backend با JWT کاربر و publishable/anon key، عضویت او را از policy خود-خوانی tenant_memberships بررسی می‌کند.

## 3. موتورهای محاسباتی

### موتور تحلیل جیره
- محاسبه عرضه مواد مغذی از inclusion و composition با حفظ واحد، basis، digestibility_system و energy_system.
- NULL به معنی unknown است؛ تبدیل missing به zero ممنوع.
- mismatch بین AME/AMEn/ME/NE یا Total/AID/SID باید خطا یا وضعیت غیرقابل ارزیابی ایجاد کند.

### موتور LP / Least-cost
- هدف فعلی: کمینه‌سازی هزینه تحت محدودیت جرم، حداقل/حداکثر ورود مواد و حدود مواد مغذی.
- نسخه Backend از SciPy linprog با HiGHS استفاده می‌کند.
- برای محاسبه آفلاین مرورگر، HiGHS WebAssembly در Web Worker در نظر گرفته شده است.
- خروجی مرورگر و سرور باید با golden fixtures و validator مستقل مقایسه شوند.
- خروجی هر دو مسیر candidate-only است؛ validation مستقل، hash ورودی و وضعیت منبع لازم است.

### موتورهای زیستی و پژوهشی
- Gompertz در وضعیت potential-growth باقی می‌ماند؛ realized growth یا compensatory growth نیست.
- NASEM 14-1 فقط lookup محدود Cobb500 early-developing است؛ معادله فاکتوریل مسدود است.
- NASEM 14-3 فقط در scope نرهای pooled Ross/Cobb و دامنه BW مستند قابل استفاده است.
- Sakomura Model 1/2 و Allometry تا بسته‌شدن گیت‌های منبع، واحد و golden-example به production requirement متصل نمی‌شوند.

## 4. زنجیره اعتبار علمی

1. انتخاب profile و version با scope دقیق سویه، variant، جنس، سن و BW.
2. انتخاب سیاست مستقل requirement: NASEM minimum یا breeder recommendation.
3. انتخاب composition ماده اولیه از COA/آزمایش lot؛ literature prior به‌عنوان داده قطعی محموله استفاده نمی‌شود.
4. کنترل unit، basis، digestibility و energy system.
5. ساخت مدل LP و حل آن.
6. بازاعتبارسنجی مستقل mass balance، bounds، nutrient supply و objective.
7. ثبت immutable input snapshot، source snapshot hash، engine version و وضعیت candidate.
8. نمایش واضح proxy، داده ناقص و محدودیت‌های تولید.

## 5. لاین‌ها و پروفایل‌ها

Ross 308، Ross 308 AP، Cobb500، Hubbard Efficiency Plus، Arbor Acres Plus و Arian شناسه‌های مستقل‌اند. Arian فقط با proxy صریح Ross 308، ثبت source hash و تأیید کاربر مجاز است. Hubbard عمومی به Efficiency Plus و Ross 308 پژوهشی به Ross 308 AP نگاشت خودکار نمی‌شود.

## 6. وضعیت پیاده‌سازی

- موجود: Backend API، schemaهای سخت‌گیرانه، تحلیل و LP candidate، provenance hash، تست‌های backend.
- اضافه‌شده در v0.10: پوسته PWA فارسی، IndexedDB، outbox محلی، پیکربندی Supabase Auth، مسیر احراز هویت JWT و عضویت tenant، HiGHS WASM adapter اولیه.
- باز: تکمیل داده‌های منبع، sync endpoint و conflict resolution، persistence گزارش‌ها، اجرای migration امن روی Supabase، parity test مرورگر/سرور، تکمیل UX و آزمون دستگاه.

## اجرای واقعی و گیت‌ها — 2026-12-04
- HiGHS WASM Worker اکنون برای offline Candidate به UI متصل است. این مسیر فقط با snapshot منبع approved و license-cleared (حداکثر 7 روز)، lot همگام‌شده/verified، COA پذیرفته‌شده، آنالیز approved و قیمت محلی اجرا می‌شود.
- Offline Candidate فقط در IndexedDB ذخیره می‌شود؛ قیمت ممکن است در زمان آفلاین منقضی شده باشد. قبل از استفاده عملی باید online rerun و source/price revalidation شود.
- Online Candidate به Backend authenticated متصل است؛ Backend lot/analysis/price را از Supabase دوباره می‌خواند و ورودی client را جایگزین می‌کند.
- پروفایل‌های فعلی 13/13 draft و partial و مجوز منبع unknown هستند؛ بنابراین اجرای تجاری عمداً مسدود است. added_supplement_specs هنوز به‌عنوان قید مستقل premix در LP نهایی وارد نشده‌اند.
- NASEM 14-1 و 14-3 فقط در scopeهای صریح source registry استفاده می‌شوند؛ NASEM عمومی برای همه سویه‌ها نیست.
- Engine versions در test_passed صرفاً CI هستند؛ خروجی candidate-only و plant feasibility NOT_ASSESSED می‌ماند.
