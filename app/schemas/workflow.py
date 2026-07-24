from typing import Any

from pydantic import BaseModel, Field


class WorkflowStartRequest(BaseModel):
    jira_key: str
    project_key: str = ""
    user_prompt: str = ""


class WorkflowStartResponse(BaseModel):
    thread_id: str
    workflow_id: int | None = None
    jira_key: str
    status: str


class PendingReviewSummary(BaseModel):
    thread_id: str
    jira_key: str | None
    status: str
    gate: str = "approval"
    context_analysis: dict[str, Any] | None = None
    created_at: str | None = None


class PendingReviewDetail(BaseModel):
    thread_id: str
    jira_key: str | None
    project_key: str | None
    status: str
    gate: str = "approval"
    context_analysis: dict[str, Any] | None = None
    locator_contract: dict[str, Any] | None = None
    bdd_test_cases: list[dict[str, Any]] = Field(default_factory=list)
    test_plan: dict[str, Any] | None = None
    dev_guidelines: dict[str, Any] | None = None
    automation_code: dict[str, Any] | None = None
    feature_package_uploaded: bool = False
    feature_package_name: str | None = None
    failure_analysis: dict[str, Any] | None = None
    validation_report: dict[str, Any] | None = None
    human_feedback: str | None = None
    qa_env_ready: bool = False
    qa_base_url: str | None = None
    qa_docker_image: str | None = None
    qa_env_source: str | None = None


class ReviewApprovalRequest(BaseModel):
    locator_contract: dict[str, Any] | None = None
    bdd_test_cases: list[dict[str, Any]] | None = None
    feedback: str = ""


class ReviewChangesRequest(BaseModel):
    feedback: str = Field(..., min_length=1, description="Instructions for the QA Test Architect rewrite")


class HumanGateConfirmRequest(BaseModel):
    feedback: str = ""


class AutomationReviewRequest(BaseModel):
    feedback: str = ""
    automation_code: dict[str, Any] | None = None


class FeatureUploadResponse(BaseModel):
    thread_id: str
    uploaded: bool
    filename: str


class QAEnvironmentRequest(BaseModel):
    """Register a runnable QA target for Playwright validation."""
    docker_image: str | None = None
    container_port: int | None = None
    qa_base_url: str | None = None
    use_demo_image: bool = False


class QAEnvironmentResponse(BaseModel):
    thread_id: str
    qa_env_ready: bool
    qa_base_url: str | None = None
    qa_docker_image: str | None = None
    qa_container_id: str | None = None
    qa_env_source: str | None = None


class JiraTicketStatusResponse(BaseModel):
    key: str
    summary: str
    status: str
    priority: str | None = None
    issue_type: str | None = None
    assignee: str | None = None  # stage owner (agent / HITL role)
    jira_assignee: str | None = None  # real Atlassian assignee
    reporter: str | None = None
    updated: str | None = None
    url: str | None = None
    workflow_status: str | None = None
    current_stage: str | None = None
    recent_comments: list[dict[str, Any]] = Field(default_factory=list)
    source: str = "live"  # live | mock
    notice: str | None = None


class WorkflowResultResponse(BaseModel):
    thread_id: str
    jira_key: str | None
    project_key: str | None = None
    status: str
    context_analysis: dict[str, Any] | None = None
    locator_contract: dict[str, Any] | None = None
    bdd_test_cases: list[dict[str, Any]] = Field(default_factory=list)
    test_plan: dict[str, Any] | None = None
    dev_guidelines: dict[str, Any] | None = None
    feature_package_uploaded: bool = False
    feature_package_name: str | None = None
    human_feedback: str | None = None
    automation_code: dict[str, Any] | None = None
    validation_report: dict[str, Any] | None = None
    failure_analysis: dict[str, Any] | None = None
    lifecycle: list[dict[str, Any]] = Field(default_factory=list)
    state_available: bool = True
    notice: str | None = None
