from pydantic import BaseModel, Field


class DataTestIdRequirement(BaseModel):
    element_description: str
    data_testid: str
    html_element: str = Field(description="e.g. <button>, <input>, <a>")
    notes: str = ""


class ApiContract(BaseModel):
    method: str = Field(description="GET | POST | PUT | DELETE | PATCH")
    endpoint: str
    request_body: dict | None = None
    response_body: dict | None = None
    status_codes: list[int] = Field(default_factory=list)
    description: str = ""


class ErrorMessage(BaseModel):
    field: str
    condition: str
    message: str


class DeveloperGuideline(BaseModel):
    feature_name: str = Field(default="")
    data_testid_requirements: list[DataTestIdRequirement] = Field(default_factory=list)
    api_contracts: list[ApiContract] = Field(default_factory=list)
    validation_rules: list[str] = Field(default_factory=list)
    error_messages: list[ErrorMessage] = Field(default_factory=list)
    coding_standards: list[str] = Field(default_factory=list)
    accessibility_requirements: list[str] = Field(default_factory=list)
    state_management_notes: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
