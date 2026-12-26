# گزارش آزمون ساخت خودکار جیره آدینه — 2026-12-26

## نسخه آزمون‌شده
- Repository: `dradine/adine-poultry-feed-formulation`
- Branch: `integration/v1.6.3-engine`
- Code commit: `bb00b46fd738ad7afdfe4b581d06b3a7a8ae0af2`
- Engine ID: `ration_auto_v163`
- Semantic version: `1.6.3+auto.1`

## نتایج CI
- Vendor and validate Adineh v1.6.3 — run `51870981718`: SUCCESS
  - v1.6.3 core engine: 1149 passed
  - Iran ingredient bank: 489 passed
  - isolated integration checks: 5 passed
- Adineh CI (pull request) — run `51870985794`: SUCCESS
  - Backend tests: 1149 passed
  - Frontend, PWA and offline browser tests: SUCCESS
  - API image build and smoke checks: SUCCESS
- Stage 8 inventory database verification — run `51870985820`: SUCCESS
  - Clean database migrations and seeds: SUCCESS
  - pgTAP tests: SUCCESS
  - independent-session race tests: SUCCESS
  - backup/restore round-trip: SUCCESS

## پوشش آزمون خودکارسازی
- Request schema و ورودی‌های اختیاری بازار/قیمت
- API fail-closed در نبود پروفایل و محموله تأییدشده
- مسیر موفق ساخت candidate با ورودی‌های mock و ذخیره immutable
- الزام اتصال دقیق variant و lot در مسیر بدون قیمت
- LP objective غیر‌اقتصادی صریح بدون قیمت صفر/ساختگی
- هدف قیمت به‌صورت کمینه‌سازی فاصله مطلق، نه سقف سخت
- اعتبارسنجی مستقل و رابط ساخت خودکار

## محدودیت علمی و عملیاتی
این گزارش فقط وضعیت آزمون نرم‌افزار را تأیید می‌کند. هیچ پروفایل نیازمندی، منبع علمی، variant، آنالیز آزمایشگاهی، سیاست مصرف یا محموله‌ای را تأیید نمی‌کند و مجوز تولید صادر نمی‌کند. داده زنده در تاریخ آزمون هنوز شامل 27 پروفایل نیازمندی approved اما partial، دو محموله unverified، صفر آنالیز، صفر variant فعال/approved و صفر سیاست مصرف approved بوده است. در این وضعیت API ساخت خودکار باید BLOCKED برگرداند و هیچ فرمولی تولید نکند.
