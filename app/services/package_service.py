import io
import json
import zipfile
from pathlib import Path
from typing import Any

STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage"
UPLOADS_DIR = STORAGE_ROOT / "uploads"
PACKAGES_DIR = STORAGE_ROOT / "packages"


def _ensure_dirs() -> None:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    PACKAGES_DIR.mkdir(parents=True, exist_ok=True)


def build_dev_package(state: dict[str, Any]) -> bytes:
    jira_key = state.get("jira_key") or "UNKNOWN"
    package = {
        "jira_key": jira_key,
        "project_key": state.get("project_key"),
        "thread_id": state.get("thread_id"),
        "locator_contract": state.get("locator_contract"),
        "dev_guidelines": state.get("dev_guidelines"),
        "bdd_test_cases": state.get("bdd_test_cases") or [],
        "test_plan": state.get("test_plan"),
        "context_analysis": state.get("context_analysis"),
    }

    readme = (
        f"# ShiftLeft QA — Developer Package for {jira_key}\n\n"
        "## Contents\n"
        "- `locator_contract.json` — required `data-testid` locators\n"
        "- `developer_guidelines.json` — API contracts, validation rules, coding standards\n"
        "- `bdd_test_cases.json` — BDD scenarios from QA Test Architect\n"
        "- `test_plan.json` — automation strategy and Playwright test cases\n"
        "- `context_analysis.json` — business context\n"
        "- `package_manifest.json` — full package bundle\n\n"
        "## Instructions\n"
        "1. Import all `data-testid` values from `locator_contract.json` into the UI.\n"
        "2. Follow `developer_guidelines.json` for APIs, validation, and accessibility.\n"
        "3. Implement UI, APIs, database changes, and business logic.\n"
        "4. Zip your completed feature artifacts and upload them in the dashboard "
        "to unlock Automation Coding.\n"
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", readme)
        zf.writestr("package_manifest.json", json.dumps(package, indent=2))
        zf.writestr(
            "locator_contract.json",
            json.dumps(package["locator_contract"] or {}, indent=2),
        )
        zf.writestr(
            "developer_guidelines.json",
            json.dumps(package["dev_guidelines"] or {}, indent=2),
        )
        zf.writestr(
            "bdd_test_cases.json",
            json.dumps(package["bdd_test_cases"], indent=2),
        )
        zf.writestr(
            "test_plan.json",
            json.dumps(package["test_plan"] or {}, indent=2),
        )
        zf.writestr(
            "context_analysis.json",
            json.dumps(package["context_analysis"] or {}, indent=2),
        )
    return buffer.getvalue()


def save_feature_upload(thread_id: str, filename: str, content: bytes) -> dict[str, str]:
    _ensure_dirs()
    thread_dir = UPLOADS_DIR / thread_id
    thread_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name or "feature-package.zip"
    target = thread_dir / safe_name
    target.write_bytes(content)
    return {
        "feature_package_path": str(target),
        "feature_package_name": safe_name,
    }


def get_upload_path(thread_id: str, filename: str | None = None) -> Path | None:
    thread_dir = UPLOADS_DIR / thread_id
    if not thread_dir.exists():
        return None
    if filename:
        path = thread_dir / Path(filename).name
        return path if path.exists() else None
    files = sorted(thread_dir.glob("*"))
    return files[-1] if files else None
