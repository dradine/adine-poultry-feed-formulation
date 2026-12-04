# آدینه — قرارداد توسعه پیش از انتقال v0.3

**وضعیت:** `NO-GO` برای full build. این سند قرارداد ممیزی است، نه مجوز تصمیم‌گیری علمی توسط برنامه‌نویس.  
**تاریخ:** 2026-12-04  
**هدف:** اکانت/تیم دوم فقط کدنویسی کند؛ حق حدس‌زدن نیاز غذایی، ضرایب، دامنه مدل، proxy strain یا margin ایمنی را ندارد.

## 1) تصمیم معماری

- 12 موتور/سرویس اصلی و 8 ماژول پشتیبان تعریف شده‌اند؛ هیچ‌کدام در ZIP v0.2 کدنویسی نشده بودند.
- تحلیل جیره و فرمولاسیون خودکار دو workflow مستقل‌اند؛ داده‌های مرجع و محاسبه مواد مغذی مشترک دارند، اما تحلیل جیره هرگز فرمول ورودی را تغییر نمی‌دهد.
- Growth Potential از Realized Growth جداست؛ رشد بالقوه ژنتیکی با رشد واقعی فارم یا جبران رشد یکی نیست.
- NASEM، breeder specs، مطالعات dose-response، داده فارم و override متخصص، profileهای جدا و نسخه‌دار هستند؛ هیچ میانگین‌گیری یا انتخاب max خودکار مجاز نیست.
- UFFDA/WUFFDA/UffdAu مرجع آموزشی الگوریتمی‌اند؛ هیچ‌کدام runtime تولیدی آدینه نیستند.
- مدل‌های Gompertz, MsChick, BGM, EFG/AVINESP و Ca/P باید adapterهای جدا با scope و version مستقل باشند؛ ضرایب آن‌ها قابل ادغام مستقیم نیستند.

## 2) دسته‌بندی موتورهای اصلی

| ID | موتور | قرارداد اصلی | وضعیت |
|---|---|---|---|
| C01 | Reference & Provenance Registry | source, edition, DOI, page/table, hash, license, population, strain, sex, unit, basis, domain, confidence, conflict state | Partial |
| C02 | Flock Context Service | farm/house/flock/cycle, strain product, sex, age, BW distribution, FI, mortality, environment, health, market target | Partial |
| C03 | Growth Potential Engine | versioned potential growth curves and tissue composition by exact genotype/sex | Blocked for production |
| C04 | Realized Growth Response Engine | observed intake/diet/environment/health → realized BW/ADG/FI/FCR with uncertainty | Blocked pending local longitudinal data |
| C05 | Compensatory Growth Engine | restriction type, timing, duration, severity, refeeding, health → recovery scenarios and uncertainty | Blocked; no universal compensation coefficient |
| C06 | Requirement Engine | daily energy, SID AA, minerals, vitamins, phosphorus, environmental modifiers, explicit margin policy | Incomplete / blocked |
| C07 | Ingredient Matrix Engine | lot-specific COA/lab/NIR, nutrient values, basis, digestibility, energy system, SD/covariance | Blocked for production |
| C08 | Ration Analysis Engine | immutable user ration → supply, deficits/surpluses, ratios, cost, uncertainty and warnings | Partial |
| C09 | Formulation Optimizer | LP/MILP candidate, hard/soft constraints, objective, solver diagnostics | Partial |
| C10 | Independent Validator | separate recomputation of formula, mass balance, nutrient supply, ratios, safety and rounding | Not implemented |
| C11 | Economic Scenario Engine | price snapshots + validated growth/FI/FCR/mortality → cost, margin, break-even, harvest scenarios | Not implemented |
| C12 | Decision Orchestrator | APPROVED / CONDITIONAL / BLOCKED / NEEDS REVIEW, source coverage, uncertainty and approval state | Partial |

## 3) ماژول‌های پشتیبان

