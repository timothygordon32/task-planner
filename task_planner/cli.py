import argparse
import os
import re
import sys

from dotenv import load_dotenv

from task_planner.api import close_task, delete_task, get_inbox_id, iter_tasks

# Todoist priority=4 is P1 (urgent); priority=1 is P4 (no priority)
_PRIORITY_EMOJI = {4: "🔴", 3: "🟡", 2: "🔵", 1: "⚪"}


def _normalize(text):
    # Replace non-alphanumeric chars with space, preserving decimal points between digits
    return re.sub(r'(?<!\d)\.(?!\d)|[^a-zA-Z0-9.\s]', ' ', text).lower()


def _all_terms_match(content, terms):
    normalized = _normalize(content)
    return all(term in normalized for term in terms)


def _resolve_task(headers, inbox_id, query_words):
    """Return the single matching task, or exit with a helpful message."""
    terms = _normalize(" ".join(query_words)).split()
    all_tasks = list(iter_tasks(headers, inbox_id))

    depth_map = {}
    for task in all_tasks:
        pid = task.get("parent_id")
        depth_map[task["id"]] = depth_map[pid] + 1 if pid else 0

    matches = [t for t in all_tasks if _all_terms_match(t["content"], terms)]

    if not matches:
        sys.exit(f"No tasks match: {' '.join(terms)!r}")

    if len(matches) > 1:
        print(f"Ambiguous — {len(matches)} tasks match {' '.join(terms)!r}:", file=sys.stderr)
        for task in matches:
            depth = depth_map[task["id"]]
            emoji = _PRIORITY_EMOJI.get(task.get("priority", 1), "⚪")
            print("  " * depth + f"- {emoji} {task['content']}", file=sys.stderr)
        sys.exit(1)

    return matches[0]


def main():
    parser = argparse.ArgumentParser(prog="tasks")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("show")
    complete_parser = subparsers.add_parser("complete")
    complete_parser.add_argument("query", nargs="+")
    delete_parser = subparsers.add_parser("delete")
    delete_parser.add_argument("query", nargs="+")

    args = parser.parse_args()
    if args.command == "show":
        load_dotenv()
        api_key = os.getenv("TODOIST_API_KEY")
        if not api_key:
            sys.exit("TODOIST_API_KEY not set")
        headers = {"Authorization": f"Bearer {api_key}"}
        inbox_id = get_inbox_id(headers)
        depth_map = {}
        for task in iter_tasks(headers, inbox_id):
            pid = task.get("parent_id")
            depth = depth_map[pid] + 1 if pid else 0
            depth_map[task["id"]] = depth
            emoji = _PRIORITY_EMOJI.get(task.get("priority", 1), "⚪")
            print("  " * depth + f"- {emoji} {task['content']}", flush=True)
    elif args.command in ("complete", "delete"):
        load_dotenv()
        api_key = os.getenv("TODOIST_API_KEY")
        if not api_key:
            sys.exit("TODOIST_API_KEY not set")
        headers = {"Authorization": f"Bearer {api_key}"}
        inbox_id = get_inbox_id(headers)
        task = _resolve_task(headers, inbox_id, args.query)
        if args.command == "complete":
            close_task(headers, task["id"])
            print(f"Completed: {task['content']}")
        else:
            delete_task(headers, task["id"])
            print(f"Deleted: {task['content']}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
