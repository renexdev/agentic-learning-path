# CLI Learning App (DeepLearning.AI L7)

This project is based on the **DeepLearning.AI** Agent Skills lesson repository:
[https-deeplearning-ai/sc-agent-skills-files (L7)](https://github.com/https-deeplearning-ai/sc-agent-skills-files/tree/main/L7)

---

## Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager
- A Notion account with API integration access

---

## Setup

### 1. Move the Claude Configuration Folder
Move `src-claude-config` into the `.claude` directory at the root of the project so Claude Code can load the lesson skills and configuration:

```bash
mv src-claude-config .claude
```

### 2. Set Up the Project Environment
Install the project dependencies using `uv`:

```bash
uv sync
```

### 3. Create a Notion Integration Token
1. Follow the [Notion API Quick Start Guide](https://developers.notion.com/guides/notion-api/quick-start) to create a new internal integration and copy your integration secret (`ntn_...`).
2. Share the target Notion page or workspace with your newly created integration so the agent has read/write access.
3. Create a `.env` file in the project root and add your Notion token:

```env
NOTION_TOKEN=your_notion_integration_token_here
```

---

## Running the Agent

Start the interactive CLI agent with `uv`:

```bash
uv run agent.py
```

### Example Conversation Prompt

Once the agent starts, try the following prompt to generate a structured learning guide and save it to Notion:

```text
Help me get started with MinerU. Create a learning guide. Show me your plan first.
```