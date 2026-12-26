# Adineh Core Engine v1.6.3

## معماری

هسته از پنج لایه مستقل تشکیل شده است:

1. **Scientific data & requirements:** strain resolver، نیازهای سن/وزن/جنس/فاز، nutrient metadata، ingredient/variant/lot matrix، digestibility priors و source lineage.
2. **Optimization:** least-cost LP، multi-option formulation، nutrient ratios، ingredient bounds، price caps، local sensitivity، parametric/multi-parametric sweeps و joint multi-blend.
3. **Manual and risk workbench:** manual formula analysis، add/remove/replace/edit، expert override، infeasibility diagnosis، empirical risk bootstrap، price scenarios، robust interval LP، enzyme tiers و premix.
4. **Economics & manufacturing:** finished-feed costing، stock projection، procurement، pellet-mill screening، Feed Specification و Mixing Sheet.
5. **Independent validation & governance:** formula validator، audit/version schema، approval/release gates و site-aware data.

## ماژول‌های کلیدی

| ماژول | مسئولیت |
|---|---|
| `formulation.py` | Least-cost LP، objective، nutrient/ratio constraints، shadow prices و reduced costs |
| `multi_scenario.py` | گزینه‌های اقتصادی، تنوع تأمین، کیفیت، موجودی و قیمت |
| `manual_workbench.py` | تحلیل فرمول دستی، draft edit، حذف/افزودن/جایگزینی، lock و expert override |
| `multi_parametric.py` | سناریوهای چندمتغیره؛ full LP re-solve در هر سناریو |
| `ingredient_entry_price.py` | قیمت آستانه‌ای مواد استفاده‌نشده با binary search و re-solve |
| `price_book.py` | quote normalization، approval، تاریخ اعتبار، variant، site و ambiguity |
| `price_sensitivity.py` / `price_forecast.py` | full re-solve برای سناریوهای قیمت و تاریخ‌های آینده |
| `parametric_sweep.py` | nutrient/energy ranging؛ نه الگوریتم کلاسیک optimum-density |
| `multi_blend.py` | چند فرمول در یک LP با موجودی مشترک |
| `premix.py` | roll-up و expansion مواد premix |
| `enzyme_response.py` | مقایسه دوزهای ثابت آنزیم به‌صورت tier scenario |
| `robust_formulation.py` | deterministic interval-robust LP |
| `empirical_risk.py` | empirical bootstrap از نمونه‌های واقعی مواد و احتمال عبور از قیود |
| `infeasibility.py` | elastic LP برای پیشنهاد تعارض/relaxation بدون اعمال خودکار |
| `ingredient_matrix.py` / `lot_matrix.py` | ماتریس مواد، ضرایب digestibility و داده lot |
| `nutrient_equations.py` / `true_protein.py` | معادلات سفارشی و TP با ضرایب و provenance صریح |
| `formula_report.py` | Feed Specification، nutrient margins، contribution و مقایسه فرمول |
| `mixing_sheet.py` | مقدار توزین، گردکردن، residual و ثبت وزن واقعی |
| `procurement.py` / `stock_projection.py` | خرید، stockout، مصرف روزانه، MOQ، pack size، lead/safety و ظرفیت |
| `feed_economics.py` | هزینه تمام‌شده خوراک، shrink، overhead، freight، بسته‌بندی، margin و tax |
| `pellet_quality.py` | weighted ingredient-profile screening برای پلت؛ نه predictor تجربی PDI |
| `quadratic_response.py` | response surface درجه‌دوم با ضرایب کاربر و multi-start SLSQP؛ local scenario، نه classic BQP |
| `validator.py` | کنترل مستقل موازنه جرم، nutrient/ratio، inclusion و rounding |

## اصول غیرقابل‌تخطی

