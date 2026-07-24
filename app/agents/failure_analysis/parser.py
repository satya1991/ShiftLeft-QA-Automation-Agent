from app.schemas.failure_analysis import FailureAnalysis


class FailureAnalysisParser:

    @staticmethod
    def parse(response: dict) -> FailureAnalysis:
        return FailureAnalysis.model_validate(response)
