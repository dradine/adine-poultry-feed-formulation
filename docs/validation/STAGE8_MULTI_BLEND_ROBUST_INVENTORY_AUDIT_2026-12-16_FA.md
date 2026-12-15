# مرحله ۸ — ممیزی چندجیره‌ای، چندمخلوطی، Robust Formulation و مدیریت موجودی

تاریخ شروع: ۲۰۲۶-۱۲-۱۶  
وضعیت: **IN PROGRESS — زیرمرحله 8.1 پیاده‌سازی شده؛ تأیید CI کد جدید در انتظار است.**

## ۸.۰ ممیزی وضعیت موجود

### قابلیت‌های موجود و قابل استفاده به‌عنوان پایه
- بانک محموله‌ها، آنالیزهای تأییدشده و قیمت‌های زمان‌دار.
- `formula_candidates` و `formula_lines` برای Candidate و خطوط یک فرمول.
- `feed_mill_constraints` برای قیود کارخانه خوراک.
- `flocks` و `flock_observations` برای اطلاعات گله.
- `engine_runs` برای snapshot و provenance اجرای موتور.
- جداسازی tenant و RLS برای داده‌های موجود.
- outbox آفلاین برای ingredient_lot، ingredient_lot_price، ingredient_analysis و ration_draft.

### شکاف‌های قطعی در کد فعال
1. در `backend/src/adineh/main.py` مسیرهای API برای multi-ration، multi-blend، robust formulation، stock projection یا mixing sheets وجود ندارد.
2. در `backend/src/adineh/schemas.py` مدل‌های request/response مستقل برای این چهار قابلیت وجود ندارد.
3. رابط فعلی فقط صفحه‌های dashboard، formulation، ingredients، profiles، reports و settings دارد؛ صفحه/جریان مستقل موجودی و برنامه چندجیره‌ای ندارد.
4. `LocalIngredientLot` مقدار موجودی، واحد موجودی، انبار/سایت، تاریخ انقضا، مقدار رزروشده و ledger movement ندارد.
5. در پایگاه داده متصل، جدول مستقل inventory ledger، stock reservation، stock transfer یا feed batch وجود ندارد.
6. `ingredient_lots` هویت و وضعیت lot را نگه می‌دارد، اما موجودی قابل مصرف یا تاریخ انقضا ندارد.
7. `feed_mill_constraints` موجود است، اما API و جریان UI برای اعمال و نسخه‌بندی آن در چند مخلوط هنوز ارائه نشده است.
8. Outbox فعلی entity typeهای موجودی/رزرو/مصرف/انتقال را نمی‌شناسد؛ افزودن جدول به‌تنهایی برای آفلاین کافی نیست.

## ۸.۱ طراحی هدف — قبل از migration

### مدل موجودی
- ledger تغییرناپذیر برای receipt، adjustment، reservation، release، consumption، return و transfer.
- هر حرکت باید tenant، lot، site/warehouse، quantity، unit، operation_id idempotent، actor، timestamp و source reference داشته باشد.
- موجودی جاری از ledger محاسبه یا با projection قابل بازسازی باشد؛ نوشتن مستقیم مقدار موجودی ممنوع.
- جلوگیری از موجودی منفی، رزرو بیش از موجودی آزاد، lot حذف‌شده/ردشده/منقضی و واحد ناسازگار.
- optimistic concurrency با record_version و کنترل conflict در sync.
- RLS و جداسازی tenant/site برای همه ردیف‌ها و RPCها.

### چندجیره‌ای و چندمخلوطی
- تعریف صریح scenario ID و رابطه آن با گله، جنس، سن، مرحله، وزن هدف و نسخه نیازمندی.
- هر جیره و هر مخلوط باید snapshot مستقل مواد، lot، قیمت، آنالیز، قیود و منبع نیازمندی داشته باشد.
- قیود مشترک موجودی و ظرفیت کارخانه باید بین همه جیره‌ها جمعی اعمال شوند؛ solver نباید یک lot را بیش از مقدار آزاد در چند سناریو تخصیص دهد.
- تراز جرم هر جیره و هر batch مستقل و سپس تراز کل برنامه بررسی شود.
- Candidateهای هر سناریو جدا ذخیره شوند و هیچ جیره‌ای بدون اعتبارسنج مستقل وارد mixing sheet نشود.

### Robust Formulation
- عدم‌قطعیت فقط از داده‌های دارای provenance و کیفیت مشخص وارد شود؛ عدم‌قطعیت آزمایشگاه، پراکندگی lot و تغییر قیمت باید از هم جدا باشند.
- تعریف صریح سناریو/بازه و معیار robust (مثلاً worst-case یا محدودیت سناریویی) پیش از انتخاب الگوریتم.
- میانگین‌گیری ساده یا ساخت انحراف معیار از داده ناکافی ممنوع.
- خروجی باید nominal، robust، worst-case، هزینه، قیود فعال، منابع عدم‌قطعیت و محدودیت feasibility را تفکیک کند.
- Robust result نباید به‌عنوان تضمین عملکرد زیستی یا رشد گله معرفی شود.

## ۸.۲ توالی اجرا و معیارهای پذیرش

| زیرمرحله | دامنه | معیار PASS |
|---|---|---|
| 8.1 | مدل داده موجودی و ledger | migration، RLS، idempotency، جلوگیری از منفی و آزمون concurrency |
| 8.2 | sync آفلاین موجودی | outbox، conflict، replay، tombstone و آزمون دو دستگاه |
| 8.3 | multi-ration / multi-blend schemas و API | جداسازی سناریو، قیود مشترک و تراز جرمی مستقل |
| 8.4 | robust engine | سناریوهای uncertainty مستند، پایداری solver و validator مستقل |
| 8.5 | allocation و stock projection | رزرو، آزادسازی، مصرف، FEFO و عدم تخصیص بیش از موجودی |
| 8.6 | mixing sheets و feed-mill constraints | batch size، گردکردن، ترتیب اختلاط و reconciliation با وزن واقعی |
| 8.7 | UI فارسی، آفلاین و تجربه کاربری | مرورگر موبایل/دسکتاپ، RTL، تقویم شمسی و بازیابی پس از reconnect |
| 8.8 | E2E و آزمون فشار | tenant isolation، هم‌زمانی، idempotency، چند فارم و سناریوهای واقعی |

## ۸.۳ گیت‌های ایمنی

- هیچ داده موجودی یا قیمت از tenant دیگر قابل خواندن/مصرف نیست.
- رزرو و مصرف باید atomic و idempotent باشد.
- هر خروجی multi-blend باید از اعتبارسنج مستقل عبور کند.
- هر سناریوی Robust باید uncertainty provenance و assumptions قابل بازبینی داشته باشد.
- mixing sheet فقط از Candidate معتبر و نسخه‌های lot/assay/price ثابت تولید می‌شود.
- Stage 8 تا اجرای آزمون‌های واقعی و مرور مستقل، مجوز تولید یا feed-mill operation ایجاد نمی‌کند.

## نتیجه ممیزی اولیه

Stage 8 در کد فعال هنوز پیاده‌سازی نشده است؛ فقط اجزای پایه lot، price، formula candidate، feed-mill constraints و tenant sync وجود دارند. نخستین کار اجرایی، طراحی و آزمون مدل ledger موجودی و گسترش sync/RLS است؛ سپس multi-ration و multi-blend روی همان مدل ساخته می‌شوند. **هیچ‌یک از زیرمرحله‌های Stage 8 هنوز PASS نیستند.**
