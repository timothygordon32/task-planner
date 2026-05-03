import subprocess
import sys
import uuid

import pytest
import requests

from task_planner.api import BASE_URL, get_inbox_id, iter_tasks


@pytest.mark.integration
def test_show_renders_subtask_indented(api_key):
    suffix = uuid.uuid4().hex[:8]
    parent_name = f"[integration-test] parent {suffix}"
    child_name = f"[integration-test] child of {suffix}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = get_inbox_id(headers)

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

    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "show"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    lines = result.stdout.splitlines()
    parent_line = f"- ⚪ {parent_name}"
    child_line = f"  - ⚪ {child_name}"

    assert parent_line in lines, f"Parent line not found in output:\n{result.stdout}"
    assert child_line in lines, f"Child line not found in output:\n{result.stdout}"

    parent_idx = lines.index(parent_line)
    child_idx = lines.index(child_line)
    assert child_idx == parent_idx + 1, (
        f"Expected child immediately after parent; parent at {parent_idx}, child at {child_idx}"
    )

    # Cleanup only runs if all assertions pass; failures leave the tasks in place
    requests.delete(f"{BASE_URL}/tasks/{child_id}", headers=headers)
    requests.delete(f"{BASE_URL}/tasks/{parent_id}", headers=headers)


@pytest.mark.integration
def test_complete_fails_when_no_tasks_match(api_key):
    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "complete",
         f"no-task-will-ever-match-{uuid.uuid4().hex}"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0


@pytest.mark.integration
def test_complete_fails_when_query_is_ambiguous(api_key):
    suffix = uuid.uuid4().hex[:8]
    name_a = f"[integration-test] ambiguous {suffix} alpha"
    name_b = f"[integration-test] ambiguous {suffix} beta"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = get_inbox_id(headers)

    r_a = requests.post(f"{BASE_URL}/tasks", headers=headers,
                        json={"content": name_a, "project_id": inbox_id})
    assert r_a.status_code == 200
    id_a = r_a.json()["id"]

    r_b = requests.post(f"{BASE_URL}/tasks", headers=headers,
                        json={"content": name_b, "project_id": inbox_id})
    assert r_b.status_code == 200
    id_b = r_b.json()["id"]

    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "complete", f"ambiguous {suffix}"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert name_a in result.stderr
    assert name_b in result.stderr

    # Cleanup only runs if all assertions pass; failures leave the tasks in place
    requests.delete(f"{BASE_URL}/tasks/{id_a}", headers=headers)
    requests.delete(f"{BASE_URL}/tasks/{id_b}", headers=headers)


@pytest.mark.integration
def test_complete_closes_unique_matching_task(api_key):
    suffix = uuid.uuid4().hex[:8]
    name = f"[integration-test] close me {suffix}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = get_inbox_id(headers)

    r = requests.post(f"{BASE_URL}/tasks", headers=headers,
                      json={"content": name, "project_id": inbox_id})
    assert r.status_code == 200
    task_id = r.json()["id"]

    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "complete", f"close me {suffix}"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    task_ids = [t["id"] for t in iter_tasks(headers, inbox_id)]
    assert task_id not in task_ids


@pytest.mark.integration
def test_complete_matches_all_terms_ignoring_punctuation(api_key):
    suffix = uuid.uuid4().hex[:8]
    # Task content has punctuation and an extra word ("it") not in the query
    name = f"[integration-test] plan, put it on market: {suffix}?"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = get_inbox_id(headers)

    r = requests.post(f"{BASE_URL}/tasks", headers=headers,
                      json={"content": name, "project_id": inbox_id})
    assert r.status_code == 200
    task_id = r.json()["id"]

    # Query omits "it" and uses no punctuation — all terms still present in task
    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "complete",
         f"plan put on market {suffix}"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    task_ids = [t["id"] for t in iter_tasks(headers, inbox_id)]
    assert task_id not in task_ids


@pytest.mark.integration
def test_delete_removes_unique_matching_task(api_key):
    suffix = uuid.uuid4().hex[:8]
    name = f"[integration-test] delete me {suffix}"
    headers = {"Authorization": f"Bearer {api_key}"}
    inbox_id = get_inbox_id(headers)

    r = requests.post(f"{BASE_URL}/tasks", headers=headers,
                      json={"content": name, "project_id": inbox_id})
    assert r.status_code == 200
    task_id = r.json()["id"]

    result = subprocess.run(
        [sys.executable, "-m", "task_planner.cli", "delete", f"delete me {suffix}"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    task_ids = [t["id"] for t in iter_tasks(headers, inbox_id)]
    assert task_id not in task_ids
