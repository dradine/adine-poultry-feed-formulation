# ممیزی امنیت و یکپارچگی مرحله ششم — ۱۵ دسامبر ۲۰۲۶

## دامنه

این ممیزی، امنیت پایگاه داده، جداسازی چندمستاجری، کنترل نقش‌ها، RPCهای backend، و یکپارچگی عملیات همگام‌سازی را پوشش می‌دهد. همه آزمون‌های pgTAP در تراکنش‌های rollback اجرا می‌شوند و هیچ داده‌ای را در پروژه زنده تغییر نمی‌دهند.

## پوشش کاتالوگ امنیتی

- فعال بودن RLS برای **۳۲ جدول کاربردی**؛ شامل جداول tenant، قیمت lot، پیشینه مواد اولیه، digestibility، quality markers و reference library.
- موجود بودن RPCهای adineh_persist_engine_run و adineh_apply_sync_batch_guarded و اجرای آن‌ها با SECURITY INVOKER.
- ردّ مجوز اجرای RPCهای حساس برای anon و authenticated و مجاز بودن آن‌ها برای service_role.
- وجود trigger فعال کنترل عضویت actor روی sync_operations.
- وجود policy برای ۲۱ جدول tenant/evidence حساس.

## آزمون‌های رفتاری

سه فایل آزمون در supabase/tests/ اجرا می‌شوند:

- stage6_rls_isolation.test.sql: جداسازی خواندن lot بین دو tenant.
- stage6_tenant_guards.test.sql: ردّ actor غیرعضو، عضویت غیرفعال، محدودیت نقش آزمایشگاه برای candidate، مجاز بودن مسیر analysis، replay توسط همان actor، ردّ replay توسط actor دیگر، و ردّ replay برای عضو غیرفعال.
- stage6_security_catalog.test.sql: بررسی ۳۲ جدول، RPCها، مجوزها، trigger و policyها.

## اجرای CI و آزمون مستقل بسته موتور

اجرای کامل روی commit `8a732ab7d202dd2897c165cfb088d055a4707d01`:
- [GitHub Actions run 49623175840](https://github.com/dradine/adine-poultry-feed-formulation/actions/runs/49623175840): تمام چهار job اصلی completed/success.
- Backend: **1,020 آزمون موفق**؛ `pip-audit`، compile، OpenAPI export/verification، Docker Compose validation، ساخت و smoke test کانتینر API موفق.
- Frontend/PWA: **63 آزمون واحد در 8 فایل** و **2 آزمون Playwright** موفق؛ `npm audit` و build PWA موفق؛ HiGHS WASM smoke test موفق و بارگذاری shell/solver در حالت offline تأیید شد.
- Database: سه فایل pgTAP، **71 آزمون موفق، صفر شکست**؛ تمام Migrationها و Seedها روی Supabase محلی تمیز replay شدند و محیط بعد از آزمون پاک‌سازی شد.
- Archive/scientific assets: ZIP/7zهای اصلی، manifestهای تو در تو، منابع مرجع و بسته موتور v1.1 اعتبارسنجی شدند.

آزمون مستقل بسته موتور v1.1:
- **279 pytest passed**؛ اجرای مجدد محلی همین تعداد را تأیید کرد.
- **92% coverage** با branch coverage گزارش‌شده؛ `compileall` موفق.
- `validate_bundle.py`: PASS.
- بررسی مستقل **95 ورودی Manifest**: صفر فایل مفقود و صفر اختلاف SHA-256.
- بررسی ساختار CSVهای داده: همه ردیف‌ها با تعداد ستون یکسان.
- `pip-audit` و `npm audit` در CI بدون شکست اجرا شدند.

اصلاح مستندسازی: CI اکنون شمار واقعی آزمون‌های اجراشده را در `data/handoff_gate_status.csv` و `RELEASE_STATUS_FA.md` نیز ثبت می‌کند تا عدد تاریخی 275/276 با نتیجه مستقل 279 اشتباه نشود. اجرای تأییدی این اصلاح در commit جدید باید سبز شود.

## محدودیت staging متصل به پروژه زنده

پروژه Supabase با وضعیت کنترلی ACTIVE_HEALTHY دیده می‌شود، اما دسترسی SQL از طریق اتصال Supabase در ChatGPT همچنان با خطای PostgreSQL 28P01 (رمز عبور نامعتبر برای postgres و supabase_read_only_user) رد می‌شود. در نتیجه هنوز امکان خواندن migration history/schema و اجرای آزمون غیرمخرب جداسازی tenant روی staging متصل به پروژه واقعی فراهم نشده است.

هیچ migration روی پروژه زنده اعمال نشده و هیچ داده یا تنظیم production تغییر نکرده است. برای رفع این مانع، اتصال Supabase باید از مسیر تنظیمات Plugins/Connections مجدداً احراز هویت شود؛ رمز عبور دیتابیس را در چت ارسال نکنید.

## گیت بسته‌شدن مرحله ششم

موارد زیر اکنون PASS هستند:

1. تمام Migrationها روی دیتابیس محلی تمیز اعمال شدند.
2. هر سه فایل pgTAP بدون خطا اجرا شدند؛ ۷۱/۷۱ assertion موفق.
3. آزمون جداسازی دو tenant، عضویت غیرفعال، نقش آزمایشگاه، سطح دسترسی RPC و replay با شناسه تکراری موفق شدند.
4. CI شاخه ممیزی سبز است.

**تنها گیت باز:** دسترسی SQL و آزمون‌های غیرمخرب staging روی پروژه Supabase واقعی، پس از رفع خطای احراز هویت.

تا بسته‌شدن این گیت، وضعیت مرحله ششم **IN PROGRESS / NOT RELEASED** باقی می‌ماند؛ مرحله هفتم آغاز نشده و این ممیزی مجوز استفاده production صادر نمی‌کند.
