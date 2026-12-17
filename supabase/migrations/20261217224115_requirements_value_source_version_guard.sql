-- Enforce exact source-version provenance for every requirement_values row.
BEGIN;

-- requirement_values.source_version_id is required for row-level source provenance.
-- Add it explicitly before the trigger/backfill below (the original migration
-- referenced the column without creating it on fresh databases).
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
    SELECT 1 FROM pg_constraint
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
  IF NEW.source_version_id IS NULL THEN
    SELECT rp.source_version_id
      INTO v_profile_source_version_id
    FROM public.requirement_profiles rp
    WHERE rp.requirement_profile_id=NEW.requirement_profile_id;

    IF v_profile_source_version_id IS NULL THEN
      RAISE EXCEPTION 'Cannot infer source_version_id: requirement profile % has no source version',
        NEW.requirement_profile_id;
    END IF;

    NEW.source_version_id := v_profile_source_version_id;
  ELSIF TG_OP='UPDATE'
        AND NEW.requirement_profile_id IS DISTINCT FROM OLD.requirement_profile_id
        AND NEW.source_version_id IS NOT DISTINCT FROM OLD.source_version_id THEN
    SELECT rp.source_version_id
      INTO v_profile_source_version_id
    FROM public.requirement_profiles rp
    WHERE rp.requirement_profile_id=NEW.requirement_profile_id;

    IF v_profile_source_version_id IS NULL THEN
      RAISE EXCEPTION 'Cannot infer source_version_id: requirement profile % has no source version',
        NEW.requirement_profile_id;
    END IF;

    NEW.source_version_id := v_profile_source_version_id;
  END IF;

  RETURN NEW;
END
$function$;

DROP TRIGGER IF EXISTS requirement_values_source_version_guard ON public.requirement_values;
CREATE TRIGGER requirement_values_source_version_guard
BEFORE INSERT OR UPDATE OF requirement_profile_id,source_version_id
ON public.requirement_values
FOR EACH ROW
EXECUTE FUNCTION public.inherit_requirement_value_source_version();

UPDATE public.requirement_values rv
SET source_version_id=rp.source_version_id
FROM public.requirement_profiles rp
WHERE rv.requirement_profile_id=rp.requirement_profile_id
  AND rv.source_version_id IS NULL;

ALTER TABLE public.requirement_values
  ALTER COLUMN source_version_id SET NOT NULL;

-- Exercise inheritance without leaving a test row behind.
DO $source_version_trigger_test$
DECLARE
  v_profile_id uuid;
  v_expected_source_version_id uuid;
  v_actual_source_version_id uuid;
BEGIN
  SELECT rp.requirement_profile_id,rp.source_version_id
    INTO v_profile_id,v_expected_source_version_id
  FROM public.requirement_profiles rp
  WHERE rp.scope->>'strain_profile_id'='INDIAN_RIVER'
  ORDER BY rp.priority
  LIMIT 1;

  IF v_profile_id IS NULL OR v_expected_source_version_id IS NULL THEN
    RAISE EXCEPTION 'Indian River requirement profile/source version not available for trigger test';
  END IF;

  INSERT INTO public.requirement_values
    (requirement_profile_id,nutrient_id,age_day_min,age_day_max,
     target_value,unit,basis,digestibility_system,source_locator,phase_code,constraint_role)
  VALUES
    (v_profile_id,'CRUDE_PROTEIN',0,0,1,'%', 'as_reported','not_applicable',
     'migration:source-version-trigger-test','TRIGGER_TEST','reference_only');

  SELECT rv.source_version_id INTO v_actual_source_version_id
  FROM public.requirement_values rv
  WHERE rv.requirement_profile_id=v_profile_id
    AND rv.source_locator='migration:source-version-trigger-test'
    AND rv.phase_code='TRIGGER_TEST';

  IF v_actual_source_version_id IS DISTINCT FROM v_expected_source_version_id THEN
    RAISE EXCEPTION 'Requirement-value source-version trigger failed: expected %, got %',
      v_expected_source_version_id,v_actual_source_version_id;
  END IF;

  DELETE FROM public.requirement_values
  WHERE requirement_profile_id=v_profile_id
    AND source_locator='migration:source-version-trigger-test'
    AND phase_code='TRIGGER_TEST';
END
$source_version_trigger_test$;

COMMENT ON FUNCTION public.inherit_requirement_value_source_version() IS
  'Inherits requirement_profiles.source_version_id when a requirement value has no row-specific source version; preserves explicit row-level source versions for separately extracted tables.';

COMMIT;