1. Nutrient Ontology & Unit Service
2. Strain/Product Registry
3. Safety & Iran Regulatory Rule Engine
4. Feed Manufacturing / Process Constraints
5. Procurement & Multi-Blend Planner
6. Robustness / Sensitivity Engine
7. Data Quality / Lab QC / Uncertainty
8. Reporting / Diagnostics / Audit

## 4) ممنوعیت‌های علمی و داده‌ای

### 4.1 منابع نیاز غذایی
- NASEM 2026 توصیه‌های حداقل برای تولید مطلوب/اجتناب از کمبود می‌دهد؛ این توصیه‌ها به‌صورت خودکار معادل هدف تجاری یا breeder target نیستند.
- NASEM confidence classes باید حفظ شوند: normal font = high confidence; bold+italic = guidance/moderate confidence; shaded = carried over from NRC 1994.
- حاشیه ایمنی باید صریح، نسخه‌دار و قابل مشاهده باشد؛ نه margin ثابت و پنهان برای تمام مواد مغذی.
- نیازهای broiler در NASEM عمدتاً بر مبنای BW هستند؛ phaseهای breeder guide بر اساس سن/market-weight/phase هستند. این دو نگاشت جدا دارند.
- NASEM Table 14-1: Cobb500 early-developing, 1–56 d, male/female؛ فقط SID Lys و فرض‌های همان مدل.
- NASEM Table 14-3: male Ross/Cobb pooled evidence؛ midpoint BW domain 108–4306 g؛ سایر AAها نسبت به SID Lys؛ ضریب 0.89 تبدیل عمومی SID→Total نیست.
- AME, AMEn, NE؛ Total AA, AID, SID؛ total P, available P, nPP, digestible P شناسه‌های مستقل‌اند. تبدیل ضمنی ممنوع.

### 4.2 Strain/product IDs
پروفایل‌ها باید مستقل باشند:
- Arian (official current broiler catalogue missing; BLOCKED)
- Ross 308, Ross 308 AP, Ross 708
- Cobb 500, Cobb 700, Cobb 800, Cobb MV×500 (separate genotype)
- Hubbard Efficiency Plus, EDGE, REDBRO, MINI
- Arbor Acres Plus

نسخه‌های numeric breeder documents:
- Ross numeric nutrition specifications inspected: 2022; 2025 Nutrition Supplement exists but must not be relabelled as a new numeric specification. Performance objectives 2022 end at day 56.
- Arbor Acres numeric nutrition specifications: 2022; 2025 handbook/supplement are separate guidance documents.
- Cobb500 broiler supplement: 2022 in current inspected source library. Cobb800 2026 is not Cobb500.
- Hubbard Efficiency Plus guide: 2023; do not transfer to other Hubbard lines. Vitamin/mineral recommendations may require breeder request.
- Arian profile remains BLOCKED until official current broiler catalogue is supplied and pinned.

### 4.3 Growth and factorial equations
**Gompertz body protein**
\[
BP(t)=BP_m\exp[-\exp(-B(t-t^*))]
\]
If BP is kg and B is day⁻¹:
\[
PD_{g/day}=1000\,B\,BP_{kg}\ln(BP_m/BP)
\]
Sakomura 2026 prints PD as g/day while BP is kg; explicit ×1000 is mandatory. The Cobb500 published initial Wi values do not exactly reproduce BP(0) from Wm/B/t*; do not force both without source resolution.

**Allometry**
\[
\ln(Y)=a+b\ln(BP),\quad Y=e^a BP^b
\]
Sakomura 2026 Table 2 footnote prints ln(a), but some a coefficients are negative. That printed form is mathematically invalid for those values. Gous 2024 Table 6 explicitly uses log-intercept form. Preserve the source typo and exact coefficient scope; do not silently rewrite provenance.

**Sakomura factorial AA**
- Model 1 has a source unit inconsistency in AAD/BWG. Do not implement until the original Sakomura 2015 source or author clarification resolves it.
- Model 2 provisional dimensional contract only: BP/BPm kg; u=BP/BPm; FP g; PD/FPD g/day; AAb/AAf mg/g; FL 0.01/day. The article prose/footnote has inconsistent units; block production use until primary source confirmation.

