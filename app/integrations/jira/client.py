import base64
import httpx

from app.core.config import settings


class JiraClient:

    def __init__(self):
        credentials = f"{settings.JIRA_EMAIL}:{settings.JIRA_API_TOKEN}"
        encoded = base64.b64encode(credentials.encode()).decode()

        self.client = httpx.Client(
            base_url=settings.JIRA_BASE_URL,
            timeout=30.0,
            headers={
                "Authorization": f"Basic {encoded}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )

    def get(self, endpoint: str, params: dict | None = None):
        response = self.client.get(endpoint, params=params)
        response.raise_for_status()
        return response.json()

    def post(self, endpoint: str, json: dict):
        response = self.client.post(endpoint, json=json)
        response.raise_for_status()
        return response.json()

    def add_comment(self, issue_key: str, body: str) -> dict:
        return self.post(
            f"/rest/api/3/issue/{issue_key}/comment",
            json={
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": body}],
                        }
                    ],
                }
            },
        )

    def create_issue(
        self,
        *,
        project_key: str,
        summary: str,
        description: str,
        issue_type: str = "Story",
        labels: list[str] | None = None,
        priority: str | None = None,
    ) -> dict:
        """Create a Jira issue. Description is plain text converted to ADF paragraphs."""
        paragraphs = []
        for block in (description or "").split("\n"):
            paragraphs.append({
                "type": "paragraph",
                "content": [{"type": "text", "text": block}] if block.strip() else [],
            })
        if not paragraphs:
            paragraphs = [{"type": "paragraph", "content": []}]

        fields: dict = {
            "project": {"key": project_key},
            "summary": summary,
            "issuetype": {"name": issue_type},
            "description": {
                "type": "doc",
                "version": 1,
                "content": paragraphs,
            },
        }
        if labels:
            fields["labels"] = labels
        if priority:
            fields["priority"] = {"name": priority}

        return self.post("/rest/api/3/issue", json={"fields": fields})

    def get_transitions(self, issue_key: str) -> list[dict]:
        resp = self.get(f"/rest/api/3/issue/{issue_key}/transitions")
        return resp.get("transitions", [])

    def transition_issue(self, issue_key: str, transition_id: str) -> None:
        self.post(
            f"/rest/api/3/issue/{issue_key}/transitions",
            json={"transition": {"id": transition_id}},
        )
