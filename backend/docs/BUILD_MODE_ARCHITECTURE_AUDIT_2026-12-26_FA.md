# ممیزی معماری و گیت‌های عملیاتی بخش ساخت جیره
تاریخ ممیزی: ۲۰۲۶-۱۲-۲۶
شاخه بررسی‌شده: `integration/v1.6.3-engine`
PR: #4 — Draft / Open
HEAD بررسی‌شده: `4ce3e2d341f6946403222294a555dc73876cc0cd`

## ۱) اسناد و پروتکل‌های الزامی که بررسی شدند
- `frontend/docs/BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md` — قرارداد محصول ساخت چندگزینه‌ای و گزارش مشتری.
- `backend/docs/STAGE8_NEXT_CHAT_HANDOFF_2026-12-17_FA.md` — وضعیت Stage 8، محدودیت API/DB و پروتکل‌های ایمنی.
- `frontend/src/App.tsx` — workflow فعلی UI و handler ساخت.
- `backend/src/adineh/main.py` — routeها و گیت‌های API.
- `backend/src/adineh/schemas.py` — قراردادهای Pydantic.
- `backend/src/adineh/database.py` — دریافت lot، آنالیز، قیمت و snapshot.
- `backend/src/adineh/engine_guard.py` — resolver نیازمندی‌ها و سیاست مصرف مواد.
- `backend/src/adineh/engine_v163_adapter.py` — اتصال solver v1.6.3 و اعتبارسنج مستقل.
- `backend/vendor/adineh_v163/package/core_engine/src/adineh/multi_scenario.py` و `formulation.py` — موتورهای موجود.

## ۲) وضعیت شاخه و CI
- HEAD بررسی‌شده در PR #4: `4ce3e2d341f6946403222294a555dc73876cc0cd`.
- PR #4 باز و Draft است؛ merge نشده.
- Root PR run `51858669570`: SUCCESS.
- Vendor run `51858662817`: SUCCESS.
- Local Supabase DB run `51858669563`: SUCCESS.
- Root push run `51858662810`: Backend و archive/scientific assets موفق؛ Frontend/PWA هنگام آخرین poll هنوز in progress بود. تا تکمیل آن، Root push را کامل سبز اعلام نکن.
- این runها روی سند/commit ممیزی‌اند و هیچ‌کدام پیاده‌سازی قابلیت ساخت خودکار را ثابت نمی‌کنند.

## ۳) یافته‌های واقعی در UI و API
### UI فعلی
- در `frontend/src/App.tsx` بخش ساخت هنوز دو مسیر ناسازگار با قرارداد محصول دارد:
  - research preview به `candidateIngredientRows` متکی است و کاربر باید مواد و قیمت دستی انتخاب/ثبت کند.
  - مسیر multi/operational به `selectedCandidateLots` متکی است و کاربر باید lotها را دستی انتخاب کند.
- دکمه‌های فعلی: «ساخت جیره پیشنهادی (پیش‌نمایش پژوهشی)» و «Candidate عملیاتی (نیازمند محموله و تأیید کامل)».
- این workflow باید با فرم مختصر مشخصات گله و قیمت هدف اختیاری جایگزین شود؛ انتخاب مواد و lot باید server-side باشد، نه در مرورگر.

### API و موتور
- `MultiScenarioFormulationRequest` از `FormulationRequest` ارث می‌برد؛ بنابراین فعلاً آرایه مواد و نیازمندی‌ها را از درخواست می‌گیرد. قرارداد مستقل «فقط مشخصات گله + قیمت هدف» وجود ندارد.
- `resolve_request_requirements` منبع، نسخه، پوشش و مجموعه کامل نیازمندی‌ها را بررسی می‌کند و برای فرمولاسیون lotهای تأییدشده را server-side resolve می‌کند؛ این گیت‌ها نباید حذف شوند.
- `fetch_approved_lot_inputs` lot را فقط در صورت verified بودن، آنالیزهای approved و قیمت فعال معتبر می‌پذیرد. واحد قیمت باید currency/per-kg/as-fed سازگار داشته باشد.
- `engine_guard.py` مقدار `OPERATIONAL_STRAIN_PROFILE_IDS` را فعلاً فقط `COBB500` و `HUBBARD_EFFICIENCY_PLUS` تعریف کرده است. سویه‌های دیگر، حتی اگر در کاتالوگ/پیش‌نمایش دیده شوند، خودکار مجاز به ساخت عملیاتی نیستند. هیچ fallback سویه‌ای نباید اضافه شود مگر source-to-product mapping مستقل، کامل و تأییدشده باشد.
- Multi-Blend و Robust scenario endpointهای موجود در handoff مرحله ۸، development-only و synthetic هستند؛ برای خروجی واقعی فارم استفاده نشوند.
- Multi-Scenario core موجود است و چند گزینه اقتصادی/متنوع‌سازی/کیفی را می‌تواند بسازد؛ گزینه‌ها در `_option` با `production_eligible=false` برمی‌گردند و candidate محسوب می‌شوند، نه تأیید تولید.
- نکته قیمت هدف: در `multi_scenario.py` پارامتر `target_price_per_kg` و `total_budget` صراحتاً سقف سخت هزینه‌اند، نه هدفی که solver باید به آن نزدیک شود. قرارداد محصول می‌خواهد قیمت هدف اختیاری به‌عنوان هدف نزدیک‌شونده تفسیر شود. این باید با objective مستقل و قیود تغذیه‌ای ثابت پیاده شود؛ تغییر معنای پارامتر فعلی بدون سازگاری عقب‌رو ممنوع است.
- مدل ورودی `Ingredient` در `schemas.py` فعلاً فیلد variant_id ندارد، در حالی که Stage 8 الزام variant-bound بودن داده عملیاتی را ثبت کرده است. پیش از auto-selection باید اتصال variant/lot در قرارداد و adapter به‌طور کامل ممیزی و تکمیل شود؛ mapping از ingredient_id به variant_id ممنوع است.

