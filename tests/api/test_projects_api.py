"""
API-only tests — fast, no browser, good for contract-level checks that don't
need a UI at all.
"""
from src.api.projects_api import ProjectsApi
from src.utils.data_factory import unique_project_name


def _api(tenant_config, api_client):
    api = ProjectsApi(tenant_config["api_url"], tenant_config["tenant_id"], token="")
    api.session = api_client
    return api


def test_create_project_returns_active_status(tenant_config, api_client, created_project_ids):
    api = _api(tenant_config, api_client)
    name = unique_project_name()

    project = api.create_project(name=name, description="API contract test")
    created_project_ids.append(project["id"])

    assert project["name"] == name
    assert project["status"] == "active"
    assert isinstance(project["id"], int)


def test_deleted_project_returns_404_on_refetch(tenant_config, api_client):
    api = _api(tenant_config, api_client)
    project = api.create_project(name=unique_project_name())
    api.delete_project(project["id"])

    import requests
    try:
        api.get_project(project["id"])
        assert False, "Expected 404 after deletion"
    except requests.HTTPError as e:
        assert e.response.status_code == 404
