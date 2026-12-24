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


## پیگیری تکمیلی پس از انتشار — 2026-12-24

### شواهد جدید روی deployment فعلی
- Frontend deployment: `e85288de-dfa8-4af3-8f9f-846260bbf6cc`، commit `eaf3191f868956833988564227a72fda3474d872`، وضعیت Railway: SUCCESS.
- API deployment: `0b94bfed-d4ca-4b92-8f1c-512ca361e909`، همان commit، وضعیت Railway: SUCCESS.
- CI روی commit مستنداتی بعدی `a5fa23aca9b8b37ef804c7a292aa6fa94222402c` سبز است: Adineh CI و Stage 8 database verification، هر دو push و pull_request.
- verifier نشان تجاری صفحه زنده را پیدا کرد: `live-frontend-brand-diagnostic` — VERIFIED.
- verifierهای API `/health`، `/ready` و OpenAPI route تحلیل دقیق `/v1/rations/analyze/v1.6.3` — VERIFIED.
- اما verifierهای UI روی deployment جدید، دکمه ورود محلی، داشبورد و عنوان صفحه تحلیل را پیدا نکردند. آزمون تشخیصی متن ورود، داشبورد و وضعیت loading هم در صفحه دیده نشد؛ فقط عنوان/نشان «آدینه» قابل مشاهده بود. در نتیجه محتوای واقعی React در محیط مرورگر Railway قابل اثبات نیست. از تکرار آزمون‌های یکسان یا redeploy حدسی خودداری شود؛ برای ادامه نیاز به تصویر صفحه واقعی کاربر یا شواهد تازه از مرورگر است.
- deployment قبلی `2e255b4b-6983-43e6-bbcf-d68ae48b2f8c` با verifier `analysis-workspace-live-ui` قبلاً UI را تأیید کرده بود، ولی آن deployment اکنون REMOVED است؛ این مدرک، نسخه فعلی را اثبات نمی‌کند.

### محدودیت مهم اجرای تحلیل
- تابع `handleAnalyzeManualFormula` به اتصال آنلاین، `apiBaseUrl`، نشست معتبر Supabase و `workspace.tenantId` نیاز دارد.
- انتخاب «ادامه فقط با حافظه محلی» برای ورود و ویرایش ترکیب کار می‌کند، اما اجرای تحلیل API را مجاز نمی‌کند؛ در این حالت باید پیش‌نیاز اتصال/ورود نمایش داده شود. این محدودیت امنیتی را با بازکردن API بدون احراز هویت دور نزنید.
- API مستقیم بدون Lot فقط داده‌های nutrient profile صریحاً user-entered را می‌پذیرد، hash و provenance را سمت سرور محاسبه می‌کند، هزینه را نامشخص نگه می‌دارد و `production_eligible=false` را حفظ می‌کند.
- مسیر تحلیل قبل از فراخوانی API منبع نیازمندی سویه/سن/جنس/مرحله را resolve و گیت علمی آن را بررسی می‌کند. در نبود منبع/نسخه معتبر یا آنالیز هم‌مبنا، باید علت توقف شفاف باشد؛ داده ناقص صفر فرض نشود.

### اقدام بعدی بدون تغییر حدسی
1. از کاربر یک تصویر از همان صفحه‌ای که در نشانی Railway یا دامنه برنامه باز کرده دریافت شود؛ مشخص شود صفحه سفید است، صفحه ورود است یا داشبورد.
2. اگر صفحه ورود است، کاربر باید با حساب و فضای کاری معتبر وارد شود؛ local-only برای تحلیل API کافی نیست.
3. اگر صفحه سفید است، با شواهد واقعی console/runtime خطای hydration مشخص شود؛ سپس فقط همان خطا اصلاح و با verifier جدید تأیید شود.
4. پس از تأیید UI، مسیر کامل از ورود، انتخاب ماده، ثبت آنالیز کاربر، ورود درصدها تا درخواست API و نمایش گزارش بررسی شود. آزمون‌های CI به‌تنهایی جای این تست end-to-end را نمی‌گیرند.


## پیگیری اجرای پیش‌نویس‌ها و تحلیل — 2026-12-24، نوبت دوم

