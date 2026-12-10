# قرارداد یکپارچه‌سازی API و Supabase

## API پیشنهادی
- `GET /api/v1/ingredients`
- `GET /api/v1/ingredients/{ingredient_id}/variants`
- `GET /api/v1/ingredients/{ingredient_id}/observations`
- `GET /api/v1/ingredients/{ingredient_id}/qc-profile`
- `POST /api/v1/ingredient-lots`
- `POST /api/v1/ingredient-lots/{lot_id}/assays`
- `POST /api/v1/ingredient-lots/{lot_id}/approve`
- `GET /api/v1/ingredient-lots/{lot_id}/matrix`
- `POST /api/v1/formulations/solve` با `mode=OPERATIONAL|SCENARIO`

## قرارداد ورودی solve
```json
{
  "mode": "SCENARIO",
  "strain_product_id": "REQUIRED_VERSIONED_PRODUCT",
  "sex_basis": "MALE|FEMALE|MIXED",
  "phase_or_age": {"age_day": 21},
  "target_profile_id": "VERSIONED_PROFILE",
  "ingredient_lot_ids": [],
  "scenario_prior_ids": [],
  "manual_values": [],
  "currency": "IRR"
}
```

## قرارداد خروجی solve
```json
{
  "status": "OPTIMAL|INFEASIBLE|BLOCKED|ERROR|VALIDATION_FAILED",
  "mode": "OPERATIONAL|SCENARIO",
  "production_eligible": false,
  "ingredient_matrix_version": "immutable-version-id",
  "source_trace": [],
  "warnings": [],
  "missing_analytes": [],
  "energy_system": "explicit-system",
  "digestibility_system": "explicit-system",
  "basis": "AS_FED|DRY_MATTER",
  "objective_value": null,
  "constraints_report": [],
  "lot_ids": []
}
```

این قرارداد نمونه‌ای برای پیاده‌سازی است؛ نام دقیق مدل‌ها باید با schema و کد موتور v1.1 reconcile شود. هیچ endpoint یا فیلدی نباید بدون تست قرارداد به production متصل شود.
