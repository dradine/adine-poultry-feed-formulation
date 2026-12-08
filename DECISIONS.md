# تصمیم‌های ثبت‌شده

## D-001 — مخزن مستقل
- تاریخ: 2026-12-04
- تصمیم: توسعه در مخزن مستقل `dradine/adine-poultry-feed-formulation`.
- دلیل: جداسازی چرخه توسعه و دارایی‌های پروژه جیره‌نویسی از سامانه‌های سلامت و واکسیناسیون.

## D-002 — مخزن عمومی و امنیت
- تاریخ: 2026-12-04
- تصمیم: به‌دلیل محدودیت هزینه، مخزن فعلاً Public باقی می‌ماند.
- الزام: هیچ secret، داده فارم واقعی یا اطلاعات محرمانه در Git commit نشود؛ از environment/secrets برای کلیدها استفاده شود.

## D-003 — Offline-first
- تاریخ: 2026-12-04
- تصمیم: آفلاین قابلیت افزوده‌شده در آینده نیست؛ یکی از اصول معماری از روز اول است.
- جهت‌گیری فنی: PWA/Service Worker + IndexedDB + Outbox/Inbox + idempotency + conflict handling. جزئیات پس از بررسی ZIP تثبیت می‌شود.

## D-004 — فارسی و تقویم
- تاریخ: 2026-12-04
- تصمیم: زبان و نمایش اصلی فارسی و RTL، تقویم هجری شمسی و ساعت ۲۴ ساعته است.
- ذخیره‌سازی و تبادل تاریخ/زمان از استاندارد ISO 8601 و UTC/offset صریح استفاده می‌کند.
- timezone پیش‌فرض پیشنهادی Asia/Tehran است و باید در تنظیمات قابل تغییر باشد.

## D-005 — اتصال‌پذیری بین سامانه‌ها
- تاریخ: 2026-12-04
- تصمیم: API نسخه‌دار، شناسه‌های پایدار و قراردادهای داده از ابتدا در طراحی لحاظ شود تا اتصال آتی به سامانه واکسیناسیون و سامانه پرورشی ممکن باشد.
- اتصال واقعی به سامانه‌های دیگر پس از بررسی API و ساختار آن‌ها انجام خواهد شد.

## D-006 — Supabase مستقل
- تاریخ: 2026-12-04
- تصمیم: این پروژه Supabase مستقل خود را خواهد داشت و از دیتابیس برنامه‌های قبلی استفاده نخواهد کرد.
- ایجاد پروژه جدید منوط به تعیین حساب/سازمان و روشن شدن هزینه است.

## D-007 — خانواده محصولات و هسته مشترک
- تاریخ: 2026-12-04
- تصمیم: معماری به‌صورت خانواده محصولات طراحی شود؛ هسته مشترک جیره‌نویسی و زیرساخت، همراه با پروفایل‌ها/بسته‌های علمی مستقل برای مرغ گوشتی، پولت، تخم‌گذار، مرغ مادر و شترمرغ.
- تصمیم اجرایی اولیه: Modular Monolith با مرزهای ماژولی روشن؛ امکان استخراج محصول یا سرویس مستقل در آینده.
- داده‌ها و قیود تغذیه‌ای هر گونه/لاین/مرحله مستقل، دارای منبع و نسخه باشند؛ اشتراک کد به معنی اشتراک اعداد نیاز غذایی نیست.
- محصولات آینده می‌توانند UI، پیکربندی، نسخه انتشار و استقرار مستقل داشته باشند و از packageهای مشترک نسخه‌بندی‌شده استفاده کنند.
- اتصال میان برنامه‌ها فقط از API/event یا تبادل داده مستند و مجاز انجام شود؛ وابستگی مستقیم به جداول داخلی محصول دیگر ایجاد نشود.
- جزئیات: ARCHITECTURE_PRODUCT_FAMILY.md.

