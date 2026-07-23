from typing import Any

from app.schemas.context import ContextAnalysis

_STRING_LIST_FIELDS = (
    "functional_requirments",
    "non_functional_requirments",
    "business_rules",
    "actors",
    "ui_screens",
    "api_endpoints",
    "dependencies",
    "risks",
    "assumptions",
)


def _to_string(item: Any) -> str:
    if item is None:
        return ""
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in (
            "screen_name",
            "name",
            "title",
            "endpoint",
            "path",
            "description",
            "value",
            "text",
        ):
            if key in item and item[key]:
                extra = []
                if key != "path" and item.get("path"):
                    extra.append(str(item["path"]))
                if key != "endpoint" and item.get("endpoint"):
                    extra.append(str(item["endpoint"]))
                if key != "method" and item.get("method"):
                    extra.insert(0, str(item["method"]))
                base = str(item[key])
                return f"{base} ({', '.join(extra)})" if extra else base
        return ", ".join(f"{k}={v}" for k, v in item.items() if v is not None)
    return str(item)


def _normalize_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [_to_string(item) for item in value if item is not None]
    return [_to_string(value)]


class ContextParser:

    @staticmethod
    def parse(response: dict) -> ContextAnalysis:
        data = dict(response or {})
        for field in _STRING_LIST_FIELDS:
            if field in data:
                data[field] = _normalize_string_list(data[field])
        if "business_objective" in data and not isinstance(data["business_objective"], str):
            data["business_objective"] = _to_string(data["business_objective"])
        return ContextAnalysis.model_validate(data)
