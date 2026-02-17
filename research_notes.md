# Research Notes - Tabby & Pochi

## Tabby VSCode Extension

The original Tabby VSCode extension provides three core features:

1. **Auto-completion**: Code completion similar to GitHub Copilot, running locally.
2. **Chat**: Project-context aware chat in the sidebar.
3. **Code Search/Reference**: High-speed retrieval of code snippets from indexed repositories.

### Difference from MCP Client

- **VSCode Extension**: Aimed at assisting human developers directly within the editor.
- **MCP Client**: Aimed at assisting AI Agents (e.g., Claude Desktop, Cursor AI) by providing them with independent "tools" to search and understand the codebase.

## Pochi and Agentic Coding

Pochi is designed as a foundation for Agentic Coding:

1. **Designed for AI Agents**: Includes bridges between VSCode host and WebUI, and use of React Terminal UI (Ink) which is suitable for agent-user interaction.
2. **Context Retrieval**: Relies on powerful search engines like Tabby (via MCP) to grab the correct project context.
3. **Automated Verification**: Emphasizes E2E testing and automation guidelines, allowing agents to write code and verify it autonomously.

Pochi acts as the "hands and feet" for AI Agents to navigate and modify the development environment.
