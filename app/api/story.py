from fastapi import APIRouter, Depends

from app.core.dependencies import get_story_service
from app.models.story_response import StorySyncResponse
from app.services.story_service import StoryService

router = APIRouter(prefix="/stories", tags=["Stories"])


@router.post("/sync", response_model=StorySyncResponse)
def sync_stories(jql: str, service: StoryService = Depends(get_story_service)):
    stories = service.sync_stories(jql)
    return StorySyncResponse(count=len(stories), stories=stories)
