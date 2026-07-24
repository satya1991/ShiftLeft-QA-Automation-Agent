from pydantic import BaseModel, Field
from datetime import datetime


class JiraUser(BaseModel):
    account_id: str | None = None
    display_name: str
    email: str | None = None
    active: bool | None = None


class JiraProject(BaseModel):
    id: str
    key: str
    name: str
    project_type: str | None = None


class JiraSprint(BaseModel):
    id: str | None = None
    name: str
    state: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    goal: str | None = None


class JiraAttachment(BaseModel):
    id: str | None = None
    filename: str
    url: str | None = None
    content_type: str | None = None
    size: int | None = None
    author: JiraUser | None = None
    created: str | None = None


class JiraComment(BaseModel):
    id: str | None = None
    author: JiraUser | None = None
    body: str
    created: str | None = None
    updated: str | None = None


class JiraTransition(BaseModel):
    id: str
    name: str


class JiraLinkedIssue(BaseModel):
    key: str
    summary: str | None = None
    issue_type: str | None = None
    status: str | None = None
    relationship: str | None = None


class JiraMetadata(BaseModel):
    labels: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    fix_versions: list[str] = Field(default_factory=list)
    affected_versions: list[str] = Field(default_factory=list)
    custom_fields: dict[str, object] = Field(default_factory=dict)


class JiraStory(BaseModel):
    key: str
    project: str
    summary: str
    description: str | None = None
    issue_type: str
    status: str
    priority: str | None = None
    resolution: str | None = None
    reporter: JiraUser | None = None
    assignee: JiraUser | None = None
    creator: JiraUser | None = None
    sprint: JiraSprint | None = None
    epic: str | None = None
    story_points: int | None = None
    comments: list[JiraComment] = Field(default_factory=list)
    attachments: list[JiraAttachment] = Field(default_factory=list)
    linked_issues: list[JiraLinkedIssue] = Field(default_factory=list)
    metadata: JiraMetadata = Field(default_factory=JiraMetadata)
    created: datetime | None = None
    updated: datetime | None = None
