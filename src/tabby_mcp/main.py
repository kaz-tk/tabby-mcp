import argparse
import asyncio
import logging
import sys

import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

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
        types.Tool(
            name="semantic_search_code",
            description="Perform a semantic (meaning-based) search across the codebase. Returns relevant code snippets.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query (natural language description of what you are looking for)."},
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="search_codebase",
            description="Search the codebase using Tabby's search engine. Returns relevant code snippets.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query (regex or text)"},
                    "repository_id": {"type": "string", "description": "The ID of the repository to search (optional)"},
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="answer_question",
            description="Ask a question about the codebase. Uses Tabby's RAG engine to provide an explanation and relevant code snippets.",
            inputSchema={
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "The question to ask about the code."},
                },
                "required": ["question"],
            },
        ),
        types.Tool(
            name="search_documents",
            description="Search linked documents (Issue, Pull Request, Web, etc.) indexed in Tabby.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query for documents."},
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="get_indexing_status",
            description="Get the current indexing status and progress of repositories in Tabby.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict):
    if name == "semantic_search_code":
        query = arguments.get("query")
        results = await client.semantic_search_code(query)
        
        if results and "error" in results[0]:
            return {"content": [{"type": "text", "text": f"Error: {results[0]['error']}"}]}
        
        text_content = ""
        for res in results:
            text_content += f"--- {res['file_path']} ---\n{res['content']}\n\n"
            
        return {
            "content": [
                {"type": "text", "text": text_content if text_content else "No semantic matches found."}
            ]
        }

    elif name == "search_codebase":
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
    
    elif name == "answer_question":
        question = arguments.get("question")
        result = await client.answer(question)
        
        if "error" in result:
            return {"content": [{"type": "text", "text": f"Error: {result['error']}"}]}
        
        answer_text = result.get("answer", "No answer provided.")
        sources_text = "\n\nSources:\n"
        for s in result.get("sources", []):
            if s["type"] == "code":
                sources_text += f"- [Code] {s['path']}\n"
            else:
                sources_text += f"- [Doc] {s['title']} ({s['link']})\n"
                
        return {"content": [{"type": "text", "text": f"{answer_text}{sources_text if result.get('sources') else ''}"}]}

    elif name == "search_documents":
        query = arguments.get("query")
        results = await client.search_documents(query)
        
        if results and "error" in results[0]:
            return {"content": [{"type": "text", "text": f"Error: {results[0]['error']}"}]}
        
        text_content = ""
        for res in results:
            text_content += f"--- {res['title']} ---\nURL: {res['link']}\n{res['content'][:500]}...\n\n"
            
        return {
            "content": [
                {"type": "text", "text": text_content if text_content else "No documentation found."}
            ]
        }

    elif name == "get_indexing_status":
        stats = await client.get_ingestion_status()
        if stats and "error" in stats[0]:
            return {"content": [{"type": "text", "text": f"Error: {stats[0]['error']}"}]}
        
        text = "Ingestion Status:\n"
        for s in stats:
            text += f"- Source: {s['source']}\n  Total: {s['total']}, Pending: {s['pending']}, Failed: {s['failed']}\n"
        
        return {"content": [{"type": "text", "text": text if stats else "No ingestion stats available."}]}

    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())

if __name__ == "__main__":
    main()
