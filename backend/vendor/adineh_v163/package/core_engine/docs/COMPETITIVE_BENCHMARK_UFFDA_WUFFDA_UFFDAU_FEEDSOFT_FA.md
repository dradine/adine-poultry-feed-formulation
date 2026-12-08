# ممیزی تطبیقی و نقشه هم‌ترازی قابلیت‌های آدینه با UFFDA، WUFFDA، UffdAu و نرم‌افزارهای تجاری

**نسخه سند:** 1.6.0  
**تاریخ بررسی منابع عمومی:** 2026-12-06  
**هدف:** تبدیل قابلیت‌های مستند نرم‌افزارهای مرجع به نیازمندی‌های قابل آزمون در آدینه؛ نه کپی رابط کاربری یا ادعای برابری عملکرد بدون آزمون.

## 1) تفکیک نام‌ها و نسخه‌ها

- **UFFDA / UFFF:** برنامه کلاسیک دانشگاه جورجیا برای آموزش و کاربرد اصول اقتصادی جیره‌نویسی. کتاب Pesti و Miller (1993) قابلیت‌هایی مانند ویرایش ماتریس مواد و مواد مغذی، sensitivity analysis، parametric cost/nutrient ranging، optimum-density formulation، multi-blending و risk analysis را توضیح می‌دهد.
- **UFFF و BQP:** مقاله Pesti و Miller در 1988 دو مدل متفاوت را تفکیک می‌کند: UFFF یک مدل خطی کمینه‌سازی هزینه است؛ BQP یک مدل درجه‌دوم برای بیشینه‌سازی پاسخ رشد با بودجه خوراک محدود است. این دو هدف یکی نیستند.
- **WUFFDA:** نسخه Windows/Excel برای least-cost formulation. صفحه رسمی UGA Extension در نسخه انگلیسی RB 438-EN، نسخه Regular و Student را عرضه می‌کند و Workbook را ابزار فرمولاسیون کم‌هزینه معرفی می‌کند.
- **WUFFDA 2.1:** نسخه تاریخی/آموزشی معرفی‌شده در 2016 با 9 worksheet شامل Title، Ingredients، Nutrients، Sensitivity Report، Formulate، Feed Specification، Mixing Sheet، Graphs و Coefficients. نام و تعداد برگه‌ها مربوط به همان نسخه است؛ لزوماً ساختار نسخه‌های دیگر نیست.
- **UffdAu:** Workbook آموزشی استرالیا که مقاله داوری‌شده 2024 آن را شرح می‌دهد. از Excel Solver استفاده می‌کند و برگه‌های تکمیلی برای پاسخ آنزیم، ضرایب digestibility، true protein، تحلیل Weende/Armidale و محاسبات انرژی دارد.
- **WFDA:** در منابع بررسی‌شده، محصول مستقل و قابل‌تأییدی با همین نام و جدا از UFFDA/WUFFDA پیدا نشد. در آدینه این نام به‌عنوان محصول مجزا فرض نشده است.
- **WUPP'EM:** ابزار جداگانه UGA برای economic modeling است؛ نباید با WUFFDA یا UFFDA یکی گرفته شود.

## 2) قابلیت‌های مستند نرم‌افزارهای مرجع

### 2.1 UFFDA و UFFF/BQP

منابع UFFDA بر این قابلیت‌ها تأکید دارند:
- ایجاد و ذخیره مسئله و ویرایش نام/حدود مواد، نام/حدود مواد مغذی، ماتریس مواد-مواد مغذی، قیمت مواد و نسبت بین مواد مغذی؛
- حل least-cost با الگوریتم LP؛
- نمایش مقدار مصرف مواد، تغییرات حاشیه‌ای قیمت و shadow price مواد مغذی؛
- حل مجدد فوری پس از تغییر قیمت یا محدودیت؛
- parametric cost/nutrient ranging؛
- optimum-density formulation؛
- multi-blending برای تخصیص ماده محدود بین چند خوراک؛
- risk analysis برای تغییرپذیری مواد اولیه و احتمال پایین‌تر بودن composition واقعی از مقدار متوسط.

