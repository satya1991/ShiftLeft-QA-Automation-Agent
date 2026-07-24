from typing import Any

from app.schemas.contract import LocatorContract


def _normalize_locator(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        text = str(item)
        return {
            "element_name": text,
            "data_testid": text.lower().replace(" ", "-"),
            "element_type": "div",
            "description": "",
        }
    data = dict(item)
    if "data_testid" not in data:
        data["data_testid"] = str(
            data.get("testid") or data.get("test_id") or data.get("id") or "unknown"
        )
    if "element_name" not in data:
        data["element_name"] = str(data.get("name") or data.get("data_testid"))
    if "element_type" not in data:
        data["element_type"] = str(data.get("type") or data.get("html_element") or "div")
    if "description" not in data:
        data["description"] = str(data.get("notes") or "")
    return data


def _normalize_page(page: Any) -> dict[str, Any]:
    if not isinstance(page, dict):
        return {"page_name": str(page), "page_url": "", "locators": []}
    data = dict(page)
    if "page_name" not in data:
        data["page_name"] = str(data.get("name") or data.get("title") or "Page")
    locators = data.get("locators") or data.get("elements") or []
    if isinstance(locators, dict):
        locators = [locators]
    data["locators"] = [_normalize_locator(loc) for loc in locators]
    return data


class ContractParser:

    @staticmethod
    def parse(response: dict) -> LocatorContract:
        data = dict(response or {})
        pages = data.get("pages") or []
        if isinstance(pages, dict):
            pages = [pages]
        data["pages"] = [_normalize_page(p) for p in pages]

        shared = data.get("shared_components") or data.get("shared") or []
        if isinstance(shared, dict):
            shared = [shared]
        data["shared_components"] = [_normalize_locator(s) for s in shared]

        if "feature_name" in data and not isinstance(data["feature_name"], str):
            data["feature_name"] = str(data["feature_name"])

        return LocatorContract.model_validate(data)