## ۴) راستی‌آزمایی فقط‌خواندنی پروژه زنده Supabase
پروژه شناسایی‌شده از طریق اتصال «Feed Dradinehvand$»:
- Project ref: `rizjpwmyvxvtbyzcnnvr`
- وضعیت: `ACTIVE_HEALTHY`
- PostgreSQL: 17.12.0.002
- هیچ DDL، migration، seed، write یا تغییر داده‌ای در این ممیزی اجرا نشد.

شمارش‌های خوانده‌شده در زمان ممیزی:
| جدول/گیت | تعداد |
|---|---:|
| tenant_memberships | 1 |
| ingredient_lots | 2 |
| ingredient_analyses با review_status=approved و superseded_at خالی | 0 |
| ingredient_lot_prices | 2 |
| ingredient_variants با approval_status=approved | 0 |
| ingredient_use_policies با approval_status=approved | 0 |
| requirement_profiles با approval_status=approved | 27 |
| requirement_values | 3295 |
| engine_runs | 2 |

توزیع وضعیت lotها:
- هر دو lot: `status=unverified`
- هر دو lot: `coa_review_status=not_submitted`
- قیمت‌های ثبت‌شده با currency برابر IRR هستند، اما وجود quote به‌تنهایی به معنی lot یا آنالیز واجد شرایط نیست.

**نتیجه قطعی:** در لحظه ممیزی هیچ lot واجد شرایط با آنالیز تأییدشده و هیچ سیاست مصرف علمی تأییدشده‌ای وجود ندارد. بنابراین موتور نباید اکنون از داده زنده جیره عملیاتی بسازد. این block باید در UI با علت دقیق نمایش داده شود، نه اینکه با داده مرجع، صفر، synthetic یا قیمت فرضی دور زده شود.

## ۵) پیامدها و ترتیب اجرایی
1. ساخت قرارداد نسخه‌دار `AutoFormulationRequest` که فقط مشخصات گله، پروفایل/منبع انتخاب‌شده توسط resolver، ارز و قیمت هدف اختیاری را می‌پذیرد؛ مواد و lotها از client دریافت نشوند.
2. پیاده‌سازی server-side ingredient pool از lotهای همان tenant که verified، COA-approved، دارای variant دقیق و تأییدشده، cohort آنالیز کامل و قیمت معتبر/فعال باشند.
3. اعمال سیاست مصرف تأییدشده و source scope روی هر ماده؛ مواد بدون policy یا با policy مبهم حذف/مسدود شوند و علت در پاسخ ثبت شود.
4. requirement resolver باید برای سویه/جنس/سن منبع دقیق، coverage کامل، نسخه و digestibility/energy system سازگار فراهم کند. تا آن زمان ساخت مسدود بماند.
5. استفاده از solver و Multi-Scenario موجود برای تولید گزینه‌های feasible؛ افزودن گزینه نزدیک‌ترین هزینه به قیمت هدف با objective مستقل. هدف قیمت نباید قید تغذیه‌ای را تضعیف کند.
6. اتصال compare/select/edit/recalculate به نسخه‌های immutable؛ محاسبه سریع UI با اعتبارسنج مستقل سرور اشتباه گرفته نشود.
7. ساخت customer report جدولی فارسی RTL با جدول ترکیب در kg/ton و درصد، جدول نیاز/تأمین/اختلاف، اقتصاد، provenance، نسخه و print/PDF.
8. تفکیک کامل analysis/build draftها و تست cross-mode، tenant isolation، version history، rounding/mass balance، target-price infeasible، report/print و E2E.
9. اجرای CI کامل روی SHA نهایی و تأیید deploy همان SHA روی سرویس متصل به branch.

## ۶) معیار توقف و عدم‌ادعا
- تا وقتی داده واقعی lot/COA/assay/price/policy و requirement profile واجد شرایط وجود ندارد، نتیجه قابل ارائه به مشتری یا production-eligible ساخته نشود.
- وجود 27 پروفایل approved به معنی operational بودن همه سویه‌ها نیست.
- دو قیمت موجود، بدون آنالیز تأییدشده و policy، برای LP کافی نیستند.
- Stage 8 و release gateها را فقط بر اساس CI سبز PASS اعلام نکن.
- این سند ممیزی است، نه ادعای تکمیل feature. در این نشست هیچ کد اجرایی ساخت جیره یا schema زنده تغییر نکرد.

## ۷) دستور برای گفت‌وگوی بعدی
قبل از هر کد:
1. این سند و `BUILD_MODE_PRODUCT_REQUIREMENTS_FA.md` را بخوان.
2. HEAD، PR و CI را تازه‌سازی کن؛ SHAهای این گزارش را به‌عنوان وضعیت دائمی فرض نکن.
3. وضعیت داده زنده را دوباره فقط‌خواندنی بررسی کن.
4. از همان موتورهای موجود توسعه بده و ابتدا قرارداد auto ingredient resolution و variant identity را تکمیل کن.
5. خروجی candidate را هرگز به‌عنوان جیره تأییدشده مشتری نمایش نده تا گیت‌های مستقل عبور کنند.
