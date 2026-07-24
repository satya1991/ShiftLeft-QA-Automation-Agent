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


def resolve_tested_package_path(state: dict[str, Any]) -> Path | None:
    """Locate the source package that was last uploaded / validated for this thread."""
    for key in ("last_tested_package_path", "feature_package_path"):
        raw = state.get(key)
        if raw:
            path = Path(str(raw))
            if path.is_file():
                return path

    thread_id = state.get("thread_id")
    if not thread_id:
        return None

    name = state.get("last_tested_package_name") or state.get("feature_package_name")
    return get_upload_path(str(thread_id), name if isinstance(name, str) else None)


def _embed_tested_source(zf: zipfile.ZipFile, source_path: Path) -> str:
    """
    Put the tested upload into the download ZIP under tested_source/.

    - If the upload is itself a ZIP, extract its members into tested_source/
      so the developer can open/edit files directly.
    - Otherwise attach the file as tested_source/<filename>.
    """
    arc_root = "tested_source"
    if source_path.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(source_path, "r") as src:
                names = [n for n in src.namelist() if n and not n.endswith("/")]
                if names:
                    for name in src.namelist():
                        if name.endswith("/"):
                            continue
                        # Avoid path traversal
                        safe = Path(name).as_posix().lstrip("/")
                        if ".." in safe.split("/"):
                            continue
                        zf.writestr(f"{arc_root}/{safe}", src.read(name))
                    return arc_root
        except zipfile.BadZipFile:
            pass

    dest_name = source_path.name or "feature-package.bin"
    zf.write(source_path, arcname=f"{arc_root}/{dest_name}")
    return f"{arc_root}/{dest_name}"


def build_dev_package(state: dict[str, Any]) -> bytes:
    jira_key = state.get("jira_key") or "UNKNOWN"
    is_bug_fix = bool(state.get("failure_analysis"))
    tested_path = resolve_tested_package_path(state)

    package = {
        "jira_key": jira_key,
        "project_key": state.get("project_key"),
        "thread_id": state.get("thread_id"),
        "package_kind": "bug_fix" if is_bug_fix else "feature_development",
        "locator_contract": state.get("locator_contract"),
        "dev_guidelines": state.get("dev_guidelines"),
        "bdd_test_cases": state.get("bdd_test_cases") or [],
        "test_plan": state.get("test_plan"),
        "context_analysis": state.get("context_analysis"),
        "failure_analysis": state.get("failure_analysis"),
        "validation_report": state.get("validation_report"),
        "tested_source_included": bool(tested_path and tested_path.is_file()),
        "tested_source_name": (
            state.get("last_tested_package_name")
            or state.get("feature_package_name")
            or (tested_path.name if tested_path else None)
        ),
    }

    if is_bug_fix:
        contents_lines = [
            "- `failure_analysis.json` — root causes and suggested fixes from failed validation",
            "- `validation_report.json` — what the Validation Agent reported",
            "- `tested_source/` — application source that was tested (fix this and re-upload)",
            "- `locator_contract.json` — required `data-testid` locators",
            "- `developer_guidelines.json` — revised implementation guidance after failures",
            "- `bdd_test_cases.json` — BDD scenarios from QA Test Architect",
            "- `test_plan.json` — automation strategy and Playwright test cases",
            "- `context_analysis.json` — business context",
            "- `package_manifest.json` — full package bundle",
        ]
        if not package["tested_source_included"]:
            contents_lines[2] = (
                "- `tested_source/` — **missing**: no feature ZIP was uploaded before "
                "validation (Docker-only QA). Obtain source another way, then upload a ZIP."
            )
        instructions = (
            "1. Open `failure_analysis.json` (and `validation_report.json`) to see what failed.\n"
            "2. Fix the application under `tested_source/` (this is the code that was tested).\n"
            "3. Apply revised rules from `developer_guidelines.json` and keep "
            "`data-testid` values from `locator_contract.json`.\n"
            "4. Zip the fixed source and upload it in the dashboard (and/or refresh the "
            "QA environment), then continue to Automation → Validation.\n"
        )
        title = f"# ShiftLeft QA — Bug-Fix Package for {jira_key}\n\n"
    else:
        contents_lines = [
            "- `locator_contract.json` — required `data-testid` locators",
            "- `developer_guidelines.json` — API contracts, validation rules, coding standards",
            "- `bdd_test_cases.json` — BDD scenarios from QA Test Architect",
            "- `test_plan.json` — automation strategy and Playwright test cases",
            "- `context_analysis.json` — business context",
            "- `package_manifest.json` — full package bundle",
        ]
        instructions = (
            "1. Import all `data-testid` values from `locator_contract.json` into the UI.\n"
            "2. Follow `developer_guidelines.json` for APIs, validation, and accessibility.\n"
            "3. Implement UI, APIs, database changes, and business logic.\n"
            "4. Zip your completed feature artifacts and upload them in the dashboard "
            "to unlock Automation Coding.\n"
        )
        title = f"# ShiftLeft QA — Developer Package for {jira_key}\n\n"

    readme = (
        title
        + "## Contents\n"
        + "\n".join(contents_lines)
        + "\n\n## Instructions\n"
        + instructions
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

        if package["failure_analysis"] is not None:
            zf.writestr(
                "failure_analysis.json",
                json.dumps(package["failure_analysis"], indent=2),
            )
        if package["validation_report"] is not None:
            zf.writestr(
                "validation_report.json",
                json.dumps(package["validation_report"], indent=2),
            )

        if tested_path and tested_path.is_file():
            _embed_tested_source(zf, tested_path)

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
    files = [p for p in sorted(thread_dir.glob("*")) if p.is_file()]
    return files[-1] if files else None
