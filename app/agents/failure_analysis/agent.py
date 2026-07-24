import json
from pathlib import Path

from app.agents.base.base_agent import BaseAgent
from app.agents.failure_analysis.parser import FailureAnalysisParser
from app.agents.failure_analysis.prompt import FAILURE_ANALYSIS_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class FailureAnalysisAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "FailureAnalysisAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)
        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=FAILURE_ANALYSIS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        analysis = FailureAnalysisParser.parse(raw)
        return {"failure_analysis": analysis.model_dump()}

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        report = state.get("validation_report") or {}
        if report:
            # Compact evidence block so the LLM cannot ignore runtime truth.
            checks = report.get("runtime_checks") or []
            failed = [c for c in checks if isinstance(c, dict) and not c.get("passed")]
            passed = [c for c in checks if isinstance(c, dict) and c.get("passed")]
            evidence = {
                "runtime_passed": report.get("runtime_passed"),
                "runtime_base_url": report.get("runtime_base_url"),
                "runtime_summary": report.get("runtime_summary"),
                "failed_runtime_checks": failed,
                "passed_runtime_checks": [
                    {"name": c.get("name"), "detail": c.get("detail")} for c in passed
                ],
                "runtime_artifacts": report.get("runtime_artifacts") or [],
                "structural_issues": [
                    i
                    for i in (report.get("issues") or [])
                    if isinstance(i, dict) and i.get("category") != "runtime"
                ],
                "summary": report.get("summary"),
            }
            parts.append(
                "Playwright Runtime Evidence (GROUND TRUTH — do not contradict):\n"
                f"{json.dumps(evidence, indent=2)}"
            )
            parts.append(f"Full Validation Report:\n{json.dumps(report, indent=2)}")

            # Attach a short DOM excerpt when page.html was captured.
            html_excerpt = FailureAnalysisAgent._read_html_excerpt(report)
            if html_excerpt:
                parts.append(
                    "Captured page.html excerpt (first ~4000 chars). "
                    "Use this to verify whether data-testid attributes exist in the DOM:\n"
                    f"```html\n{html_excerpt}\n```"
                )

        code = state.get("automation_code")
        if code:
            parts.append(f"Automation Code:\n{json.dumps(code, indent=2)}")

        contract = state.get("locator_contract")
        if contract:
            parts.append(f"Locator Contract:\n{json.dumps(contract, indent=2)}")

        plan = state.get("test_plan")
        if plan:
            parts.append(f"Test Plan:\n{json.dumps(plan, indent=2)}")

        return "\n\n".join(parts) or "Analyse failures based on available context."

    @staticmethod
    def _read_html_excerpt(report: dict, limit: int = 4000) -> str:
        artifacts = report.get("runtime_artifacts") or []
        html_path = None
        for art in artifacts:
            if not isinstance(art, dict):
                continue
            if art.get("kind") == "html" or str(art.get("name", "")).endswith(".html"):
                html_path = art.get("path")
                break
        if not html_path:
            return ""
        try:
            text = Path(html_path).read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return ""
        if len(text) <= limit:
            return text
        return text[:limit] + "\n...[truncated]..."
