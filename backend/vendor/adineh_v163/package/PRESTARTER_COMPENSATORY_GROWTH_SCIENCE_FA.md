# یادداشت علمی پیش‌استارتر و رشد جبرانی — آدینه v1.6.3

## 1) Pre-Starter/Super-Starter
Pre-Starter در آدینه یک فاز مستقل و اختیاری است؛ هیچ هدف عددی پیش‌فرضی ندارد. راهنمای رسمی Indian River 2025 برنامه Starter از روز 0 تا 10 را نشان می‌دهد و در صورت نرسیدن به وزن هدف، تمدید Starter تا روز 14 را مجاز می‌داند. در آن برنامه فاز استاندارد جداگانه Pre-Starter/Super-Starter درج نشده است. بنابراین برای Indian River نباید مقدارهای Pre-Starter از Cobb یا از Starter کپی شود.

مطالعه Ivanovich et al. 2017 (DOI 10.1016/j.aninu.2017.06.005) روی 480 جوجه Cobb 500 مخلوط‌الجنس، 6 تیمار، 4 پن در هر تیمار و 20 پرنده در هر پن، از روز 1 تا 10 انجام شد. دو سطح AME برابر 2900/3000 kcal/kg و سه سطح DAA برابر 100/107/114 درصد توصیه Cobb بررسی شد؛ CP جیره‌های آزمایشی 21.4 تا 24.6 درصد بود. نتیجه مطلوب گزارش‌شده در همان آزمایش را نمی‌توان به‌عنوان نیاز قطعی سایر سویه‌ها یا Indian River تعمیم داد.

### پیاده‌سازی v1.6.3
- `solve_custom_young_phase` پروفایل منبع‌دار را از نظر سویه، جنس، سن، سیستم انرژی، سیستم اسیدآمینه، سیستم فسفر، منبع/نسخه/محدوده صفحه و قیود عددی بررسی می‌کند.
- پروفایل research-only فقط در Scenario قابل حل است. Operational به breeder-approved، approval_id/approved_by و فهرست required_nutrient_ids نیاز دارد.
- مقادیر Added Amount در پروفایل Indian River از مسیر premix وارد می‌شوند، نه به‌عنوان مواد اولیه خام.

## 2) Starter و Starter extension
Indian River Starter از روز 0 تا 10 است؛ در صورت عدم دستیابی به وزن هدف می‌توان آن را با override مدیریتی تا روز 14 ادامه داد. این override در نرم‌افزار ثبت می‌شود و همچنان از جدول عددی Starter استفاده می‌کند.

## 3) رشد بالقوه در برابر رشد جبرانی
C03 Gompertz، رشد بالقوه پروتئین بدن را برآورد می‌کند. این مدل به‌تنهایی جبران رشد نیست. مدل مکانیکی C05 بازیابی‌شده از شیت `Compensatory_Model` در بسته v0.2 چنین است:
- ProteinGap = max(0, BP_potential − BP_actual)
- Activation = 1 − exp(−RefeedDays/tau_on)
- ExtraBPD = min(cmax × ProteinGap × Activation, BPD_cap − BPD_base)
- ActualBPD = min(BPD_base + ExtraBPD, AA_limit, Energy_limit, Physiology_cap)

کد v1.6.3 این مدل را با واحدهای صریح kg BP و g/day BPD اجرا می‌کند و C03 را برای BP_potential و BPD_base فراخوانی می‌کند. cmax و tau_on و سقف‌ها هنوز نیازمند داده واقعی‌اند. وجود ساختار قدیمی به معنای کالیبراسیون قبلی نیست؛ در شیت قدیمی نیز پارامترها باز بودند.

## 4) اعتبارسنجی تجربی ADG
داده‌های هفتگی منتشرشده Solka et al. 2026 (DOI 10.1007/s11259-025-10973-9) برای 8 بازوی محدودیت و کنترل وارد شد. 40 سلول گروه-هفته درمانی با nested leave-one-treatment-arm-out اعتبارسنجی شدند. MAE=3.566 و RMSE=4.860 g/bird/day در برابر baseline صفر-اختلاف MAE=5.385 و RMSE=6.884 است. این نتیجه فقط درون همان مطالعه است: Ross 308 نر، محدودیت از روز 8، 5 یا 10 روز، شدت 22.5–30% و هفته‌های 2–6. هیچ ادعایی درباره فارم ایران یا سویه‌های دیگر ندارد.

داده مقاله گروه-میانگین است و داده خام پن/پرنده یا اندازه‌گیری BP/BPD ارائه نمی‌کند؛ بنابراین برای fit کردن cmax/tau مناسب نیست. FCR هم به‌دلیل ناسازگاری فرمول چاپ‌شده و مقادیر جدول از مدل‌سازی حذف شد.

## 5) داده لازم برای کالیبراسیون زیستی
قالب‌های `compensatory_growth_calibration_template.csv` و `flock_daily_growth_data_template.csv` اضافه شده‌اند. برای کالیبراسیون به BP_actual و BPD اندازه‌گیری‌شده، BP_potential از مدل منبع‌دار، شناسه پروتکل محدودیت/بازخوراک‌دهی، caps مستقل اسیدآمینه/انرژی/فیزیولوژی، روش آزمایشگاهی، شناسه فارم/گله و holdout کاملاً جدا در سطح فارم نیاز است. وزن زنده به‌تنهایی جایگزین BP/BPD نیست.

## 6) منابع کلیدی
1. Aviagen. Indian River Broiler Pocket Guide (2025).
2. Ivanovich et al. Nutrient density of prestarter diets from 1 to 10 days of age... Animal Nutrition. 2017. DOI: 10.1016/j.aninu.2017.06.005.
3. Solka et al. Feed quantitative restriction effect on performance... Veterinary Research Communications. 2026. DOI: 10.1007/s11259-025-10973-9.
4. Plavnik & Hurwitz. The Performance of Broiler Chicks During and Following a Severe Feed Restriction at an Early Age. Poultry Science. 1985. DOI: 10.3382/ps.0640348.
5. Yu et al. Growth and Body Composition of Broiler Chickens in Response to Different Regimens of Feed Restriction. Poultry Science. 1990. DOI: 10.3382/ps.0692074.
6. Summers et al. Restricted Feeding and Compensatory Growth for Broilers. Poultry Science. 1990. DOI: 10.3382/ps.0691855.
