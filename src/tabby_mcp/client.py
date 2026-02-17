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
                        "score": 1.0,
                    })
                return results
                
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return [{"error": str(e)}]

    async def get_ingestion_status(self) -> List[Dict[str, Any]]:
        """Get indexing progress and status."""
        query = """
        query {
            ingestionStatus {
                source
                pending
                failed
                total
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
                return data.get("data", {}).get("ingestionStatus", [])
        except Exception as e:
            logger.error(f"Failed to get ingestion status: {e}")
            return [{"error": str(e)}]

    async def answer(self, question: str) -> Dict[str, Any]:
        """
        Ask a question about the codebase using Tabby's Answer engine (RAG).
        Returns the answer and the sources used.
        """
        mutation = """
        mutation Answer($input: CreateThreadAndRunInput!) {
            createThreadAndRun(input: $input) {
                threadId
                messages {
                    node {
                        id
                        content
                        role
                        attachments {
                            code {
                                codes {
                                    filepath
                                    content
                                }
                            }
                            doc {
                                doc {
                                    title
                                    link
                                    content
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        variables = {
            "input": {
                "thread": {
                    "userMessage": {
                        "content": question
                    }
                }
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/graphql",
                    json={"query": mutation, "variables": variables},
                    headers=self.headers
                )
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    return {"error": data["errors"][0].get("message")}
                
                run_data = data.get("data", {}).get("createThreadAndRun", {})
                messages = run_data.get("messages", [])
                
                # Try to extract the assistant's message and sources
                final_answer = ""
                sources = []
                
                for msg_edge in messages:
                    msg = msg_edge.get("node", {})
                    if msg.get("role") == "ASSISTANT":
                        final_answer = msg.get("content", "")
                        attachments = msg.get("attachments", {})
                        if attachments:
                            # Code sources
                            if attachments.get("code"):
                                for code_hit in attachments["code"].get("codes", []):
                                    sources.append({
                                        "type": "code",
                                        "path": code_hit.get("filepath"),
                                        "content": code_hit.get("content")
                                    })
                            # Doc sources
                            if attachments.get("doc"):
                                for doc_hit in attachments["doc"].get("doc", []):
                                    sources.append({
                                        "type": "doc",
                                        "title": doc_hit.get("title"),
                                        "link": doc_hit.get("link")
                                    })
                
                return {
                    "answer": final_answer,
                    "sources": sources,
                    "thread_id": run_data.get("threadId")
                }
                
        except Exception as e:
            logger.error(f"Answer failed: {e}")
            return {"error": str(e)}

    async def search_documents(self, query: str) -> List[Dict[str, Any]]:
        """
        Search documents (Issue, Pull, Web, etc.) using Tabby's retrieval engine via a thread run.
        """
        # We can use createThreadAndRun with docQuery to trigger doc retrieval
        mutation = """
        mutation SearchDocs($input: CreateThreadAndRunInput!) {
            createThreadAndRun(input: $input) {
                messages {
                    node {
                        attachments {
                            doc {
                                doc {
                                    title
                                    link
                                    content
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        variables = {
            "input": {
                "thread": {
                    "userMessage": {
                        "content": f"Search for: {query}"
                    }
                },
                "options": {
                    "docQuery": {
                        "content": query,
                        "searchPublic": True
                    }
                }
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/graphql",
                    json={"query": mutation, "variables": variables},
                    headers=self.headers
                )
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    return [{"error": data["errors"][0].get("message")}]
                
                messages = data.get("data", {}).get("createThreadAndRun", {}).get("messages", [])
                results = []
                for msg_edge in messages:
                    attachments = msg_edge.get("node", {}).get("attachments", {})
                    if attachments and attachments.get("doc"):
                        for doc_hit in attachments["doc"].get("doc", []):
                            results.append({
                                "title": doc_hit.get("title"),
                                "link": doc_hit.get("link"),
                                "content": doc_hit.get("content")
                            })
                return results
        except Exception as e:
            logger.error(f"Doc search failed: {e}")
            return [{"error": str(e)}]

    async def semantic_search_code(self, query: str) -> List[Dict[str, Any]]:
        """
        Search code using Tabby's semantic (embedding-based) retrieval engine.
        Returns code snippets without LLM generation.
        """
        mutation = """
        mutation SemanticSearch($input: CreateThreadAndRunInput!) {
            createThreadAndRun(input: $input) {
                messages {
                    node {
                        attachments {
                            code {
                                codes {
                                    filepath
                                    content
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        variables = {
            "input": {
                "thread": {
                    "userMessage": {
                        "content": f"Retrieve code related to: {query}"
                    }
                },
                "options": {
                    "codeQuery": {
                        "content": query
                    }
                }
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/graphql",
                    json={"query": mutation, "variables": variables},
                    headers=self.headers
                )
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    return [{"error": data["errors"][0].get("message")}]
                
                messages = data.get("data", {}).get("createThreadAndRun", {}).get("messages", [])
                results = []
                for msg_edge in messages:
                    attachments = msg_edge.get("node", {}).get("attachments", {})
                    if attachments and attachments.get("code"):
                        for code_hit in attachments["code"].get("codes", []):
                            results.append({
                                "file_path": code_hit.get("filepath"),
                                "content": code_hit.get("content")
                            })
                return results
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return [{"error": str(e)}]
