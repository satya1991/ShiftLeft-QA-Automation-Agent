from typing import Any

from app.schemas.developer_guideline import DeveloperGuideline


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) if not isinstance(v, str) else v for v in value]
    return [str(value)]


def _normalize_testid_req(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        text = str(item)
        return {
            "element_description": text,
            "data_testid": text.lower().replace(" ", "-"),
            "html_element": "<div>",
            "notes": "",
        }
    data = dict(item)
    if "data_testid" not in data:
        data["data_testid"] = str(data.get("testid") or data.get("id") or "unknown")
    if "element_description" not in data:
        data["element_description"] = str(data.get("description") or data.get("name") or data["data_testid"])
    if "html_element" not in data:
        data["html_element"] = str(data.get("element") or data.get("type") or "<div>")
    if "notes" not in data:
        data["notes"] = ""
    return data


def _normalize_api(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {
            "method": "GET",
            "endpoint": str(item),
            "request_body": None,
            "response_body": None,
            "status_codes": [],
            "description": "",
        }
    data = dict(item)
    if "endpoint" not in data:
        data["endpoint"] = str(data.get("path") or data.get("url") or "/")
    if "method" not in data:
        data["method"] = str(data.get("http_method") or "GET")

    codes = data.get("status_codes") or data.get("statuses") or []
    normalized_codes: list[int] = []
    if isinstance(codes, dict):
        codes = list(codes.values())
    if isinstance(codes, int):
        codes = [codes]
    if isinstance(codes, str):
        codes = [codes]
    if isinstance(codes, list):
        for code in codes:
            if isinstance(code, int):
                normalized_codes.append(code)
            elif isinstance(code, dict):
                for value in code.values():
                    try:
                        normalized_codes.append(int(value))
                    except (TypeError, ValueError):
                        continue
            else:
                try:
                    normalized_codes.append(int(str(code).strip()))
                except (TypeError, ValueError):
                    continue
    data["status_codes"] = normalized_codes

    if data.get("request_body") is not None and not isinstance(data["request_body"], dict):
        data["request_body"] = {"value": data["request_body"]}
    if data.get("response_body") is not None and not isinstance(data["response_body"], dict):
        data["response_body"] = {"value": data["response_body"]}
    if "description" not in data:
        data["description"] = ""
    return data


def _normalize_error(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {"field": "general", "condition": "error", "message": str(item)}
    data = dict(item)
    if "field" not in data:
        data["field"] = str(data.get("name") or "general")
    if "condition" not in data:
        data["condition"] = str(data.get("when") or "invalid")
    if "message" not in data:
        data["message"] = str(data.get("text") or data.get("error") or "")
    return data


class DeveloperGuidelineParser:

    @staticmethod
    def parse(response: dict) -> DeveloperGuideline:
        data = dict(response or {})

        reqs = data.get("data_testid_requirements") or data.get("testid_requirements") or []
        if isinstance(reqs, dict):
            reqs = [reqs]
        data["data_testid_requirements"] = [_normalize_testid_req(r) for r in reqs]

        apis = data.get("api_contracts") or data.get("apis") or []
        if isinstance(apis, dict):
            apis = [apis]
        data["api_contracts"] = [_normalize_api(a) for a in apis]

        errors = data.get("error_messages") or []
        if isinstance(errors, dict):
            errors = [errors]
        data["error_messages"] = [_normalize_error(e) for e in errors]

        for field in (
            "validation_rules",
            "coding_standards",
            "accessibility_requirements",
            "state_management_notes",
            "dependencies",
        ):
            data[field] = _as_string_list(data.get(field))

        if "feature_name" in data and not isinstance(data["feature_name"], str):
            data["feature_name"] = str(data["feature_name"])

        return DeveloperGuideline.model_validate(data)
