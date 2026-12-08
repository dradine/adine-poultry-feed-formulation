# ممیزی یکپارچه معماری، موتور و داده — 2026-12-05

## دامنه و روش ممیزی

این گزارش بر اساس بررسی مستقیم مخزن GitHub، شاخه فعال، فایل‌های معماری و گزارش‌های CI، سورس Backend و Frontend، migrationهای مخزن و پرس‌وجوی فقط‌خواندنی از پروژه مستقل Supabase تهیه شده است. در این نوبت هیچ SQL تغییردهنده، migration، حذف داده یا تأیید علمی انجام نشد.

## وضعیت GitHub و فایل‌های مرجع

- Repository: `dradine/adine-poultry-feed-formulation`
- Working branch: `feature/v0.10-foundation`
- PR #2: open, Draft, not merged.
- Commit پیش از این pass: `09d22198a975936a4b7763e5ecbaca35e59be304`.
- Commit همگام‌سازی فایل‌ها: `5a4f3b84f1b23be306ed6947b1097e6f2f5da823`.
- سه فایل زیر در main موجود بودند ولی در شاخه فعال نبودند؛ اکنون بدون تغییر بایت‌ها در شاخه فعال نیز ثبت شده‌اند:
  - `NASEM2026_user_provided_working_copy.pdf`
  - `Adineh_Internal_Research_Engine_v1_1_Final.zip`
  - `Adineh_RnD_Continuity_v0_8_DOWNLOAD_2.7z`

## معماری فعلی که در سورس مشاهده شد

| لایه | فناوری/مسئولیت |
|---|---|
| رابط | React 19، TypeScript، Vite 7، فارسی و RTL |
| PWA | Service Worker، manifest و cache پوسته/دارایی‌های ثابت |
| ذخیره‌سازی محلی | Dexie 4 / IndexedDB، پیش‌نویس و Outbox |
| حل‌گر آفلاین | HiGHS WASM در Web Worker |
| API | FastAPI، Python 3.11، Pydantic |
| حل‌گر سمت سرور | SciPy `linprog(method="highs")` |
| پایگاه داده | Supabase PostgreSQL 17 |
| امنیت | JWT verification در Backend، tenant membership/role، RLS و Storage خصوصی COA |
| ثبت نتیجه | engine version، source snapshot، hash ورودی/خروجی و independent validation |

دو workflow سطح بالا باید جدا باقی بمانند:
1. **Ration analysis:** تحلیل فرمول ورودی بدون تغییر خودکار آن.
2. **Automatic formulation:** تولید candidate با نیازهای تأییدشده، lotهای مجاز، قیمت معتبر، محدودیت مصرف و independent validator.

موتورهای علمی/محاسباتی باید از UI مستقل باشند و از قراردادهای immutable و نسخه‌دار استفاده کنند. خروجی feasible حل‌گر به‌تنهایی توصیه تغذیه‌ای نیست.

## وضعیت موتورهای اجرایی و پژوهشی

### موتورهای فعال در v0.10.2
- `ration_analysis@0.10.2`
- `ration_lp@0.10.2`
- LP از SciPy/HiGHS؛ تحلیل و بهینه‌سازی از هم جدا.
- کنترل metadata برای unit، basis، digestibility system و energy system.
- کنترل mass balance و inclusion bounds.
- گردکردن محدود به bounds و independent re-validation پس از rounding.
- ذخیره candidate با وضعیت عدم تأیید و ثبت provenance.

رجیستری دیتابیس نسخه‌های 0.10.2 را `test_passed` ثبت کرده است؛ این وضعیت نه scientific approval است و نه production approval.

### موتور تحقیقاتی v1.1
معماری مورد انتظار در workbook شامل ۱۲ سرویس/موتور مستقل است: Reference & Provenance, Flock Context, Growth Potential, Realized Growth Response, Compensatory Growth, Requirement, Ingredient Matrix, Ration Analysis, Formulation Optimizer, Independent Validator, Economics و Decision Orchestrator.

