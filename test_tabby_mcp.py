import asyncio
import json
from unittest.mock import MagicMock, patch
import httpx
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from tabby_mcp.client import TabbyClient

async def test_search_mock():
    client = TabbyClient()
    
    mock_response = {
        "data": {
            "repositoryGrep": {
                "files": [
                    {
                        "path": "test.py",
                        "lines": [
                            {"line": {"text": "def test_function():"}, "lineNumber": 1},
                            {"line": {"text": "    pass"}, "lineNumber": 2}
                        ]
                    }
                ]
            }
        }
    }
    
    print("Testing search logic with mock...")
    
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = MagicMock(spec=httpx.Response)
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = mock_response
        mock_post.return_value.raise_for_status = MagicMock()
        
        results = await client.search("test", repository_id="repo-1")
        
        print(f"Results: {json.dumps(results, indent=2)}")
        assert len(results) == 1
        assert results[0]["file_path"] == "test.py"
        assert "def test_function():" in results[0]["content"]
        print("Mock search test passed!")

async def test_health_mock():
    client = TabbyClient()
    
    print("\nTesting health check with mock...")
    
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_get.return_value = MagicMock(spec=httpx.Response)
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {"status": "ok"}
        mock_get.return_value.raise_for_status = MagicMock()
        
        health = await client.health()
        print(f"Health: {health}")
        assert health["status"] == "ok"
        print("Mock health test passed!")

if __name__ == "__main__":
    asyncio.run(test_search_mock())
    asyncio.run(test_health_mock())
