# چک‌لیست تحویل به اکانت دوم و استقرار

## GitHub
- [ ] ZIP را استخراج کن و کل repo را بخوان.
- [ ] pytest -q؛ انتظار 156 PASS.
- [ ] python -m compileall -q src tests reference.
- [ ] مخزن private بساز.
- [ ] .env و secrets را commit نکن.
- [ ] GitHub Actions را سبز کن.
- [ ] branch protection و required checks را فعال کن.

## Supabase staging
- [ ] پروژه staging بساز.
- [ ] migration را بازبینی کن.
- [ ] backup بگیر و migration را فقط روی staging اجرا کن.
- [ ] دو tenant و دو کاربر تستی ایجاد کن.
- [ ] cross-tenant SELECT/INSERT/UPDATE را تست کن.
- [ ] مطمئن شو engine_runs/formula_candidates/formula_lines/audit_events از client قابل نوشتن نیستند.
- [ ] rollback/restore را آزمایش کن.

## API و امنیت
- [ ] API Key داخلی را با secret تصادفی جایگزین کن.
- [ ] قبل از اتصال frontend، Supabase JWT validation و tenant membership check اضافه کن.
- [ ] service_role فقط backend.
- [ ] rate limiting و request-size limits اضافه کن.
- [ ] logs فاقد JWT، API key و داده حساس باشند.

## علمی/محصولی
- [ ] requirement resolver باید source/profile/version/age/sex/weight را بررسی کند.
- [ ] NASEM و breeder recommendation را جدا نگه دار.
- [ ] Arian proxy warning در UI و خروجی PDF بماند.
- [ ] ingredient literature priors از COA واقعی lot جدا باشد.
- [ ] هیچ مدل research-only فعال نشود.
- [ ] داده واقعی فارم و COA پیش از validation زیستی دریافت شود.

## تحویل اکانت دوم
- [ ] repository URL و commit hash
- [ ] CI logs
- [ ] migration execution result
- [ ] RLS integration test report
- [ ] JWT/tenant authorization report
- [ ] OpenAPI JSON
- [ ] فهرست موارد NOT RUN