این ZIP اکنون در شاخه فعال موجود است، اما هنوز به Backend متصل نشده است. موانع فنی ثبت‌شده:
- اختلاف nutrient IDها و نبود crosswalk قطعی.
- اختلاف basisهای `as_fed`, `dry_matter`, `as_reported`.
- تفاوت AME و AMEn و ابهام ME system.
- جداسازی total AA از AID/SID و لزوم تطبیق دقیق گونه/فرآوری/ماده اولیه.
- تفاوت ingredient aliasها مانند `DDGS` و `CORN_DDGS`.
- تفاوت مدل provenance/evidence/approval میان ZIP و دیتابیس.
- نبود hash معتبر برای `scipy==1.17.0` در lockfile موتور.
- CSV گزارش Evonik دارای ۱۶ ستون در header و ۱۷ فیلد در ۵۰ ردیف.
- گزارش ۲۷۶ تست و coverage ۹۲٪ داخل archive هنوز مستقل بازتولید نشده است.

بنابراین اتصال مستقیم ZIP به مسیر production ممنوع است. ابتدا باید adapter typed، fail-closed و source-aware ساخته شود و با golden tests مستقل اعتبارسنجی گردد.

## ممیزی زنده Supabase

پروژه مستقل `rizjpwmyvxvtbyzcnnvr` فعال و روی PostgreSQL 17 است.

| شاخص | مقدار زنده |
|---|---:|
| Migration records | 74 |
| Public base tables | 36 |
| RLS-enabled tables | 36/36 |
| RLS policies | 42 |
| Ingredient catalog | 48 |
| Reference profiles | 133 |
| Reference nutrient values | 483 |
| AA digestibility observations | 704 |
| Digestibility summaries | 7 |
| Inclusion guidance | 39 |
| Quality marker definitions | 57 |
| Quality marker reference values | 7 |
| Source documents | 46 |
| Source versions | 52 |

Profile status: 91 partial، 40 missing، 2 ambiguous، 0 complete.

Source-version approval: 52/52 draft. License metadata: 45 unknown، 2 research_only، 5 public_domain. Public-domain metadata به‌تنهایی تأیید علمی یا نسخه‌ای ایجاد نمی‌کند.

Ingredient-use-policy registry و review log هر دو صفر هستند. Tenant، membership، ingredient lot، analysis، price، engine run و formula candidate نیز همگی صفر هستند. در نتیجه در حال حاضر هیچ اجرای واقعی مبتنی بر داده tenant/lot وجود ندارد.

### هشدار مهم migration drift

تعداد فایل‌های migration محلی و رکوردهای remote هر دو ۷۴ است؛ اما فقط ۵۰ version identifier دقیقاً یکسان‌اند و ۲۴ timestamp mismatch وجود دارد، هرچند نام migrationها تطبیق دارند. این وضعیت را نمی‌توان exact match نامید. تا بررسی تطبیق version/name و محتوای SQL، هیچ `db push` یا migration جدیدی اجرا نشود. این نوبت هیچ migrationی اجرا نکرد.

### امنیت و Advisorها
- Security Advisor: بدون finding.
- Health Advisor: بدون finding.
- Performance Advisor: ۵۰ unused-index در سطح INFO.
- RLS برای هر ۳۶ جدول public فعال است؛ FORCE RLS روی هیچ‌کدام فعال نیست و باید با توجه به مالکیت جدول و مسیر دسترسی privileged جداگانه ارزیابی شود.

## ارزیابی معماری و گیت‌های باز

1. **Migration provenance:** رفع اختلاف ۲۴ version با بررسی فایل/محتوا؛ عدم اجرای migration تا آن زمان.
2. **Source governance:** همه نسخه‌های منبع هنوز draft هستند؛ policy مصرف مواد اولیه و review log خالی است.
3. **Ingredient matrix:** پوشش ۴۸ ماده catalog به معنای کامل بودن پروفایل نیست؛ ۰ پروفایل complete.
4. **Lot provenance:** داده واقعی lot/COA/lab/price وجود ندارد.
5. **Tenant isolation:** هیچ tenant/member برای آزمون زنده وجود ندارد؛ تست دو کاربر مستقل لازم است.
6. **Offline sync:** تست unit و PWA smoke وجود دارد، اما پذیرش end-to-end در قطع شبکه، retry، conflict و دستگاه واقعی باقی است.
7. **Engine v1.1:** هنوز integration نشده و runtime test suite آن مستقل اجرا نشده است.
8. **Biological validation:** آزمون مزرعه‌ای، feed-mill constraints، backtesting و بازبینی مستقل متخصص لازم است.
9. **Release operations:** device matrix، monitoring، load test، backup/restore و owner acceptance هنوز gate هستند.

