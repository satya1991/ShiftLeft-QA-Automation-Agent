from enum import Enum


class WorkflowStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    AWAITING_REVIEW = "AWAITING_REVIEW"
    REVISING_TESTS = "REVISING_TESTS"
    APPROVED = "APPROVED"
    AWAITING_FEATURE_DEV = "AWAITING_FEATURE_DEV"
    GENERATING_CODE = "GENERATING_CODE"
    AWAITING_AUTOMATION_REVIEW = "AWAITING_AUTOMATION_REVIEW"
    VALIDATING = "VALIDATING"
    AWAITING_BUG_FIX = "AWAITING_BUG_FIX"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class GraphNodes:
    CONTEXT = "context"
    CONTRACT = "contract"  # legacy label only; contract is produced by ContextAgent
    QA_TEST_ARCHITECT = "qa_test_architect"
    DEVELOPER_GUIDELINE = "developer_guideline"
    AUTOMATION_CODING = "automation_coding"
    VALIDATION = "validation"
    FAILURE_ANALYSIS = "failure_analysis"