### تغییرات ادغام‌شده
- PR #66 ادغام شد: https://github.com/dradine/adine-poultry-feed-formulation/pull/66
- merge commit شاخه انتشار: `92d7ee4c5c5a5cc05b4d11cc14e041b1673a09ef`
- هر پیش‌نویس جدید اکنون snapshot ترکیب مواد، درصد، وزن، مبنای ورود، قیمت واردشده و اندازه بچ را در payload خودش ذخیره می‌کند؛ snapshot ابری نیز همین ترکیب را بازیابی می‌کند.
- فهرست پیش‌نویس‌ها در صفحه فرمولاسیون گزینه‌های «انتخاب برای تحلیل»، «ویرایش» و «حذف…» دارد.
- ویرایش، همان شناسه پیش‌نویس را به‌روزرسانی می‌کند و ترکیب ذخیره‌شده را حفظ می‌کند؛ پیش‌نویس‌های قدیمی فاقد ترکیب با فرمول جاری جایگزین نمی‌شوند و صریحاً به‌عنوان فاقد snapshot نشان داده می‌شوند.
- حذف با واردکردن دقیق نام و تأیید نهایی انجام می‌شود. رکورد ابری با `deleted_at` از فهرست فعال خارج می‌شود؛ حذف محلی تنها پس از موفقیت update ابری انجام می‌شود. پیش‌نویس محلیِ هنوز همگام‌نشده از حافظه محلی و صف outbox حذف می‌شود.
- با ورود به مسیر تحلیل، resolver نیازمندی‌ها به‌صورت خودکار فراخوانی می‌شود.
- وضعیت آمادگی تحلیل دیگر پیام نامرتبط «محموله‌ای انتخاب نشده» را در مسیر تحلیل نشان نمی‌دهد؛ علت‌های واقعی مثل نشست نامعتبر، منبع نیازمندی مسدود/منقضی، جمع درصد غیر از ۱۰۰ و نبود آنالیز تغذیه‌ای را نمایش می‌دهد.
- آزمون بازیابی snapshot ترکیب ذخیره‌شده به‌روزرسانی شد.

### آزمون‌ها و انتشار
- PR CI run `51589638913`: SUCCESS؛ شامل build، تست‌های frontend، Playwright، backend tests، OpenAPI و image smoke.
- PR Stage 8 database run `51589638874`: SUCCESS؛ clean migration، pgTAP، race harness و backup/restore.
- CI روی merge commit: `51590064568` — SUCCESS.
- Stage 8 database روی merge commit: `51590064602` — SUCCESS.
- Vendor v1.6.3 validation روی merge commit: `51590053751` — SUCCESS.
- Railway frontend deployment: `e962c2d3-4514-4297-8ce9-67a541bd5065` — SUCCESS، commit `92d7ee4c5c5a5cc05b4d11cc14e041b1673a09ef`.
- Railway API deployment: `dfdcb10d-6449-4e41-a78f-8a0d5c1c57c8` — SUCCESS، همان commit.
- API OpenAPI verifier: VERIFIED؛ `GET /openapi.json` پاسخ 200 و مسیر `/v1/rations/analyze/v1.6.3` را منتشر می‌کند.
- Frontend brand verifier: VERIFIED؛ صفحه / عنوان «آدینه» را نشان می‌دهد.

### محدودیت باقی‌مانده در راستی‌آزمایی زنده
- آزمون مرورگر روی deployment جدید، متن «تحلیل جیره موجود» را پیدا نکرد. آزمون ورود نیز متن «ورود به حساب کاربری» را پیدا نکرد؛ فقط عنوان HTML «آدینه» قابل مشاهده بود. این الگو با مشکل قبلی mount/hydration صفحه React سازگار است، اما هنوز علت دقیق آن ثابت نشده است.
- این شکست‌ها به معنی اثبات نبودن دکمه‌ها در حالت ورود موفق نیست؛ `AuthGate` قبل از نمایش App، ورود یا انتخاب «ادامه فقط با حافظه محلی» را لازم می‌داند. verifier مرورگر بدون نشست کاربر نمی‌تواند وارد فضای کاری خصوصی شود.
- طبق پروتکل، verifierهای ناموفق تکرار نشوند و redeploy حدسی انجام نشود. برای تست کامل فهرست پیش‌نویس‌ها و تحلیل در فضای کاری واقعی، تصویر صفحه پس از ورود/انتخاب workspace لازم است.
- در حالت local-only، ذخیره، انتخاب و ویرایش پیش‌نویس محلی ممکن است؛ اجرای API تحلیل همچنان به نشست معتبر و workspace نیاز دارد.
- هیچ داده تغذیه‌ای ناقص به صفر یا مقدار تخمینی تبدیل نشده است. اگر ماده پروفایل nutrient قابل استفاده نداشته باشد، تحلیل با علت مشخص متوقف می‌شود؛ برای فعال‌کردن تحلیل آن ماده باید پروفایل کاربر-واردشده و قابل ردیابی ثبت شود و هشدار تأییدنشده باقی بماند.


