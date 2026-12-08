# راهنمای محیط ویرایش دستی و تصمیم متخصص — آدینه v1.6

## 1) فلسفه طراحی

موتور جیره‌نویسی نباید کاربر را در یک فرمول ثابت محبوس کند. متخصص باید بتواند ماده را حذف کند، ماده جدید اضافه کند، ماده‌ای را جایگزین کند، ماتریس آنالیز یا قیمت را اصلاح کند، حداقل/حداکثر ورود را تغییر دهد، ماده‌ای را روی مقدار مشخص قفل کند، ماده‌ای را اجباری کند و سپس کل جیره را دوباره حل کند.

در کنار این آزادی، آدینه باید منشأ داده، نسخه قبل، نسخه بعد، علت تغییر، کاربر و وضعیت انطباق را حفظ کند.

## 2) دو جریان مستقل

### A. تحلیل فرمول دستی (بدون Solver)

کاربر درصد مواد را وارد می‌کند. تابع `analyze_manual_formula`:
- درصد را فقط در صورت تعیین صریح `input_unit=PERCENT` به کسر تبدیل می‌کند؛
- مجموع فرمول را کنترل می‌کند و هرگز خودکار normalize نمی‌کند؛
- تأمین مواد مغذی، محدودیت‌ها، نسبت‌ها و سهم هر ماده را محاسبه می‌کند؛
- قیمت و هزینه را فقط در صورت پوشش کامل قیمت و ارز سازگار گزارش می‌کند؛
- فرمول را PASS یا NON_COMPLIANT اعلام می‌کند؛
- پذیرش آگاهانه deviation توسط کاربر را ثبت می‌کند، اما عدم انطباق را به PASS تبدیل نمی‌کند.

### B. ویرایش و بالانس مجدد

تابع `prepare_manual_workbench` یک draft جدید می‌سازد. ورودی‌های اصلی:
- `add_ingredients`: افزودن ماده جدید با مشخصات کامل؛
- `remove_ingredient_ids`: حذف ماده از candidate set؛
- `replace_ingredients`: جایگزینی یک ماده با ماده دیگر؛
- `ingredient_overrides`: اصلاح قیمت، ارز، آنالیز، metadata یا حدود ورود؛
- `ingredient_bounds`: تغییر حداقل/حداکثر؛
- `locked_inclusions`: قفل درصد/کسر دقیق؛
- `forced_inclusion_minimums`: اجباری‌کردن ماده با حداقل ورود؛
- `constraint_overrides`: تغییر یا حذف قیود مواد مغذی؛
- `ratio_constraints` و `remove_ratio_ids`: تغییر نسبت‌ها؛
- `override_reasons`: علت مکتوب هر تغییر حساس؛
- `authorized_expert_override`: مجوزی که باید از نقش احراز هویت‌شده backend استخراج شود.

تابع `optimize_manual_workbench` از صفر حل می‌کند؛ ضرایب فرمول قبلی را به‌عنوان پاسخ ثابت فرض نمی‌کند.

## 3) چه چیزهایی باعث SCENARIO می‌شوند؟

هر تغییر دستی در ماتریس مواد مغذی، قیمت، ماده فعال، حد ورود، قفل inclusion یا specification، اجرای جدید را به SCENARIO تنزل می‌دهد. تغییر دستی ماتریس هرگز به‌عنوان COA تأییدشده همان lot جا زده نمی‌شود.

اگر کاربر یک قید تغذیه‌ای را حذف یا تضعیف کند:
- `authorized_expert_override=true` لازم است؛
- علت غیرخالی لازم است؛
- رویداد در audit log ثبت می‌شود؛
- نتیجه با پروفایل فعال و پروفایل اصلی جداگانه اعتبارسنجی می‌شود؛
- `production_eligible` همچنان false است.

**هشدار:** frontend نباید خودش مقدار `authorized_expert_override` را تعیین کند. backend باید نقش کاربر را بررسی کند و فقط پس از مجوز معتبر این flag را بسازد.

## 4) پیشنهاد، هشدار و تصمیم نهایی

