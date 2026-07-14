"""
Fixed version of the original flaky login tests.

Run with, e.g.:
    pytest tests/ui/test_login_fixed.py --tenant company1 --tenant company2 \
        --browser chromium --browser firefox --browser webkit
"""
import pytest
from src.pages.login_page import LoginPage
from src.pages.dashboard_page import DashboardPage


def test_user_login(page, tenant_config, test_user, environments, env_name):
    login_page = LoginPage(page, tenant_config["base_url"])
    dashboard_page = DashboardPage(page, tenant_config["base_url"])

    bypass_2fa = environments[env_name].get("bypass_2fa", False)
    otp = "000000" if (test_user.get("requires_2fa") and bypass_2fa) else None

    if test_user.get("requires_2fa") and not bypass_2fa and otp is None:
        pytest.skip(
            "This user requires real 2FA and no bypass is configured for this "
            "environment — needs an OTP-seeding strategy from the dev team "
            "(see docs/test_plan.md, Open Questions)."
        )

    login_page.login(test_user["email"], test_user["password"], otp=otp)

    # wait_for_url + expect() inside login() already confirm success;
    # this is an extra explicit check specific to this test's intent.
    assert "/dashboard" in page.url


def test_multi_tenant_access(page, tenant_config, test_user, tenants, tenant_id):
    login_page = LoginPage(page, tenant_config["base_url"])
    dashboard_page = DashboardPage(page, tenant_config["base_url"])

    login_page.login(test_user["email"], test_user["password"])

    expected_name = tenants[tenant_id]["display_name"]
    dashboard_page.assert_only_tenant_visible(expected_name)
