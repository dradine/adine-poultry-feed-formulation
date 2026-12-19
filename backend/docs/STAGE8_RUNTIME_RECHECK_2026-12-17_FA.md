# بازبینی زنده استقرار و Supabase — ۲۰۲۶-۱۲-۱۷، پس از ثبت کلید

شاخه بررسی‌شده: `integration/v1.6.3-engine`  
پروژه Railway: `Adineh Broiler Feed Formulation`  
پروژه Supabase: `rizjpwmyvxvtbyzcnnvr`

## نتیجه

این گزارش، وضعیت runtime را پس از آن‌که مالک `SUPABASE_SERVICE_ROLE_KEY` را در Railway وارد و Deploy کرد، با ابزارهای متصل دوباره بررسی می‌کند. این گزارش بر snapshotهای قدیمی‌تر README و ممیزی Stage 8 در موارد متعارض مقدم است.

## Railway

- Environment: `production`.
- API service: `Adineh API`، state=`online`، یک replica در Amsterdam.
- آخرین API deployment: `e912c7d9-3545-4ed4-9794-63247080677e`، status=`SUCCESS`، ساخته‌شده در `2026-12-17T17:15:07Z`.
- آخرین Frontend deployment: `c8ea4e20-d749-4f05-be03-fc0be1b0f9f9`، status=`SUCCESS`، یک replica online.
- API health-checkهای Railway پس از deployment اخیر پاسخ `200 OK` داده‌اند.
- لاگ‌های startup پس از deployment اخیر شامل Application startup complete و Uvicorn listening هستند؛ خطای runtime سطح error در بازه بررسی مشاهده نشد. رکوردهای قدیمی 502 مربوط به deployment پیش از اصلاح/استقرار موفق‌اند و شاهد وضعیت فعلی نیستند.
- در API Variables، نام‌های `SUPABASE_URL`، `SUPABASE_PUBLISHABLE_KEY` و `SUPABASE_SERVICE_ROLE_KEY` موجودند. مقادیر محرمانه در خروجی ابزار redacted هستند؛ مقدار کلید خوانده یا در این سند ذخیره نشده است.
- Frontend فقط `VITE_SUPABASE_URL` و `VITE_SUPABASE_ANON_KEY` (کلید عمومی) و `VITE_API_BASE_URL` دارد؛ هیچ service-role key در نام متغیرهای Frontend دیده نشد.
- محدودیت Free رعایت شده: 1 vCPU، 0.5 GB RAM و sleep-on-idle؛ هیچ upgrade یا پرداختی انجام نشده است.

## Supabase live

- وضعیت پروژه: `ACTIVE_HEALTHY`، PostgreSQL `17.12.0.002`.
- Migration history: 95 رکورد؛ آخرین نسخه `20261217114708`.
- جدول‌های public: 43؛ RLS فعال در 43/43؛ FORCE RLS در 4 جدول.
- Security Advisor: بدون finding در severity=critical و بدون warning گزارش‌شده.
- Health Advisor: بدون warning گزارش‌شده.
- Performance findings: چهار foreign key بدون covering index و 40 مورد unused-index با severity اطلاعاتی. ایندکس‌های unused حذف نشوند مگر query-plan و بار واقعی چنین تصمیمی را توجیه کند.
- Migration افزایشی `20261217131000_stage8_fk_covering_indexes.sql` در شاخه موجود است، اما در migration history زنده وجود ندارد؛ چهار ایندکس آن در live هنوز نصب نشده‌اند.

### شمارش عملیاتی live

| موجودیت | تعداد |
|---|---:|
| tenants | 0 |
| tenant_memberships | 0 |
| inventory_sites | 0 |
| ingredient_lots | 0 |
| ingredient_lot_prices | 0 |
| ingredient_analyses | 0 |
| ingredient_variants | 0 |
| inventory_movements | 0 |
| inventory_reservations | 0 |
| inventory_reservation_batches | 0 |
| ingredient_use_policies | 0 |
| engine_runs | 0 |
| formula_candidates | 0 |

## CI و سورس

- GitHub Actions روی commit ممیزی‌شده `14a9e04959241bb0b77c128112e86230fdfec408`: Root CI و Vendor v1.6.3 هر دو SUCCESS.
- کد فعال backend در `backend/src/adineh/main.py` مسیرهای inventory/variant را دارد؛ stock projection در نبود snapshot معتبر fail-closed است. Multi-Blend و Robust در وضعیت preview/synthetic باقی می‌مانند و نباید بدون adapter عملیاتی و داده server-side تأییدشده باز شوند.
- شاخه، PR #4 Draft و unmerged باقی می‌ماند؛ `production_eligible=false` حفظ می‌شود.

## تصمیم‌های ایمنی و گام‌های قابل انجام

1. ثبت شدن نام متغیر Service Role در Railway تأیید شد، اما چون مقدار redacted است و هیچ tenant/member واقعی وجود ندارد، اتصال privileged از مسیر عملیاتی authenticated هنوز اثبات نشده است.
2. اجرای migration چهار index روی live متوقف می‌ماند تا backup قابل‌بازیابی و restore drill مستقل فراهم شود. ابزار متصل حاضر امکان export/restore backup قابل‌اثبات از پروژه live را ارائه نکرد.
3. هیچ tenant، user، lot، COA، assay، price، policy یا formula مصنوعی در live ساخته نشود؛ این داده‌ها برای آزمون واقعی باید از مالک/آزمایشگاه/مزرعه و با مجوز وارد شوند.
4. گام بعدی قابل اجرا: backup و restore drill در محیط مجاز؛ سپس تطبیق migration history، اعمال migration ایندکس‌ها و re-run Advisor.
5. برای اثبات اتصال و امنیت باید حداقل دو حساب واقعی/مجاز و دو tenant آزمایشی ساخته و cross-tenant read/write، sync retry، idempotency و raceهای inventory آزموده شوند.
6. تکمیل عملیاتی Multi-Blend/Robust، procurement، stock projection و mixing نیازمند API orchestration و UI متصل به snapshotهای immutable از requirement/source/policy/price/lot است؛ آزاد کردن endpointهای synthetic یا پرکردن داده‌های جعلی راه‌حل قابل قبول نیست.

## وضعیت نهایی

Railway deploy و health check موفق‌اند؛ متغیر محرمانه در API Variables ثبت شده؛ Supabase سالم و RLS کامل است. بااین‌حال اتصال privileged در مسیر کاربر واقعی، backup/restore زنده، داده‌های واقعی tenant/lot، آزمون دو tenant و workflowهای procurement/manufacturing هنوز اثبات/تکمیل نشده‌اند.

**Stage 8: IN PROGRESS — NOT PASS برای پذیرش عملیاتی.**  
**Research / Candidate-only؛ `production_eligible=false`.**  
**Stage 9 آغاز نشود.**
