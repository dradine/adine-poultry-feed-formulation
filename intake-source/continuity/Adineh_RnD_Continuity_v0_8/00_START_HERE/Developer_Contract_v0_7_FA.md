# قرارداد فنی توسعه‌دهنده آدینه — v0.7

## 1. مأموریت

پیاده‌سازی زیرساخت و هسته‌های عمومی تحلیل/فرمولاسیون به‌صورت candidate-only. برنامه‌نویس حق ندارد ابهام علمی، واحد، سویه، منبع یا دامنه مدل را با حدس پر کند.

## 2. اصول غیرقابل مذاکره

1. هر مقدار تغذیه‌ای باید nutrient_id، unit، basis، digestibility_system، energy_system، source_version، locator و scope داشته باشد.
2. NULL یعنی داده ناشناخته؛ هرگز NULL را صفر فرض نکن.
3. Total، AID، SID و digestible عمومی را یکی نکن.
4. ME، AME، AMEn و NE را بدون تبدیل مستند و معتبر مخلوط نکن.
5. NASEM minimum و breeder recommendation دو کلاس شواهد مستقل‌اند؛ میانگین‌گیری خودکار ممنوع.
6. پروفایل سویه/لاین/variant نسخه‌دار باشد. Ross308، Ross308 AP، Cobb500، Cobb800، Hubbard عمومی، Hubbard Efficiency Plus، Arbor Acres Plus و Arbor Acres Plus S را ادغام نکن.
7. Arian proxy باید `is_proxy=true`، شناسه منبع Ross، هشدار و تأیید کاربر داشته باشد.
8. موتور تحلیل جیره ورودی کاربر را خودکار اصلاح نمی‌کند.
9. خروجی LP فقط candidate است؛ بعد از rounding باید دوباره اعتبارسنجی شود.
10. هیچ جیره‌ای بدون independent validation و تأیید انسانی منتشر نشود.

## 3. محدوده مجاز شروع کدنویسی

- source/version registry و hash snapshots
- nutrient ontology و validation لایه واحد/مبنا
- strain/profile registry و importerهای نسخه‌دار
- import و audit trail مواد اولیه و COA
- موتور تحلیل جیره موجود (بدون تغییر فرمول)
- LP پیوسته candidate با قیود min/max و mass balance
- API و Supabase schema در محیط staging، با RLS test
- ثبت کامل input/output snapshot و test logs

## 4. ممنوع تا بسته‌شدن گیت علمی

- استفاده تولیدی از NASEM14-1 factorial equation
- استفاده تولیدی از Model 2 (تابع candidate برای آزمون و بازتولید Table 9 مجاز است)
- فعال‌سازی allometry و خروجی ترکیب بدن
- استفاده تولیدی از Model 1 فاکتوریل
- تعمیم Hubbard عمومی به Efficiency Plus
- تعمیم Ross308 research به Ross308 AP بدون منبع
- پیش‌بینی عملکرد واقعی، جبران رشد یا سود بدون داده فارم
- robust optimization بدون توزیع و covariance واقعی
- ادعای feasibility کارخانه بدون داده کارخانه

## 5. معیار پذیرش

- 114 آزمون مرجع v0.7 باید PASS بماند.
- 616 مقدار NASEM14-1 و 110 مقدار NASEM14-3 باید با فایل مرجع و script مستقل قابل بازتولید باشند.
- هیچ خطای unit/basis/energy-system یا missing-as-zero مجاز نیست.
- cross-tenant read/write در Supabase باید با RLS integration tests رد شود.
- همه خروجی‌ها versioned، reproducible و دارای source snapshot hash باشند.
- هر formula candidate بعد از rounding با validator مستقل کنترل شود.

## 6. تحویل برنامه‌نویس

کد، migrationها، OpenAPI، test report، schema diff، source snapshot hashes، README اجرای محلی و staging، و گزارش گیت‌های باز باید تحویل شوند. هیچ گیت علمی با تغییر status در UI بسته نمی‌شود؛ فقط با مدرک و آزمون.
