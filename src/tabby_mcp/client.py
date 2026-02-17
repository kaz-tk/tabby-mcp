import httpx
import logging
from typing import List, Dict, Any, Optional
from .config import config

logger = logging.getLogger(__name__)

class TabbyClient:
    def __init__(self):
        self.base_url = config.tabby_api_url.rstrip("/")
        self.api_key = config.tabby_api_key
        self.timeout = httpx.Timeout(30.0)

    @property
    def headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def health(self) -> Dict[str, Any]:
        """Check Tabby server health."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.base_url}/v1/health", headers=self.headers)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Tabby health check failed: {e}")
            return {"status": "error", "message": str(e)}

    async def list_repositories(self) -> List[Dict[str, Any]]:
        """List repositories from Tabby."""
        query = """
        query {
            repositoryList {
                id
                name
                kind
                gitUrl
            }
        }
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/graphql",
                    json={"query": query},
                    headers=self.headers
                )
                response.raise_for_status()
                data = response.json()
                return data.get("data", {}).get("repositoryList", [])
        except Exception as e:
            logger.error(f"Failed to list repositories: {e}")
            return []

    async def search(self, query: str, repository_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search codebase using repositoryGrep (regex search).
        Note: True semantic search is currently part of the Answer flow.
        """
        if not repository_id:
            repository_id = config.default_repository_id
            if not repository_id:
                repos = await self.list_repositories()
                if repos:
                    repository_id = repos[0]["id"]
                else:
                    return [{"error": "No repository found or specified."}]

        # Using repositoryGrep for content search
        # kind: GIT is hardcoded for now as it's the most common
        gql_query = """
        query Grep($id: ID!, $query: String!) {
            repositoryGrep(kind: GIT, id: $id, query: $query) {
                files {
                    path
                    lines {
                        line {
                            text
                        }
                        lineNumber
                    }
                }
            }
        }
        """
        variables = {
            "id": repository_id,
            "query": query
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/graphql",
                    json={"query": gql_query, "variables": variables},
                    headers=self.headers
                )
                response.raise_for_status()
                data = response.json()
                
                # Check for GraphQL errors
                if "errors" in data:
                    logger.error(f"GraphQL Errors: {data['errors']}")
                    return [{"error": data["errors"][0].get("message")}]
                
                grep_output = data.get("data", {}).get("repositoryGrep", {})
                files = grep_output.get("files", [])
                
                results = []
                for file in files:
                    content = "\n".join([line["line"].get("text", "") for line in file.get("lines", [])])
                    results.append({
                        "file_path": file.get("path"),
                        "content": content,
                        "score": 1.0, # Grep doesn't have semantic score
                    })
                return results
                
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return [{"error": str(e)}]
