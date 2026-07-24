from pydantic import BaseModel, ConfigDict
from datetime import datetime


class StoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    jira_key: str
    project: str
    summary: str
    description: str | None
    issue_type: str | None
    status: str | None
    priority: str | None
    reporter: str | None
    assignee: str | None
    creator: str | None
    sprint: str | None
    story_points: float | None
    created: datetime | None
    updated: datetime | None
    last_synced: datetime


class StorySyncResponse(BaseModel):
    count: int
    stories: list[StoryResponse]
