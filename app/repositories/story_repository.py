from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.story import Story

class StoryRepository:
    def __init__(self,db:Session):
        self.db=db

    def find_by_key(self,jira_key:str)->Story|None:
        stmt=select(Story).where(Story.jira_key==jira_key)
        return self.db.scalar(stmt)

    def find_all(self)->list[Story]:
        stmt=select(Story)
        return list(self.db.scalars(stmt).all())

    def create(self,story:Story)->Story:
        self.db.add(story)
        self.db.commit()
        self.db.refresh(story)
        return story

    def update(self,story:Story)->Story:
        existing=self.find_by_key(story.jira_key)

        if existing:
            existing.project=story.project
            existing.summary=story.summary
            existing.description=story.description
            existing.issue_type = story.issue_type
            existing.status = story.status
            existing.priority = story.priority
            existing.reporter = story.reporter
            existing.assignee = story.assignee
            existing.creator = story.creator
            existing.sprint = story.sprint
            existing.story_points = story.story_points
            existing.created = story.created
            existing.updated = story.updated
            existing.last_synced = story.last_synced

            return self.update(existing)

        return self.create(story)

    def delete(self,jira_key:str)-> bool:
        story=self.find_by_key(jira_key)

        if not story:
            return False

        self.db.delete(story)
        self.db.commit()
        return True   
        