## D-008 — استقلال نرم‌افزارها و ارتباط اختیاری
- تاریخ: 2026-12-04
- تصمیم اصلاحی کاربر: نرم‌افزارهای هر گروه طیور در صورت نیاز جداگانه توسعه داده شوند؛ ادغام همه گونه‌ها و سیستم‌ها در یک برنامه واحد مطلوب نیست.
- هر محصول مخزن، چرخه انتشار، پیکربندی و در صورت نیاز Supabase مستقل خواهد داشت.
- ارتباط بین محصولات فقط در صورت نیاز، از طریق API نسخه‌دار یا فایل استاندارد، با مجوز و audit انجام می‌شود.
- هیچ محصولی برای کارکرد اصلی خود به محصول دیگر وابسته نیست.
- قرارداد داده و شناسه‌های مشترک باید کوچک، سبک و قابل نسخه‌بندی باشند تا محدودیت حجم فایل مانع ارتباط آینده نشود.
- این تصمیم، D-007 را اصلاح می‌کند: هسته مشترک فقط در صورت نیاز به شکل کتابخانه/قرارداد سبک قابل استفاده مجدد است؛ نه یک برنامه واحد اجباری.


## D-009 — منبع نیازمندی، اولویت و fallback (2026-12-04)
- اگر توصیه نسخه‌دار و تأییدشده شرکت اصلاح‌کننده برای strain/sex/age/target market weight/market class/energy/digestibility دقیق وجود داشته باشد، همان منبع اولویت دارد.
- فقط برای nutrient فاقد مقدار شرکت، NASEM می‌تواند per-nutrient fallback باشد و فقط اگر scope دقیق جدول شامل سویه، جنسیت، سن/وزن زنده و سایر قیود باشد.
- NASEM Table 14-1 عمومی نیست؛ فقط Cobb500 early-developing و دامنه/جنسیت مندرج در منبع.
- NASEM Table 14-3 عمومی نیست؛ فقط male pooled Ross/Cobb و بازه live BW مندرج در جدول.
- هیچ fallback به معنای تعمیم خودکار به سویه یا جنسیت دیگر نیست؛ در صورت عدم تطابق، requirement missing/blocked می‌ماند.
- UI باید برای هر nutrient منبع، نسخه، evidence class، locator، license status و وضعیت approval را نشان دهد.
- داده source، profile و license تا بازبینی مستند مسئول علمی/حقوقی approved نمی‌شوند؛ coverage partial به complete تبدیل نمی‌شود تا مکمل‌ها و سایر نیازها واقعاً پوشش داده شوند.


## D-010 — اولویت NASEM در هم‌پوشانی محدود (2026-12-04)
- NASEM 14-1 برای Cobb500 early-developing و در روزهای 1 تا 56، priority=10 دارد.
- NASEM 14-3 فقط برای نرهای pooled Ross/Cobb و بازه live BW مندرج در منبع، priority=20 دارد.
- اگر هر دو برای یک nutrient منطبق شوند، فقط در صورت انطباق کامل scope و به‌صورت per-nutrient، اولویت عددی کمتر انتخاب می‌شود؛ بنابراین 14-1 در overlap معتبر بر 14-3 مقدم است.
- اگر چند row یا profile در بهترین priority برابر باشند، نتیجه BLOCKED_AMBIGUOUS_SOURCE است؛ انتخاب تصادفی یا بر اساس ترتیب حروفی ممنوع است.
- این priority به معنی universal شدن هیچ‌یک از دو جدول نیست.

## D-011 — مکمل‌های افزودنی مستقل از نیاز کل جیره (2026-12-04)
- `added_supplement_specs` مقادیر توصیه‌شده افزودنی شرکت به ازای هر کیلو خوراک را نگهداری می‌کند و با requirement_values یا ترکیب premix یکسان نیست.
- تا زمانی که ترکیب واقعی محصول premix، غلظت nutrientها، واحد/basis، نرخ مصرف، COA و نگاشت دقیق موجود نباشد، این مقادیر مستقیماً به قید inclusion در LP تبدیل نمی‌شوند.
- رابط آن‌ها را در بخش جداگانه و با منبع/نسخه/وضعیت نشان می‌دهد؛ ادغام ریاضی بدون composition محصول ممنوع است.

