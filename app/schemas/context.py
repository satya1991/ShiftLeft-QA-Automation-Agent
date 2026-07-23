from pydantic import BaseModel, Field


class ContextAnalysis(BaseModel):
    business_objective: str = Field(default="")
    functional_requirments: list[str] = Field(default_factory=list)
    non_functional_requirments: list[str] = Field(default_factory=list)
    business_rules: list[str] = Field(default_factory=list)
    actors: list[str] = Field(default_factory=list)
    ui_screens: list[str] = Field(default_factory=list)
    api_endpoints: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
