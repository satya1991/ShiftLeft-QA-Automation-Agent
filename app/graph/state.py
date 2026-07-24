from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class WorkflowState(TypedDict):
    workflow_id: int | None
    story_id: int | None
    thread_id: str | None

    jira_key: str | None
    project_key: str | None

    user_prompt: str | None

    retrieved_context: str | None
    context_analysis: dict[str, Any] | None

    locator_contract: dict[str, Any] | None

    bdd_test_cases: list[dict[str, Any]]
    test_plan: dict[str, Any] | None

    dev_guidelines: dict[str, Any] | None

    human_approved: bool
    human_feedback: str | None
    feature_developed: bool
    feature_package_uploaded: bool
    feature_package_path: str | None
    feature_package_name: str | None
    # Durable pointer to the package that was last validated (survives bug-fix reset)
    last_tested_package_path: str | None
    last_tested_package_name: str | None

    qa_docker_image: str | None
    qa_container_id: str | None
    qa_container_name: str | None
    qa_host_port: int | None
    qa_container_port: int | None
    qa_base_url: str | None
    qa_env_ready: bool
    qa_env_source: str | None
    qa_process_pid: int | None

    bug_fixed: bool
    automation_approved: bool

    automation_code: dict[str, Any] | None

    validation_report: dict[str, Any] | None
    validation_passed: bool

    failure_analysis: dict[str, Any] | None

    execution_status: str
    current_node: str | None
    retry_count: int
    error_message: str | None

    messages: Annotated[list, add_messages]
