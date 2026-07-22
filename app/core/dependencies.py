from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.integrations.jira.service import JiraService
from app.repositories.story_repository import StoryRepository
from app.services.story_service import StoryService
from app.repositories.workflow_repository import WorkflowRepository
from app.services.workflow_service import WorkflowService

def get_jira_service()->JiraService:
    return JiraService()

def get_story_repository(
        db:Session=Depends(get_db),
)->StoryRepository:
    return StoryRepository(db)

def get_story_service(
        jira_service:JiraService=Depends(get_jira_service),
        story_repository:StoryRepository=Depends(get_story_repository)
)->StoryService:
    return StoryService(
        jira_service=jira_service,
        story_repository=story_repository
    )

def get_workflow_repository(
    db: Session = Depends(get_db),
) -> WorkflowRepository:
    return WorkflowRepository(db)


def get_workflow_service(
    repository: WorkflowRepository = Depends(get_workflow_repository),
) -> WorkflowService:
    return WorkflowService(repository)