**تفکیک هدف:** مقاله 1988 تصریح می‌کند که کمینه‌سازی هزینه یک واحد خوراک لزوماً کمینه‌سازی هزینه یک کیلوگرم افزایش وزن یا بیشینه‌سازی رشد نیست. BQP به تابع پاسخ درجه‌دوم وزن/رشد نسبت به دریافت پروتئین و انرژی، رابطه دریافت مواد مغذی با زمان و در صورت نیاز محدودیت چربی لاشه نیاز دارد. آدینه v1.6 اکنون یک **quadratic response scenario optimizer عمومی** دارد که ضرایب را فقط از کاربر می‌گیرد و با multi-start SLSQP جواب محلی می‌یابد؛ این پیاده‌سازی عین الگوریتم تاریخی BQP نیست، fixed feed intake فرض می‌کند و global optimum را تضمین نمی‌کند. هیچ ضریب زیستی پیش‌فرضی در بسته وجود ندارد.

### 2.2 WUFFDA

صفحه رسمی UGA در سال 2024، WUFFDA را Workbook اکسل برای least-cost feed formulation معرفی می‌کند. در نسخه‌های آموزشی مشاهده‌شده:
- ماتریس ذخیره مواد از ماتریس فعال مسئله جداست؛
- قیمت، حداقل/حداکثر ورود و ترکیب تغذیه‌ای مواد ثبت می‌شود؛
- مشخصات مواد مغذی و حدود خوراک از بخش Ingredients/Nutrients به Formulate منتقل می‌شوند؛
- Feed Specification، Mixing Sheet و Graphs خروجی‌های مجزا هستند؛
- نسخه 2.1 تاریخی علاوه بر این‌ها، Sensitivity Report و Coefficients را نیز نام می‌برد.

### 2.3 UffdAu

مقاله داوری‌شده Pesti و همکاران (2024) شرح می‌دهد که UffdAu:
- با Excel Solver و روش خطی، جیره کم‌هزینه را حل می‌کند؛
- ماتریس فعال را از بخش storage مواد و specification فعال مواد مغذی می‌سازد؛
- تا 25 ماده و 34 ماده مغذی را در ماتریس فعال نمونه پشتیبانی می‌کند و داده‌های بیشتر را در storage نگه می‌دارد؛
- نسبت‌های مواد مغذی، digestibility coefficients، net-energy equations و مدل‌سازی مرحله‌ای پاسخ آنزیم را آموزش می‌دهد؛
- برگه‌های Sensitivity، Feed Specification، Mixing Sheet و Graphs دارد؛
- برگه‌های Enzymes، Coefficients، Digestibility، N-to-TP Factors، AMEn Calc، Composition Charts، Weende-vs-Armidale، ME Calc، NE Calc، Ingredient Energy و Energy Needs را برای تحلیل علمی مواد و انرژی اضافه می‌کند؛
- از sensitivity و shadow price برای بررسی اثر تغییر قیمت و حدود مواد مغذی استفاده می‌کند؛
- multi-blending را برای چند خوراک با موجودی مشترک نشان می‌دهد.

### 2.4 نرم‌افزارهای تجاری معاصر

| نرم‌افزار | قابلیت‌های تبلیغ‌شده/مستند در صفحه محصول | نکته برای آدینه |
|---|---|---|
| Feedsoft | Least-cost، shadow price، nutrient contribution، re-solve، infeasibility diagnosis، multi-blend، premix، چندسایتی، قیمت/موجودی سایت، dated price scenarios، approval/versioning، CSV، batch sheet و offline sync | الگوی خوب برای workflow متصل فرمول، موجودی، تأیید و تولید؛ claims فروشنده مستقل ارزیابی نشده‌اند |
| FACT | Least-cost، نسبت‌ها، عدم امکان و پیشنهاد رفع تعارض، shadow price، entry price مواد استفاده‌نشده، parametric یک/چندمتغیره، multi-blend، stock projection، cost/GST، formula analysis، مقایسه فرمول و trend قیمت | مبنای توسعه entry-price، multi-parametric، stock projection و finished-feed costing |
| FeedForté | نسبت اسیدآمینه قابل هضم، DEB، daily intake، premix و mixing ticket، pelletability، press capacity و abrasiveness | مبنای افزودن screening تولید پلت؛ شاخص‌های weighted آدینه پیش‌بینی PDI یا ظرفیت واقعی نیستند |
| OptiFormula | Least-cost تک‌فرمول، shadow prices، parametric price analysis، equations، batch sheets و reports | benchmark برای کاربر متخصص و فرمول‌های متعدد |
| DietForge | nonlinear phytase، سه‌متغیره parametric، stochastic optimization در نسخه beta و AI explanations | الهام برای risk analytics؛ خروجی stochastic فقط با توزیع و داده واقعی قابل اتکاست |

