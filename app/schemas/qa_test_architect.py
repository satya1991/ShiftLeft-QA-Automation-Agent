from pydantic import BaseModel, Field


class BDDStep(BaseModel):
    keyword: str = Field(description="Given | When | Then | And | But")
    step: str = Field(description="Plain-English step description")


class BDDScenario(BaseModel):
    scenario_name: str
    tags: list[str] = Field(default_factory=list)
    steps: list[BDDStep] = Field(default_factory=list)
    priority: str = Field(default="medium", description="high | medium | low")
    related_data_testids: list[str] = Field(default_factory=list)


class PageObjectSpec(BaseModel):
    class_name: str
    page_url: str = ""
    methods: list[str] = Field(default_factory=list)
    data_testids_used: list[str] = Field(default_factory=list)


class FixtureSpec(BaseModel):
    fixture_name: str
    description: str = ""
    scope: str = Field(default="function", description="function | module | session")


class PlaywrightTestCase(BaseModel):
    test_id: str = Field(description="Unique test case id e.g. TC-LOGIN-001")
    test_name: str
    description: str = ""
    related_scenario: str = ""
    priority: str = Field(default="medium")
    tags: list[str] = Field(default_factory=list)
    data_testids: list[str] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected_results: list[str] = Field(default_factory=list)
    assertions: list[str] = Field(default_factory=list)


class TestPlan(BaseModel):
    feature_name: str = Field(default="")
    feature_description: str = Field(default="")
    scenarios: list[BDDScenario] = Field(default_factory=list)
    automation_test_cases: list[PlaywrightTestCase] = Field(default_factory=list)
    smoke_tests: list[str] = Field(default_factory=list)
    regression_tests: list[str] = Field(default_factory=list)
    page_objects: list[PageObjectSpec] = Field(default_factory=list)
    fixtures: list[FixtureSpec] = Field(default_factory=list)
    automation_strategy: list[str] = Field(default_factory=list)
    traceability: list[str] = Field(default_factory=list)
    test_data_requirements: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
