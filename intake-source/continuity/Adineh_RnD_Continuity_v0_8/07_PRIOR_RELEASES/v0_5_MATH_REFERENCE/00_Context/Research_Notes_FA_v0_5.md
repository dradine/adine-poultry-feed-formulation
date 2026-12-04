# یادداشت پژوهشی تکمیلی v0.5

## 1) نسخه‌های رسمی سویه‌ها که در این ممیزی پیدا شدند
- Ross: مکمل تغذیه‌ای 2025 موجود است؛ عددی‌ترین مشخصات Ross که در منبع رسمی عمومی پیدا شد 2022 است. مکمل 2025 همچنان AMEn را روش ترجیحی معرفی می‌کند و به WPSA 1989 ارجاع می‌دهد.
- Arbor Acres: مکمل توضیحی 2025 و مشخصات عددی 2022 جدا نگهداری شوند.
- Cobb500: مکمل رسمی Broiler Performance & Nutrition Supplement که در منابع عمومی پیدا شد 2022 است. اسناد breeder دیگر Cobb در 2026 به‌معنی نسخه جدید Cobb500 broiler nutrition supplement نیستند.
- Hubbard Efficiency Plus: راهنمای مواد مغذی V-2022-03 و Performance Objectives 2023 جدا نگهداری شوند.
- Arian: در پروژه دفترچه رسمی موجود نیست؛ کاربر Ross 308 proxy را مجاز دانسته است. خروجی نباید به‌عنوان استاندارد اختصاصی آرین معرفی شود.

## 2) NASEM 2026
NASEM 2026 نیازهای جوجه گوشتی را وزن‌محور و با confidence classes ارائه می‌کند. سطح اطمینان باید به همراه هر مقدار ثبت شود. داده‌های carry-forward از NRC 1994 از مقادیر جدید جدا باشند. NASEM values حداقل‌های توصیه‌شده‌اند؛ breeder target و margin policy باید لایه مستقل داشته باشند.
- Table 14-3 extracted SID Lys equations: candidate, 108–4306 g only; official table image and cohort footnote must be checked before release.
- Table 14-1 energy footnote in the working project PDF appears to print kcal/kg where the arithmetic implies Mcal/kg. Treat as a probable source-unit typo, not a confirmed publisher correction until official page image is checked.
- Table 14-5 unit basis should be captured exactly from its footnote; do not infer "per bird per day" from the word Daily in its title.
- The previous claim that Table 14-4/14-7 headings are swapped is not confirmed. The official online table of contents identifies 14-4 as macromineral documentation and 14-7 as vitamin documentation; verify the working PDF table bodies before carrying any swap claim forward.
- Table 6-1 row 21 chemical identity remains a source-image check.

## 3) Sakomura 2026 equations
- Gompertz derivative needs ×1000 when BP is kg and PD is g/day.
- Allometry should be interpreted as log-intercept form ln(Y_g)=a+b ln(BP_g); this matches Gous 2024 and avoids ln(negative a).
- Model 1: BWG g/day and AAD mg/day are supported by the 2015 primary model; the 2026 review footnote says kg, which is dimensionally inconsistent.
- Model 2: BP in kg in the maintenance term; FP in g; PD/FPD in g/day; AAb/AAf in mg/g. Feather loss rate is conflicted at 0.001 vs 0.01/day; blocked.

## 4) MsChick 2026
Useful as architecture reference: daily deterministic average-bird model, NE and SID-AA, body protein/lipid partitioning, feed intake observed/simulated modes. Limitations: code and input workbook not public at publication; model is average bird, not individual variation; calibrated profiles and breeder targets are limited; the paper reports assumptions that should not be generalized to all lines; no dedicated Ca/P submodel. Use architecture, not unverified coefficients.

## 5) NE equations
Two candidate empirical predictors are retained as separate experimental equations:
- AMEn-based: NE = 0.808×AMEn − 0.017×CP + 0.031×EE.
- AME-based: NE = 0.815×AME − 0.026×CP + 0.020×EE − 0.024×NDF.
Units in cited work: MJ/kg DM; CP/EE/NDF in % DM. Do not mix the equations or feed them mismatched energy systems. AMEn remains v1 production baseline because current breeder guidance still uses it.

## 6) Software benchmark conclusions
- UFFDA/WUFFDA/UffdAu: transparent educational LP and ratio constraint references.
- FeedForté: poultry-specific SID-AA ratios and DEB at solve time.
- Feedsoft/FACT: shadow prices, price sensitivity, infeasibility and multi-blend planning.
- BESTMIX: lot/lab/NIR traceability and quality feedback.
- HYBRIMIN: formulation connected to production workflows.
- OptiFormula: multi-plant/multi-period stock and logistics.
- Allix3: process and product-specific adjustments.
These are public-feature benchmarks, not tested commercial implementations.

## 7) Software deployment
Pyomo is the model-building layer; HiGHS is the LP/MILP solver. Supabase is the data/auth/RLS layer. Do not run optimization in Supabase Edge Functions; use an external Python worker because of CPU time limits. RLS must be enabled and tested per operation.
