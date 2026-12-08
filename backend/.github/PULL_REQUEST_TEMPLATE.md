## Change summary

## Scientific/data provenance
- [ ] Source IDs, versions, hashes and locators added where relevant
- [ ] No unsupported parameter/unit conversions introduced
- [ ] NASEM and breeder evidence remain separate

## Safety and tenant isolation
- [ ] No NULL-to-zero coercion
- [ ] Arian proxy warning/acknowledgement preserved where relevant
- [ ] No service-role key exposed to client
- [ ] RLS/cross-tenant tests updated where relevant

## Tests
- [ ] `pytest -q`
- [ ] `python -m compileall -q src tests reference`
- [ ] Live checks marked NOT RUN if not actually executed

## Release impact
- [ ] API/OpenAPI updated
- [ ] Migration/rollback reviewed
- [ ] Open gates updated
