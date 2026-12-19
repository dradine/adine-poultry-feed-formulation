# طرح آزمون یکپارچگی بانک مواد اولیه

1. یکتایی 41 شناسه canonical و 41 variant.
2. همه variantها به ingredient_id معتبر و همه observationها به source_id/ingredient_id/variant_id معتبر وصل باشند.
3. تمام observationهای پژوهشی `solver_eligible=false` بمانند.
4. هیچ prior جهانی به‌عنوان داده lot ایران برچسب نخورد.
5. سیستم‌های AME، AMEn، TME، TMEn و ME as-reported مجزا بمانند.
6. Total AA، AID، SID، apparent/true excreta و adult-cockerel digestibility ادغام نشوند.
7. NASEM Table 20-2 دقیقاً 94 رکورد داشته باشد؛ خانه خالی صفر نشود.
8. 4 تیمار × 3 فاز مطالعه Hubbard بازسازی شود؛ جمع 12 فرمول 100±0.02 درصد باشد.
9. فرمول 30% کنجاله کلزا فقط به‌عنوان مطالعه تحت cold stress نمایش داده شود.
10. 84 مقدار انرژی جدول 9/10 مطالعه 2015 در قرنطینه باقی بماند.
11. حد inclusion در template خالی باشد.
12. QC analytes بدون numeric limit غیرمستند باقی بمانند.
13. OPERATIONAL از lot/variant assay تأییدشده استفاده کند؛ SCENARIO از prior/manual با warning استفاده کند.
14. قیمت از ماتریس غذایی مستقل و دارای timestamp باشد.
15. هر خروجی Solver شامل source trace، basis، unit، system و lot IDs باشد.
