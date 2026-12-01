# Task CLI (DeepLearning.AI L6)

This project uses the repository from **DeepLearning.AI**:  
[https-deeplearning-ai/sc-agent-skills-files (L6)](https://github.com/https-deeplearning-ai/sc-agent-skills-files/tree/main/L6)

## Setup

### 1. Python Environment (`uv`)

Create a virtual environment, sync dependencies, and run your first command:

```bash
uv venv --python 3.13
uv sync
# Test api is working
uv run --python 3.13 task add "My first task"
```

### 2. Claude Configuration

Move `@src-claude-config` into a fresh `.claude` folder in your working directory:

```bash
mkdir -p .claude
mv src-claude-config/* .claude/
```