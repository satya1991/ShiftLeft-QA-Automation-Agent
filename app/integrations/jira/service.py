from app.integrations.jira.client import JiraClient
from app.integrations.jira.constants import JIRA_FIELDS
from app.models.jira import (
    JiraAttachment,
    JiraComment,
    JiraLinkedIssue,
    JiraMetadata,
    JiraSprint,
    JiraStory,
    JiraUser,
)


class JiraService:
    """
    Business operations related to Jira.
    Converts raw Jira REST responses into application domain models.
    """

    def __init__(self):
        self.client = JiraClient()

    def get_projects(self):
        """
        Returns all Jira projects visible to the authenticated user.
        """
        return self.client.get("/rest/api/3/project")

    def _build_user(self, user_data):
        if not user_data:
            return None

        return JiraUser(
            account_id=user_data.get("accountId"),
            display_name=user_data.get("displayName"),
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
        """
        Search Jira issues using JQL.
        """

        response = self.client.post(
              "/rest/api/3/search/jql",
              json={
              "jql": jql,
              "maxResults": 100,
              "fields": [
                  "summary",
                  "description",
                  "status",
                  "priority",
                  "issuetype",
                  "project",
                  "reporter",
                  "assignee",
                  "creator",
                  "created",
                  "updated",
                  "attachment",
                  "comment",
                  "issuelinks",
                  "labels",
                  "components",
                  "fixVersions",
                  "versions",
                  JIRA_FIELDS["story_points"],
                  JIRA_FIELDS["sprint"],
                ],

              },
         )
        
        print("=" * 80)
        print(response)
        print("=" * 80)

        issues = response.get("issues", [])
        stories = []

        for issue in issues:
            fields = issue.get("fields", {})

            sprint = None
            sprint_data = fields.get(JIRA_FIELDS["sprint"])

            if sprint_data:
                if isinstance(sprint_data, list):
                    if sprint_data:
                        sprint = self._build_sprint(sprint_data[0])
                else:
                    sprint = self._build_sprint(sprint_data)

            metadata = JiraMetadata(
                labels=fields.get("labels", []),
                components=[
                    component.get("name")
                    for component in fields.get("components", [])
                ],
                fix_versions=[
                    version.get("name")
                    for version in fields.get("fixVersions", [])
                ],
                affected_versions=[
                    version.get("name")
                    for version in fields.get("versions", [])
                ],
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
        """
        Fetch a Jira issue and convert it into a JiraStory model.
        """

        issue = self.client.get(f"/rest/api/3/issue/{issue_key}")

        fields = issue.get("fields", {})

        sprint = None
        sprint_field = JIRA_FIELDS["sprint"]
        sprint_data = fields.get(sprint_field)

        if sprint_data:
            if isinstance(sprint_data, list):
                if sprint_data:
                    sprint = self._build_sprint(sprint_data[0])
            else:
                sprint = self._build_sprint(sprint_data)

        attachments = [
            JiraAttachment(
                id=attachment.get("id"),
                filename=attachment.get("filename"),
                url=attachment.get("content"),
                content_type=attachment.get("mimeType"),
                size=attachment.get("size"),
                author=self._build_user(attachment.get("author")),
                created=attachment.get("created"),
            )
            for attachment in fields.get("attachment", [])
        ]

        comments = [
            JiraComment(
                id=comment.get("id"),
                author=self._build_user(comment.get("author")),
                body=comment.get("body", ""),
                created=comment.get("created"),
                updated=comment.get("updated"),
            )
            for comment in fields.get("comment", {}).get("comments", [])
        ]

        linked_issues = []

        for link in fields.get("issuelinks", []):

            linked_issue = link.get("outwardIssue") or link.get("inwardIssue")

            if not linked_issue:
                continue

            linked_issues.append(
                JiraLinkedIssue(
                    key=linked_issue.get("key"),
                    summary=linked_issue.get("fields", {}).get("summary"),
                    issue_type=linked_issue.get("fields", {})
                    .get("issuetype", {})
                    .get("name"),
                    status=linked_issue.get("fields", {})
                    .get("status", {})
                    .get("name"),
                    relationship=link.get("type", {}).get("name"),
                )
            )

        metadata = JiraMetadata(
            labels=fields.get("labels", []),
            components=[
                component.get("name")
                for component in fields.get("components", [])
            ],
            fix_versions=[
                version.get("name")
                for version in fields.get("fixVersions", [])
            ],
            affected_versions=[
                version.get("name")
                for version in fields.get("versions", [])
            ],
            custom_fields={},
        )

        description = None

        if fields.get("description"):
            description = str(fields["description"])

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
                if fields.get("resolution")
                else None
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