## D-012 — حداقل‌سازی privilegeهای Supabase (2026-12-04)
- RLS به‌تنهایی کافی نیست؛ TRUNCATE و MAINTAIN می‌توانند خارج از row policy عمل کنند.
- anon و authenticated نباید privilegeهای table-wide مثل TRUNCATE/MAINTAIN/REFERENCES/TRIGGER داشته باشند.
- مجوزهای client فقط به SELECT/INSERT/UPDATE موردنیاز و مطابق RLS محدود می‌شوند؛ service_role فقط در backend secret store باقی می‌ماند.
- default privileges مربوط به owner واقعی پروژه postgres باید برای جداول آینده نیز least-privilege باشد و با probe زنده کنترل شود.


## D-013 — بازبینی منبع جهانی، نقش reviewer پلتفرمی (2026-12-04)
- تأیید global source profile و license تصمیمی پلتفرمی است، نه صرفاً تصمیم مالک یک workspace.
- اجرای review نیازمند هر دو شرط است: عضویت فعال با نقش owner در workspace و حضور actor در allowlist خصوصی `platform_source_reviewers`.
- allowlist فعلاً خالی است؛ هیچ کاربری خودکار به این نقش افزوده نمی‌شود. bootstrap فقط پس از احراز هویت دقیق و تأیید صریح مالک پروژه انجام می‌شود.
- draft/partial یا license=unknown نباید با تغییر status صوری به approved تبدیل شود.


## D-014 — تفکیک دامنه جدول 14-3 از رگرسیون (2026-12-04)
- lookup چاپی Table 14-3 برای گروه نر pooled Ross/Cobb در باندهای BW از 0 تا 4,300 g استفاده می‌شود؛ باند اول 0–600 g است.
- دامنه تجربی 108–4,306 g مربوط به midpointهای معادلات رگرسیون SID-lysine است، نه حداقل وزن جدول lookup.
- معادلات رگرسیون تا بازبینی مستقل و golden-data validation فعال نمی‌شوند؛ هیچ interpolation/extrapolation انجام نمی‌شود.


## D-015 — Numeric source data is approval- and license-gated (2026-12-05)
- Draft or unlicensed numeric source values must not be exposed through direct Supabase reads or the requirement preview API.
- Numeric reads require approved requirement profile, approved source version, approved strain profile version and license status `commercial_permitted` or `public_domain`.
- Draft preview returns metadata/status only; numeric fields are redacted. Supabase RLS independently enforces the same gate.
- Source metadata may remain readable without releasing the underlying numeric values.

## D-016 — Candidate rounding must preserve mass balance without violating ingredient bounds (2026-12-05)
- Rounding residual is distributed deterministically to feasible ingredients, ordered by cost and remaining capacity.
- Positive residual is assigned to the lowest-cost feasible ingredient(s); negative residual is removed from the highest-cost feasible ingredient(s).
- If no rounded vector can satisfy mass balance and all ingredient bounds, do not force a correction. Keep the rounded vector invalid and require higher precision or reformulation.
- Independent validation runs after rounding and rechecks every constraint.

## D-017 — Separate development and production dependency locks (2026-12-05)
- `backend/requirements.lock` is the hash-pinned development/test environment.
- `backend/requirements-prod.lock` is the runtime-only hash-pinned environment used by Docker.
- Docker uses Python 3.11 to match lock generation and pins pip 26.3; frontend uses `npm ci`.
- Lock generation is automated and CI verifies the lock installation.

## D-018 — Added-supplement specifications remain separate from total dietary requirements (2026-12-05)
- The 432 manufacturer-added specifications are not total dietary nutrient requirements.
- They remain reference-only and are not LP constraints until source semantics, license, product-specific premix composition, inclusion rate, units/basis and COA are validated.
- Authenticated users see only approved and license-cleared supplement rows.

