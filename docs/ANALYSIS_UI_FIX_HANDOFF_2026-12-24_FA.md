# تحویل ادامه مسیر تحلیل جیره موجود — ۲۰۲۶/۱۲/۲۴

## هدف و دامنه
- پروژه: Adineh Broiler Ration Formulation؛ دامنه فعلی فقط جوجه گوشتی.
- تمرکز این مرحله فقط تکمیل «تحلیل جیره موجود» است؛ موتور/روند ساخت جیره در این مرحله توسعه داده نشده است.
- PR: https://github.com/dradine/adine-poultry-feed-formulation/pull/65
- شاخه کاری: `feat/analysis-searchable-ingredient-picker-2026-12-24`
- شاخه مقصد انتشار: `integration/v1.6.3-engine`

## علت اصلی اختلال
فرم ترکیب جیره و بخشی از عملیات تحلیل، ناخواسته داخل شرط render مخصوص `formulationMode === "build"` قرار گرفته بود. در نتیجه در حالت analyze، editor و برخی کنترل‌های تحلیل render نمی‌شدند. علاوه بر آن، اعتبارسنجی و state قدیمی تحلیل به `selectedCandidateLots` و inclusionهای Lot وابسته بود؛ این وابستگی با نیاز «تحلیل مستقل از محموله» ناسازگار بود.

## اصلاحات انجام‌شده
1. پنل ترکیب جیره در حالت تحلیل همیشه render می‌شود؛ بخش Lot فقط در مسیر build باقی می‌ماند.
2. انتخاب از کاتالوگ با `select` واقعی و گروه‌بندی `optgroup` انجام می‌شود و افزودن به ترکیب یک اقدام صریح جداگانه است.
3. یک فرم دستی واحد و آشکار برای ثبت ماده وجود دارد؛ نام اجباری، گرید سویا اجباری، سایر مشخصات اختیاری.
4. همان فرم، جزئیات پروفایل تغذیه‌ای اختیاری، basis، منبع/شماره COA و روش را نیز می‌پذیرد. ثبت آنالیز برای ماده canonical موجود، پروفایل tenant-scoped همان کد را به‌روزرسانی می‌کند و رکورد تکراری نمی‌سازد.
5. ورود درصد/وزن دوطرفه حفظ شده و جمع درصد از ردیف‌های خود ترکیب محاسبه می‌شود؛ هیچ normalization یا تغییر خودکار inclusion رخ نمی‌دهد.
6. state و auto-link پنهان Lot از مسیر تحلیل حذف شده است؛ گزارش نام فارسی ماده را از کاتالوگ/ردیف ترکیب می‌گیرد و به Lot وابسته نیست.
7. مسیر Backend بدون Lot فقط داده صریحاً `user_entered` را می‌پذیرد، provenance/hash را سمت سرور می‌سازد و نتیجه را با هشدار روشن و `production_eligible=false` برمی‌گرداند.

## قرارداد ایمنی داده و علم
- داده مفقود یا ناسازگار صفر فرض نمی‌شود.
- پروفایل دستی، آزمایش معتبر یا COA تأییدشده محسوب نمی‌شود.
- شاخص با واحد/basis ناسازگار یا mapping پشتیبانی‌نشده وارد محاسبه نمی‌شود.
- در نبود قیمت معتبر، هزینه ناقص/ناموجود می‌ماند؛ قیمت تخمینی ساخته نمی‌شود.
- تحلیل دقیق فرمول، درصدها را ثابت نگه می‌دارد و با بهینه‌سازی یا ساخت جیره متفاوت است.
- نتیجه مسیر دستی/بدون Lot مجوز تولید نیست.

## فایل‌های اصلی تغییرکرده
- `frontend/src/App.tsx`
- `frontend/src/components/RationCompositionEditor.tsx`
- `frontend/src/components/RationCompositionEditor.test.tsx`
- `frontend/e2e/formulation-actions.pw.ts`
- `backend/src/adineh/main.py`
- `backend/tests/test_v163_exact_analysis_api.py`
- `docs/EXISTING_RATION_ANALYSIS_FOCUS_FA.md`

## راستی‌آزمایی نهایی و وضعیت انتشار