## 3) ماتریس parity آدینه v1.6

| قابلیت | وضعیت v1.6 | ماژول/محل | توضیح و مرز ادعا |
|---|---|---|---|
| بانک مواد، variant، lot و provenance | پیاده‌سازی‌شده | `ingredient_matrix.py`, `lot_matrix.py` و Ingredient Bank | storage مستقل از active candidate set |
| انتخاب مواد فعال و حذف از مسئله | پیاده‌سازی‌شده | `ingredient_selection.py` | حذف از active set، رکورد بانک را پاک نمی‌کند |
| افزودن/حذف/جایگزینی ماده | پیاده‌سازی‌شده | `manual_workbench.py` | هر تغییر draft جدید می‌سازد |
| ویرایش دستی ماتریس و قیمت | پیاده‌سازی‌شده | `manual_workbench.py` | ماتریس/قیمت دستی، SCENARIO می‌شود |
| قفل inclusion و اجبار حداقل ورود | پیاده‌سازی‌شده | `manual_workbench.py`, `formulation.py` | inclusion داخلی kg/kg است |
| تغییر min/max ماده | پیاده‌سازی‌شده | `manual_workbench.py` | گسترش bounds نیازمند authorization و reason |
| تغییر/حذف قید یا نسبت | پیاده‌سازی‌شده با کنترل | `manual_workbench.py` | تضعیف قید با reason و مجوز؛ عدم انطباق حفظ می‌شود |
| تحلیل فرمول دستی بدون Solver | پیاده‌سازی‌شده | `manual_workbench.py` | هیچ normalize خودکاری انجام نمی‌شود |
| Re-optimize پس از تغییر دستی | پیاده‌سازی‌شده | `manual_workbench.py` | حل از ابتدا؛ فرمول قبلی پاسخ ثابت فرض نمی‌شود |
| Least-cost LP | پیاده‌سازی‌شده | `formulation.py` | هدف کمینه‌سازی هزینه خوراک است، نه سود زیستی |
| نسبت‌های مواد مغذی | پیاده‌سازی‌شده | `RatioConstraint` | numerator/denominator و حداقل مخرج |
| SID/AID/CR | پیاده‌سازی‌شده با تفکیک | `ingredient_matrix.py` | CR فقط با داده روش مستقل؛ تبدیل خودکار ممنوع |
| True Protein و N-to-TP | محاسبه با ضرایب صریح | `true_protein.py` | ضریب پیش‌فرض ساخته نمی‌شود |
| معادلات مواد مغذی سفارشی | پیاده‌سازی‌شده با review | `nutrient_equations.py` | خروجی equation-based تا review عملیاتی نیست |
| Sensitivity/shadow price/reduced cost | پیاده‌سازی‌شده | `formulation.py` | حساسیت محلی basis؛ تغییر بزرگ نیازمند re-solve |
| Parametric nutrient/energy ranging | پیاده‌سازی‌شده | `parametric_sweep.py` | هر نقطه یک LP کامل؛ الگوریتم کلاسیک optimum-density نیست |
| سناریوی چندمتغیره 2/3 پارامتری | پیاده‌سازی‌شده | `multi_parametric.py` | هر سناریو جداگانه re-solve می‌شود؛ نسخه اصلی دست‌نخورده می‌ماند |
| Entry price ماده استفاده‌نشده | پیاده‌سازی‌شده | `ingredient_entry_price.py` | binary search با re-solve؛ قیمت بازار یا پیشنهاد تأمین‌کننده نیست |
| سناریوی قیمت LOW/BASE/HIGH | پیاده‌سازی‌شده | `price_sensitivity.py` | حل مجدد در هر سناریو |
| قیمت قراردادی و تاریخ اعتبار | پیاده‌سازی‌شده | `price_forecast.py` | تاریخ‌دار و user-supplied؛ forecast آماری نیست |
| Optimum-density کلاسیک | جزئی/غیرمعادل | `parametric_sweep.py` | density factor sweep موجود است؛ الگوریتم کلاسیک UFFDA ادعا نمی‌شود |
| BQP / quadratic growth response | quadratic response scenario عمومی | `quadratic_response.py` | کاربر باید ضرایب و دامنه معتبر وارد کند؛ fixed FI، multi-start SLSQP، local optimum، نه بازتولید کلاسیک BQP و نه مجوز production |
| Multi-Blend موجودی مشترک | پیاده‌سازی‌شده | `multi_blend.py` | چند خوراک در یک LP با قید stock مشترک |
| Premix قابل استفاده مجدد | پیاده‌سازی‌شده در SCENARIO | `premix.py` | premix محاسباتی تا COA محصول نهایی، عملیاتی نیست |
| پاسخ آنزیم | tier enumeration | `enzyme_response.py` | دوزهای گسسته و credits مستند؛ مدل kinetic پیوسته نیست |
| Robust interval LP | پیاده‌سازی‌شده | `robust_formulation.py` | deterministic worst-case box؛ احتمال تولید نمی‌کند |
| Empirical risk bootstrap | پیاده‌سازی‌شده | `empirical_risk.py` | بازنمونه‌گیری ردیف‌های آزمایش؛ همبستگی بین مواد مستقل فرض می‌شود |
| Infeasibility diagnosis | پیاده‌سازی‌شده | `infeasibility.py` | پیشنهاد relax؛ هیچ قیدی خودکار تغییر نمی‌کند |
| Feed Specification و سهم مواد مغذی | داده گزارش پیاده‌سازی‌شده | `formula_report.py` | اتصال PDF/Excel و UI لازم است |
| Graphs / chart series | داده نمودار پیاده‌سازی‌شده | `formula_report.py` | رندر نمودار frontend است |
| Mixing Sheet و actual weighing | پیاده‌سازی‌شده | `mixing_sheet.py` | rounding و reconciliation؛ نه اثبات یکنواختی میکسر |
| Procurement plan | پیاده‌سازی‌شده | `procurement.py` | MOQ، pack size، cap و هزینه خرید |
| Stock projection و reorder | پیاده‌سازی‌شده | `stock_projection.py` | مصرف روزانه، stockout، inbound، lead/safety، MOQ و supplier cap |
| Finished-feed cost و قیمت کیسه | پیاده‌سازی‌شده | `feed_economics.py` | overhead، freight، shrink، packaging، margin و tax ورودی دستی/مستند |
| Pellet-mill screening | screening سناریویی | `pellet_quality.py` | weighted ingredient profiles؛ نه پیش‌بینی PDI/fines/press throughput |
| Site-aware price/availability | پیاده‌سازی‌شده در هسته/schema | `price_book.py`, `multi_scenario.py`, migrations | site از context احراز هویت backend می‌آید |
| Version/audit/approval schema | schema آماده | migrations 0004–0006 | RBAC و orchestration واقعی در backend |
| Offline sync و conflict resolution | پیاده‌سازی نشده در هسته | frontend/platform | قابلیت محصولی frontend است |
| statistical price forecast | پیاده‌سازی نشده | داده تاریخی کافی لازم است | سناریوهای تاریخی/قراردادی user-supplied موجودند |
| AI explanation | optional layer | application | توضیح باید از diagnostics واقعی مشتق شود و هرگز خودکار تغییر اعمال نکند |
| Full Feed ERP | خارج از محدوده | future product layer | خرید/انبار/تولید/QC/ارسال کامل، ERP جداگانه می‌خواهد |

