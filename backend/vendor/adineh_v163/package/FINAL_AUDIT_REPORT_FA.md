# گزارش ممیزی نهایی آدینه v1.6.3
تاریخ: 2026-12-08

## 1) بازیابی مدل قدیمی رشد جبرانی
در فایل قدیمی `Adineh_Engine_ReAudit_v0_2.xlsx`، شیت `Compensatory_Model` ساختار ProteinGap، Activation، ExtraBPD و ActualBPD موجود بود؛ اما cmax، tau_on و سقف BPD باز/کالیبره‌نشده ثبت شده بودند. این مدل از نظر ساختار طراحی شده بود، اما مدل آماده تولید نبود. مشخصات بازیابی‌شده در `COMPENSATORY_MODEL_V0_2_RECOVERED_SPEC.json` نگهداری شده است.

## 2) اتصال C03 و C05
مدل Gompertz پروتئین بدن C03 برای Ross 308، Cobb 500 و Hubbard به C05 وصل شد. C03 فقط BP_potential و BPD_base را می‌دهد؛ BP_actual باید اندازه‌گیری یا با روش معتبر برآورد شود. cmax/tau و caps مقدار پیش‌فرض ندارند. برای Arian، Arbor Acres و Indian River پارامتر اختصاصی موجود نیست و proxy fallback ممنوع است.

## 3) اعتبارسنجی تجربی ADG
داده گروهی 45 سلول هفته-تیمار از مطالعه Solka et al. 2026 وارد شد. مدل مطالعه‌محور برای ADG نسبت به کنترل همان هفته برازش شد؛ nested leave-one-treatment-arm-out MAE=3.566 و RMSE=4.860 g/bird/day در برابر baseline MAE=5.385 و RMSE=6.884 به دست آمد. این فقط CV درون همان مطالعه است و جایگزین اعتبارسنجی مستقل در فارم/سویه‌های دیگر نیست. FCR به‌دلیل ابهام بین فرمول چاپ‌شده و مقادیر جدول برای برازش استفاده نشد.

## 4) اتصال Pre-Starter/Starter به Solver و Validator
- Starter با resolver سن/وزن، سیاست صریح source semantics، مسیر premix برای Added Amount، LP و Independent Validator یکپارچه شد.
- Starter extension تا روز 14 فقط با override صریح ثبت‌شده فعال می‌شود.
- Pre-Starter سفارشی با پروفایل کامل منبع‌دار و محدوده سنی مستقل به Solver/Validator متصل شد؛ هیچ مقدار پیش‌فرض تغذیه‌ای وجود ندارد.
- آزمون‌های end-to-end با ماتریس‌های مصنوعی انجام شدند؛ COA/مواد اولیه واقعی در دسترس نبود.

## 5) وضعیت شواهد Pre-Starter
آزمایش Ivanovich et al. 2017 روی 480 جوجه Cobb500 مخلوط‌الجنس در روزهای 1–10، دو سطح AME (2900/3000) و سه سطح DAA (100/107/114% توصیه Cobb) را آزمود. این داده یک آزمایش Cobb500 است و به‌عنوان پروفایل Indian River یا توصیه عمومی در Solver بارگذاری نشده است. راهنمای رسمی Indian River 2025 برنامه Starter روز 0–10 و امکان تمدید تا 14 را نشان می‌دهد، نه یک Pre-Starter استاندارد جداگانه.

## 6) نتایج نرم‌افزاری
- Core Engine pytest: 439 passed, 0 failed (آخرین اجرا باید در QA_RUN_REPORT.json تثبیت شود).
- Iran Ingredient Bank pytest: 5 passed, 0 failed.
- compileall: PASS.
- Core bundle validator: PASS؛ Transfer package validator: PASS.
- Manifest: 193 فایل در Core و 268 فایل در کل بسته، بدون هش مغایر.
- ZIP integrity: PASS؛ `zipfile.testzip` مقدار None و `unzip -t` بدون خطا؛ 301 entry.

## 7) گیت‌های باقیمانده
داده طولی BP/BPD محلی، holdout مستقل فارم، COA همان lot، آزمون کارخانه، تأیید متخصص تغذیه، حل تعارض FL و اجرای Supabase Staging ارائه نشده است. بنابراین بسته برای تحویل مهندسی مناسب است، اما مجوز توصیه جیره تجاری یا ادعای صحت زیستی صددرصدی نیست.
