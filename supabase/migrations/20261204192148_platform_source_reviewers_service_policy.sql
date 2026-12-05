-- Explicit service-role policy documents the only permitted access path for the private reviewer allowlist.
create policy platform_source_reviewers_service_role
on private.platform_source_reviewers
for all
to service_role
using (true)
with check (true);
