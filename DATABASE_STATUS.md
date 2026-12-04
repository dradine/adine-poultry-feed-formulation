# وضعیت پایگاه داده — 2026-12-04

## پروژه فعال
- Provider: Supabase
- Project ID: `rizjpwmyvxvtbyzcnnvr`
- این پروژه مستقل از سامانه واکسیناسیون و سامانه سلامت/پرورش است.
- هیچ secret یا service-role key در GitHub ذخیره نشده است.

## Migration اعمال‌شده
- نام migration: `initial_schema_v0_9_1`
- نسخه ثبت‌شده Supabase: `20261204152358`
- فایل منبع: `supabase/migrations/20261204000100_initial_schema.sql`
- وضعیت: اعمال موفق و تأیید ساختار live.

## بررسی live
- 23 جدول public؛ هر 23 جدول RLS فعال دارند.
- 31 policy در public.
- 4 trigger برای record_version و updated_at.
- 2 تابع کمکی امنیتی در schema خصوصی.
- 7 پروفایل پایه strain seed شده‌اند (از جمله Arian به‌صورت proxy صریح).
- عضویت tenant و نقش‌ها از طریق tenant_memberships کنترل می‌شوند.
- دسترسی مستقیم کاربر به engine_runs، formula_candidates، formula_lines و audit_events برای نوشتن تعریف نشده؛ این مسیرها backend-only هستند.
- عضویت‌ها فقط برای user_id خود کاربر قابل خواندن است؛ tenantها فقط با عضویت معتبر قابل مشاهده‌اند.

## محدودیت‌ها و گیت‌ها
- RLS live از نظر ساختاری بررسی شده، اما آزمون integration با دو حساب واقعی و اثبات cross-tenant read/write هنوز انجام نشده است.
- Sync endpoint هنوز پیاده‌سازی نشده؛ جدول sync_operations صرفاً ledger/idempotency پایه است.
- requirement_values و ingredient_analyses هنوز داده کامل منبع/محموله ندارند.
- هیچ مقدار تغذیه‌ای ناقص نباید صفر فرض شود.
- service-role key فقط در محیط امن سرور و هرگز در مرورگر.
- تغییرات schema بعدی باید migration افزایشی جدید داشته باشند؛ migration اعمال‌شده را ویرایش یا دوباره اجرا نکن.
