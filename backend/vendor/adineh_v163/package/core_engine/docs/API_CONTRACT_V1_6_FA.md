# قرارداد API موتور آدینه v1.6

## 1) واحدهای استاندارد داخلی

- inclusion: کسر kg/kg در بازه 0 تا 1؛ UI می‌تواند درصد نشان دهد.
- قیمت: `IRR/kg`؛ تبدیل تومان/کیسه/تن باید در PriceBook با وزن بسته و واحد صریح انجام شود.
- همه nutrient values باید `unit`, `basis` و `system_id` داشته باشند.
- digestibility systems: `SID`, `AID`, `CR`؛ هیچ relabel یا تبدیل ضمنی مجاز نیست.
- `site_id` از context احراز هویت backend می‌آید؛ نه از مقدار قابل اعتماد client.

## 2) مسیرهای اصلی موتور

| هدف | تابع |
|---|---|
| انتخاب مواد فعال از storage | `select_active_ingredients` |
| تحلیل فرمول دستی | `analyze_manual_formula` |
| ساخت draft و اعمال تغییرات | `prepare_manual_workbench` |
| بالانس مجدد بعد از تغییر | `optimize_manual_workbench` |
| فرمول کم‌هزینه | `solve_least_cost` |
| گزینه‌های اقتصادی/کیفی/تنوع تأمین | `generate_multi_scenario_formulations` |
| قیمت و quote snapshot | `build_price_snapshot` |
| اجرای سناریوهای قیمت | `run_price_sensitivity` |
| قیمت زمان‌بندی‌شده و قرارداد | `run_dated_price_scenarios` |
| چندفرمول با موجودی مشترک | `solve_multi_blend` |
| premix قابل استفاده مجدد | `build_reusable_premix`, `expand_formula_with_premixes` |
| سناریوهای دوز آنزیم | `run_enzyme_dose_tier_scenarios` |
| robust interval LP | `solve_interval_robust` |
| تشخیص infeasibility | `diagnose_infeasibility`, `solve_least_cost_with_diagnostics` |
| حساسیت پارامتریک نیاز | `run_nutrient_requirement_sweep`, `run_energy_density_sweep` |
| گزارش Feed Specification | `build_formula_report`, `compare_formula_reports` |
| Mixing Sheet | `build_mixing_sheet`, `reconcile_actual_weighing` |
| معادله تغذیه‌ای سفارشی | `calculate_derived_nutrient`, `apply_equation_to_ingredient` |
| True Protein | `calculate_digestible_true_protein` |
| برنامه خرید | `plan_procurement`, `plan_procurement_from_availability` |
| سناریوهای چندمتغیره | `run_multi_parametric_scenarios` |
| قیمت آستانه‌ای ماده استفاده‌نشده | `analyze_ingredient_entry_prices` |
| ریسک تجربی ترکیب مواد | `simulate_empirical_nutrient_risk` |
| محاسبه هزینه خوراک نهایی/کیسه | `calculate_finished_feed_costing` |
| پیش‌بینی موجودی و نقطه سفارش | `project_raw_material_stock` |
| screening پلت و ظرفیت پرس | `screen_pellet_mill_formula` |
| ارزیابی quadratic response | `evaluate_quadratic_response` |
| بهینه‌سازی response surface کاربر | `optimize_quadratic_response_scenario` |

## 3) وضعیت‌ها

- `OPERATIONAL`: فقط وقتی داده‌ها، variant، lot، COA، قیمت و availability الزامات سخت را پاس کنند.
- `SCENARIO`: ویرایش دستی، قیمت عمومی/غیرقطعی، ضرایب equation، premix محاسباتی، enzyme tier یا داده بررسی‌نشده.
- `NON_COMPLIANT`: فرمول با active spec سازگار نیست.
- `EXPERT_ACCEPTED_DEVIATION_NOT_COMPLIANT`: کاربر علت deviation را پذیرفته، اما نتیجه هنوز non-compliant است.
- `ROBUST_SCENARIO_VALIDATED`: interval LP سناریویی پاس شده؛ این وضعیت production approval نیست.
- `ROBUST_VALIDATED`: interval LP با داده lot-assay و policy صریح پاس شده؛ باز هم release نهایی نیازمند gateهای بیرونی است.

## 4) PriceBook و site

- اگر `site_id` تعیین شده، quote و availability باید همان site را داشته باشند.
- global quote/availability فقط با opt-in صریح قابل استفاده است.
- generic variant quote و generic availability به‌صورت پیش‌فرض ممنوع‌اند.
- quoteهای هم‌اولویت و هم‌تاریخ مبهم‌اند؛ انتخاب دستی quote ID لازم است.
- هر quote می‌تواند `valid_until`, `observed_at`, `lot_id` و `site_id` داشته باشد؛ offer منقضی نباید در snapshot انتخاب شود.
- OPERATIONAL price snapshot باید `PRICE_SNAPSHOT_READY`، تازه، با واحد تأییدشده و quote status=APPROVED باشد.
- `MARKET_REFERENCE` حتی اگر unit آن بعداً تأیید شود، به‌تنهایی operational supplier price محسوب نمی‌شود.
- `INVOICE_HISTORY` و `MANUAL_OVERRIDE` در OPERATIONAL باید به lot دقیق متصل باشند؛ supplier offer باید variant/site دقیق داشته باشد.
- public market reference موجودی یا supplier offer نیست.
- قیمت ITPNews تا زمان تأیید مستقل واحد/ارز، `PORTAL_UNIT_NOT_EXPLICIT` و PENDING_REVIEW باقی می‌ماند.

## 5) API مجاز برای manual edits

کلاینت فقط intent و تغییرات را ارسال می‌کند. Backend باید:
1. کاربر و tenant را احراز کند؛
2. نقش Nutritionist/Formulator را بررسی کند؛
3. در صورت حذف/تضعیف constraint، مجوز ویژه و reason را الزام کند؛
4. snapshot پایه و نسخه draft را ذخیره کند؛
5. audit event append-only ایجاد کند؛
6. هر تغییر ماتریس را SCENARIO کند؛
7. validator مستقل را اجرا کند؛
8. خروجی را بدون `production_eligible=true` نگه دارد.

## 6) محدودیت‌ها

- LP sensitivity محلی است؛ برای شوک قیمت/نیاز باید full re-solve اجرا شود.
- interval robust مدل جعبه‌ای قطعی است؛ احتمال، همبستگی و توزیع آماری ندارد.
- enzyme tierها discrete scenario هستند؛ kinetic response continuous نیست.
- energy-density sweep به معنی biological optimum یا profit optimum نیست.
- `production_eligible` در این handoff package عمداً false می‌ماند.


## 7) Multi-parametric and entry-price analysis
- `run_multi_parametric_scenarios` برای هر scenario یک LP مستقل اجرا می‌کند؛ price، nutrient bounds، ingredient bounds و active ingredient set در نسخه کپی‌شده تغییر می‌کنند.
- هیچ قید تغذیه‌ای خودکار relax نمی‌شود و همه نتایج SCENARIO هستند.
- `analyze_ingredient_entry_prices` با binary search و full LP re-solve، آستانه قیمت ورود یک ماده استفاده‌نشده را برآورد می‌کند. این عدد قیمت بازار یا quote نیست.

## 8) Empirical risk analysis
- `simulate_empirical_nutrient_risk` حداقل دو ردیف نمونه برای هر ماده مصرفی می‌خواهد.
- ردیف‌های هر ماده به‌صورت empirical bootstrap نمونه‌گیری می‌شوند؛ هیچ توزیع نرمال فرض نمی‌شود.
- همبستگی مواد مغذی درون هر ردیف یک ماده حفظ می‌شود؛ draw مواد مختلف مستقل فرض می‌شود.
- خروجی probability فقط به lot، variant، روش و تاریخ نمونه‌های ورودی مربوط است؛ برای n کم ناپایدار است و production approval نیست.

## 9) Finished-feed costing, stock projection and pellet screening
- هزینه مواد، shrink، overhead، freight، packaging، margin و tax از هم جدا هستند؛ هیچ نرخ مالیاتی/سود/هزینه ایرانی hard-code نشده است.
- stock projection فقط stock فیزیکی با status معتبر و site/variant مطابق را می‌شمارد؛ price عمومی stock نیست.
- pellet screening بر اساس weighted ingredient profile است؛ PDI، fines، pellet durability و throughput واقعی باید با داده کارخانه سنجیده شود.


## 10) Quadratic response scenario (BQP-inspired, not classic BQP)
- `QuadraticResponseModel` باید intercept، ضرایب خطی/درجه‌دوم، metadata مبدأ، metadata دریافت روزانه، دامنه ورودی، population scope و source locator داشته باشد.
- هیچ ضریب پیش‌فرض زیستی ارائه نمی‌شود.
- `optimize_quadratic_response_scenario` با fixed feed intake، feed-budget cap و multi-start SLSQP یک local candidate می‌دهد؛ global optimum تضمین نیست.
- خروجی همیشه SCENARIO و `production_eligible=false` است؛ استفاده عملیاتی به مدل محلی مستقل، اعتبارسنجی فارم و sign-off نیاز دارد.


## 11) مسیرهای API تحلیل دقیق و حل‌گر

| هدف | Endpoint | Engine / نتیجه |
|---|---|---|
| Legacy analysis compatibility | `POST /v1/rations/analyze` | Legacy؛ برای مصرف‌کنندگان قدیمی |
| Exact Formula Analysis | `POST /v1/rations/analyze/v1.6.3` | `manual_formula_analysis_v163`؛ فقط تحلیل، بدون تغییر inclusions یا optimize |
| Operational candidate preview | `POST /v1/rations/formulate/v1.6.3-preview` | `ration_lp_v163_preview`؛ نیازمند approved source/profile، lot assay، price و policy |
| Research candidate preview | `POST /v1/rations/formulate/research-preview` | `ration_lp_research_preview`؛ user-entered/literature/lab + price؛ غیرعملیاتی |
| Manual re-optimization | `POST /v1/rations/manual-workbench/reoptimize` | `manual_workbench_v163`؛ draft/candidate مستقل از تحلیل ثابت |

در exact analysis، currency با IRR پیش‌فرض برای سازگاری قدیمی و از UI به‌صورت صریح ارسال می‌شود. پاسخ تحلیل برای UI شامل `nutrients[]`, `mass_balance`, `cost_per_kg_as_fed`, `currency`, `compliance_status`, `formula_changed=false` و `optimization_performed=false` است. این endpoint به هیچ وجه جیره را optimize نمی‌کند.
