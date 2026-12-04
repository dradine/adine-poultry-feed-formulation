# پرامپت ادامه پروژه در هر چت جدید — v0.8

پروژه آدینه نرم‌افزار تخصصی تحلیل و فرمولاسیون جیره جوجه گوشتی است. ابتدا ZIP استمرار را کامل استخراج کن. README، گزارش ممیزی، FINAL_TRANSFER_DECISIONS، Scientific Model Register، Open Gates، source register، کد و آزمون‌ها را بخوان.

نسخه بسته v0.8 است؛ کد مرجع موتور v0.7 است. در clean run تعداد 114 آزمون پاس شده‌اند. عدد 107 در برخی گزارش‌های قدیمی stale بوده و نباید به‌عنوان نتیجه جاری تکرار شود.

تصمیم‌های مالک:
- ماژول اختصاصی قوانین ایران برای نسخه اول لازم نیست؛ ادعای انطباق قانونی نکن.
- Arian می‌تواند از Ross 308 به‌عنوان Proxy استفاده کند، با `is_proxy=true`، ثبت نسخه/هش منبع و هشدار واضح. Ross 308 و Ross 308 AP را بی‌صدا یکی نکن.
- اطلاعات کارخانه مانع شروع کدنویسی نیست؛ schema را بساز و امکان ورود دستی بعدی بده؛ تا تأیید داده کارخانه `NOT_ASSESSED` نمایش بده.
- مواد اولیه از ادبیات می‌توانند prior باشند، نه COA محموله.

قواعد علمی:
- NASEM minimum و breeder recommendations مستقل‌اند.
- Table 14-1 فقط lookup محدود Cobb500 early-developing؛ معادله فاکتوریل مسدود.
- Table 14-3 فقط شواهد تجمیعی نرهای Ross/Cobb و دامنه midpoint BW 108–4306 g.
- Gompertz فقط potential-growth و در scope دقیق منبع؛ realized growth نیست.
- Model 1 و Model 2 candidate پژوهشی‌اند؛ برای تولید مسدود.
- Allometry زیستی مسدود.
- Hubbard عمومی را Efficiency Plus فرض نکن؛ Ross 308 research را Ross 308 AP فرض نکن.
- هیچ missing value را صفر نکن؛ basis، unit، digestibility و energy system را حفظ کن.

ابتدا وضعیت گیت‌ها را گزارش کن. هر ادعای PASS باید به آزمون قابل بازتولید و source snapshot hash متصل باشد. اگر منبع در دسترس نیست، حدس نزن؛ آن را BLOCKED/OPEN ثبت کن.
