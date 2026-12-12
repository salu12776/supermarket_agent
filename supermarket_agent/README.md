# Campus Mart AI Agent (RAG + MCP)

**Name:** <your name>
**Roll number:** <your roll number>
**Class:** HCCDA-AI - Morning A

## What it does
A customer assistant for Campus Mart:
- `search_policy` (RAG): splits `data/store_policy.txt` into 300-character chunks (50 overlap), embeds them in an in-memory vector store and returns the 3 most similar chunks.
- `check_stock` (MCP): `stock_server.py` is an MCP server (FastMCP) returning live size, quantity, stock status and price.
- The agent picks the right tool, both, or none. If the tools cannot answer it replies: "I don't know. Please ask at the customer counter."

## Run
```bash
ollama pull nomic-embed-text
ollama pull qwen3.5:4b
python stock_server.py   # test the server alone (Ctrl+C to stop)
python agent.py          # asks the 5 test questions
```
For Gemini change `CHAT_MODEL`/`CHAT_PROVIDER` at the top of `agent.py` and set the `GOOGLE_API_KEY` environment variable (never commit keys).

## Screenshots
See `screenshots/` (FastMCP box + the 5 questions with their "Tools used" line and answer).
