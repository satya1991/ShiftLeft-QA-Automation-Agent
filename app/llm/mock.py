from typing import Any
import logging

from app.llm.base import BaseLLM

logger = logging.getLogger(__name__)

MOCK_CONTEXT = {
    "context_analysis": {
        "business_objective": "Implement user login functionality with email/password authentication, social login, and session management",
        "functional_requirments": [
            "User can login with email and password",
            "User can login via Google OAuth",
            "User can login via Microsoft OAuth",
            "Show validation errors for invalid credentials",
            "Remember me checkbox persists session",
            "Forgot password link redirects to reset flow",
        ],
        "non_functional_requirments": [
            "Page load under 2 seconds",
            "WCAG 2.1 AA accessibility compliance",
            "Responsive design for mobile and desktop",
        ],
        "business_rules": [
            "Password must be at least 8 characters",
            "Account locks after 5 failed attempts",
            "Session expires after 60 minutes of inactivity",
        ],
        "actors": ["End User", "OAuth Provider", "Authentication Service"],
        "ui_screens": ["Login Page", "Forgot Password Page", "Dashboard"],
        "api_endpoints": ["POST /auth/login", "POST /auth/oauth/google", "POST /auth/oauth/microsoft", "POST /auth/forgot-password"],
        "dependencies": ["OAuth 2.0 Provider", "SMTP Service", "Session Store"],
        "risks": ["OAuth provider downtime", "Brute force attacks", "Session hijacking"],
        "assumptions": ["Users have valid email addresses", "OAuth providers are pre-configured"],
    },
    "locator_contract": {
        "feature_name": "User Login",
        "pages": [
            {
                "page_name": "Login Page",
                "page_url": "/login",
                "locators": [
                    {"element_name": "Email Input", "data_testid": "login-email-input", "element_type": "input", "description": "Email address field"},
                    {"element_name": "Password Input", "data_testid": "login-password-input", "element_type": "input", "description": "Password field"},
                    {"element_name": "Show Password Toggle", "data_testid": "login-show-password-toggle", "element_type": "button", "description": "Toggle password visibility"},
                    {"element_name": "Remember Me Checkbox", "data_testid": "login-remember-me", "element_type": "input", "description": "Remember me checkbox"},
                    {"element_name": "Forgot Password Link", "data_testid": "login-forgot-password-link", "element_type": "a", "description": "Link to forgot password page"},
                    {"element_name": "Sign In Button", "data_testid": "login-submit-btn", "element_type": "button", "description": "Submit login form"},
                    {"element_name": "Google Login Button", "data_testid": "login-google-btn", "element_type": "button", "description": "Login via Google"},
                    {"element_name": "Microsoft Login Button", "data_testid": "login-microsoft-btn", "element_type": "button", "description": "Login via Microsoft"},
                    {"element_name": "Error Message", "data_testid": "login-error-message", "element_type": "div", "description": "Error message display"},
                ],
            }
        ],
        "shared_components": [
            {"element_name": "Loading Spinner", "data_testid": "loading-spinner", "element_type": "div", "description": "Global loading indicator"},
        ],
    },
}

# Kept for backward compatibility if any caller still expects a flat contract blob.
MOCK_CONTRACT = MOCK_CONTEXT["locator_contract"]


