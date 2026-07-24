import json
from pathlib import Path
from typing import Any


class FigmaTool:

    MOCK_PATH = Path(__file__).resolve().parent.parent / "mocks" / "mock_figma_layout.json"

    def get_layout(self, page_name: str = "") -> dict[str, Any]:
        if self.MOCK_PATH.exists():
            return json.loads(self.MOCK_PATH.read_text(encoding="utf-8"))
        return {"error": f"No Figma layout found for '{page_name}'."}
