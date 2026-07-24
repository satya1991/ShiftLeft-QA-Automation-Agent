"""
Demo-style UI happy flow - real browser clicks, typed feedback, download/upload.
Behaves like a human walking through HITL #1 (QA), #2 (Dev), #3 (SDET).
Keeps the browser open on the COMPLETED lifecycle review screen.
"""

from pathlib import Path
import tempfile
import zipfile

from playwright.sync_api import Page, expect, sync_playwright

BASE = "http://localhost:3001"
EMAIL = "admin@shiftleft.qa"
PASSWORD = "Admin@123"
JIRA_KEY = "SCRUM-6"
PROJECT_KEY = "SCRUM"


def _pause(page: Page, ms: int = 1200) -> None:
    page.wait_for_timeout(ms)


def _type_like_human(page: Page, locator, text: str, delay_ms: int = 35) -> None:
    locator.click()
    locator.fill("")
    locator.press_sequentially(text, delay=delay_ms)


def _scroll_review_sections(page: Page) -> None:
    for heading in (
        "Context Analysis",
        "Locator Contract",
        "BDD Test Cases",
        "Test Plan",
        "Developer Guidelines",
        "Developer Package Handoff",
        "Generated Automation Code",
        "Lifecycle Review",
    ):
        section = page.get_by_role("heading", name=heading)
        if section.count() and section.first.is_visible():
            section.first.scroll_into_view_if_needed()
            # Expand collapsed artifact panels so content is visible in the demo
            try:
                summary = section.first.locator("xpath=ancestor::summary[1]")
                if summary.count():
                    details = section.first.locator("xpath=ancestor::details[1]")
                    if details.count() and details.get_attribute("open") is None:
                        summary.click()
            except Exception:
                pass
            _pause(page, 1200)


def _make_feature_zip() -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp.close()
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "FEATURE_NOTES.md",
            (
                "# Feature implementation complete\n\n"
                "## Team: Frontend + Backend\n"
                "- Imported all data-testid values from locator_contract.json\n"
                "- Implemented Login UI (email, password, OAuth buttons)\n"
                "- Wired POST /auth/login and session handling\n"
                "- Added Remember Me + Forgot Password link\n"
                "- Ready for Automation Coding Agent\n"
            ),
        )
        zf.writestr(
            "implemented_locators.json",
            (
                "{\n"
                '  "login-email-input": true,\n'
                '  "login-password-input": true,\n'
                '  "login-submit-btn": true,\n'
                '  "login-google-btn": true,\n'
                '  "login-microsoft-btn": true\n'
                "}\n"
            ),
        )
    return tmp.name


