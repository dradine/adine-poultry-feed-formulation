-- v0.10.2: COA storage objects are content-addressed and create-only; new bytes use a new hash path.
drop policy if exists ingredient_coa_update on storage.objects;
