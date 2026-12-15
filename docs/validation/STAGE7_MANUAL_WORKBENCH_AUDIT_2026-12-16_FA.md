# ممیزی مرحله ۷ — کارگاه جیره‌نویسی دستی، تحلیل فرمول و بهینه‌سازی مجدد

تاریخ: ۱۴۰۵/۰۹/۲۵  
وضعیت: **IN PROGRESS — ممیزی اولیه انجام شد؛ قابلیت کامل هنوز پیاده‌سازی نشده است.**

## دامنه رسمی مرحله ۷
مرحله ۷ طبق نقشه راه ۱۲ مرحله‌ای مالک پروژه شامل سه قابلیت مجزا است:
1. ورود/ویرایش فرمول دستی با درصد هر ماده اولیه و نسخه‌بندی پیش‌نویس.
2. تحلیل دقیق همان فرمول (Analyze Exact Formula) بدون تغییر درصدها یا اجرای حل‌گر.
3. بهینه‌سازی مجدد (Re-optimize) فقط با اقدام صریح کاربر و تولید Candidate مستقل؛ نتیجه نباید جایگزین خاموش فرمول دستی شود.

## یافته‌های ممیزی کد فعلی

### موجود
- فرم مشخصات پیش‌نویس در frontend/src/App.tsx وجود دارد و اطلاعات گله/سویه/جنس/سن/مرحله را در IndexedDB ذخیره و از Outbox همگام می‌کند.
- مسیر API POST /v1/rations/analyze در backend/src/adineh/main.py وجود دارد.
- موتور analyze() در backend/src/adineh/engine.py بردار inclusion صریح را دریافت می‌کند، جمع جرمی را بدون اصلاح خودکار کنترل می‌کند، حدود ماده اولیه و عرضه مواد مغذی را محاسبه می‌کند و وضعیت LOW/HIGH/WITHIN_RANGE می‌دهد.
- مسیر بهینه‌سازی POST /v1/rations/formulate جداست و LP را اجرا می‌کند.
- UI فعلی مسیر انتخاب محموله و اجرای Candidate/LP را دارد.

### شکاف‌های قطعی رابط کاربری
- فرم «تعریف پیش‌نویس جیره» فعلاً مشخصات گله را ذخیره می‌کند؛ بردار درصد مواد اولیه در خود پیش‌نویس ثبت/ویرایش نمی‌شود.
- در UI مسیر مستقل و قابل استفاده برای Analyze Exact Formula مشاهده نشد؛ وجود API/موتور backend به‌تنهایی به معنی وجود کارگاه دستی کامل نیست.
- ورودی درصد هر ماده، جمع دقیق ۱۰۰٪، ویرایش سطرها، تحلیل همان ورودی بدون تغییر و نمایش اختلاف با حدود نیازمندی در UI کامل نشده است.
- دکمه مستقل «بهینه‌سازی مجدد» با تأیید صریح، حفظ نسخه فرمول دستی و نگهداری Candidate جدید به‌عنوان خروجی جداگانه در UI تکمیل نشده است.
- ارتباط پیش‌نویس‌های IndexedDB با بردار inclusion و تاریخچه نسخه‌های فرمول باید کامل و آزمون شود.

## اصلاح انجام‌شده در این checkpoint
در مسیر حل آفلاین، UI قبلاً target_value توصیه‌ای را در نبود lower_value/upper_value به‌عنوان هر دو حد سخت LP وارد می‌کرد. این کار می‌توانست مقدار هدف مشورتی را به قید حداقل و حداکثر اجباری تبدیل کند.

- منطق به تابع مستقل resolvedHardBounds() منتقل شد.
- فقط lower_value و upper_value صریح resolver به‌عنوان قید سخت پذیرفته می‌شوند.
- target_value صرفاً advisory باقی می‌ماند و هرگز به قید LP تبدیل نمی‌شود.
- مقدار صفر معتبر حفظ می‌شود؛ مقادیر منفی، غیرمتناهی، نوع نامعتبر و بازه وارونه رد می‌شوند.
- آزمون‌های Vitest برای target-only، lower-only، upper-only، zero و ورودی‌های نامعتبر افزوده شدند.

فایل‌ها:
- frontend/src/lib/requirementBounds.ts
- frontend/src/lib/requirementBounds.test.ts
- اصلاح مصرف در frontend/src/App.tsx

**این اصلاح، گام اول Stage 7 است؛ به معنی تکمیل کارگاه دستی نیست.**

## معیارهای پذیرش مرحله ۷

