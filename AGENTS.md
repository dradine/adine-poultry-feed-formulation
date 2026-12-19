# دستورالعمل اجباری عامل‌ها و چت‌های بعدی — پروژه آدینه

پیش از هرگونه بررسی، تغییر کد، اصلاح داده یا انتشار، این اسناد را به ترتیب بخوانید:

1. `docs/CHAT_CONTINUITY_AND_LIVE_RELEASE_RULES_FA.md` — پروتکل اجرایی اجباری تداوم کار و انتشار.
2. `docs/FORMULATION_CENTER_REBUILD_PLAN_FA.md` — معماری مصوب محصول و نقشه مراحل A تا I.
3. قراردادهای canonical موتور در `backend/vendor/adineh_v163/package/core_engine/docs/` شامل USER_WORKFLOW، API_CONTRACT، MULTI_SCENARIO_FORMULATION_SPEC، MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE و AVAILABILITY_AND_SUBSTITUTION.
4. README و آخرین handoff/audit/TASK_TRACKER و وضعیت زنده GitHub Actions و Railway.

## قواعد غیرقابل مذاکره

- محصول فعلاً فقط برای جوجه گوشتی است.
- رابط اصلی فقط دو مسیر مستقل دارد: «تحلیل جیره موجود» و «ساخت جیره جدید».
- تحلیل جیره موجود، درصدهای کاربر را دقیقاً حفظ می‌کند؛ normalization، تغییر خودکار یا بهینه‌سازی در این مسیر ممنوع است.
- ساخت جیره جدید از حل‌گر و اعتبارسنج مستقل و داده‌های معتبر استفاده می‌کند.
- پیچیدگی علمی و عملیاتی پشت صحنه می‌ماند؛ هیچ gate علمی/امنیتی/عملیاتی برای نمایش خروجی ظاهری دور زده نمی‌شود.
- پیش‌نمایش پژوهشی از Candidate عملیاتی جداست؛ `production_eligible=false` تا بسته شدن gateهای مستقل حفظ شود.
- معماری جدید یا مسیر کاربری جدید از خود اختراع نکنید. توسعه را دقیقاً مطابق نقشه راه و قراردادهای canonical ادامه دهید.
- شاخه فعال استقرار و deploymentهای Railway را در هر جلسه از وضعیت زنده بررسی کنید؛ نام شاخه یا deployment تاریخی را بدون راستی‌آزمایی مبنا نگیرید.
- هر اصلاح باید محدود، تست‌شده و در شاخه فعال استقرار ادغام شود. سپس deployment موفق Frontend/API و نتیجه آزمون برنامه از URL عمومی باید اثبات و در GitHub ثبت شود.
- PR باز، commit در feature branch، CI در حال اجرا یا deployment queued به معنی تکمیل نیست.
- هرگز ادعا نکنید تغییری در برنامه اصلی دیده می‌شود مگر آنکه commit مستقرشده و آزمون زنده تأیید شده باشد.
- تغییر Supabase زنده، secret، پرداخت/ارتقای پلن، approval منبع/پروفایل یا production eligibility نیازمند gate و مجوز صریح مربوطه است.
- در هر tranche، handoff فارسی با تاریخ، commit، PR، تست‌ها، CI run/job، merge، deployment، URL و نتیجه آزمون زنده را ثبت کنید.
- از کاربر برای تصمیم‌های فنی معمول سؤال نکنید؛ فقط موانع واقعی و نیازمند مجوز/اطلاعات اختصاصی را مطرح کنید. گزارش نهایی جامع را پس از تکمیل کار ارائه دهید.

## مقصد انتشار شناخته‌شده (باید هر جلسه مجدداً راستی‌آزمایی شود)

- Repository: `dradine/adine-poultry-feed-formulation`
- Deployment branch: `integration/v1.6.3-engine`
- Frontend: https://adine-frontend-production.up.railway.app
- API: https://adine-api-production.up.railway.app

در صورت تعارض، وضعیت زنده GitHub/Railway و commitهای جدیدتر ملاک‌اند؛ اسناد تاریخی را با تاریخ مشخص نگه دارید و بی‌صدا بازنویسی نکنید.
