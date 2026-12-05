# v1.1 patched bundle publication request

This commit intentionally triggers the gated `publish-engine-v1-1` job.

The parent revision passed the complete CI workflow on 2026-12-05:
- Archive integrity and canonical research asset checks
- v1.1 research package revalidation with 279 passing tests and a SHA-256 requirements lock
- Backend unit tests, OpenAPI verification, Compose validation, production API image build and container smoke test
- Frontend build, PWA precache verification and offline browser tests

The publisher must still wait for all three required CI jobs on this trigger revision to succeed. The original user-provided ZIP remains preserved. The patched bundle is a research/integration artifact only and is not approved for production feeding recommendations.