## ترتیب اصلاحات پیشنهادی

1. تثبیت migration history و SQL hashها، بدون دستکاری داده زنده.
2. اصلاح و اجرای مستقل تست‌های archive v1.1 در محیط locked.
3. ساخت adapter و golden testهای nutrient/basis/identity/provenance.
4. تکمیل و بازبینی علمی بانک مواد اولیه و policyهای محدودیت مصرف.
5. bootstrap هویت reviewer و tenant فقط با حساب/هویت واقعی و مجوز معتبر.
6. تست دو tenant، API bypass، offline conflict و دستگاه‌های واقعی.
7. validation تغذیه‌ای/زیستی و feed-mill و سپس ارزیابی release.

## تصمیم انتشار

**NO-GO / Research & Candidate-only.** نرم‌افزار پایه و تست‌های CI قابل توجهی دارد، اما داده‌های علمی تأییدنشده، migration drift، نبود tenant/lot واقعی و نبود اعتبارسنجی زیستی مانع استفاده از خروجی به‌عنوان دستور جیره تجاری هستند.


## Implementation verification update — 2026-12-05

Code baseline `aa863ba0024d6698d0ebd95c0d339bbca8a6ce4e` passed both push and PR CI runs (#47569848253 and #47569853483). Backend 305 tests, frontend 36 tests, Playwright 2 tests, and v1.1 research-engine 279 tests passed. Production API Docker build and smoke test, OpenAPI, Compose, archive integrity and dependency audits passed.

The v1.1 package is now bundled into Docker and exposed through restricted NASEM research preview routes; it is still not the active optimizer. The patched bundle hash is recorded in `backend/vendor/README.md`. PWA offline HiGHS WASM storage now uses IndexedDB and is verified by browser tests. Frontend tenant-scoped requests consistently include `X-Tenant-ID`. A validated DB CHECK rejects non-positive lot prices.

Live Supabase has 75/75 exact migration-version matches, 36/36 RLS-enabled public tables, no Security/Health Advisor findings, and 50 unused-index INFO notices. Ingredient/source/requirement data remain incomplete and draft; no real lots, prices, analyses, candidates or engine runs exist. Release remains NO-GO.


## Addendum — 2026-12-05 22:45 UTC

A read-only v1.1 lot-matrix preview path is now implemented. The backend reads a single lot, approved active analyses and a unique active positive price with explicit tenant filters; owner/nutritionist authorization is required. The adapter verifies COA/reviewer metadata, same-lot/date/lab consistency, exact nutrient/system/unit/basis mapping and preserves row hashes/source IDs. The actual v1.1 LotMatrixBuilder runs, but the output is marked preview_only=true, optimizer_connected=false, production_eligible=false; policy_evaluation is NOT_PERFORMED. The Persian UI exposes the preview and missing/excluded analytes. Full CI run 47578429688 passed (backend 335, frontend 42, Playwright 2, v1.1 279, Docker build/smoke, OpenAPI, Compose and PWA/offline). This does not close the major release gates: zero operational lot/price/analysis rows, no complete ingredient profiles, 13 draft requirement profiles, no optimizer integration and no field validation.


## Addendum — operational assay cohort gate (2026-12-06)

The shared v1.1 cohort validator is now invoked by the active optimizer's lot input loader as well as the read-only preview endpoint. It requires verified non-deleted lot, approved/accepted COA, tenant/lot match, active approved non-superseded analyses, reviewer/time, method, sample date and lab, with a single date and lab across all rows. Unsupported analytes are included in cohort consistency checks so they cannot bypass date/lab validation. This is intentionally fail-closed. CI head 18b1ffe5c1e674a08bbfcf1e1c4d83cb4d0f94a7 passed: backend 337, frontend 42, Playwright 2, Docker build/smoke, OpenAPI, Compose, PWA/offline and dependency audits.
