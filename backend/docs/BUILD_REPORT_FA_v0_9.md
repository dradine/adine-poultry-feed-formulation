# گزارش ساخت کد آدینه v0.9

## خروجی ساخته‌شده
یک مخزن starter مستقل برای API و موتورهای عمومی candidate-only ساخته شده است:
- FastAPI + Pydantic v2
- تحلیل جیره بدون تغییر فرمول ورودی
- حل پیوسته least-cost LP با SciPy/HiGHS
- validator مستقل برای objective، mass balance، bounds، nutrient supply و metadata
- اعتبارسنجی مجدد فرمول گرد‌شده
- provenance برای پروفایل، مواد اولیه، قیمت و requirement rows
- جداسازی evidence policy: NASEM minimum، breeder recommendation و farm target
- قفل Proxy آرین: Ross 308 با acknowledgement، source version/hash و هشدار خروجی
- migration اولیه Supabase با RLS و composite tenant FKs
- GitHub Actions، Dockerfile، OpenAPI و CLI

## نتایج آزمون
- ۱۱۴ آزمون مرجع v0.7 موفق.
- ۴۲ آزمون جدید MVP و static migration موفق.
- مجموع: ۱۵۶ PASS، صفر FAIL.
- پوشش کد package برابر ۸۶٪؛ compileall، OpenAPI export و editable install موفق.
- هر دو مثال synthetic از CLI اجرا شدند.
- مثال LP یک candidate ساخت و independent validator خروجی گرد‌شده را تأیید کرد؛ status همچنان CANDIDATE_NOT_APPROVED است.

## محدودیت‌های واقعی
Codex CLI، Docker Engine و PostgreSQL/Supabase زنده در این محیط در دسترس نبودند؛ بنابراین:
- migration واقعاً روی Supabase اجرا نشده؛
- RLS cross-tenant به‌صورت integration test اجرا نشده؛
- Docker image build نشده؛
- Supabase JWT integration وجود ندارد؛ API Key فقط برای staging داخلی است؛
- requirement resolver هنوز از پروفایل/سن/وزن به استاندارد تأییدشده query نمی‌کند؛ هشدار REQUIREMENT_SCOPE_NOT_RESOLVED صادر می‌شود؛
- داده واقعی COA یا فارم برای validation استفاده نشده است.

## حکم
این کد برای تحویل به اکانت دوم جهت بازبینی، push به GitHub private و شروع Supabase staging آماده است. هنوز production-ready نیست و نباید به‌عنوان موتور تجاری توصیه جیره عرضه شود.
