class GitHubTool:

    def get_repo_structure(self, repo: str = "") -> str:
        return f"GitHub integration stubbed for POC. Requested repo: {repo or 'N/A'}"

    def get_file_content(self, repo: str, path: str) -> str:
        return f"Stub: content of {repo}/{path}"