MOCK_TEST_PLAN = {
    "feature_name": "User Login",
    "feature_description": "End-to-end test suite for user login functionality including form validation, social login, and error handling",
    "scenarios": [
        {
            "scenario_name": "Successful login with valid credentials",
            "tags": ["@smoke", "@login"],
            "steps": [
                {"keyword": "Given", "step": "user is on the login page"},
                {"keyword": "When", "step": "user enters valid email and password"},
                {"keyword": "And", "step": "user clicks the Sign In button"},
                {"keyword": "Then", "step": "user is redirected to the dashboard"},
            ],
            "priority": "high",
            "related_data_testids": ["login-email-input", "login-password-input", "login-submit-btn"],
        },
        {
            "scenario_name": "Login fails with invalid password",
            "tags": ["@regression", "@login", "@negative"],
            "steps": [
                {"keyword": "Given", "step": "user is on the login page"},
                {"keyword": "When", "step": "user enters valid email and wrong password"},
                {"keyword": "And", "step": "user clicks the Sign In button"},
                {"keyword": "Then", "step": "error message is displayed"},
            ],
            "priority": "high",
            "related_data_testids": ["login-email-input", "login-password-input", "login-submit-btn", "login-error-message"],
        },
        {
            "scenario_name": "Login with empty fields shows validation",
            "tags": ["@regression", "@validation"],
            "steps": [
                {"keyword": "Given", "step": "user is on the login page"},
                {"keyword": "When", "step": "user clicks Sign In without entering credentials"},
                {"keyword": "Then", "step": "validation errors are shown for email and password"},
            ],
            "priority": "medium",
            "related_data_testids": ["login-submit-btn", "login-error-message"],
        },
    ],
    "automation_test_cases": [
        {
            "test_id": "TC-LOGIN-001",
            "test_name": "Successful login with valid credentials",
            "description": "Verify user can login with correct email and password",
            "related_scenario": "Successful login with valid credentials",
            "priority": "high",
            "tags": ["smoke", "login"],
            "data_testids": ["login-email-input", "login-password-input", "login-submit-btn"],
            "preconditions": ["User account exists with valid credentials"],
            "steps": ["Navigate to /login", "Fill email field", "Fill password field", "Click Sign In"],
            "expected_results": ["User redirected to dashboard", "Auth token stored"],
            "assertions": ["expect(page).toHaveURL('/dashboard')", "expect(localStorage.getItem('token')).toBeTruthy()"],
        },
        {
            "test_id": "TC-LOGIN-002",
            "test_name": "Login fails with invalid password",
            "description": "Verify error message on wrong password",
            "related_scenario": "Login fails with invalid password",
            "priority": "high",
            "tags": ["regression", "negative"],
            "data_testids": ["login-email-input", "login-password-input", "login-submit-btn", "login-error-message"],
            "preconditions": ["User account exists"],
            "steps": ["Navigate to /login", "Fill email", "Fill wrong password", "Click Sign In"],
            "expected_results": ["Error message displayed", "User stays on login page"],
            "assertions": ["expect(page.getByTestId('login-error-message')).toBeVisible()"],
        },
    ],
    "smoke_tests": ["TC-LOGIN-001"],
    "regression_tests": ["TC-LOGIN-001", "TC-LOGIN-002"],
    "page_objects": [
        {
            "class_name": "LoginPage",
            "page_url": "/login",
            "methods": ["fillEmail", "fillPassword", "clickSignIn", "getErrorMessage", "clickGoogleLogin"],
            "data_testids_used": ["login-email-input", "login-password-input", "login-submit-btn", "login-error-message", "login-google-btn"],
        }
    ],
    "fixtures": [
        {"fixture_name": "loginPage", "description": "Navigate to login page and return LoginPage POM", "scope": "function"},
        {"fixture_name": "authenticatedPage", "description": "Login and return authenticated browser context", "scope": "function"},
    ],
    "automation_strategy": [
        "Use Playwright Test with TypeScript",
        "Page Object Model for UI abstraction",
        "Data-driven tests with test fixtures",
    ],
    "traceability": [
        "TC-LOGIN-001 -> BDD: Successful login with valid credentials",
        "TC-LOGIN-002 -> BDD: Login fails with invalid password",
    ],
    "test_data_requirements": ["Valid user credentials", "Invalid passwords for negative tests"],
    "assumptions": ["Test environment has seeded user accounts"],
}

