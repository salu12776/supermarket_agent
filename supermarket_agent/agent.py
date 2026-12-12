"""Campus Mart agent: RAG tool (search_policy) + MCP tool (check_stock)."""
import asyncio
import json
import os
import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage
from langchain_core.tools import StructuredTool, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# ---- settings: change these two lines to switch models ----------------------
CHAT_MODEL = "qwen3.5:4b"        # for Gemini e.g. "gemini-2.0-flash"
CHAT_PROVIDER = "ollama"         # "ollama" or "google_genai" (needs GOOGLE_API_KEY env var)
# -----------------------------------------------------------------------------

HERE = Path(__file__).resolve().parent
policy_text = (HERE / "data" / "store_policy.txt").read_text(encoding="utf-8")

if CHAT_PROVIDER == "ollama":
    from langchain_ollama import OllamaEmbeddings
    embeddings = OllamaEmbeddings(model="nomic-embed-text")
else:
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# TODO 1 - split into chunks of 300 characters with 50 characters of overlap
splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
chunks = splitter.split_text(policy_text)

# TODO 2 - embed the chunks and keep them in memory
store = InMemoryVectorStore.from_texts(chunks, embeddings)


# TODO 3 - inside search_policy, return the 3 most similar chunks
@tool
def search_policy(query: str) -> str:
    """Search the Campus Mart store policy: opening hours, returns, refunds,
    home delivery, payment methods, loyalty card, damaged or expired products.
    Use this for any question about store rules or policies."""
    docs = store.similarity_search(query, k=3)
    return "\n---\n".join(doc.page_content for doc in docs)


class MCPAdapter:
    """Starts an MCP server over stdio and exposes its tools as LangChain tools."""

    def __init__(self, server_path):
        self.params = StdioServerParameters(command=sys.executable, args=[str(server_path)])
        self._cm = None
        self._session_cm = None
        self.session = None

    async def __aenter__(self):
        self._cm = stdio_client(self.params)
        read, write = await self._cm.__aenter__()
        self._session_cm = ClientSession(read, write)
        self.session = await self._session_cm.__aenter__()
        await self.session.initialize()
        return self

    async def __aexit__(self, *exc):
        await self._session_cm.__aexit__(*exc)
        await self._cm.__aexit__(*exc)

    async def list_tools(self):
        result = await self.session.list_tools()
        return [self._wrap(t) for t in result.tools]

    def _wrap(self, mcp_tool):
        session = self.session
        name = mcp_tool.name

        async def _call(**kwargs):
            res = await session.call_tool(name, kwargs)
            return "\n".join(c.text for c in res.content if getattr(c, "text", None))

        return StructuredTool(
            name=name,
            description=mcp_tool.description or name,
            args_schema=mcp_tool.inputSchema,
            coroutine=_call,
        )


# TODO 5 - system prompt with two rules
SYSTEM_PROMPT = """You are the Campus Mart customer assistant.
Rules:
5a. Use search_policy for questions about store rules and policies (hours, returns,
    refunds, delivery, payment, loyalty card, damaged items). Whether a product is
    in stock, or its price: call check_stock. Never guess stock or prices.
5b. If the tools do not answer the question, reply exactly:
    I don't know. Please ask at the customer counter.
Answer briefly, using only what the tools return."""

QUESTIONS = [
    "Can I return an opened packet of biscuits?",
    "Is rice in stock, and what is its price?",
    "My order is Rs. 2,500. Is home delivery free?",
    "Is milk available, and can I pay with JazzCash?",
    "Who is the owner of Campus Mart?",
]


async def ask(agent, question):
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    used = []
    for m in result["messages"]:
        if isinstance(m, AIMessage):
            used += [c["name"] for c in (m.tool_calls or [])]
    answer = result["messages"][-1].content
    print(f"\nQuestion: {question}")
    print(f"Tools used: {used}")
    print(f"Answer: {answer}")


async def main():
    # TODO 6 - start the MCP server and give the agent BOTH tools
    async with MCPAdapter(HERE / "stock_server.py") as mcp:
        mcp_tools = await mcp.list_tools()
        agent = create_agent(
            model=init_chat_model(CHAT_MODEL, model_provider=CHAT_PROVIDER),
            tools=[search_policy, *mcp_tools],
            system_prompt=SYSTEM_PROMPT,
        )
        for question in QUESTIONS:
            await ask(agent, question)


if __name__ == "__main__":
    asyncio.run(main())
