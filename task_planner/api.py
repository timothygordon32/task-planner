import requests

BASE_URL = "https://api.todoist.com/api/v1"


def get_inbox_id(headers):
    r = requests.get(f"{BASE_URL}/projects", headers=headers)
    r.raise_for_status()
    for project in r.json()["results"]:
        if project["name"] == "Inbox":
            return project["id"]
    raise ValueError("Inbox project not found")


def close_task(headers, task_id):
    r = requests.post(f"{BASE_URL}/tasks/{task_id}/close", headers=headers)
    r.raise_for_status()


def delete_task(headers, task_id):
    r = requests.delete(f"{BASE_URL}/tasks/{task_id}", headers=headers)
    r.raise_for_status()


def iter_tasks(headers, project_id):
    cursor = None
    while True:
        params = {"project_id": project_id}
        if cursor:
            params["cursor"] = cursor
        r = requests.get(f"{BASE_URL}/tasks", headers=headers, params=params)
        r.raise_for_status()
        body = r.json()
        yield from body["results"]
        cursor = body.get("next_cursor")
        if not cursor:
            break
