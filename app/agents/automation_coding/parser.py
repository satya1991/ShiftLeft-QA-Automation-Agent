from typing import Any

from app.schemas.automation_coding import AutomationCode


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, dict):
        return [f"{k}: {v}" for k, v in value.items()]
    return [str(value)]


def _normalize_code_file(item: Any, fallback_name: str = "generated.ts") -> dict[str, Any]:
    if isinstance(item, str):
        return {
            "file_name": fallback_name,
            "file_path": "",
            "language": "typescript",
            "code": item,
        }

    if not isinstance(item, dict):
        return {
            "file_name": fallback_name,
            "file_path": "",
            "language": "typescript",
            "code": str(item),
        }

    data = dict(item)
    file_name = (
        data.get("file_name")
        or data.get("filename")
        or data.get("name")
        or data.get("test_name")
        or data.get("class_name")
        or fallback_name
    )
    if isinstance(file_name, str) and not file_name.endswith((".ts", ".js", ".py")):
        file_name = f"{file_name.replace(' ', '_')}.ts"

    code = data.get("code") or data.get("content") or data.get("source") or ""
    if not code:
        nested = {
            k: v
            for k, v in data.items()
            if k not in {
                "file_name", "filename", "name", "test_name", "class_name",
                "file_path", "path", "language", "lang",
            }
        }
        if nested:
            code = str(nested)

    return {
        "file_name": str(file_name),
        "file_path": str(data.get("file_path") or data.get("path") or ""),
        "language": str(data.get("language") or data.get("lang") or "typescript"),
        "code": str(code),
    }


def _normalize_code_group(value: Any, default_prefix: str) -> list[dict[str, Any]]:
    if value is None:
        return []

    if isinstance(value, str):
        return [_normalize_code_file(value, f"{default_prefix}.ts")]

    if isinstance(value, list):
        files = []
        for idx, item in enumerate(value):
            files.append(_normalize_code_file(item, f"{default_prefix}_{idx + 1}.ts"))
        return files

    if isinstance(value, dict):
        if any(k in value for k in ("code", "content", "source", "file_name", "filename")):
            return [_normalize_code_file(value, f"{default_prefix}.ts")]

        files = []
        for name, content in value.items():
            if isinstance(content, dict):
                item = dict(content)
                item.setdefault("file_name", name if str(name).endswith((".ts", ".js")) else f"{name}.ts")
                item.setdefault("class_name", name)
                if "code" not in item:
                    nested_code = content.get("code")
                    if nested_code:
                        item["code"] = nested_code
                    else:
                        item["code"] = str(content)
                files.append(_normalize_code_file(item, f"{name}.ts"))
            else:
                files.append(_normalize_code_file(
                    {"file_name": f"{name}.ts", "code": str(content)},
                    f"{name}.ts",
                ))
        return files

    return [_normalize_code_file(value, f"{default_prefix}.ts")]


class AutomationCodingParser:

    @staticmethod
    def parse(response: dict) -> AutomationCode:
        data = dict(response or {})

        data["page_objects"] = _normalize_code_group(
            data.get("page_objects") or data.get("pageObjects"),
            "page_object",
        )
        data["test_files"] = _normalize_code_group(
            data.get("test_files") or data.get("tests") or data.get("specs"),
            "test",
        )
        data["fixtures"] = _normalize_code_group(
            data.get("fixtures"),
            "fixture",
        )
        data["utilities"] = _normalize_code_group(
            data.get("utilities") or data.get("utils"),
            "utility",
        )

        config = data.get("config")
        if config is None:
            data["config"] = {}
        elif not isinstance(config, dict):
            data["config"] = {"value": config}

        data["setup_instructions"] = _as_string_list(data.get("setup_instructions"))

        if "framework" in data and not isinstance(data["framework"], str):
            data["framework"] = str(data["framework"])
        data.setdefault("framework", "playwright")

        return AutomationCode.model_validate(data)
