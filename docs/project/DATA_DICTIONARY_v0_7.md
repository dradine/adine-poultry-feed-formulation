# قرارداد داده و واحدها v0.7

## Nutrient observation
هر مقدار ماده مغذی باید این فیلدها را داشته باشد:
- nutrient_id ثابت
- value عددی یا NULL
- unit صریح
- basis: as_fed یا dry_matter یا per_bird_day
- digestibility_system: total / AID / SID / available / digestible / N/A
- energy_system: ME / AME / AMEn / NE / N/A
- method، lab، lot، sample date، uncertainty
- source_version_id و source_locator
- strain/sex/age/BW scope در صورت نیاز

## Missing data
NULL یعنی unknown. صفر فقط وقتی مقدار واقعی اندازه‌گیری‌شده یا مقدار صریح معتبر باشد. Missing-to-zero ممنوع.

## Energy
ME، AME، AMEn و NE شناسه‌های مجزا هستند. هیچ تبدیل ضمنی مجاز نیست. Cobb500 2022 AMEn است؛ Hubbard guide بر پایه ME است.

## Amino acids
Total، AID، SID و digestible generic قابل جایگزینی نیستند. ضریب NASEM 0.89 فقط در شرایط مشخص ذرت/کنجاله سویا و feed-grade Met/Lys/Thr کاربرد دارد.

## Inclusion
درصدهای جیره در موتور LP به‌صورت fraction از 0 تا 1 ذخیره می‌شوند. مجموع باید دقیقاً 1 باشد. گرد کردن فقط بعد از حل و با اعتبارسنجی مجدد.

## Source version
هیچ داده‌ای بدون نسخه منبع و locator قابل استفاده در موتور علمی نیست. snapshot ورودی هر اجرا immutable و hash می‌شود.
