"""
Shared pytest fixtures.

Design notes:
- Browser/context lifecycle is owned by pytest-playwright + these fixtures,
  never opened manually inside a test, so teardown runs even on failure.
- `tenant_config` and `test_user` are parametrizable via pytest CLI options
  (see pytest_addoption) so the *same* test body runs across tenants/roles
  without duplication.
"""
import json
import os
import pytest
import requests
from pathlib import Path

CONFIG_DIR = Path(__file__).parent.parent / "config"


def pytest_addoption(parser):
    parser.addoption("--tenant", action="append", default=[],
                      help="Tenant id(s) to run against, e.g. company1. Repeatable.")
    parser.addoption("--role", action="store", default="admin",
                      help="User role to authenticate as: admin | manager | employee")
    parser.addoption("--env", action="store", default=os.getenv("TEST_ENV", "staging"),
                      help="Target environment: staging | prod-like")


def pytest_generate_tests(metafunc):
    if "tenant_id" in metafunc.fixturenames:
        tenants = metafunc.config.getoption("tenant") or ["company1", "company2"]
        metafunc.parametrize("tenant_id", tenants)


@pytest.fixture(scope="session")
def environments():
    with open(CONFIG_DIR / "environments.yaml") as f:
        import yaml
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def tenants():
    with open(CONFIG_DIR / "tenants.json") as f:
        return json.load(f)


@pytest.fixture
def env_name(request):
    return request.config.getoption("--env")


@pytest.fixture
def role(request):
    return request.config.getoption("--role")


@pytest.fixture
def tenant_config(tenant_id, tenants, environments, env_name):
    """Resolves base URL + credentials for a given tenant + environment."""
    env = environments[env_name]
    tenant = tenants[tenant_id]
    return {
        "tenant_id": tenant_id,
        "base_url": f"https://{tenant_id}.{env['base_domain']}",
        "api_url": env["api_url"],
        "users": tenant["users"],
    }


@pytest.fixture
def test_user(tenant_config, role):
    return tenant_config["users"][role]


@pytest.fixture
def browser_context_args(browser_context_args):
    # Explicit viewport so CI's default headless size doesn't silently differ
    # from local runs (see docs/part1_debugging.md, issue #6).
    return {**browser_context_args, "viewport": {"width": 1440, "height": 900}}


@pytest.fixture
def api_client(tenant_config):
    """Minimal API client that authenticates once and yields a requests.Session."""
    session = requests.Session()
    session.headers.update({"X-Tenant-ID": tenant_config["tenant_id"]})
    resp = session.post(
        f"{tenant_config['api_url']}/api/v1/auth/login",
        json={
            "email": tenant_config["users"]["admin"]["email"],
            "password": tenant_config["users"]["admin"]["password"],
        },
        timeout=10,
    )
    resp.raise_for_status()
    token = resp.json()["token"]
    session.headers.update({"Authorization": f"Bearer {token}"})
    yield session
    session.close()


@pytest.fixture
def created_project_ids():
    """Collects project IDs created during a test so they can be cleaned up,
    even if the test fails partway through."""
    ids = []
    yield ids


@pytest.fixture(autouse=True)
def _cleanup_projects(created_project_ids, api_client, tenant_config):
    yield
    for project_id in created_project_ids:
        try:
            api_client.delete(f"{tenant_config['api_url']}/api/v1/projects/{project_id}")
        except Exception as exc:  # pragma: no cover - best-effort cleanup
            print(f"Warning: failed to clean up project {project_id}: {exc}")
