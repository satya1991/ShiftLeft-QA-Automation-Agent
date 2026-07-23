from pathlib import Path


class PRDTool:

    MOCK_PATH = Path(__file__).resolve().parent.parent / "mocks" / "mock_prd.md"

    def get_prd(self, feature_key: str = "") -> str:
        if self.MOCK_PATH.exists():
            return self.MOCK_PATH.read_text(encoding="utf-8")
        return f"No PRD found for feature '{feature_key}'."
