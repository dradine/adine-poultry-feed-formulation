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


## بازآزمایی اتصال staging و بستن گیت دیتابیس — ۱۶ دسامبر ۲۰۲۶

این بخش وضعیت قبلی خطای 28P01 را به‌روزرسانی می‌کند. پس از برقراری خواندن مستقیم SQL مشخص شد پروژه متصل پنج migration عقب‌تر از زنجیره فعلی CI بوده است؛ مشکل فعلی از خاموش بودن پروژه یا قطع اتصال حساب نبود. پنج migration زیر، به‌ترتیب و با موفقیت روی پروژه staging متصل اعمال شدند:

1. `20261210153000_register_adineh_engine_versions_0_10_3_v163_preview`
2. `20261210160000_sync_ingredient_catalog_with_v163_bank`
3. `20261210170000_enrich_evonik_2025_soybean_46_statistics`
4. `20261211120000_cobb800_and_aviagen_2025_source_corrections`
5. `20261215170000_harden_engine_candidate_tenant_lot_guards`

### نتیجه ممیزی مستقیم staging

- Migration history: **۸۵ رکورد** پس از هم‌ترازی.
- جدول‌های public: **۳۶/۳۶ دارای RLS**.
- جدول‌های فهرست‌شده در گیت مرحله ۶: **۳۲/۳۲ دارای RLS**.
- جدول‌های حساس مورد انتظار: **۲۱/۲۱ دارای policy**.
- RPC ذخیره اجرای موتور و RPC محافظ sync هر دو موجود و `SECURITY INVOKER` هستند؛ اجرای مستقیم برای `anon` و `authenticated` رد و برای `service_role` مجاز است.
- Trigger عضویت actor روی `sync_operations` فعال است.
- Supabase Security Advisor و Health Advisor هیچ finding برنگرداندند.
- سه engine identity جدید همچنان `blocked` هستند؛ پروفایل Cobb800 و ۷۸ ردیف نیازمندی و ۵۷ ردیف supplement در وضعیت `draft` باقی مانده‌اند. این migrationها مجوز solver یا production ایجاد نکردند.

### آزمون‌های رفتاری غیرمخرب staging

آزمون‌ها در تراکنش‌های rollback اجرا شدند و پس از پایان، تعداد tenant، membership، lot، assay، sync operation، engine run، candidate و audit event آزمایشی همگی صفر بود.

- جداسازی خواندن lot بین دو tenant با نقش `authenticated` و claimهای آزمایشی: PASS.
- رد عضو غیرمجاز و عضو غیرفعال پیش از sync replay: PASS.
- replay توسط همان actor و رد replay توسط actor دیگر: PASS.
- رد INSERT مستقیم sync توسط actor غیرعضو از طریق trigger: PASS.
- رد persistence برای actor غیرعضو/غیرفعال و رد candidate توسط lab technician؛ عبور analysis مجاز lab technician از role gate: PASS.
- رد lot متعلق به tenant دیگر در candidate و رد lot فاقد assay تأییدشده: PASS.
- ثبت analysis موفق همراه audit event و جلوگیری از UPDATE/DELETE روی engine run: PASS.
- آزمون pgTAP کاتالوگ و CI محلی پاک در run `49623175840`: سه فایل، **۷۱/۷۱ assertion موفق**؛ هر چهار job اصلی CI موفق.

### مرز تأیید باقی‌مانده

**گیت مستقیم دیتابیس و امنیت SQL مرحله ۶: PASS.** اما کل مرحله ششم هنوز بسته نیست؛ موارد زیر همچنان نیازمند آزمون مستقل‌اند:

1. E2E با دو کاربر و دو JWT واقعی در دو tenant مستقل؛ آزمون فعلی claim را در تراکنش SQL شبیه‌سازی کرده و JWT واقعی نیست.
2. upload/read واقعی COA از Storage API با دو tenant و نقش‌های مجاز/غیرمجاز؛ در این بازآزمایی فقط bucket خصوصی، محدودیت MIME/حجم و policyهای Storage بررسی شدند.
3. conflict و tombstone و replay پس از لغو عضویت با دو دستگاه/کلاینت واقعی.
4. آزمون هم‌زمانی race بین تغییر assay cohort، قیمت و اجرای formulation و رد snapshot کهنه.
5. offline/outbox و reconnect روی دستگاه واقعی iOS/Safari و Android.
6. اعتبارسنجی feed-mill و امضای مستقل علمی/عملیاتی.

بنابراین **Stage 6 = IN PROGRESS** تا بسته‌شدن این موارد؛ **Production = NO-GO**. مرحله ۷ هنوز شروع نشده و نباید پیش از بسته‌شدن گیت‌های مرحله ۶، تکمیل‌شده فرض شود.


## آزمون‌های تکمیلی sync، Storage policy و هم‌زمانی — ۱۶ دسامبر ۲۰۲۶

پس از ثبت بازآزمایی اولیه، آزمون‌های تراکنشی دیگری نیز روی staging انجام شد:

- Sync conflict: عملیات upsert با `base_version` کهنه به‌درستی `conflict` شد و وضعیت conflict در outbox ثبت شد.
- Tombstone: حذف منطقی lot با نسخه صحیح اعمال شد؛ `deleted_at` ثبت و `record_version` افزایش یافت.
- Tombstone replay: replay همان operation توسط همان actor پاسخ قبلی را برگرداند و نسخه/زمان حذف دوباره تغییر نکرد.
- Revoked membership: پس از غیرفعال‌کردن عضویت، replay همان operation رد شد؛ guard پیش از idempotency lookup اجرا شد.
- Storage RLS در سطح جدول `storage.objects` با نقش و claim شبیه‌سازی‌شده: owner مجاز به INSERT در مسیر tenant خود، viewer غیرمجاز به INSERT، tenant دیگر فاقد SELECT، viewer عضو همان tenant مجاز به SELECT؛ UPDATE به علت نبود policy مجاز نبود و DELETE مستقیم SQL توسط trigger محافظ Storage رد شد.
- آزمون هم‌زمانی: دو فراخوانی هم‌زمان ثبت قیمت و یک فراخوانی بازبینی assay روی یک lot واحد اجرا شدند. هر سه موفق شدند و قفل ردیف lot آن‌ها را سریالی کرد؛ دو بازه قیمت بدون هم‌پوشانی ثبت شد و دقیقاً یک قیمت فعال باقی ماند. assay نیز approved شد و audit event ثبت شد.

همه fixtureهای این آزمون‌ها پاک شدند؛ post-check تعداد رکوردهای آزمایشی در auth.users، tenants، memberships، lots، assays، prices، sync_operations، storage.objects، engine_runs و audit_events را **صفر** نشان داد.

**محدودیت مهم:** آزمون Storage فوق، RLS دیتابیسی را با claim شبیه‌سازی کرد؛ upload/download واقعی از Storage HTTP API انجام نشد. آزمون هم‌زمانی نیز race بین قیمت و assay را پوشش داد، نه اجرای واقعی formulation در همان لحظه و رد snapshot منقضی. بنابراین گیت‌های واقعی JWT، Storage API، race مربوط به formulation و دستگاه offline همچنان بازند.
