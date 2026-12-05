-- v0.10.11: standardize COA reviewer decision vocabulary while retaining legacy accepted values.
alter table public.ingredient_lots drop constraint if exists ingredient_lots_coa_review_status_check;
alter table public.ingredient_lots add constraint ingredient_lots_coa_review_status_check
check (coa_review_status = any (array['not_submitted','pending','accepted','approved','rejected']::text[]));