def main() -> None:
    feature_zip = _make_feature_zip()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=750)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            accept_downloads=True,
        )
        page = context.new_page()

        print("DEMO: Opening login...")
        page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        page.goto(f"{BASE}/login", wait_until="networkidle")
        _pause(page, 1500)

        print("DEMO: Signing in as admin...")
        email = page.get_by_placeholder("Enter your email")
        email.wait_for(state="visible", timeout=30000)
        _type_like_human(page, email, EMAIL, delay_ms=40)
        _pause(page, 400)
        _type_like_human(page, page.get_by_placeholder("Enter your password"), PASSWORD, delay_ms=45)
        _pause(page, 600)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_url("**/", timeout=30000)
        expect(page.get_by_text("QA Dashboard")).to_be_visible(timeout=15000)
        _pause(page, 1500)

        print(f"DEMO: Starting QA workflow for {JIRA_KEY} (mocked Jira)...")
        jira = page.get_by_placeholder("Jira Key (e.g. SCRUM-6)")
        jira.scroll_into_view_if_needed()
        _type_like_human(page, jira, JIRA_KEY)
        _pause(page, 400)
        _type_like_human(page, page.get_by_placeholder("Project Key (optional)"), PROJECT_KEY)
        _pause(page, 800)
        page.get_by_role("button", name="Generate QA Artifacts").click()
        print("DEMO: Waiting for agents (Context -> Contract -> QA Test Architect)...")

        try:
            page.wait_for_url("**/review/**", timeout=300000)
        except Exception:
            err = page.locator(".bg-red-50").first
            if err.count():
                print("Start failed:", err.inner_text())
            raise

        expect(page.get_by_text("QA / Product Approval")).to_be_visible(timeout=60000)
        print("DEMO HITL #1: QA Lead reviewing artifacts...")
        _pause(page, 2000)
        _scroll_review_sections(page)

        feedback1 = page.get_by_placeholder(
            "Required for Request Changes — describe what to rewrite. Optional for Approve."
        )
        feedback1.scroll_into_view_if_needed()
        _pause(page, 500)
        _type_like_human(
            page,
            feedback1,
            "QA Lead: Contract and BDD look solid for login. "
            "Please proceed to Developer Guidelines.",
            delay_ms=28,
        )
        _pause(page, 1500)
        print("DEMO HITL #1: Clicking Approve & Continue...")
        page.get_by_role("button", name="Approve & Continue").click()

        expect(page.get_by_text("Feature Development Gate")).to_be_visible(timeout=300000)
        print("DEMO HITL #2: Developer reviewing guidelines...")
        _pause(page, 2500)

        guidelines = page.get_by_role("heading", name="Developer Guidelines")
        if guidelines.count():
            guidelines.first.scroll_into_view_if_needed()
            _pause(page, 3000)

        handoff = page.get_by_role("heading", name="Developer Package Handoff")
        handoff.scroll_into_view_if_needed()
        _pause(page, 2500)

        print("DEMO HITL #2: Downloading Dev package from Developer Guideline Agent...")
        download_btn = page.get_by_role("button", name="Download Dev Package (ZIP)")
        download_btn.scroll_into_view_if_needed()
        _pause(page, 2000)
        with page.expect_download(timeout=60000) as download_info:
            download_btn.click()
        download = download_info.value
        print(f"DEMO HITL #2: Downloaded -> {download.suggested_filename}")
        _pause(page, 4000)

        print("DEMO HITL #2: Starting Demo Docker QA environment...")
        start_demo = page.get_by_role("button", name="Start Demo Docker QA (login app)")
        start_demo.scroll_into_view_if_needed()
        _pause(page, 1500)
        start_demo.click()
        expect(page.get_by_text("QA ready")).to_be_visible(timeout=180000)
        _pause(page, 3500)

        feedback2 = page.get_by_placeholder(
            "Notes about the feature implementation (optional)..."
        )
        feedback2.scroll_into_view_if_needed()
        _type_like_human(
            page,
            feedback2,
            "Dev team: Feature deployed as Docker QA image. "
            "Login UI exposes all contract data-testid attributes. "
            "Ready for Automation Coding + Playwright validation.",
            delay_ms=28,
        )
        _pause(page, 2000)
        print("DEMO HITL #2: Confirming feature complete...")
        page.get_by_role("button", name="Feature Complete — Generate Automation").click()

        expect(page.get_by_text("Automation Lead / SDET Review")).to_be_visible(timeout=300000)
        print("DEMO HITL #3: SDET reviewing generated Playwright code...")
        _pause(page, 2500)
        _scroll_review_sections(page)

        feedback3 = page.get_by_placeholder(
            "Notes about the automation review (optional)..."
        )
        feedback3.scroll_into_view_if_needed()
        _type_like_human(
            page,
            feedback3,
            "SDET: Playwright specs and page objects look good. "
            "Locator usage matches the contract. Approving for validation.",
            delay_ms=28,
        )
        _pause(page, 1500)
        print("DEMO HITL #3: Approving automation...")
        page.get_by_role("button", name="Approve Automation — Validate").click()

        page.wait_for_url("**/result/**", timeout=300000)
        expect(page.get_by_text("Workflow Completed")).to_be_visible(timeout=60000)
        status = page.locator("span").filter(has_text="COMPLETED").first
        expect(status).to_be_visible(timeout=60000)
        print("DEMO: Workflow COMPLETED - expanding lifecycle drawers for review...")

        lifecycle = page.get_by_role("heading", name="Lifecycle Review")
        lifecycle.scroll_into_view_if_needed()
        _pause(page, 2000)

        expand_all = page.get_by_role("button", name="Expand all")
        if expand_all.count():
            expand_all.click()
            _pause(page, 2500)

        # Open a few drawers manually so the user sees expand/collapse
        for title in (
            "5. Developer Guideline Agent",
            "6. HITL #2 — Feature Development",
            "7. Automation Coding Agent",
        ):
            btn = page.get_by_role("button", name=title)
            if btn.count():
                btn.first.scroll_into_view_if_needed()
                _pause(page, 1500)

        page.mouse.wheel(0, 300)
        print(
            "DEMO: COMPLETED screen is ready. Browser will stay open for you to click around "
            "(View Jira Ticket, lifecycle drawers, etc.). Close the Chromium window when finished."
        )
        # Keep browser open until the user closes it (or ~2 hours max)
        try:
            while True:
                if page.is_closed():
                    break
                page.wait_for_timeout(5000)
        except Exception:
            page.wait_for_timeout(7_200_000)

        try:
            context.close()
        except Exception:
            pass
        try:
            browser.close()
        except Exception:
            pass

    Path(feature_zip).unlink(missing_ok=True)
    print("DEMO finished successfully.")


if __name__ == "__main__":
    main()
