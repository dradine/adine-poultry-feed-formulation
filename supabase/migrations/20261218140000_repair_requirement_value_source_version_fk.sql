-- Repair the requirement-value source-version schema contract.
-- The loader embeds source_versions through this FK. The preceding guard migration
-- referenced source_version_id but did not add the column/FK on fresh databases.
BEGIN;

ALTER TABLE public.requirement_values
  ADD COLUMN IF NOT EXISTS source_version_id uuid;

UPDATE public.requirement_values rv
SET source_version_id = rp.source_version_id
FROM public.requirement_profiles rp
WHERE rp.requirement_profile_id = rv.requirement_profile_id
  AND rv.source_version_id IS NULL;

DO $fk$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conrelid = 'public.requirement_values'::regclass
      AND conname = 'requirement_values_source_version_id_fkey'
  ) THEN
    ALTER TABLE public.requirement_values
      ADD CONSTRAINT requirement_values_source_version_id_fkey
      FOREIGN KEY (source_version_id)
      REFERENCES public.source_versions(source_version_id)
      ON DELETE RESTRICT;
  END IF;
END
$fk$;

DO $null_guard$
BEGIN
  IF EXISTS (
    SELECT 1 FROM public.requirement_values
    WHERE source_version_id IS NULL
  ) THEN
    RAISE EXCEPTION
      'Cannot enforce requirement_values.source_version_id: one or more rows have no profile source version';
  END IF;
END
$null_guard$;

ALTER TABLE public.requirement_values
  ALTER COLUMN source_version_id SET NOT NULL;

CREATE INDEX IF NOT EXISTS requirement_values_source_version_id_idx
  ON public.requirement_values(source_version_id);

CREATE OR REPLACE FUNCTION public.inherit_requirement_value_source_version()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public, pg_temp
AS $function$
DECLARE
  v_profile_source_version_id uuid;
BEGIN
  IF NEW.source_version_id IS NULL
     OR (TG_OP = 'UPDATE'
         AND NEW.requirement_profile_id IS DISTINCT FROM OLD.requirement_profile_id
         AND NEW.source_version_id IS NOT DISTINCT FROM OLD.source_version_id) THEN
    SELECT rp.source_version_id
      INTO v_profile_source_version_id
    FROM public.requirement_profiles rp
    WHERE rp.requirement_profile_id = NEW.requirement_profile_id;

    IF v_profile_source_version_id IS NULL THEN
      RAISE EXCEPTION
        'Cannot infer source_version_id: requirement profile % has no source version',
        NEW.requirement_profile_id;
    END IF;

    NEW.source_version_id := v_profile_source_version_id;
  END IF;

  RETURN NEW;
END
$function$;

DROP TRIGGER IF EXISTS requirement_values_source_version_guard
  ON public.requirement_values;

CREATE TRIGGER requirement_values_source_version_guard
BEFORE INSERT OR UPDATE OF requirement_profile_id, source_version_id
ON public.requirement_values
FOR EACH ROW
EXECUTE FUNCTION public.inherit_requirement_value_source_version();

NOTIFY pgrst, 'reload schema';
COMMIT;
