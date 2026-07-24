from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    severity: str = Field(description="error | warning | info")
    category: str = Field(
        description="syntax | locator_mismatch | missing_assertion | style | runtime"
    )
    file_name: str = ""
    line: int | None = None
    message: str
    suggestion: str = ""


class ValidationReport(BaseModel):
    passed: bool = False
    total_checks: int = 0
    passed_checks: int = 0
    failed_checks: int = 0
    issues: list[ValidationIssue] = Field(default_factory=list)
    summary: str = Field(default="")
    locator_coverage_percent: float = Field(default=0.0)
    bdd_coverage_percent: float = Field(default=0.0)
    runtime_passed: bool | None = None
    runtime_summary: str = ""
    runtime_base_url: str | None = None
    runtime_checks: list[dict] = Field(default_factory=list)
    runtime_artifacts: list[dict] = Field(default_factory=list)
    runtime_artifacts_dir: str | None = None
