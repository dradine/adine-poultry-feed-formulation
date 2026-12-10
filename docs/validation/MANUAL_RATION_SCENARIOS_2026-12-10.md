# Manual ration scenario QA — 2026-12-10

This fixture creates four software-only broiler scenarios (pre-starter, starter, grower, finisher) using explicitly synthetic nutrient matrices and illustrative Iranian market price inputs. It does **not** create ingredient lots, COAs, approved assays, approved requirements, approved ingredient-use policies, or operational prices in Supabase.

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

The tests assert four candidate solutions, mass balance, independent validation before and after rounding, and that every data row remains explicitly synthetic.


## Independent numerical rehearsal (not a repository CI result)

A separate SciPy/HiGHS reproduction was first used to explore the fixture LP and cost sensitivity. Its initial rounded values were checked against the base phase bands, not the tightened synthetic bands used by the repository test. That independent calculation therefore did **not** establish that the exact repository validator would accept the rounded output. The subsequent authoritative repository workflow found that all four 5-decimal rounded candidates crossed at least one tightened constraint and correctly withheld them.

| Phase scenario | Corn % | Soybean meal % | Oil % | Limestone % | MCP % | Salt % | DL-Met % | Lys-HCl % | Premix % | Cost (Toman/kg) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Starter | 53.284 | 41.132 | 1.798 | 1.364 | 1.483 | 0.500 | 0.128 | 0.111 | 0.200 | 78,328 |
| Grower | 56.481 | 37.281 | 2.790 | 1.217 | 1.278 | 0.500 | 0.126 | 0.127 | 0.200 | 77,767 |
| Finisher | 59.437 | 33.474 | 3.861 | 1.202 | 1.074 | 0.500 | 0.121 | 0.131 | 0.200 | 77,050 |

All three independent numerical solutions had mass balance = 100.00000% after 5-decimal rounding. The resulting rounded values met the synthetic test bands for CP, AMEn, SID lysine, SID Met+Cys, SID threonine, calcium, available phosphorus and sodium. This is a numerical demonstration only; the nutrient matrix and phase bands are synthetic and are not feeding specifications.

### Price sensitivity check (Toman/kg of finished feed)

| Price shock | Starter | Grower | Finisher |
|---|---:|---:|---:|
| Base assumptions | 78,328 | 77,767 | 77,050 |
| Corn and soybean +10% | 85,036 | 84,345 | 83,474 |
| Soybean meal +15% | 83,292 | 82,353 | 81,266 |
| Vegetable oil +20% | 78,816 | 78,551 | 78,151 |

An independent price-only sensitivity calculation showed the expected monotonic cost response. Pre-starter cost under the same shocks was 78,799 / 85,511 / 84,054 / 79,079 Toman/kg respectively. These remain exploratory cost estimates, not accepted ration costs. This does not establish that the assumed prices or synthetic composition are commercially accurate.

### Public market references

- Feed market board (ITPNews-linked; observations dated 17–18 Azar 1405): https://zeitoonisfahan.ir/feed-prices
- Converted Toman/kg table and unit explanation: https://nabzgheymat.ir/
- Itemized ITPNews rial/kg observations for amino acids, phosphate and limestone: https://nerkhzan.ir/commodities/category/مکمل‌ها%20و%20ریزمغذی‌ها
- Methionine market page (older dated observation, used only as cross-check): https://dangram.ir/prices/methionine

### Execution status and limitations

- Repository regression file added: `backend/tests/test_manual_ration_scenarios.py` (4 phase cases plus provenance guard). The first run failed because the test incorrectly expected a release; the engine's rounded-validation refusal was correct. The assertion was corrected to require raw validation PASS and rounded validation FAIL/status requires precision.
- GitHub Actions did not publish a run or status for the new commit created through the connected GitHub integration; therefore the newly added repository tests are **pending execution in CI**, not claimed as passed.
- The independent SciPy reproduction above was executed separately in the analysis environment; it is not a substitute for running the repository's exact Python package and vendored v1.6.3 runtime.
- No estimated prices or synthetic nutrient rows were inserted into the live Supabase operational tables.
- No verified public deployment URL, Vercel/Render deployment configuration, or frontend build-time environment values are present in this repository branch. The frontend requires `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_BASE_URL`; the backend requires server-only Supabase credentials. Thus a working public app URL cannot yet be supplied from repository evidence.


## Final CI verification — 2026-12-10

After correcting the test expectation to reflect fail-closed rounding behavior, both workflows completed successfully on head `34bca290025e703ea4b6a30d6c4d41b180e1cc59`:

- Root CI run 1729: **SUCCESS**
  - Backend: **820 passed**
  - Frontend/Vitest: **60 passed**
  - Playwright: **2 passed**
  - Archive/scientific asset integrity: success
  - Production API Docker image build and hardened-container smoke test: success
  - PWA build/verification and HiGHS WASM smoke test: success
- v1.6.3 vendor/integration workflow run 70: **SUCCESS**
  - Active application test suite: **820 passed**
  - Isolated/vendor tests: **5 passed**
  - Runtime compile, manifest/ingredient bank/vendor SQL validation, production Docker image build: success

The successful test asserts that raw candidates pass the independent validator, but the 5-decimal rounded results that violate a synthetic constraint remain withheld with `CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION`. This is a safe rejection, not an accepted ration. Neither CI run validates official nutritional specifications, real COAs, farm performance or production eligibility.
