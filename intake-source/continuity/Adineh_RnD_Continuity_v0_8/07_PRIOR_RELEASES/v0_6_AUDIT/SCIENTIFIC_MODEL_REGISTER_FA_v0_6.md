# دفتر ثبت مدل‌های علمی — آدینه v0.6.0

| مدل/منبع | وضعیت | مبنای علمی | شرط فعال‌سازی |
|---|---|---|---|
| Gompertz body-protein growth | پایه ریاضی قابل تست؛ پارامترها هنوز profile-specific | BP(t)=BPm·exp[-exp(-B(t-t*))]؛ اگر BPm/BP بر حسب kg باشد، مشتق kg/day است و برای g/day در 1000 ضرب می‌شود. | تأیید پارامتر، جنس، سویه، منبع، دامنه و باقیمانده شرط اولیه |
| Allometry body composition | BLOCKED | مقاله Sakomura 2026 رابطه ln(Y)=ln(a)+b ln(BP) را می‌آورد، اما بعضی ضرایب a جدول منفی‌اند؛ ln(a) برای a منفی تعریف حقیقی ندارد. | بررسی مقاله/منبع اولیه ضرایب، تعیین اینکه a log-intercept است یا ضریب خام؛ تأیید واحد BP و Y |
| Sakomura Factorial AA Model 1 | BLOCKED | AAI=AAm·BW^0.75 + AAD/k. متن مقاله AAD(g/day)=a+b×BWG(g/day) می‌گوید، ولی footnote جدول BW را kg و BWG را kg معرفی می‌کند. | دریافت/بازبینی مقاله Sakomura et al. 2015 (DOI 10.3382/japr/pfv024) و supplementary؛ تطبیق ضرایب و واحدها |
| Sakomura Factorial AA Model 2 | BLOCKED | AAI=AAm·BP^0.73·u + FL·FP·AAf + (AAb·PD+AAf·FPD)/k. تعریف BP و FL در footnote/متن/جدول سازگار نیست. | دریافت منبع اولیه و تعریف صریح BP, BPm, u, FL, FP, PD, FPD و واحد هر ضریب |
| NASEM Table 14-1 | REFERENCE / LIMITED DOMAIN | مدل Cobb 500 early-developing؛ 1–56 d؛ SID Lys intake/percentage و فرضیات FI/ME مشخص. | فقط پروفایل Cobb500 و دامنه/فرضیات منبع؛ عدم تبدیل به نیاز همه سویه‌ها |
| NASEM Table 14-3 | REFERENCE / LIMITED DOMAIN | Lys regression midpoint domain 108–4306 g؛ داده‌های مردانه Ross/Cobb؛ سایر AAها نسبت به SID Lys؛ ضریب 0.89 وابسته به فرضیات corn-soy/feed-grade AA. | enforce domain و population؛ عدم extrapolation یا تعمیم به ماده/سویه‌های دیگر |
| MsChick 2026 | RESEARCH CANDIDATE / BLOCKED FOR PRODUCTION | مدل روزانه، average bird، NE + SID-AA، چهار phenotype parameters (meanBPD, precBPD, NEI1, NEI2)، کالیبراسیون به breeder objectives و ارزیابی مستقل؛ body-composition outputs عدم قطعیت بیشتری دارند. | دریافت Supplementary Notes S1–S4 و Tables S1–S6؛ بازسازی مستقل، پارامترها، ورودی‌ها و validation؛ حفظ NE جدا از AMEn |
| Realized growth / farm prediction | BLOCKED | رشد واقعی به محیط، سلامت، خوراک، lot، آب، تراکم و مدیریت وابسته است. | داده طولی فارم، raw individual weights, sample n/SD/CV, feed waste/residual, COA lot, environment and health covariates؛ hold-out flock/farm |
| Compensatory growth | BLOCKED | ضرایب عمومی قابل انتقال نیستند؛ شدت/مدت محدودیت و refeeding در مطالعات متفاوت‌اند. | تعریف phenotype و پروتکل؛ کالیبراسیون محلی و validation مستقل |

## تفکیک انرژی
- AMEn برای نسخه اول empirical ration requirements به‌عنوان مبنای پیشنهادی نگه داشته شود، مگر سند رسمی strain مشخص خلاف آن را تعیین کند.
- NE در MsChick یک سیستم انرژی مستقل است؛ تبدیل یا مخلوط کردن مستقیم با AMEn ممنوع است.
- AME، AMEn و NE باید با شناسه و واحد مستقل در ontology ذخیره شوند.

## سلسله‌مراتب هدف غذایی
1. NASEM minimum/reference values؛
2. breeder/company target برای خط دقیق و نسخه مشخص؛
3. expert/farm target با ثبت منشأ و دلیل؛
4. safety ceilings/maximum tolerable/toxicological limits در لایه جداگانه.
این کلاس‌ها میانگین‌گیری یا جایگزین خودکار نمی‌شوند. NASEM در خلاصه رسمی خود تصریح می‌کند توصیه‌ها حداقل برای تولید مطلوب/پرهیز از کمبود هستند و margin of safety ممکن است بر اساس شرایط عملیاتی اضافه شود.
