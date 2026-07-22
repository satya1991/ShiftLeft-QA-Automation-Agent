from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class WorkflowState(TypedDict):
    workflow_id: int | None
    story_id: int | None

    jira_key: str | None
    project_key: str | None

    user_prompt: str | None

    retrieved_context: str | None

    requirement_analysis: str | None

    test_cases: list[str]

    automation_code: str | None

    validation_report: str | None

    execution_status: str

    messages: Annotated[list, add_messages]