## D-019 — Engine 0.10.2 is test-passed, not scientifically approved (2026-12-05)
- `ration_analysis@0.10.2` and `ration_lp@0.10.2` are registered as `test_passed`.
- The registry references source commit `1402b2316772ae3bd4147d16ada014417dc96125` and CI report hash `f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697`.
- This status records automated software verification only; it does not authorize commercial or production feed recommendations.


## Audit decision — 2026-12-05

- Keep PR #2 Draft; do not merge or publish a production release.
- Analysis calculations must reject inclusion values outside declared ingredient bounds; implemented and CI-verified in run 47430406985.
- Declared bounds are not equivalent to scientifically approved ingredient-use limits. Production LP remains blocked until server-side, source-backed, approval/license-gated inclusion policies exist.
- Preserve NASEM 14-1 BW reference values separately from nutrient constraints; no interpolation or hard live-weight filtering is authorized by this decision.
- Historical archives remain immutable. CI verifies original archive integrity and v0.9 manifest-copy equality; no archive files are deleted or rewritten during this audit.


## Data reproducibility decision — 2026-12-05

- NASEM 14-3 printed BW table scope is 0–4,300 g; the first band is 0–600 g. The separate 108–4,306 g SID-lysine regression domain remains research-only and is not implemented. Keep both domains separate in seed data and metadata.
- NASEM normalized-extract hash must match the corrected draft profile data; refreshed via migration after correcting the source JSON/seed.
- Breeder seed files are now part of local Supabase reset configuration. The seed function must be idempotent; repeated execution must not duplicate supplement specs or alter their approved/draft state.
- Preserve the NASEM 14-1 BW reference series separately; it is not an LP nutrient or hard live-weight filter.
- Keep PR #2 Draft. Production remains NO-GO until ingredient-use policies are source-backed and enforced server-side, licenses/approvals are resolved, and operational/scientific acceptance gates close.


## Offline sync conflict handling — 2026-12-05

- A replayed price operation with an idempotency key already bound to different data is a conflict, not a transient failure. The outbox now records it as `conflict`; network/permission errors remain retryable.
- A content-addressed COA object whose bytes do not match its path is also a conflict. End-to-end offline/retry acceptance remains a release gate.


## D-020 — Ingredient inclusion bounds require authoritative approved policy (2026-12-05)
- Client-provided minimum/maximum inclusion values are never scientific limits and must not be authoritative for optimization.
- Each ingredient bound must resolve to exactly one versioned policy matching tenant, species, production class, strain/variant, sex, age and ingredient; policy must be approved, license-cleared, source-backed and carry evidence locator and immutable provenance.
- Missing or ambiguous policy, unknown license, draft status, invalid bound or scope mismatch blocks the Candidate. No generic 0..1 fallback is permitted.
- Frontend now fails closed and uses policy-derived bounds. This does not replace backend enforcement.
- Backend must independently resolve and enforce policy, reject client-authoritative bounds, and include policy identity/version/hash/scope in immutable engine snapshots. Do not enable the server enforcement flag before backend regression tests prove direct API requests cannot bypass it.


## D-021 — Server-authoritative ingredient-use policies implemented (2026-12-05)
- The ingredient-use registry is global, versioned and source-backed. Policy scope must match chicken/broiler, strain, sex, age and any declared market class/weight range.
- Only approved policies whose source version is approved and source-document license is commercial_permitted or public_domain are eligible.
- The backend, not the client, resolves inclusion bounds and writes policy ID/version/source hash/scope fingerprint/bounds into the immutable formulation snapshot. Missing, ambiguous, malformed or out-of-scope policies block the API.
- The frontend capability flag is informational; the backend performs the authoritative check on every formulation request.
- Registry starts empty. No generic or guessed ingredient maximum is permitted. Candidate generation remains NO-GO until each selected ingredient has a scientifically reviewed and legally cleared policy.


