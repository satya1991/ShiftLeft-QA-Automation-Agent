from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.integrations.jira.service import JiraService
from app.models.story_response import StorySyncResponse
from app.repositories.story_repository import StoryRepository
from app.services.story_service import StoryService

router = APIRouter(prefix="/stories", tags=["Stories"])


from app.core.dependencies import get_story_service

@router.post(
    "/sync",
    response_model=StorySyncResponse,
)
def sync_stories(
    jql: str,
    service: StoryService = Depends(get_story_service),
):
    stories = service.sync_stories(jql)

    return StorySyncResponse(
        count=len(stories),
        stories=stories,
    )