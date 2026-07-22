from app.models.workflow import Workflow
from app.repositories.workflow_repository import WorkflowRepository


class WorkflowService:
    def __init__(self, repository: WorkflowRepository):
        self.repository = repository

    def create_workflow(
        self,
        workflow_name: str,
        description: str | None = None,
    ) -> Workflow:
        workflow = Workflow(
            workflow_name=workflow_name,
            description=description,
        )

        return self.repository.create(workflow)

    def get_workflow(self, workflow_id: int) -> Workflow | None:
        return self.repository.find_by_id(workflow_id)

    def get_all_workflows(self) -> list[Workflow]:
        return self.repository.find_all()

    def update_workflow(self, workflow: Workflow) -> Workflow:
        return self.repository.update(workflow)

    def delete_workflow(self, workflow: Workflow) -> None:
        self.repository.delete(workflow)