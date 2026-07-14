from src.api.base_api_client import BaseApiClient


class ProjectsApi(BaseApiClient):
    def create_project(self, name: str, description: str = "", team_members: list | None = None):
        resp = self.post("/api/v1/projects", json={
            "name": name,
            "description": description,
            "team_members": team_members or [],
        })
        resp.raise_for_status()
        return resp.json()

    def get_project(self, project_id: int):
        resp = self.get(f"/api/v1/projects/{project_id}")
        resp.raise_for_status()
        return resp.json()

    def delete_project(self, project_id: int):
        resp = self.delete(f"/api/v1/projects/{project_id}")
        # 404 here just means it was already cleaned up — not a test failure.
        if resp.status_code not in (200, 204, 404):
            resp.raise_for_status()
