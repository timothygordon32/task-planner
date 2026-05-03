import pytest
import requests

BASE_URL = "https://api.todoist.com/api/v1"


@pytest.mark.integration
def test_list_projects_includes_inbox(api_key):
    response = requests.get(
        f"{BASE_URL}/projects",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    assert response.status_code == 200
    names = [p["name"] for p in response.json()["results"]]
    assert "Inbox" in names
