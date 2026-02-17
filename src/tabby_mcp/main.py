import argparse
import asyncio
import logging
import sys

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.responses import Response
from starlette.routing import Route, Mount

from .client import TabbyClient

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("tabby-mcp")

# Initialize Tabby Client
client = TabbyClient()

# Create MCP Server
server = Server("tabby-mcp")

@server.list_tools()
async def handle_list_tools():
    return [
        {
            "name": "search_codebase",
            "description": "Search the codebase using Tabby's search engine. Returns relevant code snippets.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query (regex or text)"},
                    "repository_id": {"type": "string", "description": "The ID of the repository to search (optional)"},
                },
                "required": ["query"],
            },
        },
        {
            "name": "list_repositories",
            "description": "List all repositories indexed in Tabby.",
            "inputSchema": {
                 "type": "object",
                 "properties": {},
            }
        },
        {
            "name": "check_health",
            "description": "Check connection to Tabby server.",
            "inputSchema": {
                 "type": "object",
                 "properties": {},
            }
        }
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict):
    if name == "search_codebase":
        query = arguments.get("query")
        repository_id = arguments.get("repository_id")
        
        results = await client.search(query, repository_id=repository_id)
        
        text_content = ""
        for res in results:
            if "error" in res:
                return {"content": [{"type": "text", "text": f"Error: {res['error']}"}]}
            
            text_content += f"--- {res['file_path']} ---\n"
            text_content += f"{res['content']}\n\n"
            
        return {
            "content": [
                {"type": "text", "text": text_content if text_content else "No results found."}
            ]
        }
    
    elif name == "list_repositories":
        repos = await client.list_repositories()
        text = "Indexed Repositories:\n"
        for repo in repos:
            text += f"- {repo['name']} (ID: {repo['id']}, Kind: {repo['kind']})\n"
        return {"content": [{"type": "text", "text": text if repos else "No repositories found."}]}

    elif name == "check_health":
        health = await client.health()
        return {"content": [{"type": "text", "text": f"Tabby Health: {health}"}]}

    else:
        raise ValueError(f"Unknown tool: {name}")

async def run_stdio():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

def main():
    parser = argparse.ArgumentParser(description="Tabby MCP Server")
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio", help="Transport mode")
    parser.add_argument("--port", type=int, default=8000, help="Port for SSE transport")
    
    args = parser.parse_args()
    
    if args.transport == "stdio":
        asyncio.run(run_stdio())
    else:
        # SSE transport using Starlette
        sse = SseServerTransport("/messages/")

        async def handle_sse(request):
            async with sse.connect_sse(
                request.scope, request.receive, request._send
            ) as streams:
                await server.run(
                    streams[0], streams[1], server.create_initialization_options()
                )
            return Response()

        app = Starlette(
            routes=[
                Route("/sse", endpoint=handle_sse),
                Mount("/messages/", app=sse.handle_post_message),
            ]
        )
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=args.port)

if __name__ == "__main__":
    main()
