# ممیزی شکاف داده برای ساخت خودکار جیره — 2026-12-26

## نتیجه اجرایی
مسیر نرم‌افزاری ساخت خودکار، حل‌گر، اعتبارسنج مستقل، ذخیره Candidate و رابط کاربری پیاده‌سازی و در CI آزمون شده‌اند. با این حال، در پایگاه داده زنده هیچ مجموعه داده کامل و تأییدشده‌ای برای ساخت یک جیره کامل وجود ندارد. بنابراین پاسخ صحیح API در وضعیت فعلی `BLOCKED` است؛ تولید جیره با صفرگذاری، حدس یا تبدیل ناخواسته سیستم‌های هضم‌پذیری مجاز نیست.

## Snapshot پایگاه داده زنده
### داده مواد اولیه
- Tenant ingredients: 24؛ هر 24 مورد `nutrient_profile_missing`.
- Ingredient lots: 2؛ verified: 0.
- Ingredient analyses: 0.
- Ingredient variants: 0.
- Approved ingredient-use policies: 0.

### بانک مرجع جهانی
- Ingredient reference profiles: 133 ردیف.
- شناسه‌های ماده اولیه: 48.
- Nutrient observations: 483.
- وضعیت پروفایل‌ها: approved=0، partial=91، missing=40، بقیه وضعیت‌های خاص/مبهم.
- Source documents: 55؛ source versions: 62.
- Source versions: approved=7، draft=55.
- License status اسناد: public_domain=5، research_only=2، non_commercial=1، unknown=47.
- بنابراین وجود ردیف در بانک مرجع به معنی solver eligibility یا مجوز استفاده تجاری نیست.
- ساختار فعلی `ingredient_reference_values` فقط nutrient_id، mean/sd/min/max، unit، basis، sample_count، method، source_locator و notes را نگه می‌دارد؛ فیلدهای صریح `digestibility_system`، `energy_system`، phosphorus availability system و provenance نسخه منبع در سطح هر nutrient value ندارد. بنابراین اتصال امن این داده‌ها به requirementهای SID/digestible، AMEn و phosphorus source-specific به توسعه schema و resolver نیاز دارد.

### پروفایل نیازمندی سویه
- Requirement profiles: approved=27، draft=7، blocked=1.
- از 27 پروفایل approved، coverage کامل=0؛ همگی partial هستند.
- Cobb500 medium/large منبع 2022 دارای amino acids با سیستم `digestible` (نه SID)، انرژی AMEn و phosphorus source-specific است؛ این داده‌ها نباید به SID یا classical available phosphorus تبدیل/alias شوند.
- NASEM Table 14-1/14-3 هنوز draft/blocked است؛ Table 14-3 دامنه BW lookup محدود و ME در زمینه research diet دارد.

## محدودیت‌های علمی منابع مواد اولیه
- NASEM 2026 Table 20-2 فقط فهرست مواد و AAFCO identifier است؛ خود جدول، ماتریس عددی ترکیب مواد را ارائه نمی‌کند و به NANP database ارجاع می‌دهد.
- NASEM 2026 Table 3-1 در فایل فعلی عمدتاً ضرایب AID/SID است؛ این ضرایب به‌تنهایی غلظت اسیدآمینه ماده را نمی‌دهند و طبق source note، میانگین مرجع هستند، نه آنالیز محموله و نه خودکار solver-eligible.
- Evonik 2025 global priors عمدتاً میانگین محصول/کشت USA با استانداردسازی 88% DM هستند و خود CSV آن‌ها را `solver_eligible=false` علامت زده است؛ این داده‌ها آنالیز ذرت/کنجاله سویای ایران نیستند.
- ضرایب Evonik 2025 با عنوان کلی digestibility ارائه شده‌اند و روش آن‌ها در فایل به SID/AID مشخص نشده؛ نباید به SID یا digestible مشخص سویه نگاشت شوند.
- Feedipedia در رجیستری `research_only` است؛ برای مسیر تجاری/عملیاتی مجاز فرض نمی‌شود.
- NASEM Table 6-1 برای برخی منابع معدنی داده ترکیب دارد، اما available phosphorus را به‌طور عمومی فراهم نمی‌کند. تضاد چاپی sodium phosphate / sodium sulfate باید `SOURCE_CONFLICT` باقی بماند.
- پروفایل عمومی vitamin/mineral premix در بانک وجود ندارد؛ یک پرمیکس عمومی بدون آنالیز/برچسب سازنده قابل فرض نیست.

## شکاف معماری باقی‌مانده
- endpoint فعلی `/v1/rations/formulate/auto` از محموله‌های verified و آنالیزهای approved همان tenant استفاده می‌کند و قیمت را اختیاری نگه می‌دارد.
- مسیر جایگزین خودکار از global reference profiles هنوز به‌عنوان fallback مستقل به auto builder متصل نشده است.
- پیش از فعال‌سازی fallback، باید پروفایل مرجع کامل و source-approved برای هر ماده، منبع/نسخه و license قابل قبول، سیستم دقیق انرژی/هضم‌پذیری/فسفر، و مجموعه requirement کامل و سازگار برای سویه/سن/وزن هدف فراهم شود.
- در نبود داده کامل، research preview فقط می‌تواند صریحاً partial و non-feedable باشد؛ نباید به‌عنوان جیره کامل نمایش داده یا در `formula_candidates` عملیاتی ذخیره شود.

## کارهای لازم برای عبور از BLOCKED
1. تکمیل و بازبینی source/version provenance و license برای منابع مرجع قابل استفاده.
2. تکمیل ingredient matrices برای مواد پایه و افزودنی‌ها با basis، unit، digestibility/energy system و phosphorus semantics دقیق.
3. ثبت/تأیید variant و ingredient-use policy برای مواد قابل انتخاب خودکار؛ برای premix، آنالیز/برچسب واقعی سازنده لازم است.
4. تکمیل requirement coverage سویه‌ها از کاتالوگ‌های رسمی؛ برای هر سویه source-specific system حفظ شود.
5. اجرای coverage audit مستقل، تست LP و اعتبارسنجی مستقل؛ سپس ارتقای وضعیت علمی فقط برای ردیف‌هایی که واقعاً بررسی شده‌اند.

## قاعده انتشار
CI سبز و engine version با `approval_status=test_passed` فقط نرم‌افزار را تأیید می‌کند. این امر هیچ داده علمی یا محموله‌ای را approved نمی‌کند و مجوز تولید صادر نمی‌کند.
