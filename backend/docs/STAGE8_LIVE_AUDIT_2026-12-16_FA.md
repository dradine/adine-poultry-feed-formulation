# ممیزی زنده و تصمیم گیت مرحله ۸ — ۲۰۲۶-۱۲-۱۶

وضعیت: **IN PROGRESS — NOT PASS**. مرحله ۹ شروع نشود و `production_eligible=false` حفظ شود.

## مرجع کد و CI

- شاخه: `integration/v1.6.3-engine`
- HEAD بررسی‌شده: `3d073dec88ba4a3fd7109bc1dfca1927cd31f439`
- Root CI run `49846284121`: موفق؛ Backend **890 passed**، Frontend/Vitest **60 passed**، Playwright **2 passed**؛ build/API image و PWA موفق.
- Vendor run `49846283889`: موفق؛ Backend **890 passed** و vendor/isolated **5 passed**.
- Stage 8 local Supabase run `49846300813`: job دیتابیس محلی موفق؛ اجرای migrationها و seedها روی DB پاک و pgTAP با پیام **All tests successful** تمام شد.
- اجرای قدیمی‌تر DB run `49846283962` شکست خورد؛ job log نشان می‌دهد شکست در مرحله start local Supabase services رخ داده و migration/pgTAP اجرا نشده‌اند. این شکست با اجرای بعدی موفق جایگزین شده، اما از تاریخچه حذف نمی‌شود.
- Root CI run `49846300958` نیز Backend و Frontend/PWA موفق داشت؛ artifact archive/scientific integrity موفق بود.
- شواهد فوق build و تست‌های تعریف‌شده را تأیید می‌کنند، نه تکمیل قابلیت محصولی یا کارکرد عملیاتی در فارم.

## اتصال واقعی Supabase — فقط خواندنی

پروژه `dradinehvand feed` با ref `rizjpwmyvxvtbyzcnnvr` در وضعیت `ACTIVE_HEALTHY` و PostgreSQL 17.12 است. هیچ DDL، migration یا تغییر داده‌ای روی دیتابیس زنده اجرا نشده است.

### Schema و داده

- جداول canonical زنده: `inventory_sites`، `inventory_movements`، `inventory_reservations` و `ingredient_lots`.
- تاریخ‌های lot در schema زنده `received_date` و `expiry_date` هستند.
- `ingredient_catalog` شامل **65** رکورد است.
- جدول `ingredient_variants` وجود ندارد؛ در `ingredient_lots` نیز `variant_id` وجود ندارد و فقط `ingredient_id` به `ingredient_catalog` متصل است. بنابراین FK lot-to-variant و هویت canonical واریانت موجود نیست.
- شمار رکوردهای فعلی: lots **0**، inventory sites **0**، movements **0**، reservations **0**. خالی بودن جدول‌ها اثبات‌کننده کارکرد عملیاتی یا concurrency نیست.
- نام‌های قدیمی/ناسازگار `feed_mill_sites`، `received_on` و `expires_on` در schema زنده مشاهده نشدند.

### RPC و دسترسی

پنج RPC زنده موجودند:
- `adineh_create_inventory_site`
- `adineh_record_inventory_movement`
- `adineh_reserve_inventory_stock`
- `adineh_release_inventory_reservation`
- `adineh_consume_inventory_reservation`

امضاهای آن‌ها بر مبنای tenant و actor هستند؛ رزرو زنده فقط single-lot است. ثبت movement ورودی `p_notes` دارد و `p_metadata` ندارد. رزرو، آزادسازی و مصرف از شناسه reservation استفاده می‌کنند.

تمام پنج تابع در دیتابیس زنده `SECURITY DEFINER` با مالک postgres و `search_path=pg_catalog` هستند. بررسی privilege نشان داد `anon` و `authenticated` مجوز EXECUTE ندارند و `service_role` مجاز است. توابع نقش actor را از عضویت فعال tenant بررسی می‌کنند. این پیکربندی با مدل backend/service-role سازگار به نظر می‌رسد، اما جایگزین بازبینی مستقل بدنه توابع، آزمون actor spoofing و آزمون cross-tenant نیست.

RLS روی چهار جدول inventory و lot فعال است. policyهای SELECT برای authenticated با شرط `private.adineh_is_tenant_member(tenant_id)` تعریف شده‌اند؛ مسیر نوشتن مستقیم authenticated در policyها تعریف نشده و مسیر RPC backend است. هنوز آزمون دو tenant واقعی با داده‌های مجزا اجرا نشده است.

## وضعیت منفی‌های مرحله ۸

1. **Variant registry و FK lot-to-variant — باز/مسدودکننده:** registry و FK در DB زنده وجود ندارند. ساخت آن بدون تعریف دقیق شناسه و نگاشت 41 variant بانک ایران، seed حدسی و خطرناک خواهد بود.
2. **Atomic multi-lot FEFO — باز/مسدودکننده:** RPC زنده single-lot است. رزرو چند lot با چند RPC مستقل اتمیک نیست؛ backend به‌درستی FEFO را با `FEFO_ALLOCATION_NOT_DEPLOYED` مسدود می‌کند.
3. **Multi-Blend و Robust عملیاتی — باز:** endpointهای موجود فقط development scenario و fixture مصنوعی‌اند؛ adapter داده lot/COA معتبر و snapshot عملیاتی ندارند.
4. **Stock projection و procurement — باز:** تا variant registry، تنظیمات تأییدشده و داده‌های خرید معتبر، projection باید fail-closed بماند. lead time، safety stock، pack size، inbound delivery و supplier caps تأییدشده هنوز به جریان عملیاتی وصل نشده‌اند.
5. **Inventory UI فارسی — باز:** گردش کامل محل، lot، ledger، reservation، FEFO و موجودی در UI محصولی تأیید نشده است.
6. **Mixing sheets — باز:** workflow کامل batch، ترتیب توزین، تلورانس، وزن واقعی و reconciliation در محصول تأیید نشده است.
7. **Concurrency/idempotency — باز:** تست race واقعی PostgreSQL برای دو رزرو هم‌زمان، رقابت adjustment-out با reserve، consume/release و idempotency تحت رقابت هنوز لازم است.
8. **Cross-tenant و stale snapshot — باز:** policyها مشاهده شده‌اند، اما آزمون integration با دو tenant و رد snapshot منقضی/متغیر کامل نشده است.
9. **Migration drift — تا حدی اصلاح‌شده در Git، هنوز گیت deploy:** دو migration canonical زنده بازیابی شده و migration بعدی در branch به compatibility gate تبدیل شده است. با این حال هیچ migration روی DB زنده اجرا نشده و قبل از deploy باید زنجیره migration و RPCها با schema زنده در محیط staging قابل‌بازتولید تأیید شوند.

## نکات ایمنی و تصمیم

- هیچ migration یا DDL روی Supabase زنده اجرا نشد.
- هیچ رزرو یا حرکت موجودی آزمایشی در داده زنده ایجاد نشد.
- هیچ stockout date، خرید پیشنهادی یا تخصیص چند lot از داده ناقص ساخته نشد.
- تا تکمیل registry/FK، atomic batch FEFO، API عملیاتی، UI، procurement، mixing-sheet و آزمون‌های race/cross-tenant/stale-snapshot، تأیید نهایی مرحله ۸ صادر نمی‌شود.
- **موافقت نهایی برای عبور مرحله ۸: صادر نمی‌شود.** بخش‌های فعلی کد و CI موفق‌اند، اما مرحله محصولی/عملیاتی کامل نیست.
