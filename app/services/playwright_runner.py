"""Run Playwright smoke / contract checks against a live QA BASE_URL."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from app.services.package_service import STORAGE_ROOT

logger = logging.getLogger(__name__)

ARTIFACTS_ROOT = STORAGE_ROOT / "qa_runs"


def _collect_testids(contract: dict[str, Any] | None) -> list[str]:
    ids: list[str] = []
    if not contract:
        return ids
    for page in contract.get("pages") or []:
        for loc in page.get("locators") or []:
            tid = (loc.get("data_testid") or "").strip()
            if tid:
                ids.append(tid)
    for loc in contract.get("shared_components") or []:
        tid = (loc.get("data_testid") or "").strip()
        if tid:
            ids.append(tid)
    # preserve order, unique
    seen: set[str] = set()
    out: list[str] = []
    for tid in ids:
        if tid not in seen:
            seen.add(tid)
            out.append(tid)
    return out


def _safe_name(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", value).strip("._")
    return cleaned[:80] or "artifact"


def _artifacts_dir(thread_id: str | None) -> Path:
    folder = ARTIFACTS_ROOT / _safe_name(thread_id or "unknown") / "artifacts"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _take_screenshot(page: Any, path: Path) -> str | None:
    try:
        page.screenshot(path=str(path), full_page=True)
        return str(path)
    except Exception:
        logger.warning("Failed to capture screenshot %s", path, exc_info=True)
        return None


def run_playwright_against_qa(
    base_url: str,
    locator_contract: dict[str, Any] | None = None,
    *,
    thread_id: str | None = None,
) -> dict[str, Any]:
    """
    Launch headless Chromium, open the QA app, verify page load + contract data-testids.
    Automatically captures:
      - after_load.png (always, after navigation)
      - page.html (DOM snapshot)
      - fail_<testid>.png (on each failed locator check)
    Returns a structured runtime report merged into ValidationReport.
    """
    from playwright.sync_api import sync_playwright

    testids = _collect_testids(locator_contract)
    checks: list[dict[str, Any]] = []
    errors: list[str] = []
    artifacts: list[dict[str, str]] = []
    art_dir = _artifacts_dir(thread_id)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                page.goto(base_url, wait_until="domcontentloaded", timeout=30000)
                checks.append({
                    "name": "page_load",
                    "passed": True,
                    "detail": f"Loaded {base_url}",
                })
            except Exception as exc:
                fail_shot = art_dir / "page_load_failed.png"
                shot = _take_screenshot(page, fail_shot)
                check: dict[str, Any] = {
                    "name": "page_load",
                    "passed": False,
                    "detail": str(exc),
                }
                if shot:
                    check["screenshot_path"] = shot
                    artifacts.append({"name": "page_load_failed.png", "path": shot, "kind": "screenshot"})
                checks.append(check)
                errors.append(f"Page load failed: {exc}")
                browser.close()
                return _finalize(base_url, checks, errors, testids, artifacts, art_dir)

            after_load = art_dir / "after_load.png"
            shot = _take_screenshot(page, after_load)
            if shot:
                artifacts.append({"name": "after_load.png", "path": shot, "kind": "screenshot"})
                checks[-1]["screenshot_path"] = shot

            try:
                html_path = art_dir / "page.html"
                html_path.write_text(page.content(), encoding="utf-8")
                artifacts.append({
                    "name": "page.html",
                    "path": str(html_path),
                    "kind": "html",
                })
            except Exception:
                logger.warning("Failed to save page.html", exc_info=True)

            for tid in testids:
                try:
                    loc = page.get_by_test_id(tid).first
                    # Prefer visible; fall back to attached (hidden-but-present controls)
                    try:
                        loc.wait_for(state="visible", timeout=4000)
                        detail = "visible"
                    except Exception:
                        loc.wait_for(state="attached", timeout=4000)
                        detail = "attached"
                    checks.append({
                        "name": f"testid:{tid}",
                        "passed": True,
                        "detail": detail,
                    })
                except Exception as exc:
                    fail_name = f"fail_{_safe_name(tid)}.png"
                    fail_path = art_dir / fail_name
                    fail_shot = _take_screenshot(page, fail_path)
                    check = {
                        "name": f"testid:{tid}",
                        "passed": False,
                        "detail": str(exc),
                    }
                    if fail_shot:
                        check["screenshot_path"] = fail_shot
                        artifacts.append({
                            "name": fail_name,
                            "path": fail_shot,
                            "kind": "screenshot",
                        })
                    checks.append(check)
                    errors.append(f"Missing data-testid '{tid}'")

            browser.close()
    except Exception as exc:
        logger.exception("Playwright runtime failed")
        errors.append(str(exc))
        checks.append({"name": "playwright_launch", "passed": False, "detail": str(exc)})

    return _finalize(base_url, checks, errors, testids, artifacts, art_dir)


def get_artifact_path(thread_id: str, filename: str) -> Path | None:
    """Resolve a safe artifact file under the thread's artifacts directory."""
    safe = Path(filename).name
    if not safe or safe in {".", ".."}:
        return None
    path = ARTIFACTS_ROOT / _safe_name(thread_id) / "artifacts" / safe
    if path.is_file():
        return path
    return None


def _finalize(
    base_url: str,
    checks: list[dict[str, Any]],
    errors: list[str],
    testids: list[str],
    artifacts: list[dict[str, str]],
    art_dir: Path,
) -> dict[str, Any]:
    passed = sum(1 for c in checks if c.get("passed"))
    total = len(checks)
    failed = total - passed
    ok = failed == 0 and total > 0
    return {
        "runtime_passed": ok,
        "runtime_total": total,
        "runtime_passed_count": passed,
        "runtime_failed_count": failed,
        "runtime_base_url": base_url,
        "runtime_testids_checked": testids,
        "runtime_checks": checks,
        "runtime_errors": errors,
        "runtime_artifacts": artifacts,
        "runtime_artifacts_dir": str(art_dir),
        "runtime_summary": (
            f"Playwright against {base_url}: {passed}/{total} checks passed"
            + (f" — {'; '.join(errors[:3])}" if errors else "")
            + (f" — {len(artifacts)} artifact(s) captured" if artifacts else "")
        ),
    }