- inclusion در موتور کسر kg/kg است؛ UI می‌تواند درصد نشان دهد.
- unit، basis و system_id هر ماده مغذی باید روشن باشد.
- CR، SID و AID قابل جایگزینی خودکار نیستند.
- قیمت باید با ارز/واحد/تاریخ/variant/site دقیق منطبق باشد.
- quote بازار عمومی موجودی یا پیش‌فاکتور تأمین‌کننده نیست.
- هر ماتریس دستی یا equation کاربر به SCENARIO تبدیل می‌شود.
- حذف/تضعیف constraint نیازمند نقش مجاز و علت ثبت‌شده است.
- elastic LP هیچ قیدی را خودکار relax نمی‌کند.
- robust interval LP احتمال تولید نمی‌کند؛ empirical bootstrap فقط به نمونه‌های ورودی وابسته است.
- entry price قیمت بازار نیست؛ فقط آستانه تحت قیود فعلی است.
- stock projection فقط رکوردهای معتبر همان site/variant را می‌شمارد.
- pellet screening جایگزین آزمون کارخانه و اندازه‌گیری PDI نیست.
- quadratic response optimizer بدون ضرایب محلی اجرا نمی‌شود؛ fixed FI و local search دارد و global optimum را تضمین نمی‌کند.
- mixing sheet دستور توزین است؛ یکنواختی میکسر را اثبات نمی‌کند.
- `production_eligible` در این handoff عمداً false باقی می‌ماند.

## کاتالوگ نسخه‌دار سویه‌های گوشتی

- شش پروفایل عددی نسخه‌دار: Ross generic 2022، Arbor Acres generic 2022، Cobb 500، Cobb 700، Hubbard Efficiency Plus و Arian 1399.
- Indian River جداگانه با چهار پروفایل، 17 فاز و 629 ردیف nutrient نگهداری می‌شود.
- سیستم AME/AMEn/ME-WPSA، SID/digestible-unspecified/total و روش available-P نباید با یکدیگر مخلوط شوند.
- Cobb 700 مستقل از Cobb 500 است؛ برای Cobb 700 نسبت‌های SID و ریزمغذی‌های جدول مکمل نیز ثبت شده‌اند.
- گونه‌های فاقد منبع دقیق، از جمله Ross 308/AP، Ross 708، Cobb 800 و برخی محصولات Hubbard، به پروفایل نزدیک‌تر proxy نمی‌شوند.
- همه رکوردهای breeder تا approval مستقل، `production_eligible=false` هستند.

گزارش ممیزی و آزمون‌ها: `docs/validation/BREEDER_CATALOGUE_AUDIT_2026-12-10_FA.md`.

## اجرای آزمون‌ها

```bash
python -m pytest -q
python -m compileall -q src tests
python validate_bundle.py
python scripts/validate_sql_static.py
```

برای parity با نرم‌افزارهای مرجع، `docs/COMPETITIVE_BENCHMARK_UFFDA_WUFFDA_UFFDAU_FEEDSOFT_FA.md` و `data/feature_parity_matrix.csv` را ببینید.


## افزوده Indian River در v1.6.2

رجیستری و adapter داده/فاز Indian River با محدودیت‌های صریح در `core_engine/docs/INDIAN_RIVER_INTEGRATION_FA.md` افزوده شده است. این افزوده به معنی تأیید تولیدی یا اتصال کامل LP نیست.


## ماژول‌های جدید v1.6.3
- `src/adineh/compensatory_growth.py`: بازیابی مدل پروتئینی v0.2، اتصال به Gompertz C03، گیت کالیبراسیون farm-holdout و سناریوهای وزن.
- `src/adineh/empirical_recovery.py`: برازش محدود به داده گروهی Solka 2026 و nested leave-one-treatment-arm-out validation.
- `src/adineh/phase_formulation.py`: resolver فاز، اتصال Starter/Pre-Starter به LP و Independent Validator، سیاست صریح source semantics و مسیر premix.
- `data/growth/solka_2026_weekly_performance.csv`: 45 سلول گروه-هفته از مطالعه منتشرشده.
- `data/growth/compensatory_growth_calibration_template.csv`: قالب داده طولی لازم برای کالیبراسیون BP/BPD.
- `data/growth/prestarter_profile_template.json`: قالب خالی؛ هیچ مقدار تغذیه‌ای پیش‌فرضی ندارد.

**محدودیت انتشار:** مدل مکانیکی جبران رشد هنوز کالیبراسیون زیستی محلی ندارد؛ مدل تجربی Solka فقط research-only است؛ همه نتایج Solver/Validator در این بسته `production_eligible=false` باقی می‌مانند.
