from playwright.sync_api import Page, expect


class BasePage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def goto(self, path: str = ""):
        self.page.goto(f"{self.base_url}{path}", wait_until="domcontentloaded")

    def wait_for_toast(self, text: str, timeout: int = 8000):
        expect(self.page.get_by_text(text)).to_be_visible(timeout=timeout)
