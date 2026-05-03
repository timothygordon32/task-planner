import uuid
import pytest
import requests

BASE_URL = "https://api.todoist.com/api/v1"

# Todoist API priority values are inverted relative to the UI:
# priority=4 → P1 (urgent, red); priority=1 → P4 (no priority)
PRIORITY_1 = 4


def _get_inbox_id(headers):
    r = requests.get(f"{BASE_URL}/projects", headers=headers)
    r.raise_for_status()
    for project in r.json()["results"]:
        if project["name"] == "Inbox":
            return project["id"]
    pytest.fail("Inbox project not found")


def _get_inbox_tasks(headers, inbox_id):
    """Return all inbox tasks in display order, following pagination."""
    tasks, cursor = [], None
    while True:
        params = {"project_id": inbox_id}
        if cursor:
            params["cursor"] = cursor
        r = requests.get(f"{BASE_URL}/tasks", headers=headers, params=params)
        r.raise_for_status()
        body = r.json()
        tasks.extend(body["results"])
        cursor = body.get("next_cursor")
        if not cursor:
            break
    return tasks


@pytest.mark.integration
def test_create_p1_task_appears_in_inbox(api_key):
    task_name = f"[integration-test] create p1 inbox task {uuid.uuid4().hex[:8]}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = _get_inbox_id(headers)

    create_r = requests.post(
        f"{BASE_URL}/tasks",
        headers=headers,
        json={"content": task_name, "project_id": inbox_id, "priority": PRIORITY_1},
    )
    assert create_r.status_code == 200
    task_id = create_r.json()["id"]

    task_names = [t["content"] for t in _get_inbox_tasks(headers, inbox_id)]
    assert task_name in task_names

    # Cleanup only runs if all assertions pass; failures leave the task in place
    requests.delete(f"{BASE_URL}/tasks/{task_id}", headers=headers)


@pytest.mark.integration
def test_create_p1_task_at_top_of_inbox(api_key):
    task_name = f"[integration-test] p1 task at top of inbox {uuid.uuid4().hex[:8]}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = _get_inbox_id(headers)

    # Record current top task's child_order so we can undercut it
    current_tasks = _get_inbox_tasks(headers, inbox_id)
    top_child_order = current_tasks[0]["child_order"] if current_tasks else 0

    create_r = requests.post(
        f"{BASE_URL}/tasks",
        headers=headers,
        json={"content": task_name, "project_id": inbox_id, "priority": PRIORITY_1},
    )
    assert create_r.status_code == 200
    task_id = create_r.json()["id"]

    # Move to the top by setting child_order one below the current top
    move_r = requests.post(
        f"{BASE_URL}/tasks/{task_id}",
        headers=headers,
        json={"child_order": top_child_order - 1},
    )
    assert move_r.status_code == 200

    tasks_after = _get_inbox_tasks(headers, inbox_id)
    assert tasks_after[0]["id"] == task_id, (
        f"Expected task at top but got: {tasks_after[0]['content']!r}"
    )

    # Cleanup only runs if all assertions pass; failures leave the task in place
    requests.delete(f"{BASE_URL}/tasks/{task_id}", headers=headers)


@pytest.mark.integration
def test_create_subtask_under_parent(api_key):
    suffix = uuid.uuid4().hex[:8]
    parent_name = f"[integration-test] parent task {suffix}"
    child_name = f"[integration-test] subtask of {suffix}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = _get_inbox_id(headers)

    parent_r = requests.post(
        f"{BASE_URL}/tasks",
        headers=headers,
        json={"content": parent_name, "project_id": inbox_id},
    )
    assert parent_r.status_code == 200
    parent_id = parent_r.json()["id"]

    child_r = requests.post(
        f"{BASE_URL}/tasks",
        headers=headers,
        json={"content": child_name, "parent_id": parent_id},
    )
    assert child_r.status_code == 200
    child_id = child_r.json()["id"]

    tasks = _get_inbox_tasks(headers, inbox_id)
    child = next((t for t in tasks if t["id"] == child_id), None)
    assert child is not None, "Subtask not found in inbox task list"
    assert child["parent_id"] == parent_id

    # Cleanup only runs if all assertions pass; failures leave the tasks in place
    requests.delete(f"{BASE_URL}/tasks/{child_id}", headers=headers)
    requests.delete(f"{BASE_URL}/tasks/{parent_id}", headers=headers)
