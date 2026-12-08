# نقشه موتورهای آدینه و قراردادهای بین‌موتوری — v1.1.0

| شناسه | موتور | ورودی اصلی | خروجی اصلی | وضعیت بسته |
|---|---|---|---|---|
| C01 | Reference & Provenance Registry | سند، نسخه، DOI/URL، locator، hash | مقادیر versioned با منشأ | CSV registry + master versioned specs + manifest |
| C02 | Flock Context | flock/cycle، شمارش، خوراک، وزن | snapshot معتبر و خطاهای reconciliation | validator اولیه پیاده‌سازی شده |
| C03 | Growth Potential | genotype × sex × age، پارامتر پژوهشی | BP/BWG/feather/lipid trajectory | Sakomura 2026 adapters؛ فقط Ross/Cobb/Hubbard؛ research-only |
| C04 | Realized Growth | داده روزانه flock، FI، محیط، سلامت | رشد تحقق‌یافته و deviation از potential | schema و ورودی پایه؛ مدل کالیبره فارم در مرحله validation |
| C05 | Compensatory Growth | BP gap، refeeding، BPD/AA/Energy/physiology caps | bounded extra BPD + study-specific ADG response | مدل پروتئینی v0.2 بازیابی و به C03 Gompertz متصل شد؛ cmax/tau نیازمند BP/BPD داده فارم؛ مدل Solka 2026 فقط در دامنه مطالعه |
| C06 | Requirement | strain/version/phase، سن/وزن، FI، سیستم nutrient | نیاز روزانه و density | NASEM 2026 + breeder versioned + Arian 1399 |
| C07 | Ingredient Evidence & Matrix | lot assay، prior، manual scenario | ماتریس با metadata و provenance | assay matrix عملیاتی + manual/prior scenario builder |
| C08 | Ration Analysis | فرمول، ماتریس، target و metadata | supply/deficit/excess/cost | read-only analysis با کنترل واحد/basis/system |
| C09 | Multi-Scenario Formulation Optimizer | price snapshot، target price/budget، nutrient targets، matrix، bounds، quality profile | economic/balanced/premium alternatives، Pareto trade-offs، cost and nutrient report | LP با cost cap و objective قابل تنظیم؛ چند گزینه با independent validation |
| C10 | Independent Validator | فرمول و snapshot مواد اولیه | mass/nutrient/ratio/rounding report | پیاده‌سازی مستقل از Solver |
| C11 | Economic Scenario | price snapshot، FI، BW gain، هزینه‌ها | feed cost و margin scenario | محاسبات پایه؛ قیمت و عملکرد واقعی زمان‌دار لازم |
| C12 | Decision Orchestrator | internal/external gates | handoff GO یا production NO-GO | دو سیاست جدا پیاده‌سازی شده |
| S13 | Nutrient Ontology & Units | nutrient forms، units، basis، systems | canonical metadata | unit helpers + strict nutrient metadata |
| S14 | Strain/Product Registry | breeder exact variant و source version | profile و domain | Arian/Ross/Arbor Acres/Cobb/Hubbard نسخه‌دار؛ variantهای دیگر جدا |
| S15 | Safety & Legal | rule + jurisdiction + observation | SafeForm status | fail-closed؛ بدون rule/observation PASS نمی‌دهد |
| S16 | Feed Manufacturing | batch/scale/micro-dose/mixer CV | manufacturing feasibility | محاسبات پایه؛ اتصال واقعی کارخانه در مرحله پایانی |
| S17 | Procurement/Multi-blend/Availability | inventory، formula، batch، purchase minimum، market status | shortage/purchase plan، in-stock caps، full re-formulation after exclusion | procurement baseline + availability filter؛ ERP/contract linkage بعداً |
| S18 | Robustness/Sensitivity | lot scenarios، ranges، cost | worst-case/scenario output | سناریوهای deterministic؛ بدون احتمال آماری |
| S19 | Lab QC/Uncertainty | method، lab، date، SD، approval | lot assay record | قرارداد assay و عدم قطعیت؛ داده آزمایشگاه ایران بعداً |
| S20 | Reporting/Audit | calculation + source + solver diagnostics | explainable output | provenance/data outputs موجود؛ UI/API در پیاده‌سازی اپ |

## قراردادهای مهم

1. **No silent fallback:** هیچ انتقال خودکار بین سویه، variant، جنس، بازار، phase، نسخه منبع یا nutrient system انجام نمی‌شود.
2. **No silent imputation:** داده خالی/نامشخص صفر نیست؛ prior یا مقدار دستی فقط با برچسب جدا وارد می‌شود.
3. **Operational vs scenario:** `OPERATIONAL` فقط lot assay تأییدشده؛ `SCENARIO` برای prior/manual و همیشه non-production.
4. **Units first:** هر target و ingredient nutrient باید unit، basis و system_id یکسان داشته باشند.
5. **Digestibility:** SID، AID و digestible-unspecified جدا هستند.
6. **Energy:** ME، AME، AMEn و NE جدا هستند.
7. **Phosphorus:** total P، available P، nPP و digestible P بدون منبع/روش یکسان‌سازی نمی‌شوند.
8. **Arian:** کاتالوگ 1399 وارد شده؛ ابهام سنی جدول‌ها و عدم تصریح SID حفظ شده است.
9. **External validation:** آزمایشگاه، فارم و کارخانه به مرحله پایانی پروژه موکول شده‌اند؛ GO تحویل کدنویسی معادل GO تولید نیست.

**نکته:** وجود ماژول به معنی validation زیستی/صنعتی آن نیست. وضعیت هر موتور باید از `RELEASE_STATUS_FA.md` و منبع/نسخه آن خوانده شود.


## افزوده‌های v1.3

| شناسه | موتور | ورودی جدید | خروجی جدید |
|---|---|---|---|
| C09a | Multi-scenario optimizer | target price, total batch budget, premium caps, approved quality scores | economic, balanced, premium options |
| C09b | Price book | manual/supplier/market quotes, dates, currency, unit, region, delivery | immutable price snapshot in IRR/kg |
| S17a | Availability-aware formulation | stock, supplier availability, unavailable IDs | candidate filtering, stock-limited inclusion, re-optimization |
| S20a | Market price importer | ITPNews public product page | pending-review quote with source/date/range |

کیفیت و موجودی هیچ‌وقت از قیمت استنتاج نمی‌شوند.
