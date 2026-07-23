import re
from typing import Any

from app.schemas.qa_test_architect import TestPlan

_STEP_RE = re.compile(
    r"^\s*(Given|When|Then|And|But)\b[:\s]*(.*)$",
    re.IGNORECASE,
)


def _normalize_step(step: Any) -> dict[str, str]:
    if isinstance(step, dict):
        keyword = str(step.get("keyword") or step.get("type") or "And")
        text = str(step.get("step") or step.get("text") or step.get("description") or "")
        if not text and len(step) == 1:
            key, value = next(iter(step.items()))
            keyword, text = str(key), str(value)
        return {"keyword": keyword.capitalize(), "step": text.strip()}

    text = str(step or "").strip()
    match = _STEP_RE.match(text)
    if match:
        return {"keyword": match.group(1).capitalize(), "step": match.group(2).strip()}
    return {"keyword": "And", "step": text}


def _normalize_scenario(scenario: Any) -> dict[str, Any]:
    if not isinstance(scenario, dict):
        return {
            "scenario_name": str(scenario),
            "tags": [],
            "steps": [],
            "priority": "medium",
            "related_data_testids": [],
        }

    data = dict(scenario)
    steps = data.get("steps") or data.get("bdd_steps") or []
    if isinstance(steps, str):
        steps = [steps]
    data["steps"] = [_normalize_step(s) for s in steps]

    if "scenario_name" not in data:
        data["scenario_name"] = str(
            data.get("name") or data.get("title") or "Unnamed scenario"
        )

    tags = data.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    data["tags"] = [str(t) for t in tags]

    related = data.get("related_data_testids") or data.get("data_testids") or []
    if isinstance(related, str):
        related = [related]
    data["related_data_testids"] = [str(x) for x in related]
    return data


def _normalize_automation_case(case: Any) -> dict[str, Any]:
    if not isinstance(case, dict):
        return {
            "test_id": "TC-001",
            "test_name": str(case),
            "description": "",
            "related_scenario": "",
            "priority": "medium",
            "tags": [],
            "data_testids": [],
            "preconditions": [],
            "steps": [],
            "expected_results": [],
            "assertions": [],
        }

    data = dict(case)
    if "test_name" not in data:
        data["test_name"] = str(data.get("name") or data.get("title") or "Unnamed test")
    if "test_id" not in data:
        data["test_id"] = str(data.get("id") or "TC-001")

    for field in (
        "tags",
        "data_testids",
        "preconditions",
        "steps",
        "expected_results",
        "assertions",
    ):
        value = data.get(field) or []
        if isinstance(value, str):
            value = [value]
        data[field] = [str(v) if not isinstance(v, str) else v for v in value]
    return data


def _normalize_page_object(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict):
        return {
            "class_name": str(obj),
            "page_url": "",
            "methods": [],
            "data_testids_used": [],
        }
    data = dict(obj)
    if "class_name" not in data:
        data["class_name"] = str(data.get("name") or data.get("class") or "PageObject")
    for field in ("methods", "data_testids_used"):
        value = data.get(field) or []
        if isinstance(value, str):
            value = [value]
        data[field] = [str(v) for v in value]
    return data


def _normalize_fixture(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict):
        return {"fixture_name": str(obj), "description": "", "scope": "function"}
    data = dict(obj)
    if "fixture_name" not in data:
        data["fixture_name"] = str(data.get("name") or "fixture")
    return data


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


class QATestArchitectParser:

    @staticmethod
    def parse(response: dict) -> TestPlan:
        data = dict(response or {})

        scenarios = data.get("scenarios") or data.get("bdd_scenarios") or []
        if isinstance(scenarios, dict):
            scenarios = [scenarios]
        data["scenarios"] = [_normalize_scenario(s) for s in scenarios]

        cases = data.get("automation_test_cases") or data.get("test_cases") or []
        if isinstance(cases, dict):
            cases = [cases]
        data["automation_test_cases"] = [_normalize_automation_case(c) for c in cases]

        page_objects = data.get("page_objects") or []
        if isinstance(page_objects, dict):
            page_objects = [page_objects]
        data["page_objects"] = [_normalize_page_object(p) for p in page_objects]

        fixtures = data.get("fixtures") or []
        if isinstance(fixtures, dict):
            fixtures = [fixtures]
        data["fixtures"] = [_normalize_fixture(f) for f in fixtures]

        for field in (
            "smoke_tests",
            "regression_tests",
            "automation_strategy",
            "traceability",
            "test_data_requirements",
            "assumptions",
        ):
            data[field] = _as_string_list(data.get(field))

        if "feature_name" in data and not isinstance(data["feature_name"], str):
            data["feature_name"] = str(data["feature_name"])
        if "feature_description" in data and not isinstance(data["feature_description"], str):
            data["feature_description"] = str(data["feature_description"])

        return TestPlan.model_validate(data)
