# ممیزی آمادگی حل‌گر و داده‌های عملیاتی — 2026-12-18

## خلاصه اجرایی
این نسخه از نظر build و startup قابل استقرار است، اما برای تولید جیره عملیاتی آماده نیست. مانع اصلی صرفاً شبکه یا رابط کاربری نیست؛ رجیستری منبع و داده‌های واقعی مواد اولیه در پایگاه عملیاتی هنوز از گیت‌های علمی/عملیاتی عبور نکرده‌اند.

## شواهد استقرار و زیرساخت
- Commit بررسی‌شده: `dc26b1132cb6a04cc2e962d7771f6081ad3c5745` روی `integration/v1.6.3-engine`.
- GitHub Actions run `50307786109`: Archive/scientific asset integrity، Frontend/PWA و Backend/API image + hardened container smoke test همگی موفق.
- Railway Frontend deployment `b74ffe9d-832d-44da-8017-a0a29db0a71a`: SUCCESS.
- Railway API deployment `55a89d79-e846-4923-a33d-686552ba61a0`: SUCCESS.
- API startup و `GET /ready` با پاسخ 200 و Supabase dependency check موفق ثبت شد.
- API روی Sleep باقی می‌ماند؛ cold-start قبل از آماده‌شدن replica با connection-refused مواجه شد، سپس healthcheck موفق شد. Retryهای کلاینت برای 502/503/504 حفظ شوند.
- هنوز هیچ درخواست کاربرمحور `POST /v1/requirements/resolve` روی deployment جدید ثبت نشده؛ end-to-end با نشست واقعی کاربر هنوز اثبات نشده است.

## شواهد پایگاه داده عملیاتی (read-only audit)
- `source_versions`: 60 رکورد، همگی `draft`.
- `strain_profile_versions`: 10 رکورد، همگی `draft`.
- `requirement_profiles`: 19 رکورد، همگی `draft`.
- `requirement_values`: 2,075 ردیف ثبت شده‌اند، اما وجود مقدار عددی به‌تنهایی به معنی تأیید منبع/نسخه یا مجوز عملیاتی نیست.
- `ingredient_lots`: فقط 1 محموله؛ وضعیت `unverified` و COA `not_submitted`.
- `ingredient_analyses`: صفر رکورد.
- `ingredient_lot_prices`: یک قیمت ثبت شده؛ وجود قیمت بدون محموله تأییدشده و آنالیز هم‌مبنا کافی نیست.
- `source_documents`: 53 سند ثبت شده‌اند؛ ثبت سند به معنی approval نیست.

## موانع قطعی در کد
- Resolver برای سویه‌های متعدد از جمله Indian River، Arian، Cobb 700/800، Ross 308/AP و Arbor Acres Plus اتصال عملیاتی را صریحاً pending اعلام می‌کند؛ کاتالوگ/جداول محلی به‌تنهایی به پروفایل approved تبدیل نمی‌شوند.
- مسیر تحلیل فرمول ثابت نیز قبل از محاسبه، نیازمندی‌ها و ورودی‌های محموله تأییدشده را resolve می‌کند؛ بنابراین با صفر آنالیز تأییدشده و پروفایل‌های draft، تحلیل عملیاتی نیز عملاً مسدود می‌شود.
- API برای candidate عملیاتی، requirement rows تأییدشده، پوشش کامل مواد مغذی، provenance معتبر، lot/COA/assay و قیمت معتبر می‌خواهد. این گیت‌ها نباید با داده ساختگی یا تغییر status انبوه دور زده شوند.
- برای Indian River پیام UI به‌درستی می‌گوید که adapter مستقل به resolver و approval registry متصل نشده است؛ نباید به‌صورت خودکار به Ross نگاشت شود.

## اقدامات انجام‌شده
- اصلاحات retry، timeout، URL normalization، خطای اتصال قابل تشخیص و cache best-effort در Frontend/API روی commit بالا deploy شدند.
- CI کامل موفق و هر دو سرویس روی همان commit مستقر شدند.
- Sleep و محدودیت هزینه‌ای Railway تغییر داده نشد.

## کارهای لازم پیش از اعلام آمادگی عملیاتی
1. اجرای درخواست واقعی `/v1/requirements/resolve` با نشست معتبر و ثبت پاسخ دقیق برای چند سناریوی سویه/جنس/سن/وزن.
2. تهیه ماتریس علمی برای سویه‌های اولویت‌دار؛ بررسی هر source document/hash/version، دامنه سنی/جنسی/وزنی، فاز، واحد، مبنا، SID/total AA، ME/AMEn و پوشش ریزمغذی‌ها؛ سپس approval مستقل و قابل ردیابی.
3. تکمیل adapter مستقل Indian River و Arian و سایر سویه‌ها؛ عدم استفاده از proxy مگر با اعلام و مجوز صریح و علمی.
4. ثبت COA واقعی، آنالیز آزمایشگاهی با واحد/مبنا/سیستم digestibility/energy و تاریخ/آزمایشگاه، بازبینی مستقل و قیمت جاری برای محموله‌های واقعی.
5. ساخت تست‌های end-to-end برای Analyze Exact Formula، least-cost LP، multi-blend، robust، premix و مستقل بودن validator از solver؛ پوشش feasibility/infeasibility، mass balance، nutrient totals، ratio constraints، inclusion bounds، currency و rounding.
6. اجرای مقایسه با جداول استاندارد breeder در سناریوهای نر/ماده/مختلط و سنین/فازها؛ ثبت خطاها و tolerances فقط در حد rounding بی‌اهمیت تغذیه‌ای.
7. فقط پس از عبور از gates و تأیید دامپزشک/متخصص تغذیه، production eligibility فعال شود.

## وضعیت نهایی این ممیزی
- Infrastructure/build/startup: PASS.
- API ready check: PASS.
- Runtime user-authenticated requirement-resolution: NOT YET VERIFIED.
- Scientific source approvals: BLOCKED (all 60 source versions draft).
- Operational strain profile approvals: BLOCKED (all 10 strain profile versions and 19 requirement profiles draft).
- Real ingredient input readiness: BLOCKED (1 unverified lot, 0 analyses).
- Production ration solver readiness: BLOCKED. No claim of production readiness is made.
