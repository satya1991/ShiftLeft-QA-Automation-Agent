from fastapi import APIRouter, HTTPException
import traceback

from app.integrations.jira.service import JiraService
from app.models.jira import JiraStory

router = APIRouter(
    prefix="/jira",
    tags=["Jira"]
)

jira_service = JiraService()


@router.get("/search", response_model=list[JiraStory])
def search_stories(jql: str):
    try:
        return jira_service.search_stories(jql)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.get("/projects")
def get_projects():
    try:
        return jira_service.get_projects()
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.get(
    "/stories/{issue_key}",
    response_model=JiraStory
)
def get_story(issue_key: str):
    try:
        return jira_service.get_story(issue_key)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )