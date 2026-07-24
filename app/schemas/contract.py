from pydantic import BaseModel, Field


class LocatorItem(BaseModel):
    element_name: str = Field(description="Human-readable name")
    data_testid: str = Field(description="Strict data-testid value")
    element_type: str = Field(description="HTML element type: button, input, link, select, etc.")
    description: str = Field(default="")


class PageContract(BaseModel):
    page_name: str = Field(description="Name of the UI page")
    page_url: str = Field(default="")
    locators: list[LocatorItem] = Field(default_factory=list)


class LocatorContract(BaseModel):
    feature_name: str = Field(default="")
    pages: list[PageContract] = Field(default_factory=list)
    shared_components: list[LocatorItem] = Field(default_factory=list)
