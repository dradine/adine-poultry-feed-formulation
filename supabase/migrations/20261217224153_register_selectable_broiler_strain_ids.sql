-- Register every selectable broiler line so offline ration drafts can sync.
-- Registry presence is metadata only; this does not create or approve nutrient profiles.
BEGIN;

INSERT INTO public.strain_profiles
  (strain_profile_id, canonical_name, manufacturer, variant_code, is_proxy, proxy_source_profile_id)
VALUES
  ('ROSS_BROILER_2022', 'Ross Broiler 2022 (general)', 'Aviagen', 'ROSS_BROILER_2022_GENERAL', false, NULL),
  ('ARBOR_ACRES_BROILER_2022', 'Arbor Acres Broiler 2022 (general)', 'Aviagen', 'ARBOR_ACRES_BROILER_2022_GENERAL', false, NULL),
  ('COBB700', 'Cobb 700', 'Cobb-Vantress', 'COBB700', false, NULL),
  ('ROSS_708', 'Ross 708', 'Aviagen', 'ROSS708', false, NULL),
  ('HUBBARD_EDGE', 'Hubbard EDGE', 'Hubbard', 'HUBBARD_EDGE', false, NULL)
ON CONFLICT (strain_profile_id) DO NOTHING;

NOTIFY pgrst, 'reload schema';
COMMIT;
