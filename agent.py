"""
agent.py — Finance Research Agent

Connects to both MCP servers (stocks + crypto), creates a ReAct agent,
and runs the research + report generation pipeline.
"""

import sys
import asyncio
import argparse
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

from langchain_anthropic import ChatAnthropic
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning, module="langgraph")

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage

# ── Paths ──────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent
REPORTS_DIR   = BASE_DIR / "reports"
STOCKS_SERVER = BASE_DIR / "mcp_servers" / "stocks_server.py"
CRYPTO_SERVER = BASE_DIR / "mcp_servers" / "crypto_server.py"

# ── System prompt ──────────────────────────────────────────────
SYSTEM_PROMPT = """You are a professional financial research analyst.

Your job:
1. Use the available tools to gather relevant financial data for the user's query.
2. Collect enough data to make an informed analysis (prices, fundamentals, historical performance).
3. Write a comprehensive Markdown report with:
   - Executive summary
   - Data table comparing the assets
   - Analysis of each asset (fundamentals, performance, risk)
   - Final recommendation with reasoning

Rules:
- Always fetch current price AND historical performance for each asset.
- For stocks: also fetch fundamental data (P/E, market cap, sector).
- For crypto: also fetch detailed info (ATH, supply, multi-period performance).
- Be objective and data-driven. Always cite the numbers you fetched.
- End the report with a clear "## Recommendation" section.
- Write in the same language the user used to ask the question.
"""

# ── MCP server config ──────────────────────────────────────────
MCP_CONFIG = {
    "stocks": {
        "command":   sys.executable,
        "args":      [str(STOCKS_SERVER)],
        "transport": "stdio",
    },
    "crypto": {
        "command":   sys.executable,
        "args":      [str(CRYPTO_SERVER)],
        "transport": "stdio",
    },
}


# ── Core async agent ───────────────────────────────────────────

async def _run_agent(query: str) -> str:
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", temperature=0)

    client = MultiServerMCPClient(MCP_CONFIG)
    tools  = await client.get_tools()
    print(f"  Tools available: {[t.name for t in tools]}\n")

    agent  = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT)
    result = await agent.ainvoke({"messages": [HumanMessage(query)]})

    return result["messages"][-1].content


# ── Public sync entry point ────────────────────────────────────

def run(query: str) -> str:
    """Run the research agent and return the final report as a string."""
    print(f"\nResearching: {query}\n")
    return asyncio.run(_run_agent(query))


# ── Report saving ──────────────────────────────────────────────

def _save_report(content: str, query: str) -> Path:
    REPORTS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_slug = query[:40].replace(" ", "_").replace("/", "-")
    path = REPORTS_DIR / f"{safe_slug}_{timestamp}.md"
    path.write_text(content, encoding="utf-8")
    return path


# ── CLI ────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Finance Research Agent")
    parser.add_argument("--query", "-q", type=str, help="Research question")
    args = parser.parse_args()

    query = args.query
    if not query:
        print("Finance Research Agent")
        print("─" * 40)
        print("Example queries:")
        print('  "Compare AAPL vs MSFT for long-term investment"')
        print('  "Analyze BTC and ETH — which is better for 2026?"')
        print('  "Σύγκρινε AAPL vs BTC vs ETH"\n')
        query = input("Your question: ").strip()

    if not query:
        print("No query provided.")
        return

    report = run(query)

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)

    path = _save_report(report, query)
    print(f"\nReport saved → {path.name}")


if __name__ == "__main__":
    main()
