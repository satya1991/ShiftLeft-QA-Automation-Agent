from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from app.core.dependencies import get_workflow_service
from app.schemas.workflow import (
    AutomationReviewRequest,
    FeatureUploadResponse,
    HumanGateConfirmRequest,
    JiraTicketStatusResponse,
    PendingReviewDetail,
    PendingReviewSummary,
    QAEnvironmentRequest,
    QAEnvironmentResponse,
    ReviewApprovalRequest,
    ReviewChangesRequest,
    WorkflowResultResponse,
    WorkflowStartRequest,
    WorkflowStartResponse,
)
from app.services.playwright_runner import get_artifact_path
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/api", tags=["QA Workflow"])


@router.post("/workflows/start", response_model=WorkflowStartResponse, status_code=201)
def start_workflow(
    body: WorkflowStartRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        result = service.start_workflow(
            jira_key=body.jira_key,
            project_key=body.project_key,
            user_prompt=body.user_prompt,
        )
        return WorkflowStartResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/pending-reviews", response_model=list[PendingReviewSummary])
def get_pending_reviews(service: WorkflowService = Depends(get_workflow_service)):
    return service.get_pending_reviews()


@router.get("/pending-reviews/{thread_id}", response_model=PendingReviewDetail)
def get_review_detail(
    thread_id: str,
    service: WorkflowService = Depends(get_workflow_service),
):
    detail = service.get_review_detail(thread_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return PendingReviewDetail(**detail)


@router.post("/approve-review/{thread_id}")
def approve_review(
    thread_id: str,
    body: ReviewApprovalRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return service.approve_review(
            thread_id=thread_id,
            locator_contract=body.locator_contract,
            bdd_test_cases=body.bdd_test_cases,
            feedback=body.feedback,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/request-review-changes/{thread_id}")
def request_review_changes(
    thread_id: str,
    body: ReviewChangesRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return service.request_review_changes(
            thread_id=thread_id,
            feedback=body.feedback,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/workflows/{thread_id}/dev-package")
def download_dev_package(
    thread_id: str,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        content, filename = service.get_dev_package(thread_id)
        return Response(
            content=content,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post(
    "/workflows/{thread_id}/upload-feature",
    response_model=FeatureUploadResponse,
)
async def upload_feature_package(
    thread_id: str,
    file: UploadFile = File(...),
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        content = await file.read()
        result = service.upload_feature_package(
            thread_id=thread_id,
            filename=file.filename or "feature-package.zip",
            content=content,
        )
        return FeatureUploadResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post(
    "/workflows/{thread_id}/qa-environment",
    response_model=QAEnvironmentResponse,
)
def register_qa_environment(
    thread_id: str,
    body: QAEnvironmentRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        result = service.register_qa_environment(
            thread_id,
            docker_image=body.docker_image,
            container_port=body.container_port,
            qa_base_url=body.qa_base_url,
            use_demo_image=body.use_demo_image,
        )
        return QAEnvironmentResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/confirm-feature-dev/{thread_id}")
def confirm_feature_development(
    thread_id: str,
    body: HumanGateConfirmRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return service.confirm_feature_development(
            thread_id=thread_id,
            feedback=body.feedback,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/approve-automation/{thread_id}")
def approve_automation_review(
    thread_id: str,
    body: AutomationReviewRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return service.approve_automation_review(
            thread_id=thread_id,
            feedback=body.feedback,
            automation_code=body.automation_code,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/confirm-bug-fix/{thread_id}")
def confirm_bug_fix(
    thread_id: str,
    body: HumanGateConfirmRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return service.confirm_bug_fix(
            thread_id=thread_id,
            feedback=body.feedback,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/reroute-validation-failures/{thread_id}")
def reroute_validation_failures(
    thread_id: str,
    body: HumanGateConfirmRequest,
    service: WorkflowService = Depends(get_workflow_service),
):
    """Restart bug-fix loop at Developer Guideline using failed validation cases."""
    try:
        return service.reroute_validation_failures(
            thread_id=thread_id,
            feedback=body.feedback,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/workflows/{thread_id}/result", response_model=WorkflowResultResponse)
def get_workflow_result(
    thread_id: str,
    service: WorkflowService = Depends(get_workflow_service),
):
    result = service.get_workflow_result(thread_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Workflow result not found")
    return WorkflowResultResponse(**result)


@router.get("/workflows/{thread_id}/artifacts/{filename}")
def get_validation_artifact(thread_id: str, filename: str):
    """Serve a Playwright screenshot / HTML snapshot captured during Validation."""
    path = get_artifact_path(thread_id, filename)
    if path is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    media = "text/html" if path.suffix.lower() in {".html", ".htm"} else None
    if path.suffix.lower() == ".png":
        media = "image/png"
    elif path.suffix.lower() in {".jpg", ".jpeg"}:
        media = "image/jpeg"
    return FileResponse(path, media_type=media, filename=path.name)


@router.get("/workflows/{thread_id}/jira-status", response_model=JiraTicketStatusResponse)
def get_workflow_jira_status(
    thread_id: str,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return JiraTicketStatusResponse(**service.get_jira_ticket_status(thread_id=thread_id))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/jira-status/{issue_key}", response_model=JiraTicketStatusResponse)
def get_jira_status_by_key(
    issue_key: str,
    service: WorkflowService = Depends(get_workflow_service),
):
    try:
        return JiraTicketStatusResponse(**service.get_jira_ticket_status(jira_key=issue_key))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
