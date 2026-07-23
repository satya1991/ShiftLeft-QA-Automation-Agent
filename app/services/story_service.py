from datetime import datetime, timezone

from app.integrations.jira.service import JiraService
from app.models.story import Story
from app.repositories.story_repository import StoryRepository


class StoryService:

    def __init__(self, jira_service: JiraService, story_repository: StoryRepository):
        self.jira_service = jira_service
        self.story_repository = story_repository

    def sync_stories(self, jql: str) -> list[Story]:
        jira_stories = self.jira_service.search_stories(jql)
        saved: list[Story] = []

        for js in jira_stories:
            story = Story(
                jira_key=js.key,
                project=js.project,
                summary=js.summary,
                description=js.description,
                issue_type=js.issue_type,
                status=js.status,
                priority=js.priority,
                reporter=js.reporter.display_name if js.reporter else None,
                assignee=js.assignee.display_name if js.assignee else None,
                creator=js.creator.display_name if js.creator else None,
                sprint=js.sprint.name if js.sprint else None,
                story_points=js.story_points,
                created=js.created,
                updated=js.updated,
                last_synced=datetime.now(timezone.utc),
            )
            saved.append(self.story_repository.upsert(story))

        return saved
