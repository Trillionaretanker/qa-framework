from playwright.sync_api import expect
from src.pages.base_page import BasePage


class DashboardPage(BasePage):
    PROJECT_CARD = ".project-card"

    def wait_for_projects_loaded(self, min_count: int = 0, timeout: int = 10000):
        """Waits for the project list to actually finish loading before we
        make any assertion about its contents — fixes the race in the
        original test where `.all()` could run against a half-populated list.
        """
        locator = self.page.locator(self.PROJECT_CARD)
        # Wait for network to settle AND for at least the expected count,
        # rather than trusting a single snapshot.
        self.page.wait_for_load_state("networkidle")
        if min_count:
            expect(locator).to_have_count(min_count, timeout=timeout)
        return locator

    def assert_only_tenant_visible(self, expected_tenant_name: str):
        cards = self.wait_for_projects_loaded()
        count = cards.count()
        assert count > 0, "Expected at least one project to be visible for this tenant."
        for i in range(count):
            text = cards.nth(i).text_content() or ""
            assert expected_tenant_name in text, (
                f"Tenant isolation violation: found project card not belonging to "
                f"'{expected_tenant_name}': {text!r}"
            )

    def find_project_by_name(self, name: str, timeout: int = 10000):
        locator = self.page.get_by_text(name, exact=False)
        expect(locator).to_be_visible(timeout=timeout)
        return locator
