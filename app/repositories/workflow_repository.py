from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workflow import Workflow


class WorkflowRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, workflow: Workflow) -> Workflow:
        self.db.add(workflow)
        self.db.commit()
        self.db.refresh(workflow)
        return workflow

    def find_by_id(self, workflow_id: int) -> Workflow | None:
        stmt = select(Workflow).where(Workflow.id == workflow_id)
        return self.db.scalar(stmt)

    def find_all(self) -> list[Workflow]:
        stmt = select(Workflow)
        return list(self.db.scalars(stmt).all())

    def update(self, workflow: Workflow) -> Workflow:
        self.db.commit()
        self.db.refresh(workflow)
        return workflow

    def delete(self, workflow: Workflow) -> None:
        self.db.delete(workflow)
        self.db.commit()