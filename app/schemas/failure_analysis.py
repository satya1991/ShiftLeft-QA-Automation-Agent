from pydantic import BaseModel, Field


class SuggestedFix(BaseModel):
    file_name: str
    issue: str
    fix_description: str
    code_snippet: str = ""


class FailureAnalysis(BaseModel):
    root_causes: list[str] = Field(default_factory=list)
    severity: str = Field(default="medium", description="critical | high | medium | low")
    affected_tests: list[str] = Field(default_factory=list)
    suggested_fixes: list[SuggestedFix] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    requires_human_intervention: bool = Field(default=False)
    summary: str = Field(default="")
