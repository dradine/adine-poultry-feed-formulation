# محدودیت‌های امنیتی و استقرار نسخه ۰٫۹

## احراز هویت API
در این نسخه `X-API-Key` فقط برای محیط staging/internal استفاده شده است. این مکانیزم، احراز هویت کاربر Supabase و مجوز tenant را جایگزین نمی‌کند. قبل از اتصال frontend عمومی، باید JWT صادرشده توسط Supabase Auth در backend اعتبارسنجی شود و tenant از عضویت واقعی کاربر استخراج شود؛ tenant_id نباید از ورودی کاربر قابل جعل باشد.

## Supabase
Migration شامل RLS و سیاست‌های محدودکننده است، اما در این محیط PostgreSQL/Supabase زنده در دسترس نبود. تست‌های migration فعلی static checks هستند. اکانت مقصد باید:
- migration را فقط در staging اجرا کند؛
- دو tenant و دو کاربر ایجاد کند؛
- read/write cross-tenant را آزمایش کند؛
- دسترسی client به engine_runs/formula_candidates/formula_lines/audit_events را رد کند؛
- migration rollback و restore را بررسی کند.

## کلیدها
- `.env` و service-role key هرگز commit نشوند.
- service-role فقط در backend secret store نگهداری شود.
- کلید API داخلی rotate شود.
- logها نباید کلید، JWT یا داده حساس COA را ثبت کنند.

## دامنه علمی
این API خودش از دیتابیس نیازهای سویه/فاز را واکشی یا تأیید نمی‌کند. درخواست، requirement rows را از caller دریافت می‌کند و هشدار `REQUIREMENT_SCOPE_NOT_RESOLVED` می‌دهد. قبل از release باید requirement resolver از profile/version/age/sex/weight به رکوردهای تأییدشده و منبع‌دار متصل شود.
