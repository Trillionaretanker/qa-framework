# Part 1 — Debugging Flaky Test Code

## 1. Flakiness issues identified

Going through the original code line by line:

1. **Exact URL match with no wait**
   `assert page.url == "https://app.workflowpro.com/dashboard"` fires the instant
   `.click()` returns. If the redirect hasn't completed (network latency, server
   processing, or a client-side redirect after an XHR), `page.url` is still the
   login page and the test fails — even though login would have succeeded a
   moment later.

2. **No wait for dynamically loaded content**
   `.welcome-message` and `.project-card` are stated to load dynamically. Checking
   `.is_visible()` (or `.all()`) immediately after navigation races the app's own
   rendering. Locally, on a fast machine with a warm cache, the race is usually
   won. In CI, page load is slower, so it's lost more often.

3. **2FA not handled at all**
   If any test account (or a config change) triggers 2FA, `#login-btn` click
   leads to an OTP screen, not the dashboard — the test then fails for a reason
   that has nothing to do with the feature being tested.

4. **Hard-coded credentials, no config/environment separation**
   Credentials and tenant hosts are inlined. This breaks the moment tenant data,
   passwords, or environments change, and it also means these tests can't run
   against staging vs prod-like environments without editing code.

5. **No test isolation / shared browser lifecycle risk**
   Each test manually launches its own browser and never uses a shared fixture,
   which is fine in isolation, but there's no `try/finally` (or fixture-based
   teardown) around `browser.close()`. If any assertion fails, the browser
   process leaks. In CI this compounds across a suite and can exhaust
   memory/file descriptors, causing *later*, unrelated tests to fail flakily.

6. **No explicit viewport / device config**
   CI runs on different browsers and screen sizes per the prompt, but the tests
   never set a `viewport` or browser channel. Layout-dependent selectors or
   visibility checks (e.g., elements hidden by a responsive breakpoint) will
   behave differently across runners.

7. **`.all()` then iterating with `text_content()`**
   `page.locator(".project-card").all()` snapshots the current DOM matches. If
   the list is still being populated (async fetch not finished), this can
   return zero or partial elements, and the loop trivially "passes" even though
   it never really checked what the assignment wanted (tenant isolation).
   Passing on ~zero items is a silent false positive, arguably worse than a
   flaky failure.

8. **Raw `assert` instead of Playwright's auto-retrying `expect()`**
   Plain `assert` evaluates once and gives up. Playwright's `expect(locator)`
   API polls with a timeout, which is the correct tool for exactly the dynamic-
   loading problem described in the prompt.

9. **No network resilience**
   No handling for a slow/failed request (e.g., a tenant’s API being
   momentarily slower under CI load). No retry, no explicit `wait_for_load_state`
   or `wait_for_response` around the login POST.

## 2. Why these show up more in CI/CD than locally

- **Resource contention**: CI runners are typically smaller/shared VMs. Page
  render, JS execution, and network round-trips all take longer under CPU/IO
  contention, which shrinks the margin that a race condition needs to fail.
- **Headless + different default viewport**: local dev often runs headed with a
  large window; CI runs headless with a default (often smaller) viewport,
  which can change what's visible/rendered without explicit `viewport` config.
- **Network path**: CI runners often hit the app over a different network path
  (VPC peering, different region) than a developer's local machine, changing
  latency distributions — intermittent, not constant, which is the definition
  of flaky.
- **Parallelism**: CI usually runs suites in parallel across workers; if tests
  share tenant test accounts or data, one worker's writes can affect another's
  reads — this looks identical to a UI-timing bug but is actually a data race.
- **Cold caches**: CI runners spin up fresh containers with no browser cache,
  CDN warm-up, or DNS cache, so first-load timing is consistently slower and
  more variable than a developer's warm local browser.

## 3. Fixes

See `tests/ui/test_login_fixed.py` and `fixtures/conftest.py` for the working
version. Summary of changes:

- Use `pytest-playwright`'s fixtures (`page`, `browser`, `context`) instead of
  manually opening `sync_playwright()` per test, so cleanup is guaranteed via
  fixture teardown even on failure.
- Replace `assert page.url == ...` with
  `page.wait_for_url("**/dashboard", timeout=15000)` — waits instead of racing.
- Replace `assert page.locator(...).is_visible()` with
  `expect(page.locator(".welcome-message")).to_be_visible(timeout=10000)`
  (Playwright's auto-retrying assertion).
- Add a conditional 2FA branch: after clicking login, wait for *either* the
  dashboard URL or a 2FA input, and handle both instead of assuming success.
- Pull credentials and base URLs from environment/config (`config/tenants.json`,
  `.env`), never inline them.
- Set an explicit `viewport` and browser `channel` per the CI test matrix.
- Replace the `.all()` + loop pattern with `expect(locator).to_have_count(...)`
  first (to know the list has actually loaded), then assert content, and assert
  on the *absence* of other tenants' data too (not just presence of the
  correct one) — a stronger tenant-isolation check.
- Add `pytest-rerunfailures` at the CI level (`--reruns 1`) as a safety net for
  genuine environmental flakiness, but only after the above fixes — reruns
  should never be the primary fix for a race condition.
