from typing import TypedDict

from app.models.jira import JiraStory

class WorkflowState(TypedDict):
    issue_key:str
    story:JiraStory|None
    requirments:list[str]
    business_rules:list[str]
    retrieved_documents:list[str]
    generated_test_cases:list[str]
    generated_playwright_code:str|None
    validation_report:str|None