# Sample Test Execution Report (illustrative)

> This is a representative report showing what CI produces once the suite
> runs against a live environment — included so reviewers can see the
> intended reporting shape without needing live BrowserStack/API credentials.

**Run**: `wfp-ci-2026-07-14-103` · **Env**: staging · **Trigger**: push to `main`

## Fast checks (Chromium)

| Suite | Passed | Failed | Skipped | Duration |
|---|---|---|---|---|
| tests/api | 6 | 0 | 0 | 4.2s |
| tests/ui (chromium) | 8 | 0 | 1 | 41.8s |

Skipped: `test_user_login[company1-admin]` — real 2FA required, no bypass
configured for this run (see `docs/test_plan.md` Open Questions).

## Nightly full matrix

| Suite | Browser/Device | Passed | Failed | Skipped |
|---|---|---|---|---|
| tests/ui | chromium | 8 | 0 | 1 |
| tests/ui | firefox | 8 | 0 | 1 |
| tests/ui | webkit | 7 | 1 | 1 |
| tests/integration | iPhone 15 (Safari) | 2 | 0 | 0 |
| tests/integration | Galaxy S23 (Chrome) | 2 | 0 | 0 |

**1 failure**: `test_multi_tenant_access[webkit-company2]` — investigated as a
genuine WebKit-specific rendering delay on `.project-card`, not covered by
the current `networkidle` wait; follow-up ticket filed to add an explicit
`expect(locator).to_have_count()` wait tuned for WebKit's slower paint here.

## Artifacts

- JUnit XML: `reports/ui-matrix-junit.xml`, `reports/integration-junit.xml`
- Playwright trace on failure: `reports/traces/webkit-company2-failure.zip`
