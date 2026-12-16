# checkpoint مرحله ۸ — ۲۰۲۶-۱۲-۱۶

وضعیت: **IN PROGRESS — NOT PASS — مرحله ۹ شروع نشود**

## شواهد آزمون موفق روی commit 380fd8669f8011736ee371f4730da9e8bf65c91e

- Root CI:
  - Backend: **873 passed**؛ compileall موفق.
  - Frontend/Vitest: **60 passed در ۷ فایل**.
  - Playwright: **۲ آزمون E2E موفق**؛ بارگذاری HiGHS WASM و حل LP در مرورگر.
  - Supabase local reset: همه migrationها و seedهای موجود اعمال شدند.
  - pgTAP: **۱۲ آزمون موفق** در stage8_inventory_schema.test.sql.
- Vendor validation:
  - ZIP integrity موفق.
  - تطبیق manifest: ۲۷۵ فایل root، ۱۹۹ فایل core؛ ۵۴ ماژول runtime.
  - Runtime compileall و **۸۷۳ آزمون موفق**.
  - بانک مواد اولیه ایران: **۵ آزمون موفق**.
- این شواهد فقط برای SHA فوق معتبرند؛ هر commit جدید باید مجدداً CI کامل را طی کند.

## اصلاحات ثبت‌شده در مرحله ۸

- مهاجرت NASEM hash با ترتیب اجرای migration پیش از seed سازگار شد.
- گردش موجودی شامل feed-mill site، ledger تغییرناپذیر، reservation، FEFO، release و consume اتمیک در migration اضافه شد.
- تاریخ رزرو FEFO آینده رد می‌شود و lotهایی که هنوز دریافت نشده‌اند وارد تخصیص نمی‌شوند.
- idempotency مصرف و تطبیق دقیق site/lot/reservation تقویت شد.
- snapshot موجودی تاریخچه reservationهای RELEASED/CONSUMED را نگه می‌دارد ولی فقط ACTIVE را از موجودی قابل‌دسترس کم می‌کند.
- وضعیت صفر موجودی تأییدشده از UNKNOWN تفکیک شد.
- CI جدید برای schema موجودی ۱۲ آزمون pgTAP اجرا می‌کند.

## یافته مسدودکننده جدید و اصلاح fail-closed

ممیزی اتصال عملیاتی نشان داد جدول ingredient_lots در حال حاضر ingredient_id دارد اما variant_id مرجع و قابل‌تأیید ندارد. کد snapshot قبلی به‌اشتباه variant_id=ingredient_id می‌ساخت؛ این نگاشت از نظر داده‌ای اثبات‌شده نبود و می‌توانست انطباق واریانت را به‌صورت کاذب تأیید کند.

اصلاح شد:
- در backend/src/adineh/database.py دیگر variant_id ساختگی تولید نمی‌شود.
- در backend/src/adineh/main.py مسیر operational stock projection تا ایجاد registry و FK معتبر واریانت، صریحاً STOCK_PROJECTION_BLOCKED برمی‌گرداند و هیچ stockout date یا purchase quantity ارائه نمی‌کند.
- این اصلاح عمداً fail-closed است؛ نباید برای دور زدن آن از ingredient_id به‌عنوان variant_id استفاده کرد.

## گیت‌های باز و معیار عبور

1. **Multi-Blend API:** solver و تست‌های سطح موتور وجود دارند؛ DTOهای API، endpoint نسخه‌دار، adapter داده معتبر و گردش‌کار UI هنوز کامل نیست.
2. **Robust Formulation API:** موتور interval-robust و آزمون‌های adverse-bound وجود دارند؛ اتصال به COA/lot در سطح API و UI و snapshotهای تأییدشده هنوز کامل نیست.
3. **Variant registry:** ایجاد مرجع canonical برای ingredient variant و FK معتبر lot-to-variant، مهاجرت داده و کنترل تعارض‌ها الزامی است.
4. **Stock projection/procurement:** snapshot باید tenant/site/variant/lot-bound و تازه باشد؛ lead time، safety stock، حد خرید، pack size و inbound delivery باید از داده تأییدشده بیاید، نه صفرهای پیش‌فرض یا فرض‌های نامحدود.
5. **UI فارسی RTL:** صفحه‌های چندجیره‌ای، Robust، موجودی، رزرو، FEFO و برآورد خرید هنوز به APIها متصل نشده‌اند.
6. **Concurrency و امنیت:** آزمون واقعی دو تراکنش هم‌زمان برای reserve/adjust/consume، idempotency تحت race، جداسازی دو tenant و stale snapshot هنوز باید افزوده شود.
7. **Mixing sheets:** تولید و کنترل برگه اختلاط با batch size، ترتیب توزین، تلورانس و reconciliation واقعی هنوز به گردش‌کار کامل متصل نیست.
8. پس از اصلاح موارد بالا، Root CI، Vendor CI، pgTAP، API integration و E2E باید روی آخرین SHA همگی سبز باشند.

## وضعیت آخرین commitها و CI

- آخرین اصلاح fail-closed variant در commit 3201cc7e1b3ab4909d39ddd8a85e859a0f368c91 ثبت شده است.
- CI سبز مستندشده مربوط به commit قبلی 380fd8669f8011736ee371f4730da9e8bf65c91e است.
- workflowهای pull_request روی SHA جدید action_required گزارش داده‌اند و job evidence قابل‌خواندن در دسترس نیست؛ بنابراین این اصلاحات هنوز CI-verified نیستند.

## تصمیم

**مرحله ۸ تکمیل نشده است.** بخش موتور و بخش‌هایی از ledger/FEFO و تست‌های پایه پیشرفت کرده‌اند، اما APIهای Multi-Blend/Robust، اتصال UI، variant registry، procurement/mixing sheet و آزمون‌های concurrency و E2E عملیاتی باز هستند. هیچ خروجی این مرحله مجوز تولید خوراک نیست؛ production_eligible=false حفظ شود. تا بسته‌شدن تمام گیت‌ها و سبز شدن CI روی آخرین commit، مرحله ۹ آغاز نشود.
