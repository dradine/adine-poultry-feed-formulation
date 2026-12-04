# آدینه — بسته ممیزی پیش از انتقال v0.3

**حکم:** این بسته برای تحویل کامل به اکانت کدنویس آماده نیست. نسخه v0.2 به‌عنوان `SUPERSEDED` در پوشه `05_Archive` نگهداری شده است.

## فایل‌های اصلی
1. `01_Executive/Adineh_PreTransfer_Audit_Report_FA_v0_3.docx` — گزارش کامل فارسی.
2. `01_Executive/Adineh_PreTransfer_Audit_Executive_EN_v0_3.pdf` — خلاصه اجرایی انگلیسی.
3. `02_Audit_Workbook/Adineh_PreTransfer_Audit_Matrix_v0_3.xlsx` — وضعیت انتقال، ۲۰ ماژول، منابع سویه، ناسازگاری‌های ریاضی، ممیزی QA، ۶۴ گیت، قرارداد داده فارم، تست‌های پذیرش و ورودی‌های لازم.
4. `03_Specification/Developer_Contract_PreTransfer_FA_v0_3.md` — مرزهای دقیق کدنویسی و فرمول‌ها.
5. `04_Developer_Gates/TRANSFER_CHECKLIST_FA_v0_3.txt` — چک‌لیست بستن گیت‌ها.
6. `05_Archive/Adineh_ReAudit_Handoff_v0_2_SUPERSEDED.zip` — بسته قبلی فقط برای تاریخچه؛ به‌عنوان handoff نهایی استفاده نشود.

## حکم توسعه
- P1 فقط: اسکلت Auth/RLS، source registry، nutrient ontology، strain registry، lot/lab schema، داده خام فارم، audit, storage, async queue و CI.
- P2 تحلیل جیره و LP/MILP تا تأیید پروفایل نیاز و ماتریس lot مسدود است.
- P3 رشد واقعی، نیاز روزانه، اقتصاد و جبران رشد تا داده فارم و اعتبارسنجی مسدود است.
- P4 Ca/P، حرارت، robust، enzyme nonlinear و چندکارخانه‌ای تا تکمیل منابع/داده مسدود است.

## نکته حیاتی
هیچ برنامه‌نویسی نباید نیاز غذایی، ضرایب رشد، ضریب جبران رشد، proxy سویه یا margin ایمنی را حدس بزند.