## 4) محیط ویرایش متخصص: رفتار دقیق مورد انتظار

1. **Storage Library** مرجع اصلی مواد است؛ Active Candidate Set فقط فهرست مواد مجاز برای همان جیره است.
2. متخصص می‌تواند ماده را حذف کند، ماده جدید بسازد، ماده‌ای را جایگزین کند، آنالیز یا قیمت را دستی وارد کند، inclusion را lock کند، ماده‌ای را اجباری کند و حداقل/حداکثر ورود را تغییر دهد.
3. اگر آنالیز دستی یا ماتریس ناقص باشد، موتور باید unit، basis، nutrient system و source را درخواست کند. مقدار گمشده نباید صفر یا میانگین فرض شود.
4. پس از هر تغییر، دو action مستقل وجود دارد: **Analyze Exact Formula** و **Re-optimize**.
5. هر نسخه باید base snapshot، current snapshot، تغییرات، علت، کاربر، زمان، solver version و hash داشته باشد.
6. کاربر می‌تواند deviation را برای مطالعه/تصمیم تخصصی acknowledge کند؛ اما وضعیت `NON_COMPLIANT` به `PASS` تبدیل نمی‌شود.
7. حذف/تضعیف قیود تغذیه‌ای یا نسبت‌ها نیازمند نقش مجاز backend و reason است؛ client نباید خودش authorization flag بسازد.
8. تمام گزینه‌های پیشنهادی، سناریویی و دستی تا زمان gateهای QA/COA/کارخانه/فارم، `production_eligible=false` باقی می‌مانند.

