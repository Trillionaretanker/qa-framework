"""
Part 3 — full-stack integration test: create a project via API, verify it in
web UI, verify it's reachable on a real mobile device via BrowserStack, and
confirm tenant isolation (a second tenant's admin cannot see it).

Testing strategy (see docs/test_plan.md for the full write-up):
  - API is used to CREATE the project — fast, deterministic, and avoids
    coupling this test's setup to UI form behavior that other tests already
    cover.
  - UI is used to VERIFY the project is visibly rendered — this is the part
    a pure-API test can't tell us.
  - A real BrowserStack mobile device verifies the responsive layout actually
    renders/functions on mobile, not just that the same DOM exists.
  - A second tenant is used to actively assert the project is NOT visible —
    tenant isolation bugs are exactly the kind of thing that "assert it shows
    up for the right tenant" alone would miss.

Run with:
    pytest tests/integration/test_project_creation_flow.py --tenant company1
"""
import pytest
from playwright.sync_api import sync_playwright, expect

from src.api.projects_api import ProjectsApi
from src.pages.login_page import LoginPage
from src.pages.dashboard_page import DashboardPage
from src.utils.data_factory import unique_project_name
from src.mobile.mobile_helpers import connect_mobile_browser, load_mobile_devices


@pytest.fixture
def projects_api(tenant_config, api_client):
    api = ProjectsApi(tenant_config["api_url"], tenant_config["tenant_id"], token="")
    api.session = api_client  # reuse the authenticated session from conftest
    return api


@pytest.mark.integration
def test_project_creation_flow(
    page, tenant_config, test_user, tenants, tenant_id,
    projects_api, created_project_ids,
):
    project_name = unique_project_name()

    # ---- 1. API: create the project -------------------------------------
    # Retries/timeouts are handled inside BaseApiClient; a network blip here
    # should self-heal rather than fail the whole flow.
    created = projects_api.create_project(
        name=project_name,
        description="Created by integration test",
        team_members=[test_user["email"]],
    )
    created_project_ids.append(created["id"])  # ensures cleanup via conftest
    assert created["status"] == "active"

    # ---- 2. Web UI: verify the project renders ---------------------------
    login_page = LoginPage(page, tenant_config["base_url"])
    dashboard_page = DashboardPage(page, tenant_config["base_url"])

    login_page.login(test_user["email"], test_user["password"])
    dashboard_page.wait_for_projects_loaded()
    dashboard_page.find_project_by_name(project_name)

    # ---- 3. Mobile: verify it's reachable on a real device --------------
    # Kept to a single representative device per CI run (cost control — see
    # docs/part2_framework_design.md, BrowserStack strategy). Full device
    # matrix runs nightly via a separate parametrized job.
    device = load_mobile_devices()[0]
    with sync_playwright() as p:
        try:
            mobile_browser = connect_mobile_browser(p, device, build_name="wfp-integration-ci")
        except Exception as exc:
            pytest.skip(f"BrowserStack unavailable, skipping mobile check: {exc}")
        try:
            mobile_context = mobile_browser.new_context()
            mobile_page = mobile_context.new_page()
            mobile_login = LoginPage(mobile_page, tenant_config["base_url"])
            mobile_dashboard = DashboardPage(mobile_page, tenant_config["base_url"])

            mobile_login.login(test_user["email"], test_user["password"])
            mobile_dashboard.wait_for_projects_loaded()
            mobile_dashboard.find_project_by_name(project_name)
        finally:
            mobile_browser.close()

    # ---- 4. Security: tenant isolation ------------------------------------
    other_tenant_id = "company2" if tenant_id == "company1" else "company1"
    other_tenant_admin_email = tenants[other_tenant_id]["users"]["admin"]["email"]
    other_tenant_admin_password = tenants[other_tenant_id]["users"]["admin"]["password"]
    other_base_url = tenant_config["base_url"].replace(tenant_id, other_tenant_id)

    other_login_page = LoginPage(page, other_base_url)
    other_dashboard_page = DashboardPage(page, other_base_url)

    other_login_page.login(other_tenant_admin_email, other_tenant_admin_password)
    other_dashboard_page.wait_for_projects_loaded()

    # Explicitly assert ABSENCE — this is the check the original code never did.
    leaked = page.get_by_text(project_name)
    expect(leaked).to_have_count(0)
