alter table public.ingredient_use_policies
  alter column created_by set not null,
  alter column creation_note set not null;

do $$
begin
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_creation_note_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_creation_note_check
      check (length(btrim(creation_note)) between 5 and 2000);
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_reviewed_pair_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_reviewed_pair_check
      check ((reviewed_by is null) = (reviewed_at is null));
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_approval_state_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_approval_state_check
      check (
        (approval_status in ('approved','superseded') and approved_by is not null and approved_at is not null)
        or
        (approval_status in ('draft','reviewed','blocked') and approved_by is null and approved_at is null)
      );
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_review_note_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_review_note_check
      check (reviewed_at is null or (review_note is not null and length(btrim(review_note)) between 5 and 2000));
  end if;
end $$;
