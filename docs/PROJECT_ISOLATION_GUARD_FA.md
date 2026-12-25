# قفل محدوده پروژه و جلوگیری از تغییر ناخواسته پروژه‌های مستقل

آخرین بازبینی: ۲۰۲۶-۱۲-۲۵

## قانون مطلق محدوده

این مخزن فقط برای محصول **«جیره آدینه» / Adineh Broiler Ration Formulation** است. هرگونه بررسی، تغییر کد، داده، migration، تنظیمات، deployment یا دامنه باید فقط در منابع دقیق زیر انجام شود:

| سامانه | شناسه مجاز | کاربرد |
|---|---|---|
| GitHub repository | `dradine/adine-poultry-feed-formulation` | تنها مخزن کد مجاز |
| GitHub deployment branch | `integration/v1.6.3-engine` | تنها شاخه متصل به نسخه زنده |
| Supabase project ref | `rizjpwmyvxvtbyzcnnvr` | پایگاه داده اختصاصی جیره |
| Railway project ID | `afae9922-0f41-439d-80d8-25cc52f574c0` | پروژه استقرار اختصاصی جیره |
| Railway environment ID | `ac4f520f-fb45-473b-be44-5b98a471d06c` | محیط production جیره |
| Railway Frontend service ID | `3cd84d7d-208e-4e03-864a-e533e1aa37a8` | رابط کاربری جیره |
| Railway API service ID | `32221026-d016-4f18-9e65-cd24358d6b34` | API جیره |
| Frontend service URL | `https://adineh-frontend-production.up.railway.app` | میزبان رابط جیره |
| API service URL | `https://adineh-api-production.up.railway.app` | میزبان API جیره |
| Verified Frontend URL | `https://adineh-frontend-production.up.railway.app` | میزبان مستقیم و تأییدشده رابط جیره |\n| Unverified/forbidden custom domain | `app.adinepoultryhealth.ir` | فعلاً به سایت مستقل مرکز سلامت طیور و Supabase با ref متفاوت `vzcczkavlopznljnnehp` پاسخ می‌دهد؛ تا تأیید صریح کاربر، استفاده/تغییر DNS/اتصال آن به جیره ممنوع است |

## ممنوعیت‌های صریح

1. هیچ repository، branch، project، database، service، environment، bucket، domain، DNS، secret، workflow یا حساب متعلق به برنامه‌های مستقل دیگر کاربر را باز نکنید، تغییر ندهید، deploy نکنید و برای آزمایش از آن استفاده نکنید.
2. نام‌های مشابه، نام صاحب حساب، ایمیل، نام سازمان یا سابقه گفت‌وگو دلیل کافی برای انتخاب یک منبع نیستند؛ فقط شناسه‌های دقیق جدول بالا معتبرند.
3. هیچ‌گاه شناسه پروژه جیره را از روی حدس جایگزین نکنید. اگر شناسه زنده با این سند تعارض داشت، پیش از هر write متوقف شوید و فقط با بررسی read-only هویت را تطبیق دهید.
4. در Supabase، ابتدا نام و ref پروژه را با `list_projects/get_project` تطبیق دهید. فقط `rizjpwmyvxvtbyzcnnvr` مجاز است. پروژه‌های دیگر حتی اگر در همان حساب یا سازمان باشند خارج از محدوده‌اند.
5. در Railway، قبل از هر عملیات write، project/environment/service IDs را دوباره بررسی کنید. فقط دو service ID جدول بالا مجازند. هر سرویس دیگر خارج از محدوده است.
6. در GitHub، قبل از هر write، repository و branch را کنترل کنید. هر تغییر اجرایی باید در همین repository و در نهایت در شاخه فعال انتشار ادغام و روی سرویس جیره راستی‌آزمایی شود.
7. این سند مجوز دسترسی یا قفل فنی در حساب‌های بیرونی ایجاد نمی‌کند؛ یک guardrail اجرایی اجباری برای تمام چت‌ها و عامل‌هاست. هیچ عامل مجاز نیست برای «قفل کردن» پروژه‌های دیگر، تنظیمات یا منابع آن پروژه‌ها را تغییر دهد.

## پیش‌پرواز اجباری در هر چت

قبل از هر کار، به ترتیب:

1. این سند و `AGENTS.md` را بخوانید.
2. شاخه زنده GitHub و HEAD آن را بخوانید و مطمئن شوید branch همان `integration/v1.6.3-engine` است.
3. دو سرویس Railway را با IDهای مجاز بالا بررسی و commit مستقرشده را تطبیق دهید.
4. Supabase project ref را با `rizjpwmyvxvtbyzcnnvr` تطبیق دهید.
5. اگر حتی یک شناسه خارج از این فهرست ظاهر شد، هیچ عملیات تغییردهنده‌ای روی آن انجام ندهید.

## اصل تصمیم

**پروژه‌های دیگر کاربر مستقل و خارج از محدوده‌اند. تنها پروژه مجاز برای این کار، «جیره آدینه» با شناسه‌های دقیق همین سند است.** این محدودیت در همه چت‌های جدید، حتی وقتی حافظه یا تاریخچه در دسترس نیست، لازم‌الاجراست.
