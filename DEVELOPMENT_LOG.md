# گزارش توسعه

## 2026-12-04 — پایه‌گذاری اسناد پروژه
- مخزن GitHub `dradine/adine-poultry-feed-formulation` بررسی شد.
- مخزن Public، شاخه پیش‌فرض main و در زمان بررسی بدون سورس (size=0) بود.
- نیازمندی‌های Offline-first، رابط فارسی/شمسی، API قابل اتصال به سامانه‌های دیگر و امنیت مخزن عمومی ثبت شد.
- معماری آفلاین به‌عنوان معماری هدف اولیه مستند شد: PWA/Service Worker، IndexedDB، Outbox/Inbox، عملیات idempotent، tombstone و مدیریت تعارض.
- فناوری نهایی عمداً تعیین نشد؛ باید پس از دریافت و بررسی ZIP انجام شود.
- Supabase پروژه مستقل هنوز انتخاب یا ایجاد نشده است.

## 2026-12-04 — ثبت معماری خانواده محصولات
- نیاز آینده برای محصولات مجزای پولت، مرغ تخم‌گذار، مرغ مادر و شترمرغ ثبت شد.
- سند ARCHITECTURE_PRODUCT_FAMILY.md ایجاد شد.
- جهت‌گیری: Modular Monolith در شروع، هسته مشترک نرم‌افزاری و Nutrition Domain Pack مستقل برای هر گونه/سیستم تولید.
- از ادغام استانداردهای علمی گونه‌ها یا ایجاد microservices زودهنگام اجتناب می‌شود.

## 2026-12-04 — اصلاح معماری بر اساس محدودیت ارسال و ترجیح کاربر
- کاربر ترجیح داد نرم‌افزارهای گروه‌های طیور جداگانه ساخته شوند، نه در یک برنامه واحد.
- تصمیم D-008 ثبت شد؛ معماری خانواده محصولات به مدل نرم‌افزارهای مستقل با ارتباط اختیاری تغییر کرد.
- قراردادهای تبادل سبک و نسخه‌دار، شناسه‌های پایدار و import/export آفلاین به‌عنوان مسیر اتصال آینده ثبت شدند.


## 2026-12-04 — بررسی بسته‌ها و شروع v0.10 foundation
- هر دو بسته از GitHub قابل دریافت بودند. بسته Handoff شامل Developer Handoff ZIP و Continuity Archive تو در تو بود؛ archive inspection انجام و فایل‌های متنی/کد/CSV و خروجی PDF/Excel قابل استفاده استخراج شدند.
- قرارداد توسعه و گیت‌های علمی بررسی شد. 114 آزمون مرجع v0.7 و تطبیق 616 مقدار Table 14-1 و 110 مقدار Table 14-3 گزارش شده‌اند؛ این‌ها اعتبار کل محصول یا مدل‌های research را تأیید نمی‌کنند.
- شاخه feature/v0.10-foundation ایجاد/توسعه یافت: PWA RTL، IndexedDB، outbox، HiGHS WASM، backend API، JWT/JWKS و tenant guard.
- چند شکست CI شناسایی و اصلاح شد: parser migration، parse خروجی HiGHS از Columns[].Primal، unused import تست، و مسیرهای migration tests.
- تست‌های CI نهایی در commit f217839bf9373632ca7e06233e2349d8c3d1fbe7: backend success، frontend typecheck/build/tests success.
- migration اولیه با نام initial_schema_v0_9_1 به Supabase مستقل rizjpwmyvxvtbyzcnnvr اعمال شد.
- بررسی live: 23/23 public tables دارای RLS، 31 policy، 4 trigger، 2 private helper function و 7 strain profile seed.
- اصلاح مهم آفلاین: رکوردهای IndexedDB و Outbox اکنون با tenantId جدا می‌شوند؛ داده‌های قدیمی فاقد tenant به فضای local-only مهاجرت می‌کنند.
- پیش‌نویس جیره اکنون به‌صورت محلی با tenant scope ذخیره و فهرست می‌شود؛ optimizer هنوز به‌درستی غیرفعال است.
- cache فضای کاری با شناسه کاربر namespace شد و در تغییر حساب، workspace قبلی پاک می‌شود تا نشت بین حساب‌ها رخ ندهد.
- CI سبز برای commit af2f563521b78e02ca7762355c5401d7ec2d4e2d در run 47365081729 تأیید شد.
- گیت باقی‌مانده: sync API، conflict resolution، آزمون cross-tenant با دو کاربر واقعی، داده‌های عددی کامل و اعتبارسنجی علمی/فارم. محصول برای انتشار تجاری آماده نیست.