## 5) محدودیت‌های علمی که عمداً حفظ شده‌اند

- CR، SID و AID روش‌های متفاوت‌اند؛ هیچ relabel یا تبدیل ضمنی مجاز نیست.
- true protein فقط با ضرایب N-to-TP و digestibility مستند محاسبه می‌شود.
- enzyme credits باید مختص محصول، دوز، substrate، سن/فاز و شواهد معتبر باشند.
- empirical bootstrap فقط توزیع مشاهده‌شده همان نمونه‌ها را بازنمونه‌گیری می‌کند؛ با n کم، احتمال‌ها ناپایدارند.
- robust interval LP احتمال یا confidence level نمی‌سازد.
- LP shadow price یک حساسیت محلی در basis فعلی است.
- entry price، قیمت آستانه‌ای تحت ماتریس/قیود فعلی است؛ قیمت پیشنهادی فروشنده نیست.
- weighted pellet profile شاخص screening است؛ PDI، fines، durability و ظرفیت پرس باید در کارخانه اندازه‌گیری شوند.
- quadratic response optimizer فقط با ضرایب کاربر و به‌صورت SCENARIO اجرا می‌شود؛ بدون مدل پاسخ محلی، ضرایب نمونه یا default ساخته نمی‌شود. این ماژول جایگزین BQP تاریخی نیست.
- optimum-density کلاسیک تا وقتی الگوریتم/داده معتبر در اختیار نباشد، با یک sweep ساده معادل‌سازی نمی‌شود.

## 6) منابع اصلی

1. Pesti, G. M., & Miller, B. R. (1993). *Animal Feed Formulation: Economic and Computer Applications*. Springer. https://link.springer.com/book/9780442013356
2. Pesti, G. M., & Miller, B. R. (1988). Feed Formulation Software for Instruction. *NACTA Journal*. https://nactaarchives.org/attachments/article/1062/Pesti_NACTA_Journal_March_1988-10.pdf
3. Chen, C. (2024). English Instructions for WUFFDA. UGA Extension, RB 438-EN. https://fieldreport.caes.uga.edu/publications/RB438-EN/wuffda-english/
4. Alhotan et al. (2016). Windows User-Friendly Feed Formulation 2.1. https://www.researchgate.net/publication/311206834_Windows_User-Friendly_Feed_Formulation_21
5. Pesti et al. (2024). Teaching the principles of least-cost poultry feed formulation utilizing the Solver function within a computer software workbook. *Poultry Science*, 103(6), 103636. https://doi.org/10.1016/j.psj.2024.103636
6. Feedsoft Formulation (vendor product information). https://feedsoft.com/formulation/
7. FACT Formulation (vendor product information). https://factformulation.com/features
8. FeedForté Poultry (vendor product information). https://feedforte.com/poultry-feed-formulation/
9. OptiFormula Pro (vendor product information). https://www.optiformula.com/en/pro
10. DietForge (vendor product information). https://www.dietforge.ai/