- موتور پیشنهاد می‌دهد؛ متخصص می‌تواند گزینه را بپذیرد یا تغییر دهد.
- حذف یک ماده، محدودیت بازار یا قید تغذیه‌ای نباید بی‌صدا اتفاق بیفتد.
- اگر فرمول با قید اصلی سازگار نیست، acknowledgment فقط ثبت تصمیم است، نه رفع علمی مشکل.
- اگر کاربر فرمول غیرمنطبق را برای مطالعه انتخاب کند، آن فرمول باید در وضعیت `EXPERT_ACCEPTED_DEVIATION_NOT_COMPLIANT` باقی بماند.
- خروجی عملیاتی فقط پس از بررسی متخصص تغذیه، QA، آزمایشگاه، کارخانه و فارم قابل release است.

## 5) چرخه پیشنهادی در UI

1. انتخاب سویه، جنس، سن، وزن هدف، فاز و پروفایل نیاز.
2. انتخاب کارخانه/سایت و snapshot قیمت و موجودی.
3. انتخاب مواد فعال از storage library.
4. اجرای solver و نمایش گزینه‌ها.
5. ورود به Formula Workbench و ویرایش/حذف/جایگزینی/قفل مواد.
6. تحلیل دستی یا Re-optimize.
7. نمایش هم‌زمان نتایج active profile و original profile.
8. ساخت Feed Specification، نمودارها و Mixing Sheet.
9. ثبت approvalها و release gateها.

## 6) نقش‌های پیشنهادی

| نقش | اختیار |
|---|---|
| Owner/Admin | مدیریت سایت‌ها، کاربران، تنظیمات، مجوزها |
| Nutritionist/Formulator | ساخت و ویرایش draft، اجرای Solver، ثبت علت تغییرات |
| QA | بررسی COA، provenance، deviation، release check و کیفیت محصول |
| Production | مشاهده Mixing Sheet و ثبت وزن واقعی/انحراف؛ بدون تغییر ماتریس علمی |
| Viewer | مشاهده گزارش‌ها و نسخه‌ها، بدون ویرایش |

## 7) مثال API مفهومی

```python
workbench = prepare_manual_workbench(
    base_ingredients,
    base_constraints,
    remove_ingredient_ids=["SOYBEAN_MEAL_48"],
    add_ingredients=[custom_sunflower_meal],
    locked_inclusions={"LIMESTONE": 0.012},
    ingredient_overrides={
        "MAIZE_GRAIN": {
            "cost_per_kg": 245000,
            "cost_currency": "IRR",
        }
    },
    override_reasons={
        "remove:SOYBEAN_MEAL_48": "موجودی ماده در سایت تمام شده است.",
        "add:SUNFLOWER_MEAL_CUSTOM": "جایگزین انتخابی متخصص با آنالیز دستی ثبت‌شده.",
        "ingredient:MAIZE_GRAIN": "قیمت آخرین پیش‌فاکتور تأییدشده.",
    },
    requested_run_mode="OPERATIONAL",
    editor_id="authenticated-user-id",
)

optimized = optimize_manual_workbench(workbench)
```

نمونه بالا صرفاً ساختار API را نشان می‌دهد؛ ID مواد و قیمت‌ها باید از بانک واقعی و quote تأییدشده همان سایت بیایند. اگر ماتریس یا قیمت دستی وارد شود، خروجی SCENARIO خواهد بود.

## 8) تحلیل‌های تکمیلی پس از ویرایش
پس از Re-optimize می‌توان:
- سناریوهای چندمتغیره قیمت/نیاز/حد ورود را با `run_multi_parametric_scenarios` مقایسه کرد؛
- قیمت آستانه‌ای ماده استفاده‌نشده را با `analyze_ingredient_entry_prices` محاسبه کرد؛
- در صورت وجود نمونه‌های lot-based، ریسک ترکیب را با `simulate_empirical_nutrient_risk` سنجید؛
- هزینه محصول نهایی و کیسه را با `calculate_finished_feed_costing` محاسبه کرد؛
- اثر برنامه تولید بر stock و خرید را با `project_raw_material_stock` بررسی کرد؛
- پروفایل مواد را برای screening پلت با `screen_pellet_mill_formula` ارزیابی کرد؛
- در صورت داشتن ضرایب پاسخ معتبر، سناریوی quadratic response را با `optimize_quadratic_response_scenario` اجرا کرد.

## 9) تست‌های پوشش‌دهنده

در `tests/test_v15_workbench_mixing_robust_sensitivity.py` سناریوهای افزودن/حذف/جایگزینی، ویرایش ماتریس، قفل inclusion، حذف/تضعیف قید با authorization، تحلیل درصد دستی، عدم normalize خودکار، پذیرش deviation بدون ادعای compliance و re-optimization مستقل آزموده شده‌اند.