### 4.4 MsChick / BGM / Ca-P
- MsChick 2026 is a daily NE/SID-AA mechanistic reference, not a complete ration app. Scope: average bird, 0–63 d, thermoneutral, four calibrated Ross308/Cobb500 sex profiles, no Ca/P submodel; its calibration used Aviagen 2014 and Cobb 2015 objectives. Obtain supplementary Notes S1–S4 and Tables S1–S8; map every variable/unit/constant; recalibrate against current product targets.
- BGM 2023 predicts FI, growth, body composition and economic response; reported prediction error reached 15% for FI, BW and body protein in its evaluation. It is a candidate reference, not ground truth.
- Ca/P model 2023 has modules for Ca/P digestion, soft tissue/feather dynamics, body ash and phytase effects; its paper says inversion to dietary requirement was ongoing. Keep it separate.
- EFG and AVINESP are related mechanistic families but differ in parameterization and biological process descriptions; do not merge coefficients.

## 5) Calculation contracts

### 5.1 Ration analysis
For ingredient inclusion fractions `x_i` and nutrient matrix `a_ij` on the same explicit basis:
- `supply_j = Σ_i x_i * a_ij`
- `Σ_i x_i = 1`
- Report nutrient concentration, daily intake if FI is known, ratio, cost, uncertainty, source and warnings.
- Never mutate the supplied ration.
- Unknown nutrient values are NULL/unknown, never zero.
- Missing critical data blocks a definitive result; if a validated uncertainty interval exists, show it explicitly.

### 5.2 LP
\[
\min \sum_i c_i x_i
\]
subject to:
\[
\sum_i x_i=1,\quad L_j\le\sum_i a_{ij}x_i\le U_j,\quad l_i\le x_i\le u_i
\]
All `a_ij`, `x_i`, `c_i` must have compatible basis/units. Cost is per kg as-fed formula unless another basis is explicit.

### 5.3 Amino acid ratio
For `A/B ≥ r`, linearize:
\[
\sum_i(a_{iA}-r a_{iB})x_i\ge0
\]
and add a positive denominator condition `Σ_i a_iB x_i ≥ ε` when biologically required. Test zero denominator, missing denominator and incompatible digestibility bases.

### 5.4 MILP / manufacturing / procurement
- Binary inclusion `y_i`: `min_i*y_i ≤ x_i ≤ max_i*y_i`.
- Batch mass `q_i = x_i * batch_kg`.
- Shared inventory: sum of all formula/period usage cannot exceed lot stock.
- Add minimum order, delivery dates, silo capacity, scale increment, micro-ingredient tolerance, mixer CV, pellet/process and quality-release constraints only when plant data are provided.
- Hard legal/toxicological/withdrawal constraints are never relaxed.

### 5.5 Robustness
Start with scenario LP over validated lot-quality scenarios. Chance constraints require empirical distributions and covariance; do not invent SD or assume normality without evidence.

### 5.6 Daily requirement / FI coupling
`required_feed_% = required_mg_day / (FI_kg_day * 10000)`.
Separate observed FI from predicted FI. If FI is endogenous to diet energy and growth, use a documented outer iteration/coupled model with convergence tolerance, max iterations, damping and fail state. Do not silently use one guessed FI.

## 6) Solver and platform architecture

- Pyomo is the model-building layer, not a solver.
- HiGHS is the initial open-source LP/MILP backend candidate; pin version/options/tolerances and benchmark on realistic formulation fixtures.
- Do not use nonlinear/MINLP solver until a validated nonlinear biological/ingredient relationship is specified.
- Supabase: Auth, Postgres, Storage, RLS, append-only audit.
- Python worker: long-running formulation and growth jobs; do not execute heavy solves inside Postgres triggers or Edge Functions.
- Every run must persist immutable input snapshot/hash, source revisions, lot IDs, prices, model/solver versions, tolerances, solver logs, diagnostics, independent validation and approval state.

## 7) Required Supabase contract

