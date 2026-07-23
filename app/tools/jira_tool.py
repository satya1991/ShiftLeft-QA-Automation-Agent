from app.integrations.jira.service import JiraService
from app.models.jira import JiraStory


class JiraTool:

    def __init__(self) -> None:
        self.jira_service = JiraService()

    def get_story(self, issue_key: str) -> JiraStory:
        return self.jira_service.get_story(issue_key)

    def get_projects(self) -> list[dict]:
        return self.jira_service.get_projects()

    def search_stories(self, jql: str) -> list[JiraStory]:
        return self.jira_service.search_stories(jql)
