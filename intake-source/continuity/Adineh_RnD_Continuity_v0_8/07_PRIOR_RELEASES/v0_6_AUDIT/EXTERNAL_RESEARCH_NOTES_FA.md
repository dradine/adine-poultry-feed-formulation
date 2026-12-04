# به‌روزرسانی منابع علمی و رسمی — 2026-12-04

این بخش جدا از محتوای استخراج‌شده از ZIP است. موارد زیر با جست‌وجوی منابع عمومی رسمی/علمی کنترل شده‌اند.

## 1) NASEM 2026
مرجع رسمی: National Academies of Sciences, Engineering, and Medicine, *Nutrient Requirements of Poultry: Tenth Revised Edition* (2026), DOI 10.17226/25395.
صفحه رسمی NAP، نسخه چاپی را 424 صفحه معرفی می‌کند؛ فایل کاربر در ZIP 701 صفحه PDF است و metadata آن Booksvets.com/ConvertAPI را نشان می‌دهد. بنابراین فایل موجود یک working copy ثالث است، نه فایل رسمی ناشر. SHA-256 آن اکنون در manifest محاسبه و ثبت شده است.
خلاصه رسمی کتاب تصریح می‌کند توصیه‌های NASEM عمدتاً حداقل سطوح مرجع برای تولید مطلوب و اجتناب از کمبود هستند؛ منابع شرکت‌های ژنتیکی معمولاً margin of safety دارند و nutritionist باید این تفاوت را جداگانه مدیریت کند. نیاز برویلرها بر مبنای وزن گزارش می‌شود تا تفاوت سرعت رشد سویه‌ها بهتر مدیریت شود.
منبع: https://www.nationalacademies.org/projects/DELS-BANR-15-01/publication/25395
متن آنلاین: https://www.nationalacademies.org/read/25395

## 2) Sakomura et al. 2026 — Modeling poultry growth and requirement for energy and essential amino acids
Animal Nutrition 26 (2026), 235–247؛ DOI: 10.1016/j.aninu.2025.12.016؛ متن کامل در PMC.
این review، مدل‌های Gompertz، allometry و دو مدل فاکتوریل اسیدآمینه را مرور می‌کند. در نسخه آنلاین، جدول 7 و توضیح پیرامونی برای Model 1 ناسازگاری واحد دارند: footnote جدول BW و BWG را kg معرفی می‌کند، درحالی‌که متن AAD و BWG را g/day می‌نویسد. در Model 2 نیز تعریف BP در footnote با واحدهای رشد/جدول پارامترها سازگاری روشن ندارد. بنابراین هیچ‌یک نباید بدون منبع اولیه و آزمون golden به موتور تولیدی تبدیل شوند.
منبع: https://pmc.ncbi.nlm.nih.gov/articles/PMC13272540/
DOI: https://doi.org/10.1016/j.aninu.2025.12.016
Supplementary spreadsheet در صفحه ناشر/مقاله معرفی شده اما در این ممیزی دانلود و به بسته ضمیمه نشده است.

## 3) Sakomura et al. 2015 — Modeling amino acid requirements of poultry
Journal of Applied Poultry Research 24(2), 267–282؛ DOI: 10.3382/japr/pfv024.
این مقاله منبع اولیه‌ای است که review سال 2026 به آن ارجاع می‌دهد. نسخه/مکمل مقاله باید بررسی شود تا ابهام واحد Model 1 و Model 2 حل شود.
منبع: https://doi.org/10.3382/japr/pfv024

## 4) MsChick 2026
Dukhta et al., *MsChick: A dynamic mechanistic model for simulating nutrient partitioning and growth in broilers*, Poultry Science (2026), 107842; DOI 10.1016/j.psj.2026.107842.
نسخه قابل مشاهده در تاریخ ممیزی Journal Pre-proof است، نه نسخه نهایی Version of Record. مدل با time step روزانه و average bird کار می‌کند، از NE و SID-AA استفاده می‌کند و phenotype را با meanBPD, precBPD, NEI1 و NEI2 توصیف می‌کند. کالیبراسیون به breeder objectives Ross 308/Cobb 500 نر و ماده انجام شده و ارزیابی مستقل دارد؛ body weight و body water بهتر از lipid/feather/BP/ash بازتولید شده‌اند. متغیرهای داخلی diagnostic/model-derived هستند، نه اندازه‌گیری مستقیم فیزیولوژیک.
Supplementary Notes S1–S4 و Tables S1–S6 در مقاله ارجاع شده‌اند؛ دریافت فایل‌های تکمیلی و بازسازی مستقل برای استفاده عملی ضروری است.
منبع مقاله: https://www.sciencedirect.com/science/article/pii/S0032579126014744
DOI: https://doi.org/10.1016/j.psj.2026.107842

## 5) Aviagen Ross
صفحه رسمی Ross 308 فهرست اسناد Broiler Performance Objectives، Nutrition Specifications و Nutrition Supplement را دارد. Ross Broiler Nutrition Supplement در Info Center با تاریخ 3 April 2025 دیده می‌شود؛ Performance Objectives PDF بررسی‌شده در بسته نسخه 2022 است. این دو نسخه نباید با هم اشتباه شوند.
صفحه رسمی: https://aviagen.com/eu/brands/ross/products/ross-308
Ross 308/308 FF Performance Objectives 2022: https://ross-intl.aviagen.com/assets/Tech_Center/Ross_Broiler/RossxRoss308-BroilerPerformanceObjectives2022-EN.pdf

## 6) نرم‌افزارهای مرجع
Benchmark موجود در v0.2 از UFFDA/WUFFDA/UffdAu، WUPP'EM، FACT، FeedForté، Feedsoft، WinFumi، BESTMIX، OptiFormula و Allix3 نام می‌برد. ویژگی‌های محصول‌های تجاری، تا زمانی که demo/fixture مستقل اجرا نشده، فقط vendor claims محسوب می‌شوند. اصول قابل اقتباس عبارت‌اند از nutrient matrix/versioning، LP least-cost، shadow prices/sensitivity، infeasibility diagnosis، multi-blend، batch/mill constraints، lot/COA traceability و audit trail.
WUFFDA official UGA page: https://fieldreport.caes.uga.edu/publications/RB438-EN/wuffda-english/

## نکته حقوقی/مجوز
PDF کاربر و منابع ثالث فقط برای کار داخلی/تحقیق استفاده شوند. پیش از بازتوزیع عمومی یا استفاده تجاری، نسخه رسمی و مجوز ناشر/پایگاه داده بررسی شود.
