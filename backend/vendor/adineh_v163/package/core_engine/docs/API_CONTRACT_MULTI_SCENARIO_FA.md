# قرارداد API نسخه 1.3 — فرمولاسیون چندگزینه‌ای و قیمت

## 1. تولید گزینه‌های جیره

`POST /api/v1/formulations/generate-options`

ورودی پیشنهادی:

```json
{
  "strain_product_id": "VERSIONED_STRAIN_PRODUCT",
  "sex_basis": "MIXED",
  "age_day": 21,
  "phase_id": "GROWER",
  "run_mode": "SCENARIO",
  "target_price_per_kg": null,
  "total_budget": 102000000,
  "batch_size_kg": 1000,
  "price_snapshot_id": "UUID-PRICE-SNAPSHOT",
  "availability_snapshot_ids": ["UUID-AVAILABILITY-SNAPSHOT"],
  "availability_mode": "MARKET_CONFIRMED",
  "balanced_profile_id": "OPTIONAL-APPROVED-PROFILE",
  "premium_profile_id": "OPTIONAL-APPROVED-PROFILE",
  "quality_score_set_id": "OPTIONAL-APPROVED-SCORE-SET",
  "balanced_max_price_premium_pct": 3,
  "premium_max_price_premium_pct": 8,
  "optional_ingredient_settings": {
    "PHYTASE": false,
    "TOXIN_BINDER": true
  },
  "unavailable_ingredient_ids": []
}
```

اگر target price و total budget هر دو وارد شوند، سقف مؤثر کوچک‌تر استفاده می‌شود. در ورودی واقعی، IDهای پروفایل و snapshot باید از دیتابیس نسخه‌دار خوانده شوند؛ هیچ نام نمونه‌ای نباید به‌عنوان داده واقعی استفاده شود.

## 2. خروجی چندگزینه‌ای

```json
{
  "status": "MULTI_OPTION_READY",
  "budget_cap_per_kg": 102000,
  "currency": "IRR",
  "production_eligible": false,
  "alternatives": [
    {
      "label": "ECONOMIC_LEAST_COST",
      "status": "VALIDATED_SCENARIO",
      "cost_per_kg": 98700,
      "batch_cost": 98700000,
      "inclusion_fraction": {},
      "nutrient_totals": {},
      "validation": {"passed": true, "errors": []},
      "price_provenance": {},
      "warnings": []
    },
    {
      "label": "BALANCED_HIGHER_SPEC",
      "status": "VALIDATED_SCENARIO",
      "cost_per_kg": 100500,
      "batch_cost": 100500000,
      "inclusion_fraction": {},
      "nutrient_totals": {},
      "validation": {"passed": true, "errors": []}
    },
    {
      "label": "PREMIUM_QUALITY",
      "status": "NOT_CONFIGURED",
      "message": "Approved quality profile is missing"
    }
  ]
}
```

اعداد بالا صرفاً شکل قرارداد JSON هستند و خروجی واقعی/قیمت بازار نیستند. UI باید فقط گزینه‌هایی را به‌عنوان جیره معتبر نشان دهد که validator آن‌ها PASS داده باشد.

## 3. ورود quote قیمت

`POST /api/v1/prices/quotes`

حداقل فیلدها:
- ingredient_id, variant_id (در صورت مشخص بودن)
- price_value, price_unit
- quote_date
- quote_kind, source_name, source_url/source_locator
- supplier/origin/region و delivery/payment terms در صورت وجود
- status ابتدا `PENDING_REVIEW`

فقط quote با وضعیت APPROVED وارد snapshot می‌شود.

## 4. ساخت price snapshot

`POST /api/v1/prices/snapshots`

ورودی: `as_of_date`, `max_age_days`, `selected_quote_ids`, `requested_variants`, `selection_policy`.

خروجی: `selected_prices_irr_per_kg`, `provenance`, `missing_ingredient_ids`, `stale_quotes`, `warnings`.

## 5. refresh قیمت ITPNews

`POST /api/v1/market-sources/itpnews/refresh`

این endpoint باید feature flag داشته باشد و در نسخه اول به‌صورت user-triggered باشد. هر رکورد واردشده از ITPNews `PENDING_REVIEW` است. اگر صفحه تغییر کرده یا داده قابل parse نیست، refresh باید خطا بدهد و quote قبلی را به‌عنوان جدید ثبت نکند.

## 6. اعلام عدم دسترسی و بازفرمولاسیون

`POST /api/v1/formulations/{run_id}/reformulate`

ورودی:

```json
{
  "unavailable_ingredient_ids": ["CANOLA_MEAL"],
  "availability_snapshot_id": "UUID-AVAILABILITY-SNAPSHOT",
  "price_snapshot_id": "UUID-PRICE-SNAPSHOT"
}
```

خروجی باید فرمول جدید، مواد اضافه/حذف‌شده، delta inclusion، delta cost و validator report را برگرداند. جایگزینی یک‌به‌یک ممنوع است.

## 7. ورود داده ریزمغذی

برای premix/enzyme/additive باید `product_id`, `guaranteed_analysis`, `dose`, `label_version`, `price_quote_id` و `approval` ثبت شود. اگر قلم فعال یا دارای حداقل inclusion است ولی قیمت ندارد، run اقتصادی باید block شود یا صریحاً `COST_INCOMPLETE` اعلام کند؛ صفر فرض نشود.

## 8. Snapshot و audit

هر formulation run باید این موارد را نگه دارد:
- نسخه موتور و solver.
- نسخه requirement profile و strain product.
- price snapshot ID و quote IDs انتخاب‌شده.
- availability snapshot IDs.
- quality score set/profile IDs.
- input JSON و matrix snapshot.
- گزینه‌های تولیدشده، objective و هزینه واقعی هر گزینه.
- validator report مستقل.
- status و warnings.

## 9. تحلیل جیره موجود با قیمت

`POST /api/v1/rations/analyze`

ورودی شامل `formula`, `target_profile_id` و `price_snapshot_id` است. ماتریس مواد مغذی از نسخه ماده/lot خوانده می‌شود و قیمت از همان snapshot immutable می‌آید.

- اگر تمام مواد جیره قیمت معتبر داشته باشند، هزینه هر کیلو و provenance محاسبه می‌شود.
- اگر حتی یک ماده جیره قیمت نداشته باشد، تحلیل تغذیه‌ای همچنان اجرا می‌شود، اما `cost_status=INCOMPLETE` و `ingredient_cost_per_kg_feed=null` برمی‌گردد.
- موتور هرگز قیمت ماده گمشده را صفر یا میانگین فرض نمی‌کند.
