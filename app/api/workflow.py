from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_workflow_service
from app.models.workflow_response import WorkflowResponse
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.get("/", response_model=list[WorkflowResponse])
def get_workflows(service: WorkflowService = Depends(get_workflow_service)):
    return service.get_all_workflows()


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: int, service: WorkflowService = Depends(get_workflow_service)):
    workflow = service.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


@router.delete("/{workflow_id}", status_code=204)
def delete_workflow(workflow_id: int, service: WorkflowService = Depends(get_workflow_service)):
    workflow = service.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    service.delete_workflow(workflow)