MOCK_DEV_GUIDELINES = {
    "feature_name": "User Login",
    "data_testid_requirements": [
        {"element_description": "Email input field", "data_testid": "login-email-input", "html_element": "<input>", "notes": "type=email required"},
        {"element_description": "Password input field", "data_testid": "login-password-input", "html_element": "<input>", "notes": "type=password"},
        {"element_description": "Sign in submit button", "data_testid": "login-submit-btn", "html_element": "<button>", "notes": "type=submit"},
        {"element_description": "Error message container", "data_testid": "login-error-message", "html_element": "<div>", "notes": "role=alert"},
        {"element_description": "Google OAuth button", "data_testid": "login-google-btn", "html_element": "<button>", "notes": ""},
        {"element_description": "Microsoft OAuth button", "data_testid": "login-microsoft-btn", "html_element": "<button>", "notes": ""},
    ],
    "api_contracts": [
        {
            "method": "POST",
            "endpoint": "/auth/login",
            "request_body": {"username": "string (email)", "password": "string"},
            "response_body": {"access_token": "string", "token_type": "bearer"},
            "status_codes": [200, 401, 422],
            "description": "Authenticate user and return JWT",
        },
    ],
    "validation_rules": ["Email must be valid format", "Password minimum 8 characters"],
    "error_messages": [
        {"field": "email", "condition": "empty", "message": "Email is required"},
        {"field": "password", "condition": "empty", "message": "Password is required"},
        {"field": "credentials", "condition": "invalid", "message": "Invalid email or password"},
    ],
    "coding_standards": ["Use data-testid attributes on all interactive elements", "Follow ARIA best practices"],
    "accessibility_requirements": ["All form inputs must have associated labels", "Error messages use role=alert"],
    "state_management_notes": ["Store auth token in localStorage", "Clear token on logout"],
    "dependencies": ["react-router-dom for navigation", "fetch API for HTTP calls"],
}

MOCK_AUTOMATION_CODE = {
    "framework": "playwright",
    "page_objects": [
        {
            "file_name": "login.page.ts",
            "file_path": "tests/pages/login.page.ts",
            "language": "typescript",
            "code": (
                "import { Page, Locator } from '@playwright/test';\n\n"
                "export class LoginPage {\n"
                "  readonly page: Page;\n"
                "  readonly emailInput: Locator;\n"
                "  readonly passwordInput: Locator;\n"
                "  readonly submitBtn: Locator;\n"
                "  readonly errorMessage: Locator;\n"
                "  readonly googleBtn: Locator;\n\n"
                "  constructor(page: Page) {\n"
                "    this.page = page;\n"
                "    this.emailInput = page.getByTestId('login-email-input');\n"
                "    this.passwordInput = page.getByTestId('login-password-input');\n"
                "    this.submitBtn = page.getByTestId('login-submit-btn');\n"
                "    this.errorMessage = page.getByTestId('login-error-message');\n"
                "    this.googleBtn = page.getByTestId('login-google-btn');\n"
                "  }\n\n"
                "  async goto() {\n"
                "    await this.page.goto('/login');\n"
                "  }\n\n"
                "  async fillEmail(email: string) {\n"
                "    await this.emailInput.fill(email);\n"
                "  }\n\n"
                "  async fillPassword(password: string) {\n"
                "    await this.passwordInput.fill(password);\n"
                "  }\n\n"
                "  async clickSignIn() {\n"
                "    await this.submitBtn.click();\n"
                "  }\n\n"
                "  async getErrorMessage(): Promise<string> {\n"
                "    return await this.errorMessage.textContent() || '';\n"
                "  }\n"
                "}\n"
            ),
        }
    ],
    "test_files": [
        {
            "file_name": "login.spec.ts",
            "file_path": "tests/login.spec.ts",
            "language": "typescript",
            "code": (
                "import { test, expect } from '@playwright/test';\n"
                "import { LoginPage } from './pages/login.page';\n\n"
                "test.describe('User Login - Successful login with valid credentials', () => {\n"
                "  test('TC-LOGIN-001: should login successfully', async ({ page }) => {\n"
                "    const loginPage = new LoginPage(page);\n"
                "    await loginPage.goto();\n"
                "    await loginPage.fillEmail('admin@shiftleft.qa');\n"
                "    await loginPage.fillPassword('Admin@123');\n"
                "    await loginPage.clickSignIn();\n"
                "    await expect(page).toHaveURL(/dashboard/);\n"
                "  });\n"
                "});\n\n"
                "test.describe('User Login - Login fails with invalid password', () => {\n"
                "  test('TC-LOGIN-002: should show error on wrong password', async ({ page }) => {\n"
                "    const loginPage = new LoginPage(page);\n"
                "    await loginPage.goto();\n"
                "    await loginPage.fillEmail('admin@shiftleft.qa');\n"
                "    await loginPage.fillPassword('wrongpassword');\n"
                "    await loginPage.clickSignIn();\n"
                "    await expect(page.getByTestId('login-error-message')).toBeVisible();\n"
                "  });\n"
                "});\n"
            ),
        }
    ],
    "fixtures": [
        {
            "file_name": "auth.fixture.ts",
            "file_path": "tests/fixtures/auth.fixture.ts",
            "language": "typescript",
            "code": (
                "import { test as base } from '@playwright/test';\n"
                "import { LoginPage } from '../pages/login.page';\n\n"
                "export const test = base.extend<{ loginPage: LoginPage }>({\n"
                "  loginPage: async ({ page }, use) => {\n"
                "    const loginPage = new LoginPage(page);\n"
                "    await loginPage.goto();\n"
                "    await use(loginPage);\n"
                "  },\n"
                "});\n"
            ),
        }
    ],
    "utilities": [],
    "config": {"baseURL": "http://localhost:3000", "timeout": 30000},
    "setup_instructions": ["npm init playwright@latest", "npx playwright install"],
}

