from unittest.mock import patch, MagicMock

from app.graph.builder import GraphBuilder
from app.graph.constants import GraphNodes, WorkflowStatus
from app.schemas.contract import LocatorContract
from app.schemas.qa_test_architect import TestPlan
from app.schemas.developer_guideline import DeveloperGuideline
from app.schemas.automation_coding import AutomationCode
from app.schemas.validation import ValidationReport
from app.schemas.failure_analysis import FailureAnalysis
from app.schemas.context import ContextAnalysis


class TestSchemaValidation:

    def test_context_analysis_defaults(self):
        obj = ContextAnalysis()
        assert obj.business_objective == ""

    def test_locator_contract_strict(self):
        data = {
            "feature_name": "Login",
            "pages": [{
                "page_name": "Login Page",
                "page_url": "/login",
                "locators": [{
                    "element_name": "Email Input",
                    "data_testid": "input-email",
                    "element_type": "input",
                    "description": "Email field",
                }],
            }],
            "shared_components": [],
        }
        contract = LocatorContract.model_validate(data)
        assert contract.pages[0].locators[0].data_testid == "input-email"

    def test_test_plan_with_automation_cases(self):
        data = {
            "feature_name": "Login",
            "scenarios": [{
                "scenario_name": "Valid login",
                "tags": ["@smoke"],
                "steps": [
                    {"keyword": "Given", "step": "user is on login page"},
                    {"keyword": "When", "step": "user enters valid credentials"},
                    {"keyword": "Then", "step": "user sees dashboard"},
                ],
                "priority": "high",
                "related_data_testids": ["input-email", "btn-login"],
            }],
            "automation_test_cases": [{
                "test_id": "TC-LOGIN-001",
                "test_name": "Valid login with email",
                "related_scenario": "Valid login",
                "data_testids": ["input-email", "btn-login"],
                "steps": ["enter email", "click login"],
                "expected_results": ["dashboard visible"],
                "assertions": ["expect dashboard"],
            }],
            "automation_strategy": ["Playwright POM"],
            "traceability": ["REQ-1 -> Valid login -> TC-LOGIN-001 -> input-email"],
        }
        plan = TestPlan.model_validate(data)
        assert len(plan.automation_test_cases) == 1
        assert plan.automation_test_cases[0].test_id == "TC-LOGIN-001"

    def test_automation_code_validation(self):
        data = {
            "framework": "playwright",
            "page_objects": [{
                "file_name": "login.page.ts",
                "file_path": "pages/",
                "language": "typescript",
                "code": "export class LoginPage {}",
            }],
            "test_files": [],
        }
        code = AutomationCode.model_validate(data)
        assert code.framework == "playwright"

    def test_validation_report(self):
        report = ValidationReport(passed=True, total_checks=5, passed_checks=5, failed_checks=0)
        assert report.passed is True

    def test_failure_analysis(self):
        fa = FailureAnalysis(root_causes=["Missing locator"], severity="high", summary="One locator not used")
        assert fa.severity == "high"

    def test_developer_guideline(self):
        dg = DeveloperGuideline(feature_name="Login", coding_standards=["Use TypeScript strict mode"])
        assert len(dg.coding_standards) == 1


class TestGraphStructure:

    def test_graph_compiles(self):
        builder = GraphBuilder()
        compiled = builder.build()
        assert compiled is not None

    def test_graph_has_all_nodes(self):
        builder = GraphBuilder()
        compiled = builder.build()
        node_names = set(compiled.nodes.keys())
        expected = {
            GraphNodes.CONTEXT,
            GraphNodes.QA_TEST_ARCHITECT,
            GraphNodes.DEVELOPER_GUIDELINE,
            GraphNodes.AUTOMATION_CODING,
            GraphNodes.VALIDATION,
            GraphNodes.FAILURE_ANALYSIS,
            "__start__",
            "__end__",
        }
        assert expected.issubset(node_names)
        assert GraphNodes.CONTRACT not in node_names
        assert len(node_names) == 8


