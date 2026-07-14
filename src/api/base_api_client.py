import requests
from requests.adapters import HTTPAdapter, Retry


class BaseApiClient:
    def __init__(self, base_url: str, tenant_id: str, token: str):
        self.base_url = base_url
        self.session = requests.Session()

        # Retry on transient network/server errors only — never on 4xx, since
        # those are real assertions we want the test to see, not mask.
        retries = Retry(total=3, backoff_factor=0.5, status_forcelist=[502, 503, 504])
        self.session.mount("https://", HTTPAdapter(max_retries=retries))

        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "X-Tenant-ID": tenant_id,
            "Content-Type": "application/json",
        })

    def post(self, path: str, json: dict, timeout: int = 10):
        return self.session.post(f"{self.base_url}{path}", json=json, timeout=timeout)

    def get(self, path: str, timeout: int = 10):
        return self.session.get(f"{self.base_url}{path}", timeout=timeout)

    def delete(self, path: str, timeout: int = 10):
        return self.session.delete(f"{self.base_url}{path}", timeout=timeout)
