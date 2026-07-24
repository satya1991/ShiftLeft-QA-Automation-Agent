import logging
import uuid
from typing import Any

from fastapi import HTTPException

from app.core.config import settings
from app.database.session import SessionLocal
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.graph import graph
from app.integrations.jira.service import JiraService
from app.models.workflow import Workflow
from app.repositories.workflow_repository import WorkflowRepository
from app.services.package_service import build_dev_package, save_feature_upload
from langgraph.types import Command

logger = logging.getLogger(__name__)

_HUMAN_WAIT_STATUSES = {
    WorkflowStatus.AWAITING_REVIEW,
    WorkflowStatus.AWAITING_FEATURE_DEV,
    WorkflowStatus.AWAITING_AUTOMATION_REVIEW,
    WorkflowStatus.AWAITING_BUG_FIX,
}


def _is_retryable_llm_error(exc: BaseException) -> bool:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    return (
        "ratelimit" in name
        or "rate_limit" in text
        or "rate limit" in text
        or "tokens per day" in text
        or "tpd" in text
        or "429" in text
        or "overloaded" in text
        or "service unavailable" in text
    )

_jira = JiraService()


def _adf_to_text(body: Any) -> str:
    if body is None:
        return ""
    if isinstance(body, str):
        return body
    if isinstance(body, dict):
        parts: list[str] = []

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                if node.get("type") == "text" and node.get("text"):
                    parts.append(str(node["text"]))
                for child in node.get("content") or []:
                    walk(child)
            elif isinstance(node, list):
                for child in node:
                    walk(child)

        walk(body)
        return " ".join(parts).strip()
    return str(body)


