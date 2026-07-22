from enum import Enum

class WorkflowStatus(str,Enum):
    PENDING="PENDING"
    RUNNING="RUNNING"
    COMPLETED="COMPLETED"
    FAILED="FAILED"

    class GraphNodes:
        START="start"
        CONTEXT="context"
        REQUIRMENT="requirment"
        TEST_ANALYSIS="test_analysis"
        AUTOMATION="automation"
        VALIDATION="validation"
        PERSISTENCE="persistence"
        END="end"