import base64
import httpx

from app.core.config import settings

class JiraClient:
    """
    Low-Level Jira REST API client.
    Responsible only for HTTP communication with Jira.
    """

    def __init__(self):
        credentials=(
            f"{settings.JIRA_EMAIL}:{settings.JIRA_API_TOKEN}"
        )

        encoded_credentials=base64.b64encode(
            credentials.encode()
        ).decode()

        self.client=httpx.Client(
            base_url=settings.JIRA_BASE_URL,
            timeout=30.0,
            headers={
                "Authorization":f"Basic {encoded_credentials}",
                "Accept":"application/json",
                "Content-Type":"application/json"
            }
        )

    def get(self, endpoint: str, params: dict | None = None):
        response = self.client.get(
        endpoint,
        params=params,
    )

        response.raise_for_status()

        return response.json()  


    def post(self,endpoint:str,json:dict):
        response=self.client.post(endpoint,json=json)
        response.raise_for_status()
        return response.json()    