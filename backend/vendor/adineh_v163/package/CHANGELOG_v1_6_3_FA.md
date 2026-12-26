# تغییرات v1.6.3

- بازیابی مدل مکانیکی جبران رشد از مشخصات v0.2 و تبدیل آن به کد اجرایی بدون ضرایب پیش‌فرض.
- افزودن کالیبراسیون cmax/tau با داده BP/BPD و جداسازی گله‌ای train/holdout.
- افزودن مدل تجربی محدود به مطالعه Solka 2026 و داده 45 سلول گروه-هفته؛ اعتبارسنجی leave-one-treatment-arm-out.
- افزودن رجیستری شواهد Pre-Starter 2017 (Cobb 500) با برچسب research-only.
- اتصال فازهای Pre-Starter/Starter به LP و Independent Validator از طریق پروفایل منبع‌دار و سیاست قیود صریح.
- جلوگیری از تبدیل خودکار specification/target/guidance/added amount به قید hard LP.
- سخت‌گیری بیشتر در اعتبارسنجی پروفایل Pre-Starter و تداخل با Starter extension.

- اتصال C03 Gompertz body-protein potential به C05 مکانیکی، با no-proxy برای سویه‌های فاقد پارامتر.
- افزودن empirical ADG recovery model با nested leave-one-treatment-arm-out validation از داده Solka 2026.
- اتصال Starter و Pre-Starter سفارشی به LP و Independent Validator؛ پشتیبانی از Added Amount از مسیر premix.
- افزودن Starter extension تا روز 14 با override و provenance.
- افزودن قالب داده طولی فارم و پروفایل خالی Pre-Starter.
