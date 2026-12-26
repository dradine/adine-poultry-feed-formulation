# تحویل فنی به تیم کدنویسی — آدینه v1.6.0

## 1) نقطه شروع

نسخه مرجع `Adineh_Broiler_Ration_Developer_Package_v1_5` است. در توسعه بعدی، فقط همین نسخه مبنا قرار گیرد. `core_engine` موتور مستقل و `iran_ingredient_bank` بانک داده است.

## 2) قرارداد مهم backend

- Tenant و site باید از JWT/session احراز هویت‌شده استخراج شوند.
- `authorized_expert_override` را از client نپذیرید؛ backend باید نقش و مجوز را تعیین کند.
- هر edit یک draft جدید با `base_snapshot`, `current_snapshot`, `formula_version` و event append-only بسازد.
- هر تغییر nutrient matrix یا price دستی را SCENARIO نگه دارید.
- قیمت public market را به supplier offer یا stock تبدیل نکنید.
- quote/availability باید با exact variant و site منطبق باشد؛ generic/global فقط با opt-in صریح.
- در صورت ابهام چند quote هم‌اولویت، کاربر باید quote ID را انتخاب کند.
- حذف یا تضعیف constraint/ratio فقط با role مجاز و reason انجام شود.
- acceptance of deviation هیچ‌گاه compliance flag را true نکند.
- `production_eligible` را در تمام endpointهای این handoff false نگه دارید.

## 3) اتصال UI موردنیاز

1. صفحه Storage Ingredient Library و Active Candidate Set.
2. صفحه Formula Workbench با grid قابل ویرایش: inclusion، lock، min/max، price، nutrient matrix، variant و lot.
3. دو action مجزا: `Analyze Exact Formula` و `Re-optimize`.
4. نمایش active profile و original profile در کنار هم.
5. نمایش هشدارها، candidate relaxations و infeasibility diagnosis بدون تغییر خودکار.
6. صفحات PriceBook، quote review، availability و انتخاب سایت.
7. صفحات Multi-Blend، premix، enzyme tiers، robust intervals و price scenario.
8. Feed Specification report و chart data.
9. Mixing Sheet و ثبت وزن واقعی.
10. Multi-parametric scenarios و Entry Price analysis.
11. Empirical risk bootstrap و Robust Interval.
12. Finished-feed costing، stock projection و pellet-mill screening.
13. User-supplied quadratic response scenario optimizer.
14. Approval history، release gate checklist و audit log.

## 4) پایگاه داده

مهاجرت‌های 0004 تا 0007 به ترتیب پس از 0001 تا 0003 اجرا شوند. migration 0007 ذخیره‌سازی سناریوهای چندمتغیره، entry-price، ریسک تجربی، costing، stock projection و pellet screening را اضافه می‌کند. ابتدا در staging:
- composite foreign keys و tenant isolation بررسی شوند؛
- claim `tenant_id` در JWT با قرارداد auth واقعی پروژه تطبیق داده شود؛
- append-only بودن draft events، approvals و release checks تأیید شود؛
- نقش‌ها برای INSERT/UPDATE/DELETE به‌صورت server-side اعمال شوند؛
- global price/availability به‌صورت پیش‌فرض وارد snapshot سایت نشود.

## 5) APIهای پیشنهادی

| Endpoint مفهومی | کار |
|---|---|
| `POST /formulation-runs` | اجرای فرمول اولیه |
| `POST /formulation-drafts` | ساخت draft از run/option |
| `PATCH /formulation-drafts/{id}` | اعمال تغییرات در نسخه جدید؛ نه overwrite تاریخچه |
| `POST /formulation-drafts/{id}/analyze` | تحلیل فرمول دقیق بدون Solver |
| `POST /formulation-drafts/{id}/optimize` | Re-optimize از ابتدا |
| `POST /price-snapshots` | انتخاب quoteهای approved، variant و site |
| `POST /price-sensitivity` | اجرای سناریوهای قیمت |
| `POST /multi-blend` | حل joint blend با stock cap مشترک |
| `POST /robust-formulation` | interval robust solve |
| `POST /mixing-sheets` | ساخت دستور توزین |
| `POST /mixing-sheets/{id}/weighing` | ثبت actual weigh و deviation |
| `POST /formulation-approvals` | ثبت امضای نقش مجاز |
| `POST /formulation-scenarios/multi-parametric` | اجرای چند سناریوی 2/3 متغیره |
| `POST /ingredient-entry-prices` | قیمت آستانه‌ای مواد استفاده‌نشده |
| `POST /risk/empirical-bootstrap` | محاسبه ریسک تجربی lot-based |
| `POST /finished-feed-costing` | قیمت تمام‌شده، کیسه، margin و tax |
| `POST /stock-projection` | مصرف روزانه، stockout و سفارش پیشنهادی |
| `POST /pellet-mill-screen` | screening شاخص‌های مواد/پلت |
| `POST /quadratic-response-scenarios` | local scenario optimization با ضرایب پاسخ کاربر |

## 6) گیت‌های تکمیل توسعه

- اتصال frontend و backend؛
- اجرای migrationها در Supabase staging؛
- تست RBAC، tenant/site isolation و audit immutability؛
- خروجی PDF/Excel و import CSV؛
- اجرای integration test با Supabase واقعی.

## 7) گیت‌های تولید (خارج از تست نرم‌افزار)

- COA/NIR محموله‌های واقعی؛
- آزمون روش نمونه‌برداری و uncertainty؛
- آزمون میکسر و micro-dosing؛
- آزمون محصول نهایی؛
- آزمون فارم و کالیبراسیون performance؛
- sign-off متخصص تغذیه طیور و دامپزشک.

## 8) قابلیت‌هایی که نباید ادعای کاذب درباره آن‌ها شود

- انرژی sweep، biological optimum نیست.
- قیمت‌های سناریویی، پیش‌بینی بازار نیستند.
- robust intervals، probability یا confidence level نیستند.
- premix محاسباتی، COA premix تولیدشده نیست.
- enzyme tier، منحنی پاسخ in-vivo نیست.
- mixing sheet، یکنواختی میکسر را تأیید نمی‌کند.
- نرم‌افزار v1.6 یک Feed ERP کامل برای تولید/انبار/ارسال نیست.
