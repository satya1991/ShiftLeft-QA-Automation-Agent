import logging

from app.core.config import settings
from app.integrations.jira.client import JiraClient
from app.integrations.jira.constants import JIRA_FIELDS
from app.integrations.jira.mock_store import add_mock_comment, get_mock_story
from app.models.jira import (
    JiraAttachment,
    JiraComment,
    JiraLinkedIssue,
    JiraMetadata,
    JiraSprint,
    JiraStory,
    JiraUser,
)

logger = logging.getLogger(__name__)


def _adf_to_plain(body) -> str:
    if body is None:
        return ""
    if isinstance(body, str):
        return body
    if isinstance(body, dict):
        parts: list[str] = []

        def walk(node) -> None:
            if isinstance(node, dict):
                if node.get("type") == "text" and node.get("text"):
                    parts.append(str(node["text"]))
                for child in node.get("content") or []:
                    walk(child)
            elif isinstance(node, list):
                for child in node:
                    walk(child)

        walk(body)
        return "\n".join(parts).strip() if parts else ""
    return str(body)


class JiraService:

    def __init__(self):
        self.client = JiraClient()

    def get_projects(self):
        if settings.JIRA_USE_MOCK:
            return [{"key": "SCRUM", "name": "ShiftLeft QA Platform (mock)"}]
        return self.client.get("/rest/api/3/project")

    def add_comment(self, issue_key: str, message: str) -> None:
        if settings.JIRA_USE_MOCK:
            add_mock_comment(issue_key, message)
            logger.info("[mock-jira] comment on %s: %s", issue_key, message[:120])
            return
        try:
            self.client.add_comment(issue_key, message)
        except Exception:
            logger.warning("Failed to add Jira comment to %s", issue_key)

    def create_story(
        self,
        *,
        project_key: str,
        summary: str,
        description: str,
        issue_type: str = "Story",
        labels: list[str] | None = None,
        priority: str | None = "High",
    ) -> dict:
        if settings.JIRA_USE_MOCK:
            key = f"{project_key}-MOCK"
            add_mock_comment(key, f"[created mock] {summary}")
            return {"key": key, "id": "mock", "self": None}
        return self.client.create_issue(
            project_key=project_key,
            summary=summary,
            description=description,
            issue_type=issue_type,
            labels=labels,
            priority=priority,
        )

    def transition_issue(self, issue_key: str, target_status: str) -> None:
        try:
            transitions = self.client.get_transitions(issue_key)
            for t in transitions:
                if t.get("name", "").lower() == target_status.lower():
                    self.client.transition_issue(issue_key, t["id"])
                    return
            logger.warning("Transition '%s' not found for %s", target_status, issue_key)
        except Exception:
            logger.warning("Failed to transition %s to '%s'", issue_key, target_status)

    def _build_user(self, user_data):
        if not user_data:
            return None
        return JiraUser(
            account_id=user_data.get("accountId"),
            display_name=user_data.get("displayName") or "Unknown",
            email=user_data.get("emailAddress"),
            active=user_data.get("active"),
        )

    def _build_sprint(self, sprint_data):
        if not sprint_data:
            return None
        return JiraSprint(
            id=str(sprint_data.get("id")) if sprint_data.get("id") else None,
            name=sprint_data.get("name"),
            state=sprint_data.get("state"),
            start_date=sprint_data.get("startDate"),
            end_date=sprint_data.get("endDate"),
            goal=sprint_data.get("goal"),
        )

    def search_stories(self, jql: str) -> list[JiraStory]:
        response = self.client.post(
            "/rest/api/3/search/jql",
            json={
                "jql": jql,
                "maxResults": 100,
                "fields": [
                    "summary", "description", "status", "priority",
                    "issuetype", "project", "reporter", "assignee",
                    "creator", "created", "updated", "attachment",
                    "comment", "issuelinks", "labels", "components",
                    "fixVersions", "versions",
                    JIRA_FIELDS["story_points"],
                    JIRA_FIELDS["sprint"],
                ],
            },
        )

        issues = response.get("issues", [])
        stories = []

        for issue in issues:
            fields = issue.get("fields", {})

            sprint = None
            sprint_data = fields.get(JIRA_FIELDS["sprint"])
            if sprint_data:
                if isinstance(sprint_data, list) and sprint_data:
                    sprint = self._build_sprint(sprint_data[0])
                elif isinstance(sprint_data, dict):
                    sprint = self._build_sprint(sprint_data)

            metadata = JiraMetadata(
                labels=fields.get("labels", []),
                components=[c.get("name") for c in fields.get("components", [])],
                fix_versions=[v.get("name") for v in fields.get("fixVersions", [])],
                affected_versions=[v.get("name") for v in fields.get("versions", [])],
                custom_fields={},
            )

            stories.append(
                JiraStory(
                    key=issue["key"],
                    project=fields["project"]["name"],
                    summary=fields["summary"],
                    description=None,
                    issue_type=fields["issuetype"]["name"],
                    status=fields["status"]["name"],
                    priority=(fields.get("priority") or {}).get("name"),
                    resolution=None,
                    reporter=self._build_user(fields.get("reporter")),
                    assignee=self._build_user(fields.get("assignee")),
                    creator=self._build_user(fields.get("creator")),
                    sprint=sprint,
                    epic=None,
                    story_points=fields.get(JIRA_FIELDS["story_points"]),
                    comments=[],
                    attachments=[],
                    linked_issues=[],
                    metadata=metadata,
                    created=fields.get("created"),
                    updated=fields.get("updated"),
                )
            )

        return stories

    def get_story(self, issue_key: str) -> JiraStory:
        if settings.JIRA_USE_MOCK:
            return get_mock_story(issue_key)

        issue = self.client.get(f"/rest/api/3/issue/{issue_key}")
        fields = issue.get("fields", {})

        sprint = None
        sprint_data = fields.get(JIRA_FIELDS["sprint"])
        if sprint_data:
            if isinstance(sprint_data, list) and sprint_data:
                sprint = self._build_sprint(sprint_data[0])
            elif isinstance(sprint_data, dict):
                sprint = self._build_sprint(sprint_data)

        attachments = [
            JiraAttachment(
                id=a.get("id"),
                filename=a.get("filename"),
                url=a.get("content"),
                content_type=a.get("mimeType"),
                size=a.get("size"),
                author=self._build_user(a.get("author")),
                created=a.get("created"),
            )
            for a in fields.get("attachment", [])
        ]

        comments = [
            JiraComment(
                id=c.get("id"),
                author=self._build_user(c.get("author")),
                body=_adf_to_plain(c.get("body")),
                created=c.get("created"),
                updated=c.get("updated"),
            )
            for c in fields.get("comment", {}).get("comments", [])
        ]

        linked_issues = []
        for link in fields.get("issuelinks", []):
            linked = link.get("outwardIssue") or link.get("inwardIssue")
            if not linked:
                continue
            linked_issues.append(
                JiraLinkedIssue(
                    key=linked.get("key"),
                    summary=linked.get("fields", {}).get("summary"),
                    issue_type=linked.get("fields", {}).get("issuetype", {}).get("name"),
                    status=linked.get("fields", {}).get("status", {}).get("name"),
                    relationship=link.get("type", {}).get("name"),
                )
            )

        metadata = JiraMetadata(
            labels=fields.get("labels", []),
            components=[c.get("name") for c in fields.get("components", [])],
            fix_versions=[v.get("name") for v in fields.get("fixVersions", [])],
            affected_versions=[v.get("name") for v in fields.get("versions", [])],
            custom_fields={},
        )

        description = _adf_to_plain(fields.get("description")) or None

        return JiraStory(
            key=issue["key"],
            project=fields["project"]["name"],
            summary=fields["summary"],
            description=description,
            issue_type=fields["issuetype"]["name"],
            status=fields["status"]["name"],
            priority=(fields.get("priority") or {}).get("name"),
            resolution=(
                fields.get("resolution", {}).get("name")
                if fields.get("resolution") else None
            ),
            reporter=self._build_user(fields.get("reporter")),
            assignee=self._build_user(fields.get("assignee")),
            creator=self._build_user(fields.get("creator")),
            sprint=sprint,
            epic=None,
            story_points=fields.get(JIRA_FIELDS["story_points"]),
            comments=comments,
            attachments=attachments,
            linked_issues=linked_issues,
            metadata=metadata,
            created=fields.get("created"),
            updated=fields.get("updated"),
        )
