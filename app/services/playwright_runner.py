"""Run Playwright smoke / contract checks against a live QA BASE_URL."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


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


def run_playwright_against_qa(
    base_url: str,
    locator_contract: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Launch headless Chromium, open the QA app, verify page load + contract data-testids.
    Returns a structured runtime report merged into ValidationReport.
    """
    from playwright.sync_api import sync_playwright

    testids = _collect_testids(locator_contract)
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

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
                checks.append({
                    "name": "page_load",
                    "passed": False,
                    "detail": str(exc),
                })
                errors.append(f"Page load failed: {exc}")
                browser.close()
                return _finalize(base_url, checks, errors, testids)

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
                    checks.append({"name": f"testid:{tid}", "passed": True, "detail": detail})
                except Exception as exc:
                    checks.append({
                        "name": f"testid:{tid}",
                        "passed": False,
                        "detail": str(exc),
                    })
                    errors.append(f"Missing data-testid '{tid}'")

            browser.close()
    except Exception as exc:
        logger.exception("Playwright runtime failed")
        errors.append(str(exc))
        checks.append({"name": "playwright_launch", "passed": False, "detail": str(exc)})

    return _finalize(base_url, checks, errors, testids)


def _finalize(
    base_url: str,
    checks: list[dict[str, Any]],
    errors: list[str],
    testids: list[str],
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
        "runtime_summary": (
            f"Playwright against {base_url}: {passed}/{total} checks passed"
            + (f" — {'; '.join(errors[:3])}" if errors else "")
        ),
    }
