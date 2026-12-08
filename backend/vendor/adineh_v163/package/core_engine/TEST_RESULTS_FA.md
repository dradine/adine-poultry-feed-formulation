# نتایج آزمون آدینه v1.6.3

## وضعیت آزمون
- Core Engine: 439 passed, 0 failed (آخرین اجرای کامل؛ شامل مدل رشد جبرانی، nested CV، Starter/Pre-Starter LP و Validator).
- Iran Ingredient Bank: 5 passed, 0 failed.
- Python compileall: PASS.
- Ingredient bank validation: PASS؛ 12 جیره مطالعه‌ای با جمع 100%، همه داده‌های پژوهشی/مطالعه‌ای از Solver تولیدی جدا، 84 ردیف انرژی قرنطینه‌شده، 6 یادداشت/issue منبع ثبت‌شده.
- Core bundle validator: PASS.
- Transfer package validator: PASS؛ manifest شامل 268 فایل است و manifest داخلی Core شامل 193 فایل است.
- ZIP integrity: PASS؛ `zipfile.testzip` مقدار None و `unzip -t` بدون خطا؛ آرشیو نهایی 301 entry دارد.

## اعتبارسنجی تجربی مدل ADG
- منبع: Solka et al. 2026، DOI 10.1007/s11259-025-10973-9؛ 8 بازوی محدودیت × 5 هفته = 40 سلول درمانی؛ 5 سلول کنترل؛ مجموع 45.
- Nested leave-one-treatment-arm-out: MAE 3.566 و RMSE 4.860 g/bird/day؛ baseline صفر-اختلاف: MAE 5.385 و RMSE 6.884.
- بهبود MAE حدود 33.8% و RMSE حدود 29.4% نسبت به baseline ساده در همان مطالعه است. این ارزیابی cross-validation درون یک آزمایش است، نه اعتبارسنجی خارجی یا فارم ایران.

## آزمون Solver/Validator
- Starter: همه ردیف‌های nutrient منبع برای فاز Starter با policy صریح نگاشت شدند؛ Added Amount از مسیر premix وارد شد؛ LP و محاسبه مستقل validator هر دو موفق شدند. ماتریس مواد پایه و premix در این تست مصنوعی است.
- Starter extension: سن 12 با override تا روز 14 به جدول Starter نگاشت شد؛ منبع فاز و override ثبت شد.
- Pre-Starter: مسیر custom profile از روز 1 تا 10 با قیدهای آزمایشی مصنوعی به LP و validator متصل شد. این مقادیر نمونه آزمون‌اند، نه توصیه تغذیه‌ای.

## آزمون مدل جبران رشد
- فرمول ProteinGap/Activation/ExtraBPD/ActualBPD بازیابی و تست شد.
- اتصال C03 Gompertz به C05 برای Ross 308 male تست شد؛ Arian/Indian River بدون پارامتر اختصاصی با خطا متوقف می‌شوند.
- مسیر کالیبراسیون cmax/tau با داده مصنوعی صرفاً برای صحت نرم‌افزار تست شد؛ هیچ پارامتر واقعی فارم تولید نشده است.

## محدودیت قطعی
هیچ داده خام محلی BP/BPD، COA واقعی مواد اولیه، آزمون کارخانه، یا اجرای Supabase Staging در این اجرای ممیزی ارائه نشده است. بنابراین نسخه از نظر مهندسی/اتصال ماژول‌ها قابل تحویل به تیم کدنویسی است، اما برای صدور جیره تجاری یا ادعای صحت زیستی تأیید نشده است.
