from playwright.sync_api import Page, expect
from src.pages.base_page import BasePage


class LoginPage(BasePage):
    def login(self, email: str, password: str, otp: str | None = None):
        """
        Logs in and handles the fact that some users require 2FA.

        Rather than assuming success, we race the two legitimate outcomes of
        clicking login: landing on the dashboard, or being shown a 2FA prompt.
        Whichever happens is handled explicitly instead of failing on an
        untested assumption (see docs/part1_debugging.md, issue #3).
        """
        self.goto("/login")
        self.page.fill("#email", email)
        self.page.fill("#password", password)
        self.page.click("#login-btn")

        otp_input = self.page.locator("#otp-code")
        dashboard_marker = self.page.locator(".welcome-message")

        # Wait for either outcome to appear, up to 15s.
        otp_input.or_(dashboard_marker).first.wait_for(state="visible", timeout=15000)

        if otp_input.is_visible():
            if otp is None:
                raise AssertionError(
                    "Login hit a 2FA prompt but no OTP was supplied. "
                    "Pass otp=... or use a test user/environment with bypass_2fa=True."
                )
            self.page.fill("#otp-code", otp)
            self.page.click("#otp-submit-btn")

        self.page.wait_for_url("**/dashboard", timeout=15000)
        expect(dashboard_marker).to_be_visible(timeout=10000)
