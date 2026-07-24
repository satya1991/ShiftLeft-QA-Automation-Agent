from pydantic import BaseModel, Field


class CodeFile(BaseModel):
    file_name: str
    file_path: str = Field(default="")
    language: str = Field(default="typescript")
    code: str


class AutomationCode(BaseModel):
    framework: str = Field(default="playwright", description="playwright | cypress")
    page_objects: list[CodeFile] = Field(default_factory=list)
    test_files: list[CodeFile] = Field(default_factory=list)
    fixtures: list[CodeFile] = Field(default_factory=list)
    utilities: list[CodeFile] = Field(default_factory=list)
    config: dict = Field(default_factory=dict)
    setup_instructions: list[str] = Field(default_factory=list)
