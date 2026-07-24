from datetime import datetime
from pydantic import BaseModel, ConfigDict


class WorkflowResponse(BaseModel):
    id: int
    workflow_name: str
    description: str | None
    status: str
    thread_id: str | None
    jira_key: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
