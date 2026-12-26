# ممیزی پوشش سویه‌های جوجه گوشتی و برنامه اتصال — 2026-12-17

## هدف
این سند رجیستری هویت ژنتیکی و وضعیت اتصال داده‌های تغذیه‌ای را از هم جدا می‌کند. وجود نام یک سویه در فهرست انتخاب به معنی وجود استاندارد عددی معتبر یا مجوز ساخت جیره نیست. هیچ سویه‌ای نباید به سویه نزدیک‌تر alias شود.

## سویه‌های با شواهد حضور در بازار ایران
منابع پژوهشی ایرانی، Ross 308، Cobb 500، Arbor Acres، Hubbard، Lohmann و Arian را در زمره هیبریدهای گوشتی مورد استفاده/بررسی در ایران گزارش کرده‌اند. مقاله 2024 در Veterinary Research Forum حضور Arbor Acres، Arian، Cobb 500، Hubbard، Lohmann و Ross 308 را ذکر می‌کند. مطالعه ایرانی مقایسه‌ای نیز Ross 308، Cobb 500 و Arian را از جوجه‌کشی‌های تجاری تهیه کرده است. یک مطالعه میدانی مزارع البرز، Cobb و Lohmann را در منطقه خود پرتکرار گزارش کرده است. این شواهد، فهرست بازار در تاریخ انتشار مقاله‌اند و جایگزین آمار رسمی جاری جوجه‌ریزی/سهم بازار سال 2026 نیستند.

| شناسه محصول در رجیستری | نام نمایشی | اهمیت/دامنه | وضعیت در موتور عملیاتی |
|---|---|---|---|
| ROSS_308_AP | Ross 308 AP | سند تغذیه‌ای عمومی Ross 2022 در seed عملیاتی موجود است، اما سند اختصاصی AP نیست | تطبیق دقیق محصول تأیید نشده؛ API اکنون fail-closed است |
| ARBOR_ACRES_PLUS | Arbor Acres Plus | کاتالوگ عمومی Arbor Acres 2022 در seed عملیاتی موجود است؛ معادل‌سازی اختصاصی Plus تأیید نشده | تطبیق دقیق محصول تأیید نشده؛ API اکنون fail-closed است |
| COBB500 | Cobb 500 | سویه مهم ایران و جهان؛ مکمل رسمی 2022 | متصل به resolver؛ کلاس وزن باید صریح باشد و تأییدهای منبع همچنان لازم‌اند |
| HUBBARD_EFFICIENCY_PLUS | Hubbard Efficiency Plus | حضور Hubbard در مطالعات ایران؛ راهنمای اختصاصی 2022 | متصل به resolver؛ دامنه مواد معدنی/ویتامین‌ها محدودیت منبع دارد |
| ARIAN_BROILER | آرین گوشتی | لاین تجاری ایران؛ راهنمای تغذیه‌ای 1399 در کاتالوگ محلی موجود است | داده منبع‌دار محلی؛ هنوز به resolver/approval عملیاتی متصل نیست |
| INDIAN_RIVER | Lohmann Indian River | برند/لاین Aviagen؛ جدول نیازهای تغذیه‌ای 2022 و Pocket Guide 2025 در بسته محلی | adapter مستقل موجود؛ هنوز اتصال کامل API/DB/LP عملیاتی ندارد |
| COBB700 | Cobb 700 | لاین مجزای Cobb؛ مکمل اختصاصی در بسته محلی | داده منبع‌دار؛ هنوز seed/approval عملیاتی ندارد |

## لاین‌های بین‌المللی که باید در رجیستری بمانند
- ROSS_708: شناسه مستقل؛ پروفایل تغذیه‌ای عددی دقیق و نسخه‌دار در بسته فعلی تأیید نشده است.
- COBB800: شناسه مستقل؛ performance objectives به‌تنهایی نیازهای عددی کامل جیره نیست.
- HUBBARD_EDGE: شناسه مستقل؛ راهنمای تغذیه‌ای گوشتی دقیق و نسخه‌دار در بسته عملیاتی موجود نیست.
- HUBBARD_REDBRO و HUBBARD_MINI: اسناد شناسایی‌شده در بسته، parent-stock هستند؛ نباید به‌عنوان جوجه گوشتی استفاده شوند.
- COBB_MVx500: ژنوتیپ متمایز و داده پژوهشی؛ پژوهش رشد جایگزین مشخصات تغذیه‌ای رسمی نیست.
- Vencobb 400 و لاین‌های بازارهای منطقه‌ای: برای توسعه بین‌المللی ثبت پژوهشی شوند، اما تا دریافت سند رسمی تغذیه‌ای، انتخاب اجرایی/solver ممنوع بماند.

## یافته مهم: Indian River
Indian River از نظر منبع علمی، یک پروفایل عمومی نیست؛ چهار کد مجزای profile دارد:
- IR_STD_LE_2KG: جدول 1، وزن هدف حداکثر 2.0 kg.
- IR_STD_2_0_TO_3_5KG: جدول 2، وزن هدف 2.0 تا 3.5 kg.
- IR_STD_GT_3_5KG: جدول 3، وزن هدف بیش از 3.5 kg.
- IR_ALL_PLANT_1_7_TO_3_5KG: جیره تماماً پروتئین گیاهی، جدول مستقل، وزن هدف 1.7 تا 3.5 kg.

