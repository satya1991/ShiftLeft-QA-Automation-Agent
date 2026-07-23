"""In-memory mock Jira tickets + comments for demos (JIRA_USE_MOCK=true)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from app.models.jira import (
    JiraComment,
    JiraLinkedIssue,
    JiraMetadata,
    JiraSprint,
    JiraStory,
    JiraUser,
)

_MOCK_PATH = Path(__file__).resolve().parents[2] / "mocks" / "mock_jira.json"
_lock = Lock()
_comments: dict[str, list[dict[str, Any]]] = {}
_base_story: dict[str, Any] | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_base() -> dict[str, Any]:
    global _base_story
    if _base_story is None:
        _base_story = json.loads(_MOCK_PATH.read_text(encoding="utf-8"))
    return dict(_base_story)


def _user(data: dict[str, Any] | None) -> JiraUser | None:
    if not data:
        return None
    return JiraUser(
        account_id=data.get("account_id"),
        display_name=data.get("display_name") or "Shift-Left Bot",
        email=data.get("email"),
        active=data.get("active", True),
    )


def get_mock_story(issue_key: str) -> JiraStory:
    data = _load_base()
    key = issue_key or data.get("key") or "SCRUM-101"
    data["key"] = key

    with _lock:
        runtime = list(_comments.get(key, []))

    file_comments = data.get("comments") or []
    merged = list(file_comments) + runtime

    comments = [
        JiraComment(
            id=c.get("id"),
            author=_user(c.get("author")),
            body=c.get("body") or "",
            created=c.get("created"),
            updated=c.get("updated"),
        )
        for c in merged
    ]

    sprint_data = data.get("sprint") or {}
    sprint = None
    if sprint_data:
        sprint = JiraSprint(
            id=str(sprint_data.get("id")) if sprint_data.get("id") else None,
            name=sprint_data.get("name"),
            state=sprint_data.get("state"),
            start_date=sprint_data.get("start_date"),
            end_date=sprint_data.get("end_date"),
            goal=sprint_data.get("goal"),
        )

    linked = [
        JiraLinkedIssue(
            key=li.get("key"),
            summary=li.get("summary"),
            issue_type=li.get("issue_type"),
            status=li.get("status"),
            relationship=li.get("relationship"),
        )
        for li in (data.get("linked_issues") or [])
    ]

    meta = data.get("metadata") or {}
    metadata = JiraMetadata(
        labels=meta.get("labels") or [],
        components=meta.get("components") or [],
        fix_versions=meta.get("fix_versions") or [],
        affected_versions=meta.get("affected_versions") or [],
        custom_fields=meta.get("custom_fields") or {},
    )

    return JiraStory(
        key=key,
        project=data.get("project") or "SCRUM",
        summary=data.get("summary") or "Mock story",
        description=data.get("description"),
        issue_type=data.get("issue_type") or "Story",
        status=data.get("status") or "To Do",
        priority=data.get("priority"),
        reporter=_user(data.get("reporter")),
        assignee=_user(data.get("assignee")),
        creator=_user(data.get("creator")),
        sprint=sprint,
        epic=data.get("epic"),
        story_points=data.get("story_points"),
        comments=comments,
        attachments=[],
        linked_issues=linked,
        metadata=metadata,
        created=data.get("created"),
        updated=data.get("updated") or _now(),
    )


def add_mock_comment(issue_key: str, message: str) -> None:
    with _lock:
        bucket = _comments.setdefault(issue_key, [])
        bucket.append({
            "id": f"mock-{len(bucket) + 1}",
            "author": {
                "account_id": "shift-left-bot",
                "display_name": "Shift-Left QA Bot",
                "email": "bot@shiftleft.qa",
                "active": True,
            },
            "body": message,
            "created": _now(),
            "updated": _now(),
        })
