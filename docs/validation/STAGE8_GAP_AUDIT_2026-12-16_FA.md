# ممیزی شکاف‌های مرحله ۸ — ۲۰۲۶-۱۲-۱۶

وضعیت: **IN PROGRESS — NOT PASS**
دامنه: چندجیره‌ای، چندمخلوطی، Robust Formulation، تولید برگه اختلاط، پیش‌بینی موجودی و اتصال عملیاتی.

## خلاصه یافته‌های تأییدشده

### ۱) دارایی‌های موتور v1.6.3
در بسته vendored مسیر `backend/vendor/adineh_v163/package/core_engine/src/adineh/` ماژول‌های زیر وجود دارند:
- `multi_blend.py`: حل مشترک چند فرمول با ظرفیت موجودی/خرید مشترک.
- `multi_scenario.py`: سناریوهای دسترسی/قیمت/مواد اولیه.
- `robust_formulation.py`: حل بازه‌ای قطعی با کران‌های سخت و بدون ادعای احتمالاتی.
- `mixing_sheet.py`: برگه توزین، گردکردن و تطبیق توزین واقعی.
- `stock_projection.py`: پیش‌بینی موجودی و پیشنهاد سفارش.
- `procurement.py`: محاسبه کسری و برنامه خرید.

این فایل‌ها در بسته مرجع وجود دارند؛ وجود کد vendored به‌تنهایی به معنای اتصال آن به محصول، API یا تأیید عملیاتی نیست.

### ۲) تست‌های موتور
تست‌های v1.6.3 شامل سناریوهایی برای:
- Multi-Blend با محدودیت موجودی مشترک؛
- Robust interval و استفاده از کران نامساعد برای حداقل مواد مغذی؛
- رد کردن assay نامنطبق با lot/variant؛
- تولید برگه اختلاط و نمایش residual گردکردن؛
- تطبیق توزین واقعی و تشخیص انحراف؛
- کسری خرید، حداقل سفارش، اندازه بسته و ظرفیت تأمین‌کننده؛
- عدم ادعای احتمال برای سناریوهای قطعی.

محدودیت: بخش قابل توجهی از این آزمون‌ها آزمون واحد توابع بسته vendored هستند و به‌تنهایی اتصال API، پایگاه داده، UI، احراز هویت یا گردش‌کار واقعی را ثابت نمی‌کنند.

### ۳) اتصال API و UI — شکاف مسدودکننده
- در `backend/src/adineh/main.py` مسیرهای inventory وجود دارند: snapshot، sites، movements، reservations، release و consume.
- در همان فایل مسیرهای محصولی برای Multi-Blend، Robust Formulation، stock projection و mixing sheets پیدا نشد.
- `backend/src/adineh/engine_v163_adapter.py` در حال حاضر runtime و مسیر preview فرمولاسیون v1.6.3 را wrap می‌کند؛ wrapperهای سرویس/API برای چهار عملیات فوق در آن مشاهده نشد.
- در `frontend/src/App.tsx` ارجاعی به inventory، mixing، robust، multi-blend یا مسیر inventory API پیدا نشد. در نتیجه UI محصول این قابلیت‌ها را هنوز در گردش‌کار قابل استفاده ارائه نمی‌کند.

### ۴) موجودی — پیاده‌سازی زیرساختی موجود، اما هنوز کامل نیست
Migrationهای:
- `20261215230402_stage8_inventory_ledger.sql`
- `20261215233049_stage8_inventory_fk_indexes.sql`

جداول tenant-scoped، ledger تغییرناپذیر، reservation، idempotency key، قفل ردیف lot با `FOR UPDATE`، محدودیت موجودی آزاد، کنترل وضعیت lot/COA/expiry، RLS و RPCهای service-role-only را تعریف می‌کنند. APIهای مربوط نیز در backend موجودند.

شکاف‌های باقی‌مانده:
- آزمون واقعی PostgreSQL با دو تراکنش هم‌زمان برای reserve/adjustment/consume هنوز از تست‌های موجود اثبات نشده است؛ تست فعلی inventory عمدتاً schema/API contract و بررسی ایستای migration است.
- تخصیص خودکار FEFO بین lotها و گردش‌کار انتخاب lot برای تولید در API محصولی دیده نشد.
- snapshot موجودی هنوز به محاسبه Multi-Blend/stock projection متصل نشده است.
- تاریخ انقضا در موجودی ثبت و برای رزرو کنترل می‌شود؛ ولی چرخه کامل هشدار انقضا/مصرف FEFO و تطبیق برنامه تولید با موجودی اثبات نشده است.

## ماتریس وضعیت

