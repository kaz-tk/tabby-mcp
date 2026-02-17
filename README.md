# tabby-mcp

TabbyML サーバーを MCP (Model Context Protocol) サーバーとして統合し、AI エージェントがコードベースを理解・検索・対話できるようにするツールです。

## 特徴

- **AI Answer (RAG)**: プロジェクト全体を理解した上での質問回答。
- **Semantic Search**: コードの意味に基づいた高度な検索。
- **Indexing Status**: インデックスの進歩状況をリアルタイム監視。
- **Clean & Lightweight**: 依存関係を最小限に抑え、高速に動作。

## 構成

- **Pochi (VSCode Extension)**: ユーザー側のインターフェース・インデックス管理者。
- **tabby-mcp (This Project)**: AI エージェント（Antigravity等）が Tabby を使うためのゲートウェイ。

## セットアップ

### 1. Tabby サーバーの起動

```bash
docker-compose up -d
```

### 2. インストール

```bash
pip install -e .
```

### 3. MCP 設定 (Antigravity 等)

`mcp_config.json` に以下を追加してください：

```json
{
  "mcpServers": {
    "tabby-mcp": {
      "command": "python3",
      "args": ["-m", "tabby_mcp.main"],
      "env": {
        "TABBY_API_URL": "http://localhost:8080"
      }
    }
  }
}
```

## ライセンス

MIT
