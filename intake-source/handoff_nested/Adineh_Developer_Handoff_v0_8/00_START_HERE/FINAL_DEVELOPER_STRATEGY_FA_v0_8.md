# راهبرد نهایی تحویل به اکانت برنامه‌نویسی — v0.8

## هدف
اکانت مقصد مسئول پیاده‌سازی GitHub، CI، Supabase، API و لایه‌های داده است؛ تصمیم‌گیری علمی یا اصلاح بی‌سند مدل‌ها در شرح وظایف آن نیست.

## فایل‌هایی که مالک پروژه باید تحویل دهد
1. `Adineh_Developer_Handoff_v0_8.zip` — بسته اصلی برنامه‌نویس.
2. `Adineh_RnD_Continuity_v0_8.zip` — آرشیو کامل تحقیق‌وتوسعه و منابع؛ نسخه‌ای از آن درون بسته برنامه‌نویس نیز قرار دارد.
هر دو را نگه دارید؛ برای جلوگیری از وابستگی به گفت‌وگوی قبلی، فقط به لینک‌های چت تکیه نکنید.

## ترتیب اجرای برنامه‌نویس
### Gate A — مخزن و کیفیت کد
- مخزن خصوصی Git، branch protection، PR، code review و version tags.
- CI: lint، compile، unit tests؛ 114 تست مرجع v0.7 باید پاس بمانند.
- فایل‌های منبع، کد، داده و مهاجرت‌ها versioned باشند؛ فایل‌های secrets هرگز commit نشوند.

### Gate B — Supabase staging
- migrationهای نسخه‌دار و قابل rollback.
- tenant, membership, roles و RLS.
- تست‌های integration برای جلوگیری از خواندن/نوشتن cross-tenant.
- service-role فقط در backend؛ هرگز در مرورگر/اپ کاربر.
- تا اجرای موفق تست زنده، SQL فقط draft است.

### Gate C — provenance و داده
- immutable source snapshot و SHA-256.
- nutrient ontology، unit/basis/digestibility/energy-system validation.
- strain/profile registry با exact variant و version.
- ingredient catalog، ingredient lots، COA/lab/NIR، NULL-not-zero.
- Arian proxy و هشدار آن مطابق تصمیم مالک.

### Gate D — موتورهای مجاز
- تحلیل جیره بدون تغییر خودکار فرمول کاربر.
- LP پیوسته candidate با قیود و mass balance.
- post-rounding validation و independent recomputation.
- API فقط candidate-only؛ وضعیت BLOCKED/INCOMPLETE_PROFILE باید روشن باشد.

### Gate E — پذیرش
- golden tests، API contract tests، RLS integration tests، migration rollback tests.
- تست با داده مصنوعی و سپس داده آزمایشگاهی/فارم.
- گزارش گیت‌ها و artifact hashes قبل از هر release.

## محدوده‌های مسدود
NASEM 14-1 factorial equation، Model 1 و Model 2 برای تولید، Allometry زیستی، realized growth، compensatory growth، profit/economics، robust optimization و ادعای feasibility کارخانه تا بسته‌شدن گیت علمی/داده‌ای مربوط فعال نشوند.

## قواعدی که برنامه‌نویس حق تغییرشان را ندارد
- NASEM minimum و breeder recommendation را میانگین نگیرد.
- Total/AID/SID و ME/AME/AMEn/NE را مخلوط نکند.
- NULL را صفر نگیرد.
- variantهای سویه را alias نکند.
- Arian proxy را پنهان نکند.
- مقادیر ادبیات را COA واقعی lot معرفی نکند.
- داده کارخانه را حدس نزند؛ ورود دستی بعدی مجاز است.
- هیچ موتور research candidate را با تغییر flag به production تبدیل نکند.

## معیار تحویل از اکانت برنامه‌نویس
Repository URL/commit hash، migrationها، RLS test report، OpenAPI implementation، test logs، schema diff، README اجرای local/staging، artifact manifest و فهرست blockers.