| حوزه | کد موتور | API محصولی | UI | اثبات یکپارچه |
|---|---|---|---|---|
| Multi-Blend | موجود در vendor | مشاهده نشد | مشاهده نشد | ناکافی |
| Robust Formulation | موجود در vendor | مشاهده نشد | مشاهده نشد | ناکافی |
| Mixing sheets | موجود در vendor | مشاهده نشد | مشاهده نشد | ناکافی |
| Stock projection / procurement | موجود در vendor | مشاهده نشد | مشاهده نشد | ناکافی |
| Inventory ledger/reservations | migration و backend موجود | موجود | مشاهده نشد | تست staging هم‌زمانی لازم |

## برنامه اصلاحی مرحله ۸

1. ساخت adapterهای محدود و typed برای Multi-Blend، Robust Formulation، mixing sheet و stock projection؛ عدم عبور payload خام یا provenance تأییدنشده به موتور.
2. تعریف schemaهای درخواست/پاسخ با اعتبارسنجی tenant، currency، unit، ingredient/variant/lot، profile و run_mode.
3. افزودن routeهای نسخه‌دار preview/scenario و operational فقط پس از اعتبارسنجی داده و provenance؛ حالت scenario هرگز production eligible نشود.
4. اتصال stock projection به snapshot موجودی tenant/site و جلوگیری از تلقی snapshot کهنه به‌عنوان موجودی قطعی.
5. طراحی تخصیص FEFO و رزرو اتمیک lotها؛ مصرف واقعی فقط از reservation فعال و منطبق با فرمول/بچ.
6. افزودن UI فارسی RTL برای ساخت چند جیره، اجرای چندمخلوطی، نمایش کران‌های robust، برگه توزین و موجودی/کسری.
7. افزودن تست‌های integration و PostgreSQL concurrency، tenant isolation، idempotency، stale snapshot، unit conversion، infeasibility و rounding reconciliation.
8. اجرای CI کامل و staging E2E؛ تا پیش از آن Stage 8 بسته نمی‌شود.

## قاعده انتشار
این ممیزی هیچ‌یک از قابلیت‌های مذکور را برای تولید خوراک یا استفاده تجاری تأیید نمی‌کند. وضعیت release همچنان Research/Beta و NO-GO برای production باقی می‌ماند.

## تأیید مستقیم staging در ۲۰۲۶-۱۲-۱۶

- فهرست مهاجرت‌های Supabase پروژه متصل نشان می‌دهد هر دو migration موجودی `20261215230402` و `20261215233049` روی پایگاه داده اعمال شده‌اند.
- بررسی `pg_proc` نشان داد هر پنج RPC موجودی در schema عمومی ثبت شده‌اند؛ نقش `authenticated` مجوز EXECUTE ندارد و `service_role` مجوز دارد.
- بررسی `pg_class/pg_policies` نشان داد RLS برای هر سه جدول `inventory_sites`، `inventory_movements` و `inventory_reservations` فعال است و هرکدام یک policy خواندن tenant membership دارند. FORCE ROW LEVEL SECURITY فعال نیست؛ این موضوع در طراحی فعلی باید با مالکیت و مسیرهای service-role دوباره بازبینی شود، نه اینکه به‌تنهایی به‌عنوان نقص قطعی تلقی شود.
- این بررسی‌ها read-only بوده‌اند؛ هیچ رکورد عملیاتی یا تراکنش آزمایشی در پایگاه داده تولید/متصل ایجاد یا تغییر داده نشده است. در نتیجه هم‌زمانی واقعی هنوز اثبات نشده است.

## یافته کدریویو تکمیلی — Multi-Blend operational availability

در `solve_multi_blend()` ورودی‌های `stock_kg` و `max_purchase_kg` به‌صورت اختیاری تعریف شده‌اند. قید موجودی مشترک فقط برای کلیدهایی ساخته می‌شود که در یکی از این دو mapping آمده باشند. در نتیجه در `run_mode="OPERATIONAL"` اگر هر دو mapping خالی/ناقص باشند، برای مواد اولیه فاقد کلید، سقف موجودی/خریدی در LP اعمال نمی‌شود و حل‌کننده می‌تواند مصرف نامحدود ضمنی را فرض کند. این رفتار برای یک API عملیاتی قابل قبول نیست.

**اصلاح لازم پیش از اتصال API:** در حالت OPERATIONAL باید برای تک‌تک مواد اولیه استفاده‌شده، snapshot معتبر و تازه موجودی و سقف خرید/تأمین‌کننده یا اعلام صریح «عدم امکان خرید» وجود داشته باشد؛ کلیدهای مفقود نباید به معنی ظرفیت نامحدود تفسیر شوند. علاوه بر آن، snapshot باید site/tenant/variant/lot-bound باشد و پس از حل، هنگام رزرو اتمیک دوباره کنترل شود. برای SCENARIO می‌توان مقادیر فرضی را پذیرفت، اما خروجی باید صریحاً غیرعملیاتی بماند.