MOCK_FAILURE_ANALYSIS = {
    "root_causes": ["Locator 'login-show-password-toggle' not found in generated code"],
    "severity": "medium",
    "affected_tests": ["TC-LOGIN-001"],
    "suggested_fixes": [
        {
            "file_name": "login.page.ts",
            "issue": "Missing show password toggle locator",
            "fix_description": "Add showPasswordToggle locator to LoginPage class",
            "code_snippet": "readonly showPasswordToggle: Locator;\n// in constructor:\nthis.showPasswordToggle = page.getByTestId('login-show-password-toggle');",
        }
    ],
    "recommendations": ["Add locators for all contract elements to page objects"],
    "requires_human_intervention": False,
    "summary": "Minor locator coverage gap detected. One contract locator not mapped to page object.",
}


def _detect_agent(system_prompt: str) -> dict[str, Any]:
    p = system_prompt.strip().lower()
    first_lines = p[:200]

    if "technical lead" in first_lines or "developerguideline" in p:
        return MOCK_DEV_GUIDELINES

    if "root-cause analysis" in first_lines or ("failure" in first_lines and "qa engineer" in first_lines):
        return MOCK_FAILURE_ANALYSIS

    if "sdet" in first_lines or "automation engineer" in first_lines:
        return MOCK_AUTOMATION_CODE

    if "test architect" in first_lines:
        return MOCK_TEST_PLAN

    if "solution architect" in first_lines or "ui test automation contracts" in first_lines:
        return MOCK_CONTRACT

    if "business analyst" in first_lines or "locator_contract" in first_lines[:800]:
        return MOCK_CONTEXT

    return MOCK_CONTEXT


class MockLLM(BaseLLM):

    @property
    def provider_name(self) -> str:
        return "Mock"

    def invoke(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self._log_request()
        result = _detect_agent(system_prompt)
        logger.info("MockLLM returning pre-built response for detected agent")
        self._log_response()
        return result
