"""One-shot: create the live Login story in Jira and print the key."""
from app.core.config import get_settings

get_settings.cache_clear()
from app.core.config import settings
from app.integrations.jira.service import JiraService

print("JIRA_USE_MOCK=", settings.JIRA_USE_MOCK)
svc = JiraService()
desc = (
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
    "9. All interactive elements expose data-testid attributes for automation.\n\n"
    "Shift-Left QA Platform seed story for end-to-end workflow."
)

try:
    created = svc.create_story(
        project_key=settings.JIRA_PROJECT_KEY or "SCRUM",
        summary="Implement User Login Page",
        description=desc,
        issue_type="Story",
        labels=["shift-left", "authentication", "qa"],
        priority="High",
    )
except Exception as exc:
    print("retry without priority:", exc)
    created = svc.create_story(
        project_key=settings.JIRA_PROJECT_KEY or "SCRUM",
        summary="Implement User Login Page",
        description=desc,
        issue_type="Story",
        labels=["shift-left", "authentication", "qa"],
        priority=None,
    )

key = created["key"]
story = svc.get_story(key)
base = (settings.JIRA_BASE_URL or "").rstrip("/")
print("CREATED", key)
print("SUMMARY", story.summary)
print("DESC", (story.description or "")[:220].replace("\n", " | "))
print("URL", f"{base}/browse/{key}")
