# تغییرات آدینه v1.5.0

## محیط متخصص
- افزودن Manual Formula Analysis و Manual Workbench.
- افزودن/حذف/جایگزینی مواد، ویرایش قیمت و nutrient matrix، تغییر حدود، lock inclusion و forced inclusion.
- کنترل مجوز و علت برای حذف/تضعیف قیود و نسبت‌ها؛ ثبت audit log؛ عدم ارتقای خودکار به وضعیت تولید.

## قابلیت‌های نزدیک به UFFDA/WUFFDA/UffdAu
- storage-vs-active ingredient set.
- parametric nutrient/energy sweeps و LP sensitivity.
- joint multi-blend با موجودی مشترک.
- premix roll-up/reuse و raw-material expansion.
- enzyme dose-tier scenarios.
- true-protein calculator با ضرایب صریح؛ CR system قابل ورود دستی ولی بدون پیش‌فرض NASEM.
- Feed Specification data report، chart series و Mixing Sheet.

## قیمت، موجودی و چندسایتی
- quote expiry، ambiguity detection و human quote selection.
- site-aware price/availability؛ global quote/availability فقط با opt-in.
- supplier offer linkage، MOQ، pack size، supplier capacity و procurement cost.
- dated price scenarios و contract locks؛ بدون ادعای forecast آماری.

## ریاضی و اعتبارسنجی
- robust interval LP با adverse lower/upper bounds.
- elastic LP infeasibility diagnosis بدون auto-relax.
- user-defined nutrient equations با unit/basis/system/provenance.
- independent regression tests و bundle manifest.

## پایگاه داده
- migration 0004: manual workbench، audit events، formula analyses و mixing sheets.
- migration 0005: intervals، quality score scope، price unit review، procurement و source registry.
- migration 0006: feed-mill sites، approval records و release gate checks.
