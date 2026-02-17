import os
from dataclasses import dataclass

@dataclass
class Config:
    # Tabby server URL
    tabby_api_url: str = os.environ.get("TABBY_API_URL", "http://localhost:8080")
    # Tabby API Key (optional)
    tabby_api_key: str = os.environ.get("TABBY_API_KEY", "")
    # Default Repository ID to search (if not specified)
    # This can be found in the Tabby UI or via API
    default_repository_id: str = os.environ.get("TABBY_REPOSITORY_ID", "")

config = Config()