مبنای اسیدهای آمینه SID، انرژی AMEn و فسفر قابل‌استفاده classical است. وزن دقیق 2.0 kg نیازمند انتخاب صریح جدول 1 یا 2 است. روز 52 در نسبت ایده‌آل اسیدهای آمینه، تعارض انرژی Finisher 2 در جدول 2 و چند مورد دیگر همچنان گیت مسدودکننده دارند. برنامه استاندارد این راهنما Starter روزهای 0–10 است و در شرایط مشخص می‌تواند تا روز 14 تمدید شود؛ نام Pre-Starter به‌صورت خودکار از راهنمای سویه برداشت نمی‌شود. موتور رشد Indian River خاموش می‌ماند تا داده ژنتیکی معتبر مختص همین لاین فراهم شود.

## اصلاحات انجام‌شده در این مرحله
1. فهرست سویه در صفحه فرمولاسیون به گروه‌های «پروفایل دارای منبع مستقل و اتصال به resolver»، «منبع عددی موجود با تطبیق محصول/اتصال ناقص» و «شناسه فاقد مشخصات عددی مستقل» تقسیم شد. فقط Cobb 500 و Hubbard Efficiency Plus در گروه اتصال عملیاتی باقی می‌مانند. Ross 2022 generic و Arbor Acres 2022 generic به‌اشتباه به‌عنوان پروفایل اختصاصی Ross 308/AP یا Arbor Acres Plus معرفی نمی‌شوند.
2. Indian River و Arian به‌صورت هویت‌های مستقل در UI اضافه شدند؛ انتخاب Arian دیگر به Ross 308 تبدیل نمی‌شود.
3. Cobb 700، Ross 708، Cobb 800 و Hubbard EDGE به فهرست توسعه اضافه شدند تا از ثبت نام‌های غیررسمی و alias ناخواسته جلوگیری شود.
4. API نیازمندی‌ها برای شناسه‌های فاقد اتصال عملیاتی و نیز تطبیق‌های نامطمئن Ross/Arbor Acres پاسخ 409 شفاف و fail-closed می‌دهد؛ هیچ fallback یا proxy خودکار مجاز نیست.
5. رابط کاربری پیام ساختاریافته خطای API را به متن قابل‌فهم تبدیل می‌کند.

## مراحل بعدی اجباری
1. ایجاد source document/version و hash مستقل برای Indian River 2022 و Arian 1399؛ ثبت تمام locatorها و مجوز استفاده.
2. تبدیل کنترل‌شده داده‌های Indian River و Arian به requirement_profiles و requirement_values یا ایجاد adapterهای source-aware هم‌ارز؛ حفظ واحد، basis، سیستم انرژی، digestibility، semantics و وضعیت unresolved هر ردیف.
3. طراحی انتخاب‌گر وابسته: target market weight، market class، sex basis، age/phase و سیستم AA فقط در صورت پشتیبانی منبع ظاهر شوند.
4. Golden tests برای مرزهای وزن/سن، فازهای باز، overlap، روزهای مسدود، عدم تبدیل SID به digestible و عدم تبدیل ME/AME/AMEn.
5. اتصال به LP فقط پس از approval هر قید و تعیین policy صریح برای TARGET_REFERENCE، SPECIFICATION_REFERENCE، GUIDANCE و ADDED_AMOUNT.
6. اجرای تست round-trip منبع، تست API، frontend tests، CI و staging smoke test.
7. ثبت پوشش عملیاتی جدا از پوشش کاتالوگ. هیچ تست نرم‌افزاری به‌تنهایی مجوز تولید نیست.

## منابع
- Aviagen, Ross Broiler Nutrition Specifications 2022: https://en.aviagen.com/assets/Tech_Center/Ross_Broiler/Ross-BroilerNutritionSpecifications2022-EN.pdf
- Aviagen, Arbor Acres Broiler Nutrition Specifications 2022: https://aa-intl.aviagen.com/assets/Tech_Center/AA_Broiler/AA-BroilerNutritionSpecifications2022-EN.pdf
- Aviagen, Indian River Broiler Nutrition Specifications 2022: https://ross-intl.aviagen.com/assets/Tech_Center/LIR_Broiler/IR-BroilerNutritionSpecifications2022-EN.pdf
- Aviagen, Indian River Broiler Pocket Guide 2025: https://lir.aviagen.com/assets/Tech_Center/LIR_Broiler/Aviagen-IR-Broiler-PocketGuide-EN.pdf
- Yousefi et al. 2024, Veterinary Research Forum, commercial broiler strains reported in Iran: https://pmc.ncbi.nlm.nih.gov/articles/PMC11251535/
- Iranian Journal of Veterinary Research 2014, commercial Ross 308/Cobb 500/Arian comparison: https://applications.emro.who.int/imemrf/Iran_J_Vet_Res/Iran_J_Vet_Res_2014_15_2_116_121.pdf
- Varmaghany et al., five-strain comparison including Cobb, Hubbard, Ross 308, Arbor Acres and Arian: https://doi.org/10.4025/actascianimsci.v43i1.50295
- USDA APHIS Poultry Industry Manual, breeding company/product portfolio context: https://www.aphis.usda.gov/animal_health/emergency_management/downloads/documents_manuals/poultry_ind_manual.pdf

## Release boundary
The expanded selector is a catalogue/navigation improvement, not a production release. Indian River, Arian native, Cobb 700 and blocked strains remain non-runnable through the operational requirement API until the required source and approval integration is complete. Production = NO-GO; candidate-only.
