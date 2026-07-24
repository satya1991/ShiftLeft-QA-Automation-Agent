from typing import Any

from app.agents.contract.parser import ContractParser
from app.schemas.context import ContextAnalysis
from app.schemas.contract import LocatorContract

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

_CONTEXT_KEYS = {
    "business_objective",
    *_STRING_LIST_FIELDS,
}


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
        # Accept common spelling without the historical typo
        if "functional_requirements" in data and "functional_requirments" not in data:
            data["functional_requirments"] = _normalize_string_list(
                data.pop("functional_requirements")
            )
        if "non_functional_requirements" in data and "non_functional_requirments" not in data:
            data["non_functional_requirments"] = _normalize_string_list(
                data.pop("non_functional_requirements")
            )
        if "business_objective" in data and not isinstance(data["business_objective"], str):
            data["business_objective"] = _to_string(data["business_objective"])
        return ContextAnalysis.model_validate(data)

    @staticmethod
    def parse_bundle(response: dict) -> tuple[ContextAnalysis, LocatorContract]:
        """Parse combined BA + locator-contract JSON from a single LLM call."""
        data = dict(response or {})

        if isinstance(data.get("context_analysis"), dict):
            ctx_raw = dict(data["context_analysis"])
        else:
            ctx_raw = {k: v for k, v in data.items() if k in _CONTEXT_KEYS or k in (
                "functional_requirements",
                "non_functional_requirements",
            )}

        if isinstance(data.get("locator_contract"), dict):
            contract_raw = dict(data["locator_contract"])
        elif "pages" in data or "shared_components" in data:
            contract_raw = {
                "feature_name": data.get("feature_name", ""),
                "pages": data.get("pages") or [],
                "shared_components": data.get("shared_components") or [],
            }
        else:
            contract_raw = {}

        analysis = ContextParser.parse(ctx_raw)
        contract = ContractParser.parse(contract_raw)
        return analysis, contract
