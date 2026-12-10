# بسته مرجع توسعه آدینه — v1.6.3

این بسته نسخه مرجع توسعه موتور جیره‌نویسی جوجه گوشتی آدینه است. نسخه 1.6 بر نسخه 1.5 بنا شده و قابلیت‌های تخصصی ویرایش دستی، parity با UFFDA/WUFFDA/UffdAu، تحلیل چندمتغیره، قیمت آستانه‌ای مواد، ریسک تجربی، هزینه خوراک نهایی، پیش‌بینی موجودی و screening پلت را اضافه می‌کند.

## محتویات بسته

- `core_engine/`: هسته Python، solver، validator مستقل، PriceBook، موتورهای چندسناریویی و قرارداد API.
- `iran_ingredient_bank/`: بانک مواد اولیه ایران، variants، مطالعات، ضرایب و منابع.
- `docs/`: مستندات علمی، benchmark نرم‌افزارها، گردش کار، API، handoff و محدودیت‌ها.
- `core_engine/supabase/migrations/`: مهاجرت‌های پایگاه داده 0001 تا 0007.
- `core_engine/data/`: داده‌ها و قالب‌های ورود دستی، قیمت، موجودی، کیفیت، robust/risk، Multi-Blend و سناریوها.
- `MANIFEST_SHA256.csv`: hash همه فایل‌های بسته برای کنترل کامل انتقال.

## قابلیت‌های اصلی v1.6

1. Least-cost LP با قیود حداقل/حداکثر مواد مغذی، حد ورود مواد، نسبت‌ها و سقف قیمت.
2. محیط متخصص برای افزودن/حذف/جایگزینی/ویرایش مواد، آنالیز و قیمت، قفل/اجبار inclusion و Re-optimize کامل.
3. تحلیل فرمول دستی بدون normalize خودکار؛ پذیرش deviation آن را compliant نمی‌کند.
4. LP sensitivity، shadow price، reduced cost و parametric nutrient/energy sweeps.
5. سناریوهای چندمتغیره قیمت/نیاز/حد ورود با full LP re-solve.
6. Entry Price مواد استفاده‌نشده با binary search و full LP re-solve.
7. PriceBook با quote approval، تاریخ اعتبار، variant، ارز/واحد، منبع و site.
8. Multi-Blend، premix قابل استفاده مجدد، enzyme tiers و user-defined nutrient equations.
9. Deterministic robust interval LP و empirical bootstrap risk analysis با نمونه‌های واقعی lot.
10. تشخیص infeasibility با elastic LP؛ هیچ قیدی خودکار relax نمی‌شود.
11. Feed Specification، سهم مواد مغذی، chart data، Mixing Sheet و actual-weigh reconciliation.
12. برنامه خرید، MOQ/pack/cap، stock projection، stockout و reorder recommendation.
13. Finished-feed costing برای مواد، shrink، overhead، freight، packaging، margin، tax و کیسه.
14. Pellet-mill screening برای pelletability، abrasiveness، روغن، رطوبت، فیبر، نشاسته و throughput limit.
15. Site-aware price/availability، approval schema و release checks.
16. User-supplied quadratic response scenario optimizer (BQP-inspired, not classic BQP).

## شروع سریع توسعه

```bash
cd core_engine
python -m pip install -e .
python -m pytest -q
python -m compileall -q src tests
python validate_bundle.py
python scripts/validate_sql_static.py

cd ../iran_ingredient_bank
python -m pytest -q tests
python src/validate_bank.py
```

## اسناد اصلی

- `core_engine/docs/API_CONTRACT_V1_6_FA.md`
- `core_engine/docs/MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE_FA.md`
- `core_engine/docs/USER_WORKFLOW_V1_6_FA.md`
- `core_engine/docs/DEVELOPER_HANDOFF_V1_6_FA.md`
- `core_engine/docs/COMPETITIVE_BENCHMARK_UFFDA_WUFFDA_UFFDAU_FEEDSOFT_FA.md`
- `core_engine/data/feature_parity_matrix.csv`
- `RELEASE_STATUS_FA.md`

## مرز تحویل

**GO برای انتقال به تیم توسعه و اجرای staging؛ NO-GO برای تولید تجاری تا عبور از gateهای بیرونی.** اجرای واقعی migrationها در Supabase، پیاده‌سازی RBAC در backend، اتصال frontend، COA مواد اولیه ایران، آزمون کارخانه/میکسر، آزمون فارم و تأیید متخصص تغذیه/دامپزشک هنوز gateهای جداگانه‌اند. `production_eligible` در این handoff عمداً false است.


## افزوده Indian River در v1.6.2

رجیستری و adapter داده/فاز Indian River با محدودیت‌های صریح در `core_engine/docs/INDIAN_RIVER_INTEGRATION_FA.md` افزوده شده است. این افزوده به معنی تأیید تولیدی یا اتصال کامل LP نیست.


## v1.6.3 — رشد جبرانی و Pre-Starter/Starter
گزارش تکمیل و محدودیت‌ها در `COMPENSATORY_PRESTARTER_INTEGRATION_v1_6_3_FA.md` است. مدل پروتئینی اصلی بدون پارامترهای ساختگی بازیابی شده؛ مدل تجربی گروه‌میانگین Solka 2026 فقط برای دامنه مطالعه معتبر است. مسیر Solver/Validator برای Starter و Pre-Starter با قیدهای صریح و منبع‌دار اضافه شده است. این نسخه production nutrition approval صادر نمی‌کند.


## ممیزی کاتالوگ سویه‌ها — 10 دسامبر 2026

کاتالوگ نسخه‌دار شش پروفایل عددی شامل Ross عمومی، Arbor Acres عمومی، Cobb 500، Cobb 700، Hubbard Efficiency Plus و آرین 1399 را نگه می‌دارد. Indian River با چهار پروفایل و adapter مستقل مدیریت می‌شود. Cobb 700 از مکمل رسمی خودش اضافه شده و با Cobb 500 ادغام نشده است. سویه‌های فاقد سند تغذیه‌ای اختصاصی (از جمله Ross 308/AP، Ross 708، Cobb 800 و Hubbard EDGE/REDBRO/MINI) fail-closed باقی می‌مانند. جزئیات، اصلاحات و محدودیت‌ها در `docs/validation/BREEDER_CATALOGUE_AUDIT_2026-12-10_FA.md` ثبت شده‌اند. وجود این داده‌ها به معنی approval یا production eligibility نیست.

## وضعیت علمی نسخه 1.6.3
- مدل Gompertz پروتئین بدن C03 به مدل مکانیکی جبران رشد C05 متصل شده است؛ پارامترهای cmax/tau هنوز با داده فارم کالیبره نشده‌اند.
- مدل تجربی ADG مبتنی بر داده‌های گروهی مطالعه Ross 308 سال 2026 اضافه شده و فقط برای همان پروتکل/دامنه مجاز است.
- Starter و Pre-Starter از مسیرهای phase-aware به LP و Independent Validator وصل شده‌اند؛ Pre-Starter عدد پیش‌فرض ندارد و باید پروفایل کامل و منبع‌دار داشته باشد.
- آزمون‌های یکپارچه Starter/Pre-Starter با fixture مصنوعی انجام شده‌اند؛ این به معنی اعتبارسنجی با COA واقعی یا تأیید جیره تجاری نیست.