### GitHub
- PR #65 به‌صورت squash در `integration/v1.6.3-engine` ادغام شد: https://github.com/dradine/adine-poultry-feed-formulation/pull/65
- merge commit: `eaf3191f868956833988564227a72fda3474d872`
- CI روی merge commit موفق:
  - Adineh CI push run `51505526132`
  - Stage 8 database push run `51505526177`
  - Adineh CI pull-request run `51505532845`
  - Stage 8 database pull-request run `51505532849`
- Frontend: ۸۸ آزمون واحد و ۱۲ آزمون Playwright موفق.
- Backend: compile، tests، OpenAPI، Compose validation و smoke test hardened API container موفق.
- Database: clean migrations/seeds، pgTAP، race harness/tests و backup/restore round-trip موفق.

### Railway
- Frontend deployment: `e85288de-dfa8-4af3-8f9f-846260bbf6cc` — SUCCESS
- API deployment: `0b94bfed-d4ca-4b92-8f1c-512ca361e909` — SUCCESS
- هر دو deployment روی commit `eaf3191f868956833988564227a72fda3474d872` و شاخه `integration/v1.6.3-engine` هستند.
- URL frontend: `https://adineh-frontend-production.up.railway.app/`
- URL API: `https://adineh-api-production.up.railway.app/`

### Verifierهای زنده
- API `/health`: VERIFIED، پاسخ HTTP 200 در 318ms.
- API `/ready`: VERIFIED، پاسخ HTTP 200 در 808ms؛ اتصال پایگاه داده آماده است.
- بررسی مرورگر رابط کاربری روی deployment جدید هنوز VERIFIED نشده است. تلاش‌های verifier در مرحله ورود/تشخیص صفحه به کنترل‌های مورد انتظار نرسیدند (یک بار دکمه ورود محلی، بار دیگر action داشبورد و بار دیگر دکمه ادامه محلی پیدا نشد). طبق پروتکل verifier، پس از شکست تکراری همان ادعا، تلاش خودکار بیشتری انجام نمی‌شود و نباید ادعای تأیید UI زنده مطرح شود.
- بنابراین: انتشار Railway و سلامت API تأیید شده‌اند؛ آزمون‌های کد/مرورگر CI سبز هستند؛ اما مشاهده و تأیید دستی رابط زنده هنوز لازم است.

## بررسی دستی باقی‌مانده
در مرورگر، `https://adineh-frontend-production.up.railway.app/` را باز کن و وارد «تحلیل جیره موجود» شو. این موارد را بررسی کن:
1. فرم ترکیب جیره و فرم دستی ماده واقعاً دیده شوند.
2. انتخابگر کاتالوگ و دکمه «افزودن به ترکیب» کار کنند.
3. ورود وزن/درصد و تبدیل دوطرفه در دسترس باشد.
4. در حالت تحلیل، هیچ پنل انتخاب یا ثبت Lot وجود نداشته باشد.
5. دکمه «تحلیل و دریافت گزارش جیره» دیده شود و در نبود داده تغذیه‌ای معتبر، علت عدم امکان تحلیل را صریح نشان دهد.
6. پروفایل دستی هشدار تأییدنشده داشته باشد و `production_eligible=false` بماند.

اگر صفحه پس از ورود به این مسیر نرسید یا یکی از کنترل‌ها دیده نشد، یک تصویر از همان صفحه ارسال کن؛ کد را بدون شاهد جدید دوباره تغییر یا redeploy نکن.

## تعارض مستنداتی برای تصمیم بعدی
سند `AGENTS.md` و بخش UX در سند تمرکز تحلیل، در نسخه فعلی می‌گویند داشبورد/launcher و دکمه ساخت در فاز تحلیل پنهان باشد؛ اما E2E فعلی دو اقدام اصلی صفحه ورودی را assert می‌کند و تصمیم UX قبلی پروژه نیز صفحه ورودی خلوت با دو مسیر «تحلیل جیره» و «ساخت جیره» را مطرح کرده است. در این مرحله مسیر ساخت توسعه داده نشده و UI آن خودسرانه تغییر نکرده است. پیش از بازطراحی صفحه ورودی، این تعارض باید با آخرین خواسته صریح کاربر حل شود.
