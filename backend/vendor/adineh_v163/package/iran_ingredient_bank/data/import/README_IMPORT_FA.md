# فایل‌های Import برای Supabase

این پوشه CSVهای آماده نگاشت به جدول‌های migration `0002_iran_ingredient_bank.sql` را دارد.

ترتیب import:
1. `ingredient_catalog_import.csv` → `public.ingredient_catalog`
2. `ingredient_variants_import.csv` → `public.ingredient_variants`
3. `ingredient_research_sources_import.csv` → `public.ingredient_research_sources`
4. `ingredient_observations_import.csv` → `public.ingredient_observations`
5. `ingredient_qc_analyte_definitions_import.csv` → `public.ingredient_qc_analyte_definitions`
6. فایل‌های `ingredient_study_*_import.csv` → جدول هم‌نام در migration

نکته‌ها:
- ستون `variant` در `ingredient_catalog` برای ردیف canonical مقدار `BASE` می‌گیرد؛ نوع دقیق ماده در `ingredient_variants` ثبت می‌شود.
- CSVهای Import فقط داده پژوهشی/مرجع‌اند. آن‌ها را در `ingredient_assays` بارگذاری نکنید.
- مقادیر `solver_eligible=false` را تغییر ندهید.
- ستون‌های generated identity در جدول‌های study را import نکنید؛ دیتابیس خودکار می‌سازد.
- تاریخ‌ها و ستون‌های عددی خالی را NULL نگه دارید، نه صفر.
