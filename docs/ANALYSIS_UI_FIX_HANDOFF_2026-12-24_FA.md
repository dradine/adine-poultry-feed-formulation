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

## راستی‌آزمایی کد پیش از تغییرات مستندات
- Adineh CI run `51504496497`: موفق؛ archive/scientific integrity، Backend/API image، Frontend/PWA و offline browser tests همگی سبز.
- Stage 8 database verification run `51504496361`: موفق؛ clean migrations/seeds، pgTAP، race harness/tests و backup/restore round-trip سبز.
- Frontend: ۸۸ آزمون واحد و ۱۲ آزمون Playwright موفق.
- Backend: compile، tests، OpenAPI، Compose validation و smoke test hardened API container موفق.

> این سند و افزوده معماری commitهای مستنداتی هستند؛ CI برای HEAD جدید پس از افزودن این اسناد باید دوباره سبز شود. هنوز نباید merge یا deploy را فرض کرد.

## وضعیت انتشار زنده
- آخرین production frontend deployment شناخته‌شده قبل از PR65: `cc12fe15-1c69-4d19-a955-17b9e2d73f50`
- commit زنده قبلی: `01729d53bacfbfe6ad17d6e1ac5ef48b0668d153`
- URL بررسی frontend: `https://adineh-frontend-production.up.railway.app/`
- تا زمان merge PR65 و موفقیت deployment جدید، تغییرات این PR در نسخه زنده نیستند.

## گام‌های بعدی اجباری
1. CI و Stage 8 verification را روی HEAD نهایی (شامل اسناد) دوباره سبز کن.
2. PR #65 را به `integration/v1.6.3-engine` merge کن؛ merge در شاخه فرعی یا گزارش به‌تنهایی تکمیل نیست.
3. deployment جدید Railway برای frontend و API را بررسی کن و commit منتشرشده را با merge commit تطبیق بده.
4. نسخه واقعی را در URL Railway باز کن و این موارد را smoke-test کن:
   - صفحه اصلی ساده با دو مسیر مورد توافق پروژه؛
   - در حالت تحلیل، ترکیب جیره و فرم دستی واقعاً دیده شوند؛
   - Lot selector در تحلیل وجود نداشته باشد؛
   - انتخاب کاتالوگ + دکمه افزودن، هر دو کار کنند؛
   - وزن/درصد دوطرفه و ۶۰٪ + ۴۰٪ بدون Lot قابل ثبت باشد؛
   - آنالیز دستی برای ماده پایه موجود ذخیره شود؛
   - دکمه گزارش تحلیل قابل اجرا باشد و در صورت نبود پروفایل معتبر، دلیل علمی را نشان دهد؛
   - نتیجه دستی هشدار و `production_eligible=false` داشته باشد و نام فارسی مواد در گزارش دیده شود.
5. اگر پروفایل تغذیه‌ای ماده‌ای وجود ندارد، آن را صفر فرض نکن؛ به کاربر بگو چه داده‌ای برای آن ماده کم است.
6. دامنه `app.adinepoultryhealth.ir` قبلاً DNS ناسازگار با Railway داشته؛ اگر URL سفارشی باز نشد، ابتدا DNS را جداگانه بررسی کن و URL Railway را معیار smoke test قرار بده.

## تعارض مستنداتی برای تصمیم بعدی
سند `AGENTS.md` و بخش UX در سند تمرکز تحلیل، در نسخه فعلی می‌گویند داشبورد/launcher و دکمه ساخت در فاز تحلیل پنهان باشد؛ اما E2E فعلی دو اقدام اصلی صفحه ورودی را assert می‌کند و تصمیم UX قبلی پروژه نیز صفحه ورودی خلوت با دو مسیر «تحلیل جیره» و «ساخت جیره» را مطرح کرده است. در این مرحله مسیر ساخت توسعه داده نشده و UI آن خودسرانه تغییر نکرده است. پیش از بازطراحی صفحه ورودی، این تعارض باید با آخرین خواسته صریح کاربر حل شود.