## D-022 — Policy authoring and approval are reviewer-only and auditable (2026-12-05)
- Policy authoring creates draft only; approval is a separate explicit decision with a mandatory rationale.
- Only an authenticated platform source reviewer with active owner membership may create or review a policy. API and database both enforce the gate.
- Approval requires approved, normalized-extract-hash-pinned source version and a commercial_permitted/public_domain source license.
- Supersession is allowed only for the same ingredient and identical scope fingerprint; the old policy is atomically superseded when the replacement is approved.
- Reviewer allowlist remains empty until a verified identity is explicitly bootstrapped. Policy registry remains empty until scientific and legal review is complete.


## D-023 — Empty reviewer registry is a deliberate release gate (2026-12-05)
- The policy registry, review log and platform reviewer allowlist remain empty until verified identities and source-backed limits are available.
- Empty policy data must block Candidate generation. Do not add generic values to make the optimizer appear functional.
- The authoring API can create draft records only for verified platform reviewers; approval requires an independent review decision and source/license gates.
- Latest CI 1052 predates the final reviewer API/schema changes; a fresh green run is mandatory before merge.


## D-024 — Policy scope and supersession are database-enforced (2026-12-05)
- The current policy registry is explicitly chicken/broiler only; non-empty strain/sex arrays, integer age ranges and valid market-weight bounds are checked in PostgreSQL, not only in Pydantic.
- Supersession requires an already-approved policy for the same ingredient and identical scope fingerprint. This is enforced by a database trigger and rechecked during approval.
- Approved-policy and reviewer-queue reads are paginated; a 1000-row PostgREST limit must never silently truncate policy coverage.


## D-025 — Policy audit metadata is mandatory (2026-12-05)
- Every draft policy must identify its creator and include a nonblank creation rationale.
- Every review decision must pair reviewer identity/time and a substantive note; approved/superseded states must retain approval identity/time, while draft/reviewed/blocked states must not claim approval.
- These consistency rules are database constraints, not only API validation.


## D-026 — Policy strain scope must reference canonical strain IDs (2026-12-05)
- Policy scopes cannot contain free-text strain aliases or nonexistent IDs. PostgreSQL verifies every scope strain ID against `public.strain_profiles` on insert.
- This check complements the backend's exact `RequirementContext.strain_profile_id` match and prevents approved-but-never-matching policy records.


## D-027 — CI green does not equal clinical release approval (2026-12-05)
- CI 1102 validates code integrity, backend tests, frontend build, OpenAPI, Docker build and container health smoke. It does not validate scientific inclusion limits, license rights, ingredient lot quality, farm economics, or field/device behavior.
- Keep PR Draft and candidate generation fail-closed until those domain-specific release gates are closed.


## D-028 — Final CI acceptance and draft boundary (2026-12-05)
- CI 1107 passed on the final branch head with 285 backend tests and frontend/archive/container checks green.
- Implementation PR remains Draft. Do not merge or deploy production while policy registry, review log and platform reviewer allowlist are empty and source/license/real-lot evidence gates remain open.


## D-029 — NASEM 2026 is the primary scientific reference (2026-12-05)

- The project's primary and default scientific reference is the 701-page NASEM 2026 working copy identified by the project owner as **BooksVets/ConvertAPI**.
- The owner explicitly authorizes use of this working copy for internal project research, data extraction, development and testing. The earlier uncertainty must not block such internal project use.
- Where NASEM does not cover a topic, lacks sufficient implementation detail, or its scope does not match the target context, supplement it with reputable peer-reviewed literature (Elsevier, ScienceDirect, Springer, PubMed-indexed articles) and authoritative academic books on poultry nutrition and poultry diseases.
- Record why a supplementary source is needed and preserve exact page/table/DOI/PMID, scope, units and reporting basis. Make source conflicts explicit and evaluate them; never silently attribute supplementary data to NASEM.
- Existing narrowly scoped breeder/company source decisions remain valid only within their exact matching scope.
- This decision authorizes project-internal use; it does not assert public redistribution rights for the complete book file.
- The binding workflow is documented in docs/SCIENCE_REFERENCE_POLICY.md and applies to all developers, future chats and AI agents working on this repository.
