from pydantic import BaseModel, Field


class CreateJiraStoryRequest(BaseModel):
    project_key: str = Field(default="SCRUM")
    summary: str = Field(
        default="Implement User Login Page",
        min_length=3,
    )
    description: str = Field(
        default=(
            "As a registered user, I want to log in with my email and password "
            "so that I can access my dashboard.\n\n"
            "Acceptance Criteria:\n"
            "1. Login form with email and password fields.\n"
            "2. Client-side email validation.\n"
            "3. Inline validation errors for empty/malformed fields.\n"
            "4. Redirect to /dashboard on success.\n"
            "5. Show 'Invalid email or password' on failure.\n"
            "6. Rate limit after 5 failed attempts.\n"
            "7. 'Forgot Password?' link.\n"
            "8. 'Remember Me' checkbox.\n"
            "9. All interactive elements expose data-testid attributes for automation."
        ),
        min_length=3,
    )
    issue_type: str = "Story"
    priority: str | None = "High"
    labels: list[str] = Field(default_factory=lambda: ["shift-left", "authentication", "qa"])


class CreateJiraStoryResponse(BaseModel):
    key: str
    id: str | None = None
    url: str | None = None
    project_key: str
    summary: str
