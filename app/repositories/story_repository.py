from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.story import Story


class StoryRepository:

    def __init__(self, db: Session):
        self.db = db

    def find_by_key(self, jira_key: str) -> Story | None:
        stmt = select(Story).where(Story.jira_key == jira_key)
        return self.db.scalar(stmt)

    def find_all(self) -> list[Story]:
        stmt = select(Story)
        return list(self.db.scalars(stmt).all())

    def create(self, story: Story) -> Story:
        self.db.add(story)
        self.db.commit()
        self.db.refresh(story)
        return story

    def update(self, existing: Story, incoming: Story) -> Story:
        existing.project = incoming.project
        existing.summary = incoming.summary
        existing.description = incoming.description
        existing.issue_type = incoming.issue_type
        existing.status = incoming.status
        existing.priority = incoming.priority
        existing.reporter = incoming.reporter
        existing.assignee = incoming.assignee
        existing.creator = incoming.creator
        existing.sprint = incoming.sprint
        existing.story_points = incoming.story_points
        existing.created = incoming.created
        existing.updated = incoming.updated
        existing.last_synced = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(existing)
        return existing

    def upsert(self, story: Story) -> Story:
        existing = self.find_by_key(story.jira_key)
        if existing:
            return self.update(existing, story)
        return self.create(story)

    def delete(self, jira_key: str) -> bool:
        story = self.find_by_key(jira_key)
        if not story:
            return False
        self.db.delete(story)
        self.db.commit()
        return True
