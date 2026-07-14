# WorkFlow Pro — QA Automation Case Study

This repo is my solution to the WorkFlow Pro B2B SaaS QA take-home. It's organized
as a real (if trimmed-down) automation framework rather than three disconnected
scripts, because Part 2 of the assignment is specifically about framework thinking.

```
qa-framework/
├── config/                 # Environment, tenant, and BrowserStack config
├── src/
│   ├── pages/               # Page Object Model classes
│   ├── api/                 # API client wrappers
│   ├── mobile/              # Mobile/BrowserStack helpers
│   └── utils/               # Auth, data factory, tenant manager
├── tests/
│   ├── ui/                  # Part 1 — fixed login tests
│   ├── api/                 # API-only tests
│   ├── mobile/              # Mobile-specific checks
│   └── integration/         # Part 3 — API+UI+mobile+tenant isolation
├── fixtures/conftest.py      # Shared pytest fixtures
├── test_data/                # Seed/test data (JSON)
├── ci/github-actions.yml      # CI pipeline
├── reports/                   # Sample execution report
└── docs/
    ├── part1_debugging.md
    ├── part2_framework_design.md
    └── test_plan.md
```

## Where each part of the assignment lives

| Assignment part | Files |
|---|---|
| Part 1 — Debugging flaky tests | `docs/part1_debugging.md` (analysis) + `tests/ui/test_login_fixed.py` (fix) |
| Part 2 — Framework design | `docs/part2_framework_design.md` + the folder structure itself + `config/` |
| Part 3 — API+UI+mobile integration | `tests/integration/test_project_creation_flow.py` |
| Test plan | `docs/test_plan.md` |
| Sample execution report | `reports/sample_report.md` |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install --with-deps chromium firefox webkit
```

Copy `.env.example` to `.env` and fill in real values:

```bash
cp .env.example .env
```

Required env vars:

```
BROWSERSTACK_USERNAME=...
BROWSERSTACK_ACCESS_KEY=...
WORKFLOWPRO_API_TOKEN=...
TEST_ENV=staging          # staging | prod-like
```

## Running tests

```bash
# All UI tests, headed, on Chromium
pytest tests/ui --headed --browser chromium

# Full matrix (Chromium + Firefox + WebKit), parallel
pytest tests/ui -n auto --browser chromium --browser firefox --browser webkit

# API-only tests (fast, no browser needed)
pytest tests/api

# Integration test (API + UI + mobile via BrowserStack)
pytest tests/integration --tenant company1 --tenant company2

# Everything, with HTML report
pytest --html=reports/latest.html --self-contained-html
```

## Key assumptions made

Since the assignment states requirements are intentionally incomplete, I made and
documented explicit assumptions rather than guessing silently. Full list in
`docs/test_plan.md#assumptions`, summarized here:

1. Authentication is via a POST to `/api/v1/auth/login` returning a bearer token;
   the UI login form ultimately hits the same endpoint.
2. 2FA is only enforced for a subset of user roles (assumed: Admin), and can be
   bypassed in test environments via a test-only header (`X-Test-Bypass-2FA`) or
   a seeded static OTP — this must be confirmed with the dev team.
3. Each tenant has an isolated subdomain (`company1.workflowpro.com`) and data is
   scoped server-side by `X-Tenant-ID`/subdomain, not just filtered client-side.
4. Test data is created via API and torn down via API in a fixture teardown,
   not left behind — avoids state leaking between CI runs.
5. Mobile testing targets the responsive web app via BrowserStack real-device
   browsers (not a native app), since no app package/store link was provided.
6. BrowserStack is used for cross-browser desktop + real mobile devices, but
   local Chromium is used for fast dev-loop / most CI runs to control cost.

## Live-session talking points

I kept `docs/part2_framework_design.md`'s "Missing Requirements" section and
`docs/test_plan.md`'s "Open Questions" section deliberately visible (not just
buried) — those are exactly what I'd want to walk through live.