MOCK_CONTEXT = {
    "context_analysis": {
        "business_objective": "User login",
        "functional_requirments": ["Login form"],
        "non_functional_requirments": [],
        "business_rules": [],
        "actors": ["User"],
        "ui_screens": ["Login Page"],
        "api_endpoints": ["/api/auth/login"],
        "dependencies": [],
        "risks": [],
        "assumptions": [],
    },
    "locator_contract": {
        "feature_name": "Login",
        "pages": [{
            "page_name": "Login Page",
            "page_url": "/login",
            "locators": [{
                "element_name": "Email",
                "data_testid": "input-email",
                "element_type": "input",
                "description": "Email field",
            }],
        }],
        "shared_components": [],
    },
}

MOCK_TEST_PLAN = {
    "feature_name": "Login",
    "feature_description": "Login feature",
    "scenarios": [{
        "scenario_name": "Valid Login",
        "tags": ["@smoke"],
        "steps": [
            {"keyword": "Given", "step": "user on login page"},
            {"keyword": "When", "step": "user enters credentials"},
            {"keyword": "Then", "step": "user sees dashboard"},
        ],
        "priority": "high",
        "related_data_testids": ["input-email"],
    }],
    "automation_test_cases": [{
        "test_id": "TC-LOGIN-001",
        "test_name": "Valid Login",
        "related_scenario": "Valid Login",
        "data_testids": ["input-email"],
        "steps": ["fill email", "submit"],
        "expected_results": ["dashboard"],
        "assertions": ["visible"],
    }],
    "smoke_tests": ["Valid Login"],
    "regression_tests": ["Valid Login"],
    "page_objects": [],
    "fixtures": [],
    "automation_strategy": ["Playwright"],
    "traceability": [],
    "test_data_requirements": [],
    "assumptions": [],
}


class TestHITLInterrupt:

    @patch("app.graph.nodes.context_node.JiraTool")
    @patch("app.agents.context.agent.LLMFactory")
    @patch("app.agents.qa_test_architect.agent.LLMFactory")
    def test_pauses_after_qa_test_architect_for_approval(
        self, mock_qa_factory, mock_ctx_factory, mock_jira_cls,
    ):
        mock_jira = MagicMock()
        mock_jira.get_story.side_effect = RuntimeError("skip live jira in unit test")
        mock_jira_cls.return_value = mock_jira

        # Avoid live Jira blow-up: patch ContextNode.execute path by providing retrieved_context
        # via a lightweight stub — instead stub JiraTool to return a minimal story.
        from app.models.jira import JiraStory

        mock_jira.get_story.side_effect = None
        mock_jira.get_story.return_value = JiraStory(
            key="TEST-1",
            project="TEST",
            summary="Login",
            description="User can log in",
            issue_type="Story",
            status="To Do",
            priority="Medium",
        )

        mock_llm = MagicMock()
        mock_ctx_factory.create.return_value = mock_llm
        mock_qa_factory.create.return_value = mock_llm

        mock_llm.invoke.side_effect = [MOCK_CONTEXT, MOCK_TEST_PLAN]

        builder = GraphBuilder()
        compiled = builder.build()

        initial = {
            "workflow_id": 1,
            "thread_id": "test-thread",
            "jira_key": "TEST-1",
            "project_key": "TEST",
            "user_prompt": "",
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

        config = {"configurable": {"thread_id": "test-thread"}}
        compiled.invoke(initial, config)

        snapshot = compiled.get_state(config)
        state = snapshot.values

        assert state.get("context_analysis") is not None
        assert state.get("locator_contract") is not None
        assert state.get("test_plan") is not None
        assert state.get("test_plan", {}).get("automation_test_cases")
        assert state.get("dev_guidelines") is None
        assert state.get("automation_code") is None
        assert state.get("execution_status") == WorkflowStatus.AWAITING_REVIEW
        assert GraphNodes.DEVELOPER_GUIDELINE in list(snapshot.next)
        assert mock_llm.invoke.call_count == 2