### 7.1 ورود و نگهداری فرمول دستی
- هر فرمول شامل شناسه پایدار، tenant، نام، سویه/variant، جنس، سن، phase، وزن/کلاس بازار، basis و ارز مشخص باشد.
- هر سطر شامل ingredient_id، lot_id در صورت عملیاتی بودن، inclusion fraction، منبع/نسخه آنالیز، و وضعیت همگام‌سازی باشد.
- درصدها finite و در محدوده مجاز باشند؛ جمع باید دقیقاً ۱۰۰٪ در tolerance تعریف‌شده ورودی باشد. سیستم نباید درصدها را بی‌اجازه normalize کند.
- تغییرات به‌صورت نسخه جدید ذخیره شوند؛ تاریخچه قبلی immutable بماند.
- تعارض sync هرگز با overwrite خاموش حل نشود.

### 7.2 Analyze Exact Formula
- فقط از inclusionهای واردشده توسط کاربر استفاده شود؛ هیچ LP/optimizer فراخوانی نشود.
- خروجی باید صریحاً ANALYSIS_ONLY_NO_FORMULA_CHANGE باشد.
- عرضه هر nutrient، واحد، basis، digestibility/energy system، حد پایین/بالا، فاصله تا حد، وضعیت LOW/HIGH/WITHIN_RANGE و نسبت‌های energy-normalized را نشان دهد.
- هزینه فقط با قیمت معتبر، هم‌ارز و هم‌مبنا محاسبه شود؛ در غیر این صورت «ناموجود/غیرقابل محاسبه» باشد، نه صفر.
- missing/NULL nutrient، metadata mismatch، denominator نامعتبر، mass-balance failure و lot غیرقابل اعتماد fail-closed شوند.
- تحلیل نباید فرمول، درصدها یا نسخه ذخیره‌شده را تغییر دهد.

### 7.3 Re-optimize
- دکمه و تأیید مستقل از تحلیل داشته باشد.
- ورودی LP باید نسخه مشخص فرمول دستی و snapshot مشخص از requirement/lot/assay/price/policy را pin کند.
- خروجی به‌عنوان Candidate جدید ذخیره شود؛ فرمول دستی مبنا دست‌نخورده بماند.
- تفاوت درصدها، هزینه، nutrient margins و محدودیت‌های فعال در مقایسه side-by-side نمایش داده شود.
- هیچ قید advisory به hard bound تبدیل نشود؛ هیچ قید علمی برای رسیدن به جواب relax نشود.
- خروجی پس از rounding دوباره با اعتبارسنج مستقل بررسی شود.

## آزمون‌های الزامی پیش از PASS
- Unit/API: فرمول ۱۰۰٪، جمع کمتر/بیشتر از ۱۰۰٪، inclusion منفی/بیش از ۱، ingredient تکراری، unknown ingredient، metadata mismatch، nutrient NULL، حد یک‌طرفه، ratio و denominator نامعتبر.
- Non-mutation: تحلیل فرمول باید همان inclusionها را برگرداند و هیچ تغییر/نسخه جدیدی در فرمول ذخیره‌شده ایجاد نکند.
- Separation: Analyze نباید solver را صدا بزند؛ Re-optimize باید solver را جداگانه صدا بزند.
- Regression: target advisory نباید به قید سخت تبدیل شود.
- Persistence: ذخیره نسخه دستی، تحلیل، Candidate بهینه‌شده و ارتباط parent/version بدون overwrite.
- Tenant/offline: جداسازی tenant، outbox، conflict، retry و reload آفلاین.
- Browser: فرم RTL و ورود درصدها در viewport موبایل/desktop.

## مرزهای مرحله
- این مرحله فقط کارگاه دستی، تحلیل فرمول و اقدام مستقل بهینه‌سازی مجدد را می‌سنجد.
- Robust/Multi-Blend/Inventory متعلق به Stage 8 است.
- Pre-Starter/Compensatory/Premix متعلق به Stage 9 است.
- API/DB/RLS/tenant security متعلق به Stage 10 است؛ اصلاحات امنیتی قبلی که با عنوان «مرحله ششم» ثبت شده بودند، از نظر نقشه راه رسمی باید زیر Stage 10 بازشماری شوند.
- رابط عمومی، PWA/offline و تجربه کاربری عمومی Stage 11 است؛ UI اختصاصی کارگاه در Stage 7 بررسی می‌شود.

## وضعیت فعلی
- اصلاح مرز advisory/hard bounds: **کد ثبت شد؛ CI جدید در انتظار نتیجه**.
- Analyze Exact Formula در backend موجود است؛ اتصال UI و workflow کامل: **باز**.
- ویرایش/ذخیره بردار inclusion در پیش‌نویس: **باز**.
- Re-optimize مستقل با حفظ فرمول دستی و مقایسه نسخه‌ها: **باز**.
- Stage 7: **IN PROGRESS / NOT PASS**.
- Production: **NO-GO / Candidate-only**.