## پیگیری تکمیلی حذف امن پیش‌نویس — 2026-12-24

### اصلاح مسیر حذف پس از بازبینی RLS
- PR #67 ادغام شد: https://github.com/dradine/adine-poultry-feed-formulation/pull/67
- merge commit: `ad76dbf8069fbcbcc583dec75803049a5c38ad0b`
- بازبینی migration نشان داد جدول `ration_drafts` برای نقش authenticated فقط SELECT دارد؛ بنابراین حذف مستقیم از Supabase client عمداً مجاز نیست.
- حذف ابری اکنون از مسیر موجود `POST /v1/sync/batch` با entity `ration_draft` و action `delete` انجام می‌شود. RPC موجود، tenant، نقش، base_version و idempotency را کنترل می‌کند، `deleted_at` را ثبت می‌کند و رویداد audit می‌نویسد.
- نسخه محلی تا پاسخ موفق سرور به‌صورت tombstone مخفی می‌ماند؛ فقط پس از پذیرش سرور پاک می‌شود. اگر عملیات pending یا conflict باشد، حذف متوقف می‌شود تا ویرایش همگام‌نشده یا تعارض نسخه باعث حذف ناخواسته نشود.
- حذف پیش‌نویس ابری فقط برای نقش owner و nutritionist فعال است؛ پیش‌نویس local-only که هرگز به سرور نرفته، فقط از حافظه محلی و outbox حذف می‌شود.
- آزمون‌های frontend برای حذف محلی، حذف ابری version-guarded، مخفی‌سازی tombstone، conflict و جلوگیری از حذف هنگام pending edit اضافه شد.

### آزمون و انتشار PR #67
- PR Adineh CI run `51592397932`: SUCCESS؛ build/PWA، unit tests، Playwright، backend tests و API image.
- PR Stage 8 database run `51592397925`: SUCCESS؛ clean migrations/seeds، pgTAP، race harness و backup/restore.
- Frontend deployment: `d538acd1-be0b-4c60-84f7-51673d5cc72c` — SUCCESS، commit `ad76dbf8069fbcbcc583dec75803049a5c38ad0b` 
- Frontend brand verifier `draft-delete-frontend-deploy`: VERIFIED؛ صفحه / متن «آدینه» را نشان داد.
- API deployment قبلی `dfdcb10d-6449-4e41-a78f-8a0d5c1c57c8` روی commit `92d7ee4c5c5a5cc05b4d11cc14e041b1673a09ef` بدون تغییر backend باقی است؛ verifierهای `/ready` و `/openapi.json` هر دو VERIFIED (HTTP 200) هستند.

### محدودیت نهایی
- آزمون مرورگر بدون نشست کاربر، دکمه‌های صفحه workspace را پیدا نکرد؛ صفحه قبل از نمایش workspace پشت AuthGate است و verifier ناشناس وارد حساب نمی‌شود. آزمون مرورگر فقط نشان تجاری را روی deployment جدید تأیید کرد.
- هنوز تست end-to-end در workspace واقعی کاربر (انتخاب پیش‌نویس، ویرایش، حذف، همگام‌سازی و اجرای تحلیل) اثبات نشده است.
- برای تحلیل API باید ورود معتبر و workspace فعال وجود داشته باشد. در local-only فقط ترکیب و پیش‌نویس محلی قابل ویرایش است.
- اگر ماده nutrient profile معتبر و user-entered نداشته باشد، تحلیل با blocker روشن متوقف می‌شود؛ هیچ مقدار ناموجودی صفر یا تخمینی فرض نمی‌شود.


## رفع مانع تحلیل منبع جزئی و تشخیص دقیق گیت‌ها — 2026-12-24

### علت ریشه‌ای مشاهده‌شده
- seed function در `supabase/migrations/20261204155927_breeder_source_registry.sql` و نسخه idempotent آن، رکوردهای جدید requirement profile، source version و strain profile version را با `approval_status='draft'` ایجاد می‌کند؛ تأیید خودکار انجام نمی‌شود.
- پروفایل Cobb500 medium/large در `supabase/seeds/20261204_breeder_profiles.sql` دارای `scope.coverage_status='partial'` است.
- endpoint resolver می‌توانست ۱۶ ردیف را preview کند، اما gate واحد `source_gates_passed` هم تأیید منبع و هم پوشش کامل production را الزام می‌کرد؛ بنابراین حتی exact-formula analysis که backend از قبل برای partial source پشتیبانی می‌کرد، در frontend متوقف می‌شد.
- ترکیب خالی و جمع درصد غیر از ۱۰۰ دو blocker مستقل باقی می‌مانند؛ نرمال‌سازی خودکار ممنوع است.

