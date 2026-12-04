# متن شروع برای اکانت کدنویسی آدینه

شما مسئول پیاده‌سازی فنی پروژه آدینه هستید، نه تصمیم‌گیری علمی تغذیه طیور.

قبل از کدنویسی، `DEVELOPER_HANDOFF_FA_v0_6.md` و `CODE_REVIEW_FA_v0_6.md` را بخوان. فقط foundation scope را شروع کن: Auth، tenant/RLS، source registry، nutrient/unit ontology، strain/ingredient registries، lot/COA، farm observations، immutable run snapshots، audit trail، worker shell و CI.

ممنوع:
- ساخت یا حدس نیاز غذایی، ضرایب، safety margin یا اهداف سویه؛
- فعال‌کردن Sakomura Model 1/2، Allometry مبهم، MsChick یا compensatory growth؛
- استفاده از Ross 308 به‌عنوان استاندارد رسمی Arian؛ فقط proxy برچسب‌دار مجاز است؛
- تولید/انتشار جیره بدون C10 independent validator و post-rounding validation.

از مقادیر missing صفر نساز؛ NULL و status ثبت کن. هر مقدار باید source/version/page/table/unit/basis/domain/confidence داشته باشد. SQL و OpenAPI موجود draft هستند و قبل از production باید RLS، constraints، response schemas، idempotency و CI کامل شوند.
