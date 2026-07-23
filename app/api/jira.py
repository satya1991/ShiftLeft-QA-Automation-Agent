from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.integrations.jira.service import JiraService
from app.models.jira import JiraStory
from app.schemas.jira_create import CreateJiraStoryRequest, CreateJiraStoryResponse

router = APIRouter(prefix="/jira", tags=["Jira"])

jira_service = JiraService()


@router.get("/search", response_model=list[JiraStory])
def search_stories(jql: str):
    try:
        return jira_service.search_stories(jql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects")
def get_projects():
    try:
        return jira_service.get_projects()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stories", response_model=CreateJiraStoryResponse, status_code=201)
def create_story(body: CreateJiraStoryRequest):
    try:
        created = jira_service.create_story(
            project_key=body.project_key,
            summary=body.summary,
            description=body.description,
            issue_type=body.issue_type,
            labels=body.labels,
            priority=body.priority,
        )
        key = created.get("key") or ""
        base = (settings.JIRA_BASE_URL or "").rstrip("/")
        return CreateJiraStoryResponse(
            key=key,
            id=str(created.get("id")) if created.get("id") else None,
            url=f"{base}/browse/{key}" if base and key else None,
            project_key=body.project_key,
            summary=body.summary,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stories/{issue_key}", response_model=JiraStory)
def get_story(issue_key: str):
    try:
        return jira_service.get_story(issue_key)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