At minimum:
`organizations`, `users_roles`, `source_documents`, `source_parameters`, `nutrient_definitions`, `requirement_profiles`, `ingredient_master`, `ingredient_lots`, `ingredient_analyses`, `ingredient_nutrients`, `price_books`, `formulas`, `formula_versions`, `formula_constraints`, `formula_ingredients`, `formulation_runs`, `solver_diagnostics`, `flock_cycles`, `daily_observations`, `predictions`, `approvals`, `audit_events`.

Before full handoff, specify:
- exact SQL types, PK/FK, unique/index constraints, enums and checks
- RLS matrix by organization and role
- immutable source/raw-observation policy
- API/OpenAPI request and response schemas
- async job queue, retry, timeout and idempotency
- migration/rollback and CI workflows
- multi-tenant, role, concurrency, audit and data-retention tests

## 8) Release states
- `BLOCKED`: source missing, scope mismatch, critical nutrient unknown, hard rule violation or validation failure.
- `NEEDS_REVIEW`: source conflict, uncertain parameter, proxy strain, or out-of-domain risk.
- `CONDITIONAL`: candidate passes numerical checks but a specified expert/data approval remains.
- `APPROVED`: independent validator passes, all required source/data gates closed, authorized human reviewer approves, input hash and model version frozen.
No solver may self-approve its own output.

## 9) Developer phases
**P1 (only phase that may start now):** Auth/RLS, source registry, nutrient ontology skeleton, strain/product registry structure, lot/lab schemas, immutable raw flock data, audit events, storage, async job queue, CI/test harness. No nutrient recommendations or formulation release.

**P2:** Ration analysis and LP/MILP only after selected requirement profile and ingredient matrix are approved; independent validator mandatory.

**P3:** Realized growth, requirement, economics and compensatory models only after current strain sources and local farm data/hold-out validation.

**P4:** Ca/P/phytase, thermal, robust/chance constraints, nonlinear enzymes, multi-site procurement and carcass/economic optimization only after full equations/data/validation.

## 10) Acceptance tests required before full transfer
- Every published equation has golden input/output fixtures from the original source table.
- Unit/basis round trips, invalid conversions, NULL handling and source version conflicts.
- Gompertz analytic derivative vs finite difference and published parameter/initial-condition residual.
- Allometry positive/negative coefficient scope, unit and tissue tests.
- NASEM domain boundaries and population rejection tests (assert actual exception/status; no tautological booleans).
- Full LP/MILP fixture with ≥10 ingredients, ≥20 nutrient constraints, ratios, ingredient bounds, premix, batch and hard safety.
- Infeasible/unbounded and soft-constraint diagnostics; hard constraints never relaxed.
- Independent validator implemented on a separate calculation path.
- Scenario/robust test with a deliberately failing low-quality lot.
- Ingredient import, COA/lab/NIR traceability, version and NULL tests.
- Supabase RLS tests with two organizations and multiple roles.
- Idempotency, retries, concurrency, immutable audit, migration rollback/forward.
- No production release if any hard test or source gate is open.

## 11) Immediate blockers before full transfer
1. Official current Arian broiler catalogue.
2. Exact v1 product variants for Ross/Cobb/Hubbard/Arbor Acres.
3. Official NAP NASEM PDF replacing the third-party watermarked file and complete source/page audit.
4. MsChick supplementary S1–S4 and exact parameter/unit mapping.
5. Primary-source resolution of Sakomura factorial AA unit anomalies and Gompertz initial BP residual.
6. Current numerical breeder documents for each exact line.
7. Iranian ingredient lot COA/lab/NIR, prices, moisture, digestibility and variability.
8. Current Iranian legal limits, additive approvals and withdrawal rules.
9. Farm longitudinal data and hold-out validation.
10. Feed mill equipment/process tolerances and independent nutritionist/veterinarian/QA review.

**Final rule:** The coding account must implement approved contracts only. It must not research, infer or invent scientific inputs. Until all critical blockers are closed, the package is an audit/specification checkpoint, not a production-ready handoff.
