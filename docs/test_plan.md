# Test Plan — WorkFlow Pro

## Scope

In scope for this case study:
- Login (including 2FA-aware handling) across tenants and roles
- Multi-tenant data isolation on the dashboard/project list
- Project creation, validated across API, web UI, and mobile web
- Cross-browser coverage (Chrome, Firefox, Safari) via local + BrowserStack
- Basic API contract checks for the project creation endpoint

Out of scope (would need confirmation before building — see Open Questions):
- Native mobile apps
- Billing/subscription flows
- Full RBAC permission matrix beyond Admin/Manager/Employee login
- Load/performance testing
- Accessibility/visual regression testing

## Test levels & tools

| Level | Tool | Why |
|---|---|---|
| API | `requests` + pytest | Fast, no browser overhead, good for contract/data checks |
| Web UI | Playwright (`pytest-playwright`) | Auto-waiting locators solve most of Part 1's flakiness class |
| Cross-browser | Playwright + BrowserStack | Safari/WebKit needs real engine coverage, not emulation |
| Mobile | BrowserStack real devices via Playwright CDP | Real rendering/touch behavior, no app package available |
| Integration | pytest orchestrating all of the above | Mirrors real user journeys across layers |

## Assumptions

1. Login ultimately calls `POST /api/v1/auth/login` and returns a bearer token
   used for both API calls and (indirectly) the UI session.
2. 2FA is enforced for Admin-role accounts only; staging supports a bypass
   (static OTP or header) — **must confirm with the dev team**, currently the
   single biggest risk to automating Admin flows reliably.
3. Tenant isolation is enforced server-side (by subdomain/`X-Tenant-ID`), so a
   UI-only "assert Company2 not shown" check is a real security check, not
   just a client-rendering check — worth confirming this isn't just
   client-side filtering.
4. Test environments allow creating/deleting projects freely without approval,
   and this repo's tests always clean up what they create.
5. "Mobile" means the responsive web app rendered in a real mobile browser,
   not a native iOS/Android app.
6. CI has network access to BrowserStack; local dev may not (a `pytest.skip`
   fallback exists for the integration test's mobile step).

## Test data management

- **Users**: seeded per tenant per role in `config/tenants.json` (real
  credentials come from env/secret store, never committed).
- **Projects**: created fresh per test run with a UUID-suffixed unique name
  (`src/utils/data_factory.py`), and deleted in an `autouse` fixture teardown
  (`fixtures/conftest.py::_cleanup_projects`) — this avoids both stale-data
  false positives and unbounded data growth in shared staging.
- **Parallel-safety**: unique names per test run mean two parallel workers
  never collide, so `pytest-xdist` fan-out is safe without a shared lock.

## Open questions (would raise in live session / with the team before v1)

- What's the actual mechanism for bypassing/automating 2FA in test envs?
- Is staging a private sandbox per test run, or shared, and does test data
  need approval/cleanup coordination with other teams?
- What reporting tool does the team already use (if any)?
- BrowserStack plan limits (parallel sessions, device-minutes/month)?
- Full RBAC rules per role, so permission-boundary tests can be written
  (e.g., can an Employee delete another user's project?)
- Any existing native mobile app to test instead of/alongside responsive web?
- What's an acceptable flake-tolerance policy for CI (rerun count, quarantine
  process for a test that's still flaky after the fixes in Part 1)?

## Risk-based prioritization

If forced to cut scope under the 90-minute constraint, the priority order was:
1. Fix the actual flaky test (given, concrete, clearly gradeable)
2. Tenant isolation (highest business risk — a leak here is a security
   incident, not just a bug)
3. Cross-layer integration (API+UI+mobile) — validates the "whole" flow
4. Framework scaffolding depth (kept realistic but not exhaustive — e.g. no
   full RBAC test matrix, since role permissions weren't specified)
