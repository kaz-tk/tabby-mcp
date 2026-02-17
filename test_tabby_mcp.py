import asyncio
import json
import unittest
from unittest.mock import MagicMock, patch
import httpx
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from tabby_mcp.client import TabbyClient

class TestTabbyClient(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = TabbyClient()

    @patch("httpx.AsyncClient.post")
    async def test_search(self, mock_post):
        mock_post.return_value = MagicMock(spec=httpx.Response)
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "data": {
                "repositoryGrep": {
                    "files": [
                        {
                            "path": "test.py",
                            "lines": [
                                {"line": {"text": "def test_function():"}, "lineNumber": 1}
                            ]
                        }
                    ]
                }
            }
        }
        mock_post.return_value.raise_for_status = MagicMock()
        
        results = await self.client.search("test", repository_id="repo-1")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["file_path"], "test.py")

    @patch("httpx.AsyncClient.post")
    async def test_get_ingestion_status(self, mock_post):
        mock_post.return_value = MagicMock(spec=httpx.Response)
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "data": {
                "ingestionStatus": [
                    {"source": "repo1", "pending": 0, "failed": 0, "total": 100}
                ]
            }
        }
        mock_post.return_value.raise_for_status = MagicMock()
        
        status = await self.client.get_ingestion_status()
        self.assertEqual(len(status), 1)
        self.assertEqual(status[0]["source"], "repo1")

    @patch("httpx.AsyncClient.post")
    async def test_answer(self, mock_post):
        mock_post.return_value = MagicMock(spec=httpx.Response)
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "data": {
                "createThreadAndRun": {
                    "threadId": "thread_123",
                    "messages": [
                        {
                            "node": {
                                "role": "ASSISTANT",
                                "content": "The auth flow is...",
                                "attachments": {
                                    "code": {"codes": [{"filepath": "auth.py", "content": "..."}]},
                                    "doc": None
                                }
                            }
                        }
                    ]
                }
            }
        }
        mock_post.return_value.raise_for_status = MagicMock()
        
        result = await self.client.answer("What is the auth flow?")
        self.assertEqual(result["answer"], "The auth flow is...")
        self.assertEqual(len(result["sources"]), 1)

    @patch("httpx.AsyncClient.post")
    async def test_semantic_search_code(self, mock_post):
        mock_post.return_value = MagicMock(spec=httpx.Response)
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "data": {
                "createThreadAndRun": {
                    "messages": [
                        {
                            "node": {
                                "attachments": {
                                    "code": {"codes": [{"filepath": "src/main.py", "content": "print('Hello')"}]}
                                }
                            }
                        }
                    ]
                }
            }
        }
        mock_post.return_value.raise_for_status = MagicMock()
        
        results = await self.client.semantic_search_code("hello")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["file_path"], "src/main.py")

if __name__ == "__main__":
    unittest.main()