### اصلاحات PR #68
- PR: https://github.com/dradine/adine-poultry-feed-formulation/pull/68
- merge commit: `5a128d9aab114dcce01e524f4b14da392b907af9`
- پاسخ resolver اکنون دو gate مستقل دارد:
  - `analysis_source_gates_passed`: فقط پس از READY بودن resolver و approved بودن پروفایل، نسخه منبع و نسخه سویه؛ برای exact-formula analysis.
  - `source_gates_passed`: همان گیت سخت‌گیرانه قبلی با الزام coverage=complete؛ برای LP، ساخت جیره و مسیر production.
- پروفایل partial پس از تأیید رسمی می‌تواند گزارش تحلیل دقیق همان مواد مغذی دارای داده را تولید کند؛ missing nutrients نامشخص باقی می‌مانند و هشدار PARTIAL_SOURCE_PROFILE_ANALYSIS_ONLY حفظ می‌شود. هیچ production eligibility صادر نمی‌شود.
- پروفایل draft/reviewed/blocked همچنان برای تحلیل مسدود است. هیچ approval خودکاری انجام نشده است.
- UI وضعیت‌های approval هر سه لایه، missing nutrients و ambiguity را به‌جای پیام عمومی نشان می‌دهد. متن وضعیت partial نیز تفاوت exact analysis و production را توضیح می‌دهد.
- وضعیت resolver برای پوشش جزئی به `PARTIAL_PROFILE_ANALYSIS_ONLY` تغییر نام یافت.

### اصلاح تکرار پیام PR #69
- PR: https://github.com/dradine/adine-poultry-feed-formulation/pull/69
- merge commit: `d7fe85c9a73c3f8a5efa64c206c046ffb2688bc9`
- پیام نهایی تحلیل که قبلاً در بالای فرم و کنار دکمه اجرا تکرار می‌شد، فقط یک‌بار در کنار خروجی اجرا نمایش داده می‌شود.
- فهرست blockers یک عنوان توضیحی دارد و هر دلیل فقط یک‌بار نمایش داده می‌شود.

### CI و deployment
- PR #68 Adineh CI run `51615877078`: SUCCESS؛ archive integrity، backend tests/API image و frontend/PWA.
- PR #68 Stage 8 DB run `51615877097`: SUCCESS؛ clean migrations/seeds و database verification.
- Main Adineh CI run `51616487893`: SUCCESS.
- Main Stage 8 DB run `51616487876`: SUCCESS.
- PR #69 Adineh CI run `51616953653`: SUCCESS.
- PR #69 Stage 8 DB run `51616953631`: SUCCESS.
- API deployment `fa6c0d03-101a-4534-b541-991d92f5436a` — SUCCESS، commit `5a128d9aab114dcce01e524f4b14da392b907af9`; `/ready` VERIFIED، HTTP 200 در 550ms.
- Frontend deployment پس از PR #68 `b842340e-8376-4aa8-bb8f-26fc4675e4ff` — SUCCESS؛ branded entry browser verifier VERIFIED.
- Frontend deployment پس از PR #69 `78d9a761-5fba-44d6-893d-72ce34d0d5ac` — SUCCESS؛ branded entry browser verifier VERIFIED.

### شرط باقی‌مانده برای تحلیل واقعی Cobb500
- پروفایل COBB500_2022 باید توسط مالک دارای مجوز Platform Source Reviewer، با یادداشت مستند بازبینی منبع/نسخه/دامنه، از صف استانداردهای تغذیه‌ای تأیید شود. UI این اختیار را فقط در صورت `workspace.role=owner` و `sourceReviewAllowed=true` نشان می‌دهد.
- تا پیش از approval، تحلیل API باید مسدود بماند؛ پیام جدید وضعیت draft را روشن می‌کند.
- پس از approval، partial coverage اجازه exact analysis با هشدار می‌دهد، اما همچنان ساخت/بهینه‌سازی جیره را باز نمی‌کند.
- در فضای کاری واقعی هنوز لازم است حداقل یک ماده با پروفایل مغذی قابل استفاده اضافه شود و درصدهای واقعی تمام مواد جمعاً دقیقاً ۱۰۰٪ باشند. ورود مواد/درصد و اجرای کامل گزارش در نشست کاربر با verifier ناشناس قابل اثبات نیست.
