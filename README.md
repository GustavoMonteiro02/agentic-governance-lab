# Gemini Agent MVP

First MVP for an AI Agent project: a simple chat with Gemini.

This version has two interfaces:

1. CLI chat in the terminal
2. FastAPI `/chat` endpoint

The goal is to keep the architecture clean so we can later add:

- LangGraph orchestration
- tools/function calling
- MCP servers
- RAG/vector database
- persistent memory
- evaluation and tracing
- frontend UI

---

## 1. Setup

```bash
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Then edit `.env` and add your key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

---

## 2. Run CLI chat

```bash
python -m src.chat_cli
```

Example:

```text
You: Explain what an AI agent is
Assistant: ...
```

---

## 3. Run API server

```bash
uvicorn src.api:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

Test `/chat` with this body:

```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful AI agent MVP."
    },
    {
      "role": "user",
      "content": "Hello, what can you do?"
    }
  ]
}
```

---

## 4. Project structure

```text
src/
  api.py                         # FastAPI app
  chat_cli.py                    # Terminal chat
  config.py                      # Environment settings
  schemas.py                     # Request/response models
  providers/
    gemini_provider.py           # Gemini-specific provider wrapper
```

---

## 5. Next milestones

### MVP 1
Basic Gemini chat. Current version.

### MVP 2
Add provider abstraction for multiple LLMs: Gemini, Groq, Ollama, OpenAI/Azure OpenAI.

### MVP 3
Add tools: calculator, file reader, web search mock, database query.

### MVP 4
Add LangGraph: agent state, routing, tool execution, human approval.

### MVP 5
Add MCP: connect external tools through MCP servers.

### MVP 6
Add RAG: documents, embeddings, vector database.

### MVP 7
Add evaluation and observability.


---

## Troubleshooting

### `unsupported operand type(s) for |: 'type' and 'NoneType'`

This happens on Python 3.9 when code uses Python 3.10-style union hints such as `str | None`.
This MVP now uses `typing.Optional` and `typing.Tuple` so it works on Python 3.9.

### `No matching distribution found for google-genai>=1.55.0`

This MVP pins `google-genai==1.47.0`, which is compatible with your current Python 3.9 environment.
For a longer-term setup, install Python 3.11 or 3.12 and then you can use newer SDK versions.
