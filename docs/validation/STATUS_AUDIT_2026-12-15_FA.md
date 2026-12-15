# ممیزی وضعیت پروژه آدینه — ۱۵ دسامبر ۲۰۲۶

## مبنای بررسی
- مخزن: `dradine/adine-poultry-feed-formulation`
- شاخه کاری: `fix/precision-aware-batch-validation-2026-12-10`
- HEAD بررسی‌شده پیش از این سند: `bb6af5d9e21f5de036c757d984e221e72e54b173`
- PR: #6، باز و Draft؛ ادغام نشده است.
- Base فعلی PR: `integration/v1.6.3-engine` (نه `main`).
- آخرین Root CI روی HEAD فوق: run `49414559400`، SUCCESS؛ jobهای archive/scientific asset integrity، backend/API image و frontend/PWA/offline browser همگی موفق.
- آخرین Vendor workflow روی همان HEAD: run `49414551180`، SUCCESS؛ jobهای Supabase local migration check و vendor/test موفق.
- CI موفق، فقط آزمون‌های خودکار روی همان commit را تأیید می‌کند؛ تأیید علمی/میدانی یا مجوز production نیست.

## اصلاحات و قابلیت‌های قابل مشاهده در شاخه
- اعتبارسنجی مستقل پس از گردکردن بچ و تفکیک `PASS_MASS_ONLY` از قبولی تغذیه‌ای.
- هم‌راستاسازی تحلیل مواد مغذی و هزینه با inclusion گرد‌شده، همراه با نگهداری خروجی خام برای ردیابی.
- fail-closed برای مبناها و سیستم‌های انرژی/هضم‌پذیری ناسازگار؛ unknown nutrient به‌عنوان صفر فرض نمی‌شود.
- محافظت در برابر پروفایل‌های مکمل `added_supplement_specs` تا زمان پیاده‌سازی دوزدهی premix.
- رجیستری نسخه موتور و preflight برای جلوگیری از اجرای نسخه ثبت‌نشده/blocked.
- اصلاح نگاشت basis و digestibility در مسیر مستقل Indian River با آزمون رگرسیون.
- تفکیک بانک پژوهشی مواد اولیه از مواد واجد شرایط حل‌گر؛ ۹ variant کنجاله سویا و داده‌های پژوهشی همچنان solver-ineligible هستند.
- کنترل manifest، ZIP، overlay و مهاجرت‌ها در CI.

## محدودیت‌ها و موانع باقیمانده
1. داده‌های عملیاتی واقعی lot-level شامل COA/assay معتبر برای مواد و مکمل‌ها هنوز باید ثبت و تأیید شوند؛ fixture مصنوعی جایگزین داده آزمایشگاهی نیست.
2. PriceBook واقعی، تاریخ‌دار و متصل به lot/شرایط تحویل برای تمام مواد منتخب وجود ندارد؛ قیمت‌های عمومی فقط سناریوی حساسیت‌اند.
3. پروفایل‌های نیازمندی سویه × جنس × سن × وزن بازار هنوز کامل و approved نیستند. سناریوهای LP چند سویه از ماتریس مصنوعی استفاده می‌کنند و اعتبار جیره تجاری را اثبات نمی‌کنند.
4. adapter اختصاصی/تأیید basis برای Hubbard Efficiency Plus، Arian و Indian River باید در دامنه‌های مربوط تکمیل و جداگانه اعتبارسنجی شود؛ عدم fallback ضمنی برای Ross 308 AP، Ross 708 و Hubbard EDGE حفظ شود.
5. مدل کامل premix، ویتامین/مینرال/آنزیم، غلظت، دوز، حداقل توزین و اعتبارسنجی پس از گردکردن هنوز مانع تولید است.
6. آزمون واقعی staging با احراز هویت، دو tenant، RLS، persistence، API/UI و outbox/offline sync هنوز باید اجرا شود. CI migration روی Supabase محلی تازه، معادل migration روی پروژه زنده نیست.
7. آزمون کارخانه‌ای با گام باسکول، اندازه بچ، ترتیب افزودن، میکرودوزینگ، یکنواختی اختلاط و نمونه‌برداری لازم است.
8. اعتبارسنجی مستقل فارم با داده طولی و holdout، و تأیید متخصص تغذیه طیور لازم است.
9. آزمون پذیرش روی دستگاه واقعی (به‌ویژه Safari/iOS و Android)، استقرار staging/production، observability و بار واقعی هنوز گیت‌های جداگانه‌اند.

## تصمیم انتشار
- وضعیت CI/بسته vendor در HEAD بررسی‌شده: PASS.
- وضعیت علمی/داده‌ای و پذیرش میدانی: INCOMPLETE.
- وضعیت انتشار: **RESEARCH/BETA — PRODUCTION NO-GO**.
- `production_eligible=false` باید حفظ شود.
- موتور قدیمی حذف نشود.
- هیچ migration روی Supabase زنده و هیچ ارتقای approval/solver eligibility صرفاً بر اساس CI انجام نشود.
- PR #6 تا بستن گیت‌های علمی، داده‌ای، staging و کارخانه‌ای Draft بماند.

## ترتیب کار بعدی
1. تکمیل و بازبینی مستقل پروفایل‌های breeder برای هر سویه/جنس/فاز/وزن با source locator، واحد، basis، energy system و digestibility system.
2. تکمیل ماتریس مواد و مکمل‌ها با داده هم‌lot و سیاست مصرف منبع‌دار.
3. پیاده‌سازی premix/microdosing و آزمون مستقل حل‌گر و validator.
4. ساخت PriceBook تاریخ‌دار و سناریوهای اقتصادی مبتنی بر داده قابل ردیابی.
5. اجرای staging E2E با دو tenant و آزمون قطع/وصل آفلاین.
6. آزمون کارخانه و holdout فارم، سپس بازبینی مستقل و تصمیم release.

این سند یک checkpoint ممیزی است و ادعای رفع گیت‌های باز را ندارد.
