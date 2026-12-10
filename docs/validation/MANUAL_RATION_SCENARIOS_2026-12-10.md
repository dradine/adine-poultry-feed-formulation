# Manual ration scenario QA — 2026-12-10

This fixture creates three software-only broiler scenarios (starter, grower, finisher) using explicitly synthetic nutrient matrices and illustrative Iranian market price inputs. It does **not** create ingredient lots, COAs, approved assays, approved requirements, approved ingredient-use policies, or operational prices in Supabase.

## Illustrative input price basis
All input prices are IRR/kg as required by the backend schema. The reference market observations were published as Toman/kg and multiplied by 10 for IRR conversion:
- Maize: 59,500 Toman/kg (approximate)
- Soybean meal: 86,600 Toman/kg (approximate)
- Vegetable oil: 140,000 Toman/kg (manual estimate; no sufficiently strong dated quote)
- Limestone: 1,075 Toman/kg (converted from a 10,750 Rial/kg board value)
- Monocalcium phosphate: 305,200 Toman/kg (converted from a 3,052,000 Rial/kg board value)
- Salt: 15,000 Toman/kg (manual estimate)
- DL-methionine: 1,840,000 Toman/kg (converted from 18,400,000 Rial/kg)
- L-lysine HCl: 915,000 Toman/kg (converted from 9,150,000 Rial/kg)
- L-threonine: 1,775,000 Toman/kg (converted from 17,750,000 Rial/kg)
- Vitamin-mineral premix: 250,000 Toman/kg (manual estimate)

Market observations are approximate, not firm supplier quotations. The market feed page last reported a 17 Azar 1405 observation; a secondary summary published two days before this QA run reported the main-grain and soybean meal values in Toman/kg. Additives and unquoted items are provisional manual estimates.

## Nutrient matrix and requirement caveat
All ingredient nutrient concentrations, amino-acid digestibility values, inclusion bounds, and phase requirement bands in the test are synthetic placeholders chosen to exercise the optimizer, energy-normalized SID amino-acid constraints, minerals, cost objective, mass balance, and post-rounding validation. They are **not** NASEM 2026, Ross 308, Cobb 500, Iranian regulation, or laboratory COA data. Do not copy these values into production catalogs or use the resulting candidate formulas for feeding.

## Execution
Run from backend with the project's pinned lock:
`pytest -q tests/test_manual_ration_scenarios.py`

The tests assert three candidate solutions, mass balance, independent validation before and after rounding, and that every data row remains explicitly synthetic.
