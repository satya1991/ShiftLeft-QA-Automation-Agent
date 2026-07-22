from datetime import datetime, timezone

from app.integrations.jira.service import JiraService
from app.models.story import Story
from app.repositories.story_repository import StoryRepository


class StoryService:

    def __init__(
        self,
        jira_service: JiraService,
        story_repository: StoryRepository,
    ):
        self.jira_service = jira_service
        self.story_repository = story_repository

    def sync_stories(self, jql: str) -> list[Story]:

        jira_stories = self.jira_service.search_stories(jql)

        saved_stories: list[Story] = []

        for jira_story in jira_stories:

            story = Story(
                jira_key=jira_story.key,
                project=jira_story.project,
                summary=jira_story.summary,
                description=jira_story.description,
                issue_type=jira_story.issue_type,
                status=jira_story.status,
                priority=jira_story.priority,
                reporter=(
                    jira_story.reporter.display_name
                    if jira_story.reporter
                    else None
                ),
                assignee=(
                    jira_story.assignee.display_name
                    if jira_story.assignee
                    else None
                ),
                creator=(
                    jira_story.creator.display_name
                    if jira_story.creator
                    else None
                ),
                sprint=(
                    jira_story.sprint.name
                    if jira_story.sprint
                    else None
                ),
                story_points=jira_story.story_points,
                created=jira_story.created,
                updated=jira_story.updated,
                last_synced=datetime.now(timezone.utc),
            )

            saved_story = self.story_repository.upsert(story)

            saved_stories.append(saved_story)

        return saved_stories