# Indian River integration — Adineh v1.6.1

## Scope actually integrated
- Added `INDIAN_RIVER` to the versioned strain/product registry as a non-proxy, source-version-locked profile.
- Added source tables under `data/indian_river/` (629 nutrient rows plus profile, phase, ratio, energy, source and QA metadata).
- Added `adineh.indian_river` adapter for explicit target-weight profile resolution, age-to-phase resolution, 37-nutrient completeness guard, day-52 ratio gap guard, additional-finisher review gate, and explicit source metadata.
- Added regression tests to the core test suite.

## Deliberate restrictions
This is a registry + data + profile/phase adapter integration. It is **not** a complete Indian River operational nutrient/ingredient matrix connection to the LP formulation and ration-analysis engines. The supplied patch does not contain a complete validated Indian River ingredient matrix, and its numeric targets include unresolved source conflicts and non-hard guidance fields. Do not silently convert `Nutrient_Data_Long.csv` rows into hard LP constraints.

- Table 2 Finisher 2 energy conflict remains blocked; preserve printed source values.
- Standard ideal-AA ratio schedule day 52 remains blocked.
- CP is guidance, not a hard minimum.
- Added micronutrient amounts and minimum-total choline semantics remain distinct.
- Classical available phosphorus must not be mixed with digestible/retainable P.
- Growth engine stays disabled for Indian River; performance data remain reference-only.
- No production approval is granted.

## Verification boundary
Adapter tests validate profile/phase/data guards only. They do not prove biological performance, local ingredient adequacy, solver integration for Indian River, API/UI/Supabase integration, or farm/feed-mill validity.


## افزوده v1.6.3 — اتصال کنترل‌شده به Solver/Validator
- ماژول `phase_formulation.py` اکنون ردیف‌های Indian River را فقط پس از تعیین سیاست صریح برای هر nutrient به قید LP تبدیل می‌کند.
- `TARGET_REFERENCE` و `SPECIFICATION_REFERENCE` بدون approval_id/approved_by/reason به hard constraint تبدیل نمی‌شوند.
- `GUIDANCE_NOT_REQUIREMENT` قابل تبدیل به قید نیست.
- `ADDED_AMOUNT` فقط با مسیر `PREMIX_DOSING` و سیاست دقیق/حداقل/بازه‌ای مجاز است؛ nutrient باید در ماتریس premix با واحد و system_id یکسان وجود داشته باشد.
- خروجی Solver پس از حل با `validator.py` مستقل بازمحاسبه می‌شود.
- آزمون یکپارچه Starter با تمام ردیف‌های منبع و یک ماتریس کاملاً مصنوعی انجام شده؛ این آزمون اتصال نرم‌افزار را اثبات می‌کند، نه کفایت زیستی یا آنالیز مواد اولیه واقعی.
- برای Indian River هنوز growth potential profile معتبر و مختص این سویه در بسته وجود ندارد؛ اتصال C03/C05 از Sakomura برای Indian River مسدود است و هیچ proxy fallback انجام نمی‌شود.


## نکته مهم درباره Pre-Starter در Indian River (Pocket Guide 2025)
راهنمای رسمی Indian River برنامه تغذیه را با Starter از روز 0 تا 10 معرفی می‌کند و اجازه می‌دهد در صورت نرسیدن به وزن هدف، Starter تا 14 روز ادامه یابد؛ سپس Grower و Finisher می‌آیند. در این برنامه فاز استاندارد جداگانه‌ای به نام Pre-Starter/Super-Starter وجود ندارد. بنابراین آدینه آن را به‌صورت فاز اختیاری قابل تعریف پشتیبانی می‌کند، اما هیچ هدف عددی Cobb یا سویه دیگر را به Indian River تعمیم نمی‌دهد. مسیر `solve_custom_young_phase` برای پروفایل Pre-Starter مستقل، منبع‌دار و دارای سن/سویه/جنس/سیستم انرژی و اسیدآمینه صریح است.
