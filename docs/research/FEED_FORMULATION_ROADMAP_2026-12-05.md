# Feed formulation research and product roadmap

Date: 2026-12-05

This note records external design patterns worth evaluating for the Adineh ration platform. It does not import third-party code or data. Any implementation must preserve source licensing and poultry-specific validation.

## 1. Transparent least-cost core

Pesti et al. (2024), *Teaching the principles of least-cost poultry feed formulation utilizing the Solver function within a computer software workbook*, Poultry Science 103:103636, DOI: 10.1016/j.psj.2024.103636, describes UffdAu as a teaching workbook with separate ingredient-composition, nutrient-specification and price/bound inputs. The paper describes LP formulation, nutrient ratios, digestibility coefficients, net-energy equations, step-function approximations for nonlinear enzyme responses, shadow-price/sensitivity analysis and multi-blending.

Reference: https://pmc.ncbi.nlm.nih.gov/articles/PMC11000179/
Workbook resource: https://www.poultryhub.org/research/resources-for-researchers/uffdau

Product implications:
- Keep the LP model deterministic, inspectable and auditable; keep ingredient matrix, nutrient specs, prices and inclusion policies separate.
- Add a solver explanation panel: active constraints, binding nutrient bounds, slack, dual values/shadow prices and infeasibility diagnostics.
- Add parametric sensitivity reports for ingredient price, nutrient targets and raw-material bounds.
- Add multi-blend planning for several diets sharing limited ingredient inventory.
- Model nonlinear additives/enzymes only through explicitly documented piecewise/step approximations, with response curves and validation metadata. Do not silently linearize biological effects.

## 2. Compare with established teaching tools

UGA Extension maintains WUFFDA and a broader poultry nutrition toolkit including ingredient safety optimization, nutritional requirement modeling and premix formulation tools.

Reference: https://fieldreport.caes.uga.edu/publications/RB438-EN/wuffda-english/
Toolkit: https://poultry.caes.uga.edu/extension/poultry-nutrition/tool-kit.html

Product implications:
- Add a premix-specific formulation workflow distinct from complete-feed formulation.
- Add a maximum-ingredient optimization/safety study workspace, clearly separated from routine least-cost formulation.
- Add a requirements-modeling workspace for fitting dose-response data only when trial data and statistical validation are available.

## 3. Multi-objective and uncertainty-aware optimization (research track)

Uribe-Guerra et al. (2024), *Feed formulation using multi-objective Bayesian optimization*, Computers and Electronics in Agriculture 224:109173, DOI: 10.1016/j.compag.2024.109173, explores multi-objective Bayesian optimization and nutrient-content variability in pig diets. It is not direct validation for broiler diets.

Reference: https://www.sciencedirect.com/science/article/pii/S0168169924005647

Product implications:
- Keep Bayesian or robust optimization as a future optional decision-support layer, not a replacement for the verified LP baseline.
- First collect representative ingredient-lot assays, supplier variability, price histories and finished-feed lab results.
- Compare deterministic least-cost, robust-feasibility and Pareto alternatives on held-out farm/lot data before any production use.
- Report cost, nutrient-risk, formulation stability and ingredient availability as separate objectives; never hide the trade-off in a single opaque score.

## 4. Prioritized implementation order

1. Close the scientific/legal policy registry and ingredient-lot assay provenance gates.
2. Finish backend, frontend and offline synchronization tests.
3. Add LP diagnostics (binding constraints, slack, dual values, infeasibility explanations).
4. Add price/requirement sensitivity analysis and scenario comparison.
5. Add multi-blend inventory optimization.
6. Add premix-specific workflow and MIOW-style ingredient safety study workspace.
7. Prototype robust/multi-objective optimization using poultry-specific data; keep it experimental until externally validated.

## Release boundary

A feature appearing in this roadmap is not approved for clinical or commercial use. No numerical ingredient limit, nutrient response curve, or optimization objective may be promoted to production without a traceable source, applicable license, explicit biological scope and review evidence.