class WorkflowService:

    def __init__(self, repository: WorkflowRepository) -> None:
        self.repository = repository

    def _post_jira_comment(self, thread_id: str, message: str) -> None:
        try:
            snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
            jira_key = None
            if snapshot and snapshot.values:
                jira_key = snapshot.values.get("jira_key")
            if not jira_key:
                wf = self.repository.find_by_thread_id(thread_id)
                jira_key = wf.jira_key if wf else None
            if jira_key:
                _jira.add_comment(jira_key, message)
        except Exception:
            logger.warning("Failed to post HITL Jira comment for thread %s", thread_id)

    def _release_db(self) -> None:
        try:
            self.repository.db.commit()
        except Exception:
            try:
                self.repository.db.rollback()
            except Exception:
                pass

    def _set_workflow_status(self, thread_id: str, status: str) -> None:
        db = SessionLocal()
        try:
            repo = WorkflowRepository(db)
            workflow = repo.find_by_thread_id(thread_id)
            if workflow:
                workflow.status = status
                repo.update(workflow)
        except Exception:
            logger.exception("Failed to persist status %s for thread %s", status, thread_id)
            db.rollback()
        finally:
            db.close()

    def create_workflow(self, workflow_name: str, description: str | None = None) -> Workflow:
        workflow = Workflow(workflow_name=workflow_name, description=description)
        return self.repository.create(workflow)

    def get_workflow(self, workflow_id: int) -> Workflow | None:
        return self.repository.find_by_id(workflow_id)

    def get_all_workflows(self) -> list[Workflow]:
        return self.repository.find_all()

    def update_workflow(self, workflow: Workflow) -> Workflow:
        return self.repository.update(workflow)

    def delete_workflow(self, workflow: Workflow) -> None:
        self.repository.delete(workflow)

    def start_workflow(
        self, jira_key: str, project_key: str = "", user_prompt: str = "",
    ) -> dict[str, Any]:
        thread_id = str(uuid.uuid4())

        db_workflow = Workflow(
            workflow_name=f"qa-{jira_key}-{thread_id[:8]}",
            description=f"QA automation for {jira_key}",
            thread_id=thread_id,
            jira_key=jira_key,
            status=WorkflowStatus.PENDING,
        )
        db_workflow = self.repository.create(db_workflow)
        workflow_id = db_workflow.id
        self._release_db()

        initial_state: dict[str, Any] = {
            "workflow_id": workflow_id,
            "thread_id": thread_id,
            "jira_key": jira_key,
            "project_key": project_key,
            "user_prompt": user_prompt,
            "story_id": None,
            "retrieved_context": None,
            "context_analysis": None,
            "locator_contract": None,
            "bdd_test_cases": [],
            "test_plan": None,
            "dev_guidelines": None,
            "human_approved": False,
            "human_feedback": None,
            "feature_developed": False,
            "feature_package_uploaded": False,
            "feature_package_path": None,
            "feature_package_name": None,
            "last_tested_package_path": None,
            "last_tested_package_name": None,
            "qa_docker_image": None,
            "qa_container_id": None,
            "qa_container_name": None,
            "qa_host_port": None,
            "qa_container_port": None,
            "qa_base_url": None,
            "qa_env_ready": False,
            "qa_env_source": None,
            "qa_process_pid": None,
            "bug_fixed": False,
            "automation_approved": False,
            "automation_code": None,
            "validation_report": None,
            "validation_passed": False,
            "failure_analysis": None,
            "execution_status": WorkflowStatus.PENDING,
            "current_node": None,
            "retry_count": 0,
            "error_message": None,
            "messages": [],
        }

        config = {"configurable": {"thread_id": thread_id}}

        try:
            graph.invoke(initial_state, config)
        except Exception:
            logger.exception("Workflow failed for %s", jira_key)
            self._set_workflow_status(thread_id, WorkflowStatus.FAILED)
            raise

        self._set_workflow_status(thread_id, WorkflowStatus.AWAITING_REVIEW)
        try:
            _jira.add_comment(
                jira_key,
                "[Shift-Left QA] Workflow started. Context / Contract / QA Test Architect "
                "completed. Awaiting HITL #1 (QA / Product Approval).",
            )
        except Exception:
            logger.warning("Failed to post start comment on %s", jira_key)

        return {
            "thread_id": thread_id,
            "workflow_id": workflow_id,
            "jira_key": jira_key,
            "status": WorkflowStatus.AWAITING_REVIEW,
        }

    def get_pending_reviews(self) -> list[dict[str, Any]]:
        pending: list[dict[str, Any]] = []

        for status in _HUMAN_WAIT_STATUSES:
            workflows = self.repository.find_by_status(status)
            for wf in workflows:
                if not wf.thread_id:
                    continue
                try:
                    snapshot = graph.get_state({"configurable": {"thread_id": wf.thread_id}})
                    if not snapshot or not snapshot.values:
                        continue
                    s = snapshot.values
                    pending.append({
                        "thread_id": wf.thread_id,
                        "jira_key": s.get("jira_key") or wf.jira_key,
                        "status": wf.status,
                        "gate": self._gate_for_status(wf.status),
                        "context_analysis": s.get("context_analysis"),
                        "created_at": str(wf.created_at) if wf.created_at else None,
                    })
                except Exception:
                    logger.warning("Could not load state for thread %s", wf.thread_id)

        return pending

    @staticmethod
    def _gate_for_status(status: str) -> str:
        if status == WorkflowStatus.AWAITING_REVIEW:
            return "approval"
        if status == WorkflowStatus.AWAITING_FEATURE_DEV:
            return "feature_development"
        if status == WorkflowStatus.AWAITING_AUTOMATION_REVIEW:
            return "automation_review"
        if status == WorkflowStatus.AWAITING_BUG_FIX:
            return "bug_fix"
        return "unknown"

    def get_review_detail(self, thread_id: str) -> dict[str, Any] | None:
        snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
        if not snapshot or not snapshot.values:
            return None

        s = snapshot.values
        status = s.get("execution_status", "")

        db_workflow = self.repository.find_by_thread_id(thread_id)
        if db_workflow and db_workflow.status in _HUMAN_WAIT_STATUSES:
            status = db_workflow.status
        elif (
            db_workflow
            and db_workflow.status == WorkflowStatus.FAILED
            and (s.get("feature_package_uploaded") or s.get("qa_env_ready"))
            and s.get("failure_analysis")
        ):
            # Recoverable LLM failure after Bug Fix Gate — keep UI on that gate.
            status = WorkflowStatus.AWAITING_BUG_FIX

        return {
            "thread_id": thread_id,
            "jira_key": s.get("jira_key"),
            "project_key": s.get("project_key"),
            "status": status,
            "gate": self._gate_for_status(status),
            "context_analysis": s.get("context_analysis"),
            "locator_contract": s.get("locator_contract"),
            "bdd_test_cases": s.get("bdd_test_cases", []),
            "test_plan": s.get("test_plan"),
            "dev_guidelines": s.get("dev_guidelines"),
            "automation_code": s.get("automation_code"),
            "feature_package_uploaded": bool(s.get("feature_package_uploaded")),
            "feature_package_name": s.get("feature_package_name"),
            "failure_analysis": s.get("failure_analysis"),
            "validation_report": s.get("validation_report"),
            "human_feedback": s.get("human_feedback"),
            "qa_env_ready": bool(s.get("qa_env_ready")),
            "qa_base_url": s.get("qa_base_url"),
            "qa_docker_image": s.get("qa_docker_image"),
            "qa_env_source": s.get("qa_env_source"),
        }

    def _resolve_status_after_resume(self, snapshot) -> str:
        if not snapshot or not snapshot.values:
            return WorkflowStatus.COMPLETED

        values = snapshot.values
        next_nodes = list(snapshot.next) if snapshot.next else []
        exec_status = values.get("execution_status", "")

        if GraphNodes.DEVELOPER_GUIDELINE in next_nodes:
            if exec_status == WorkflowStatus.AWAITING_REVIEW:
                return WorkflowStatus.AWAITING_REVIEW
            if values.get("failure_analysis"):
                return WorkflowStatus.AWAITING_BUG_FIX
            return WorkflowStatus.AWAITING_REVIEW

        if GraphNodes.AUTOMATION_CODING in next_nodes:
            if exec_status == WorkflowStatus.AWAITING_BUG_FIX or values.get("failure_analysis"):
                return WorkflowStatus.AWAITING_BUG_FIX
            return WorkflowStatus.AWAITING_FEATURE_DEV

        if GraphNodes.VALIDATION in next_nodes:
            return WorkflowStatus.AWAITING_AUTOMATION_REVIEW

        if exec_status in (
            WorkflowStatus.AWAITING_REVIEW,
            WorkflowStatus.AWAITING_FEATURE_DEV,
            WorkflowStatus.AWAITING_AUTOMATION_REVIEW,
            WorkflowStatus.AWAITING_BUG_FIX,
        ):
            return exec_status

        if values.get("validation_passed"):
            return WorkflowStatus.COMPLETED

        if values.get("retry_count", 0) >= 2 and not values.get("validation_passed"):
            return WorkflowStatus.FAILED

        return exec_status or WorkflowStatus.COMPLETED

    def _raise_resume_failure(
        self,
        thread_id: str,
        exc: BaseException,
        *,
        restore_status: str | None = None,
    ) -> None:
        """Mark FAILED, or restore a HITL gate for retryable LLM/rate-limit errors."""
        if restore_status and _is_retryable_llm_error(exc):
            logger.warning(
                "Retryable LLM error for thread %s — restoring gate %s: %s",
                thread_id,
                restore_status,
                exc,
            )
            self._set_workflow_status(thread_id, restore_status)
            raise HTTPException(
                status_code=503,
                detail=(
                    "LLM rate limit or temporary outage while continuing the workflow. "
                    "The human gate was restored — wait a bit (or try the other Groq key) "
                    f"and click Continue again. Details: {exc}"
                ),
            ) from exc

        logger.exception("Resume failed for thread %s", thread_id)
        self._set_workflow_status(thread_id, WorkflowStatus.FAILED)
        raise

    def _resume_and_sync(
        self,
        thread_id: str,
        *,
        restore_status_on_retryable: str | None = None,
    ) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        self._release_db()

        try:
            graph.invoke(None, config)
        except Exception as exc:
            self._raise_resume_failure(
                thread_id,
                exc,
                restore_status=restore_status_on_retryable,
            )

        snapshot = graph.get_state(config)
        final_status = self._resolve_status_after_resume(snapshot)
        self._set_workflow_status(thread_id, final_status)

        return {"thread_id": thread_id, "status": final_status}

    def approve_review(
        self,
        thread_id: str,
        locator_contract: dict[str, Any] | None = None,
        bdd_test_cases: list[dict[str, Any]] | None = None,
        feedback: str = "",
    ) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}

        update_values: dict[str, Any] = {
            "human_approved": True,
            "human_feedback": feedback or None,
            "execution_status": WorkflowStatus.APPROVED,
        }

        if locator_contract is not None:
            update_values["locator_contract"] = locator_contract
        if bdd_test_cases is not None:
            update_values["bdd_test_cases"] = bdd_test_cases

        graph.update_state(config, update_values)
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL #1 — QA / Product approved artifacts."
            + (f" Feedback: {feedback}" if feedback else ""),
        )
        return self._resume_and_sync(thread_id)

    def request_review_changes(self, thread_id: str, feedback: str) -> dict[str, Any]:
        instructions = (feedback or "").strip()
        if not instructions:
            raise HTTPException(
                status_code=400,
                detail="Instructions are required when requesting QA to rewrite test cases",
            )

        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        db_workflow = self.repository.find_by_thread_id(thread_id)
        status = db_workflow.status if db_workflow else snapshot.values.get("execution_status")
        if status != WorkflowStatus.AWAITING_REVIEW:
            raise HTTPException(
                status_code=400,
                detail="Changes can only be requested during HITL #1 (QA / Product review)",
            )

        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL #1 — Changes requested. QA Test Architect will rewrite "
            f"the test plan.\nInstructions: {instructions}",
        )
        self._set_workflow_status(thread_id, WorkflowStatus.REVISING_TESTS)
        self._release_db()

        try:
            graph.invoke(
                Command(
                    goto=GraphNodes.QA_TEST_ARCHITECT,
                    update={
                        "human_approved": False,
                        "human_feedback": instructions,
                        "execution_status": WorkflowStatus.REVISING_TESTS,
                    },
                ),
                config,
            )
        except Exception:
            logger.exception("QA rewrite failed for thread %s", thread_id)
            self._set_workflow_status(thread_id, WorkflowStatus.FAILED)
            raise

        snapshot = graph.get_state(config)
        final_status = self._resolve_status_after_resume(snapshot)
        # Rewrite always returns to HITL #1 for re-review
        if snapshot and snapshot.values:
            if snapshot.values.get("execution_status") == WorkflowStatus.AWAITING_REVIEW:
                final_status = WorkflowStatus.AWAITING_REVIEW
            elif GraphNodes.DEVELOPER_GUIDELINE in (list(snapshot.next) if snapshot.next else []):
                final_status = WorkflowStatus.AWAITING_REVIEW
        self._set_workflow_status(thread_id, final_status)

        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] QA Test Architect rewrite completed. Awaiting HITL #1 re-review.",
        )
        return {"thread_id": thread_id, "status": final_status}

    def get_dev_package(self, thread_id: str) -> tuple[bytes, str]:
        snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        s = snapshot.values
        if not s.get("dev_guidelines"):
            raise HTTPException(
                status_code=400,
                detail="Developer package is not ready yet (guidelines missing)",
            )

        package_bytes = build_dev_package(s)
        jira_key = s.get("jira_key") or "UNKNOWN"
        filename = f"{jira_key}-dev-package.zip"
        self._post_jira_comment(
            thread_id,
            f"[Shift-Left QA] HITL #2 — Dev downloaded implementation package ({filename}).",
        )
        return package_bytes, filename

    def upload_feature_package(
        self,
        thread_id: str,
        filename: str,
        content: bytes,
    ) -> dict[str, Any]:
        snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        db_workflow = self.repository.find_by_thread_id(thread_id)
        status = (db_workflow.status if db_workflow else None) or snapshot.values.get(
            "execution_status", ""
        )
        if status not in (
            WorkflowStatus.AWAITING_FEATURE_DEV,
            WorkflowStatus.AWAITING_BUG_FIX,
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Package upload only allowed during AWAITING_FEATURE_DEV or "
                    f"AWAITING_BUG_FIX (current: {status})"
                ),
            )

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        saved = save_feature_upload(thread_id, filename, content)
        config = {"configurable": {"thread_id": thread_id}}
        update: dict[str, Any] = {
            "feature_package_uploaded": True,
            "feature_package_path": saved["feature_package_path"],
            "feature_package_name": saved["feature_package_name"],
            # Keep a durable copy for bug-fix downloads (path survives gate reset).
            "last_tested_package_path": saved["feature_package_path"],
            "last_tested_package_name": saved["feature_package_name"],
        }

        # Try to start a live QA target from the upload (static/Node/Python/Dockerfile).
        qa_info: dict[str, Any] = {}
        try:
            from app.services.package_qa_service import (
                ensure_qa_target_from_state,
                stop_qa_environment,
            )

            stop_qa_environment(
                container_id=snapshot.values.get("qa_container_id"),
                process_pid=snapshot.values.get("qa_process_pid"),
            )
            env = ensure_qa_target_from_state({
                **snapshot.values,
                **update,
                "qa_base_url": None,
                "qa_env_ready": False,
            })
            if env:
                update.update(env)
                qa_info = {
                    "qa_base_url": env.get("qa_base_url"),
                    "qa_env_source": env.get("qa_env_source"),
                }
        except Exception as exc:
            logger.warning(
                "Could not auto-start QA from upload for %s: %s",
                thread_id,
                exc,
            )
            qa_info = {"qa_start_warning": str(exc)}

        graph.update_state(config, update)
        gate_label = (
            "Bug Fix Gate"
            if status == WorkflowStatus.AWAITING_BUG_FIX
            else "HITL #2"
        )
        self._post_jira_comment(
            thread_id,
            f"[Shift-Left QA] {gate_label} — Dev uploaded package: "
            f"{saved['feature_package_name']}"
            + (
                f" — QA started ({qa_info.get('qa_env_source')} @ {qa_info.get('qa_base_url')})"
                if qa_info.get("qa_base_url")
                else ""
            ),
        )

        return {
            "thread_id": thread_id,
            "uploaded": True,
            "filename": saved["feature_package_name"],
            **qa_info,
        }

    def register_qa_environment(
        self,
        thread_id: str,
        *,
        docker_image: str | None = None,
        container_port: int | None = None,
        qa_base_url: str | None = None,
        use_demo_image: bool = False,
    ) -> dict[str, Any]:
        from app.services.docker_qa_service import (
            DockerQAError,
            register_external_qa_url,
            start_qa_container,
        )

        snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        db_workflow = self.repository.find_by_thread_id(thread_id)
        status = (db_workflow.status if db_workflow else None) or snapshot.values.get(
            "execution_status", ""
        )
        if status not in (
            WorkflowStatus.AWAITING_FEATURE_DEV,
            WorkflowStatus.AWAITING_BUG_FIX,
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "QA environment only allowed during AWAITING_FEATURE_DEV or "
                    f"AWAITING_BUG_FIX (current: {status})"
                ),
            )

        # Replace any previous ephemeral container / local process for this thread
        from app.services.package_qa_service import stop_qa_environment

        stop_qa_environment(
            container_id=snapshot.values.get("qa_container_id"),
            process_pid=snapshot.values.get("qa_process_pid"),
        )

        try:
            if qa_base_url and qa_base_url.strip():
                env = register_external_qa_url(qa_base_url.strip())
            else:
                image = docker_image
                if use_demo_image or not image:
                    image = settings.DOCKER_QA_DEFAULT_IMAGE
                env = start_qa_container(
                    thread_id=thread_id,
                    image=image,
                    container_port=container_port,
                    ensure_demo=True,
                )
        except DockerQAError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to start QA env: {exc}") from exc

        config = {"configurable": {"thread_id": thread_id}}
        graph.update_state(config, {
            **env,
            "qa_process_pid": env.get("qa_process_pid"),
            # Docker QA env satisfies the old upload gate
            "feature_package_uploaded": True,
            "feature_package_name": env.get("qa_docker_image") or env.get("qa_base_url"),
        })
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL #2 — QA environment ready "
            f"({env.get('qa_env_source')}: {env.get('qa_base_url')}).",
        )
        return {
            "thread_id": thread_id,
            "qa_env_ready": True,
            "qa_base_url": env.get("qa_base_url"),
            "qa_docker_image": env.get("qa_docker_image"),
            "qa_container_id": env.get("qa_container_id"),
            "qa_env_source": env.get("qa_env_source"),
        }

    def confirm_feature_development(
        self,
        thread_id: str,
        feedback: str = "",
    ) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        s = snapshot.values
        if not (s.get("qa_env_ready") or s.get("feature_package_uploaded")):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Register a Docker QA environment (or external URL) — or upload a "
                    "feature package — before confirming development"
                ),
            )

        graph.update_state(config, {
            "feature_developed": True,
            "human_feedback": feedback or None,
            "execution_status": WorkflowStatus.GENERATING_CODE,
        })
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL #2 — Dev confirmed feature development complete."
            + (f" QA target: {s.get('qa_base_url')}" if s.get("qa_base_url") else "")
            + (f" Notes: {feedback}" if feedback else ""),
        )

        return self._resume_and_sync(
            thread_id,
            restore_status_on_retryable=WorkflowStatus.AWAITING_FEATURE_DEV,
        )

    def approve_automation_review(
        self,
        thread_id: str,
        feedback: str = "",
        automation_code: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        update_values: dict[str, Any] = {
            "automation_approved": True,
            "human_feedback": feedback or None,
            "execution_status": WorkflowStatus.VALIDATING,
        }
        if automation_code is not None:
            update_values["automation_code"] = automation_code

        graph.update_state(config, update_values)
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL #3 — Automation Lead / SDET approved generated Playwright code."
            + (f" Notes: {feedback}" if feedback else ""),
        )
        return self._resume_and_sync(
            thread_id,
            restore_status_on_retryable=WorkflowStatus.AWAITING_AUTOMATION_REVIEW,
        )

    def confirm_bug_fix(
        self,
        thread_id: str,
        feedback: str = "",
    ) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        db_workflow = self.repository.find_by_thread_id(thread_id)
        status = (db_workflow.status if db_workflow else None) or snapshot.values.get(
            "execution_status", ""
        )
        # Allow FAILED recovery when the package/env is already ready (e.g. prior
        # Automation Coding call hit a Groq rate limit and left the gate stuck).
        if status not in (
            WorkflowStatus.AWAITING_BUG_FIX,
            WorkflowStatus.FAILED,
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Bug fix confirm only allowed during AWAITING_BUG_FIX (current: {status})",
            )

        s = snapshot.values
        if not (
            s.get("feature_package_uploaded")
            or s.get("qa_env_ready")
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Upload the fixed feature package (or register/update the QA environment) "
                    "before confirming the bug fix."
                ),
            )

        if status == WorkflowStatus.FAILED:
            self._set_workflow_status(thread_id, WorkflowStatus.AWAITING_BUG_FIX)

        update = {
            "bug_fixed": True,
            "human_feedback": feedback or None,
            "execution_status": WorkflowStatus.GENERATING_CODE,
            "validation_passed": False,
        }
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] HITL — Dev confirmed bug fix; continuing bug-fix loop "
            "(Automation → Validation)."
            + (f" Notes: {feedback}" if feedback else ""),
        )

        next_nodes = list(snapshot.next) if snapshot.next else []
        # Normal path: interrupted after Developer Guideline → resume into Automation.
        if GraphNodes.AUTOMATION_CODING in next_nodes:
            graph.update_state(config, update)
            return self._resume_and_sync(
                thread_id,
                restore_status_on_retryable=WorkflowStatus.AWAITING_BUG_FIX,
            )

        # Recover stuck/ended threads by jumping back into the loop at Automation.
        self._release_db()
        try:
            graph.invoke(
                Command(goto=GraphNodes.AUTOMATION_CODING, update=update),
                config,
            )
        except Exception as exc:
            self._raise_resume_failure(
                thread_id,
                exc,
                restore_status=WorkflowStatus.AWAITING_BUG_FIX,
            )

        snapshot = graph.get_state(config)
        final_status = self._resolve_status_after_resume(snapshot)
        self._set_workflow_status(thread_id, final_status)
        return {"thread_id": thread_id, "status": final_status}

    def reroute_validation_failures(
        self,
        thread_id: str,
        feedback: str = "",
    ) -> dict[str, Any]:
        """Manually restart the bug-fix loop at Developer Guideline with failed cases."""
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise HTTPException(status_code=404, detail="Workflow not found")

        s = snapshot.values
        report = s.get("validation_report") or {}
        passed = bool(s.get("validation_passed") or report.get("passed"))
        if passed and not s.get("failure_analysis"):
            raise HTTPException(
                status_code=400,
                detail="No validation failures to reroute — validation already passed.",
            )

        max_retries = max(1, int(getattr(settings, "MAX_VALIDATION_RETRIES", 10) or 10))
        retry = int(s.get("retry_count", 0) or 0)
        if retry >= max_retries:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum validation retries ({max_retries}) already reached.",
            )

        # Seed a minimal failure_analysis from the validation report when missing.
        failure = s.get("failure_analysis")
        if not failure:
            issues = report.get("issues") or []
            failure = {
                "root_causes": [
                    i.get("message") for i in issues if isinstance(i, dict) and i.get("message")
                ][:10]
                or ["Validation failed — see validation_report"],
                "severity": "high",
                "affected_tests": [
                    i.get("message")
                    for i in issues
                    if isinstance(i, dict) and i.get("category") == "runtime"
                ][:10],
                "suggested_fixes": [],
                "recommendations": [
                    "Apply revised developer guidelines and re-run the QA environment checks."
                ],
                "requires_human_intervention": True,
                "summary": report.get("summary")
                or "Validation failures routed back to Developer Guideline Agent.",
            }

        note = (feedback or "").strip()
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] Validation failures rerouted to Developer Guideline Agent "
            "for a new bug-fix package."
            + (f" Notes: {note}" if note else ""),
        )
        self._set_workflow_status(thread_id, WorkflowStatus.RUNNING)
        self._release_db()

        try:
            graph.invoke(
                Command(
                    goto=GraphNodes.DEVELOPER_GUIDELINE,
                    update={
                        "failure_analysis": failure,
                        "bug_fixed": False,
                        "human_feedback": note or s.get("human_feedback"),
                        "validation_passed": False,
                        "execution_status": WorkflowStatus.RUNNING,
                    },
                ),
                config,
            )
        except Exception:
            logger.exception("Reroute to Developer Guideline failed for %s", thread_id)
            self._set_workflow_status(thread_id, WorkflowStatus.FAILED)
            raise

        snapshot = graph.get_state(config)
        final_status = self._resolve_status_after_resume(snapshot)
        if snapshot and snapshot.values:
            if snapshot.values.get("execution_status") == WorkflowStatus.AWAITING_BUG_FIX:
                final_status = WorkflowStatus.AWAITING_BUG_FIX
            elif GraphNodes.AUTOMATION_CODING in (
                list(snapshot.next) if snapshot.next else []
            ):
                final_status = WorkflowStatus.AWAITING_BUG_FIX
        self._set_workflow_status(thread_id, final_status)
        self._post_jira_comment(
            thread_id,
            "[Shift-Left QA] Revised Developer Guidelines ready. "
            "Awaiting Bug Fix Gate (development team).",
        )
        return {"thread_id": thread_id, "status": final_status}

    def get_workflow_result(self, thread_id: str) -> dict[str, Any] | None:
        snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
        db_workflow = self.repository.find_by_thread_id(thread_id)

        if not snapshot or not snapshot.values:
            if not db_workflow:
                return None
            return {
                "thread_id": thread_id,
                "jira_key": db_workflow.jira_key,
                "project_key": None,
                "status": db_workflow.status,
                "context_analysis": None,
                "locator_contract": None,
                "bdd_test_cases": [],
                "test_plan": None,
                "dev_guidelines": None,
                "feature_package_uploaded": False,
                "feature_package_name": None,
                "human_feedback": None,
                "automation_code": None,
                "validation_report": None,
                "failure_analysis": None,
                "lifecycle": [],
                "state_available": False,
                "notice": (
                    "Live workflow artifacts are unavailable because LangGraph state "
                    "was lost (usually after an API restart). Postgres still has this "
                    "run's metadata. Re-start the workflow from the Dashboard to "
                    "regenerate artifacts, or open the Jira ticket for comment history."
                ),
            }

        s = snapshot.values
        status = s.get("execution_status", "")
        if db_workflow and db_workflow.status:
            status = db_workflow.status

        validation = s.get("validation_report") or {}
        validation_passed = bool(
            s.get("validation_passed") or validation.get("passed")
        )

        lifecycle = [
            {
                "id": "context",
                "title": "1. Context Agent (BA)",
                "role": "Business Analyst",
                "summary": "Ingested Jira / PRD / Figma and produced business context analysis.",
                "status": "done" if s.get("context_analysis") else "pending",
                "artifact_key": "context_analysis",
            },
            {
                "id": "contract",
                "title": "2. Locator Contract (from Context Agent)",
                "role": "Business Analyst",
                "summary": "Generated data-testid locator contract in the same BA step (no separate Contract Agent).",
                "status": "done" if s.get("locator_contract") else "pending",
                "artifact_key": "locator_contract",
            },
            {
                "id": "qa_architect",
                "title": "3. QA Test Architect",
                "role": "QA Architect",
                "summary": "Produced BDD scenarios and automation test plan.",
                "status": "done" if s.get("test_plan") else "pending",
                "artifact_key": "test_plan",
            },
            {
                "id": "hitl1",
                "title": "4. HITL #1 — QA / Product Approval",
                "role": "QA Lead",
                "summary": (
                    "Human reviewed/edited contract & BDD, then approved."
                    if s.get("human_approved")
                    else "Awaiting QA Lead approval (or revision loop)."
                ),
                "status": "done" if s.get("human_approved") else "pending",
                "artifact_key": "bdd_test_cases",
            },
            {
                "id": "dev_guidelines",
                "title": "5. Developer Guideline Agent",
                "role": "Technical Lead",
                "summary": "Created developer implementation package (APIs, locators, standards).",
                "status": "done" if s.get("dev_guidelines") else "pending",
                "artifact_key": "dev_guidelines",
            },
            {
                "id": "hitl2",
                "title": "6. HITL #2 — Feature Development",
                "role": "Development Team",
                "summary": (
                    (
                        f"QA env ready ({s.get('qa_env_source')}: {s.get('qa_base_url')}). "
                        if s.get("qa_env_ready") or s.get("qa_base_url")
                        else "Dev downloaded package / registered QA environment. "
                    )
                    + (
                        f"Package: {s.get('feature_package_name')}."
                        if s.get("feature_package_name") and not s.get("qa_base_url")
                        else ""
                    )
                ),
                "status": "done" if s.get("feature_developed") else "pending",
                "artifact_key": "feature_package",
            },
            {
                "id": "automation",
                "title": "7. Automation Coding Agent",
                "role": "Automation Engineer",
                "summary": "Generated Playwright tests, page objects, and fixtures.",
                "status": "done" if s.get("automation_code") else "pending",
                "artifact_key": "automation_code",
            },
            {
                "id": "hitl3",
                "title": "8. HITL #3 — Automation Lead / SDET Review",
                "role": "SDET / Automation Lead",
                "summary": "Human reviewed generated automation before validation.",
                "status": "done" if s.get("automation_approved") else "pending",
                "artifact_key": "automation_code",
            },
            {
                "id": "validation",
                "title": "9. Validation",
                "role": "Validation Agent",
                "summary": (
                    (
                        f"Live Playwright against {validation.get('runtime_base_url')}: "
                        f"{validation.get('runtime_summary') or ('passed' if validation.get('runtime_passed') else 'ran')}."
                    )
                    if validation.get("runtime_base_url") or validation.get("runtime_summary")
                    else (
                        "Structural validation of automation vs contract/BDD."
                        + (" Passed." if validation_passed else " Failed or not run.")
                    )
                ),
                "status": (
                    "done"
                    if validation
                    else "pending"
                ),
                "artifact_key": "validation_report",
            },
        ]

        if s.get("failure_analysis"):
            lifecycle.append({
                "id": "failure",
                "title": "Failure Analysis",
                "role": "Failure Analysis Agent",
                "summary": "Analyzed validation failures and suggested fixes.",
                "status": "done",
                "artifact_key": "failure_analysis",
            })

        return {
            "thread_id": thread_id,
            "jira_key": s.get("jira_key"),
            "project_key": s.get("project_key"),
            "status": status,
            "context_analysis": s.get("context_analysis"),
            "locator_contract": s.get("locator_contract"),
            "bdd_test_cases": s.get("bdd_test_cases") or [],
            "test_plan": s.get("test_plan"),
            "dev_guidelines": s.get("dev_guidelines"),
            "feature_package_uploaded": bool(s.get("feature_package_uploaded")),
            "feature_package_name": s.get("feature_package_name"),
            "human_feedback": s.get("human_feedback"),
            "automation_code": s.get("automation_code"),
            "validation_report": s.get("validation_report"),
            "failure_analysis": s.get("failure_analysis"),
            "lifecycle": lifecycle,
            "state_available": True,
            "notice": None,
        }

    def get_jira_ticket_status(self, thread_id: str | None = None, jira_key: str | None = None) -> dict[str, Any]:
        key = jira_key
        workflow_status = None
        current_node = None
        if thread_id:
            snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
            if snapshot and snapshot.values:
                key = key or snapshot.values.get("jira_key")
                workflow_status = snapshot.values.get("execution_status")
                current_node = snapshot.values.get("current_node")
            db_workflow = self.repository.find_by_thread_id(thread_id)
            if db_workflow:
                key = key or db_workflow.jira_key
                if db_workflow.status:
                    workflow_status = db_workflow.status

        if not key:
            raise HTTPException(status_code=400, detail="jira_key or thread_id with jira_key is required")

        base = (settings.JIRA_BASE_URL or "").rstrip("/")

        try:
            story = _jira.get_story(key)
        except Exception as exc:
            err = str(exc)
            hint = ""
            if "404" in err:
                hint = (
                    f" Issue '{key}' does not exist in your live Jira. "
                    "Use a real key from project SCRUM (e.g. SCRUM-1, SCRUM-2, SCRUM-5)."
                )
            raise HTTPException(
                status_code=404 if "404" in err else 502,
                detail=f"Failed to fetch live Jira ticket '{key}'.{hint}",
            ) from exc

        comments = []
        for c in (story.comments or [])[-15:]:
            comments.append({
                "author": c.author.display_name if c.author else None,
                "body": _adf_to_text(c.body),
                "created": str(c.created) if c.created else None,
            })

        source = "mock" if settings.JIRA_USE_MOCK else "live"
        notice = (
            "Demo mode: showing mocked Jira ticket + in-memory stage comments."
            if settings.JIRA_USE_MOCK
            else None
        )

        stage_owner, current_stage = self._resolve_stage_owner(
            workflow_status=str(workflow_status) if workflow_status else None,
            current_node=str(current_node) if current_node else None,
        )
        jira_assignee = story.assignee.display_name if story.assignee else None

        return {
            "key": story.key,
            "summary": story.summary,
            "status": story.status,
            "priority": story.priority,
            "issue_type": story.issue_type,
            # Primary "Assignee" in UI = who owns the current Shift-Left stage
            "assignee": stage_owner,
            "jira_assignee": jira_assignee,
            "reporter": story.reporter.display_name if story.reporter else None,
            "updated": str(story.updated) if story.updated else None,
            "url": f"{base}/browse/{story.key}" if base else None,
            "workflow_status": workflow_status,
            "current_stage": current_stage,
            "recent_comments": list(reversed(comments)),
            "source": source,
            "notice": notice,
        }

    @staticmethod
    def _resolve_stage_owner(
        workflow_status: str | None,
        current_node: str | None,
    ) -> tuple[str, str]:
        """Map workflow status / node → (assignee label, stage label).

        Stage names match the application UI (ReviewPage / Lifecycle titles).
        HITL format: Role (Exact Stage Name From App)
        """
        status = (workflow_status or "").upper()
        node = (current_node or "").lower()

        # Agent stages — titles aligned with lifecycle / node roles in the app
        node_owners = {
            GraphNodes.CONTEXT: ("Context Agent (BA + Locator Contract)", "Context Analysis"),
            GraphNodes.CONTRACT: ("Context Agent (BA + Locator Contract)", "Locator Contract"),
            GraphNodes.QA_TEST_ARCHITECT: ("QA Test Architect", "QA Test Architect"),
            GraphNodes.DEVELOPER_GUIDELINE: ("Developer Guideline Agent", "Developer Guideline Agent"),
            GraphNodes.AUTOMATION_CODING: ("Automation Coding Agent", "Automation Coding Agent"),
            GraphNodes.VALIDATION: ("Validation Agent", "Validation"),
            GraphNodes.FAILURE_ANALYSIS: ("Failure Analysis Agent", "Failure Analysis"),
        }

        # HITL gates — exact titles from ReviewPage.tsx
        if status == WorkflowStatus.AWAITING_REVIEW:
            return "QA Architect (QA / Product Approval)", "QA / Product Approval"
        if status == WorkflowStatus.REVISING_TESTS:
            return "QA Test Architect (QA / Product Approval)", "QA / Product Approval"
        if status == WorkflowStatus.AWAITING_FEATURE_DEV:
            return "Development Team (Feature Development Gate)", "Feature Development Gate"
        if status == WorkflowStatus.GENERATING_CODE:
            return "Automation Coding Agent", "Automation Coding Agent"
        if status == WorkflowStatus.AWAITING_AUTOMATION_REVIEW:
            return (
                "SDET / Automation Lead (Automation Lead / SDET Review)",
                "Automation Lead / SDET Review",
            )
        if status == WorkflowStatus.VALIDATING:
            return "Validation Agent", "Validation"
        if status == WorkflowStatus.AWAITING_BUG_FIX:
            return "Development Team (Bug Fix Gate)", "Bug Fix Gate"
        if status == WorkflowStatus.COMPLETED:
            return "Completed", "Workflow Completed"
        if status == WorkflowStatus.FAILED:
            return "Failed", "Workflow Failed"
        if status == WorkflowStatus.APPROVED:
            return "Developer Guideline Agent", "Developer Guideline Agent"
        if status in (WorkflowStatus.PENDING, WorkflowStatus.RUNNING) or node:
            if node in node_owners:
                owner, stage = node_owners[node]
                label = f"{owner} ({stage})" if owner != stage else owner
                return label, stage
            if status == WorkflowStatus.RUNNING:
                return "Shift-Left Agents", "Running"
            return "Shift-Left Agents", "Pending"

        return "Unassigned", "Unknown"
