# Finance Researcher Agent

An AI-powered financial research analyst built with LangGraph and MCP (Model Context Protocol). Ask a question in natural language and the agent fetches real-time data from Yahoo Finance and CoinGecko, then produces a structured Markdown report with analysis and investment recommendations.

## What it does

```
Natural language query
        ↓
   LangGraph ReAct Agent
   (decides which tools to call)
        ↓
  ┌─────────────────┐    ┌──────────────────┐
  │  Stocks MCP     │    │  Crypto MCP      │
  │  (Yahoo Finance)│    │  (CoinGecko API) │
  └─────────────────┘    └──────────────────┘
        ↓
  Markdown report with:
  - Comparative data table
  - Per-asset analysis (fundamentals, performance, risk)
  - Investment recommendation
```

## Project structure

```
finance-researcher/
├── mcp_servers/
│   ├── stocks_server.py    ← MCP Server #1: stock data via yfinance
│   └── crypto_server.py    ← MCP Server #2: crypto data via CoinGecko
├── reports/                ← generated reports saved here
├── state.py                ← LangGraph shared state definition
├── agent.py                ← ReAct agent + MCP client + CLI entry point
└── requirements.txt
```

## Setup

```bash
uv venv
uv pip install -r requirements.txt
```

Create a `.env` file:

```env
ANTHROPIC_API_KEY=your-key-here

# Optional: LangSmith tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-langsmith-key
LANGCHAIN_PROJECT=finance-researcher
```

## Usage

### Interactive (type your query)

```bash
python agent.py
```

### Direct query

```bash
python agent.py --query "Compare AAPL vs MSFT for long-term investment"
python agent.py -q "Analyze BTC and ETH — which is better for 2026?"
python agent.py -q "Compare AAPL vs BTC vs ETH"
```

Reports are saved automatically to `reports/`.

## Available tools

The agent has 6 tools across 2 MCP servers:

| Tool | Server | Description |
|------|--------|-------------|
| `get_stock_price` | Stocks | Current price + daily % change |
| `get_stock_info` | Stocks | P/E, market cap, revenue, sector, analyst rating |
| `get_price_history` | Stocks | Historical closes + period performance |
| `get_crypto_price` | Crypto | Current price + 24h change + market cap |
| `get_crypto_info` | Crypto | ATH, supply, 7d/30d/1y performance |
| `get_crypto_history` | Crypto | Historical daily prices up to 365 days |

Supported stocks: any valid ticker (AAPL, MSFT, NVDA, TSLA, ...)  
Supported crypto: BTC, ETH, BNB, SOL, XRP, ADA, DOGE, DOT, AVAX, MATIC (or any CoinGecko id)

## How it works

The agent uses the **ReAct pattern** (Reasoning + Acting):

1. Reads the user query
2. Decides which tools to call based on the assets mentioned
3. Fetches price, fundamentals, and historical data for each asset
4. Synthesizes all data into a structured Markdown report

Unlike a fixed pipeline, the agent dynamically selects how many tools to call depending on the query — one asset or five, stocks only or mixed with crypto.

## Tech stack

- [LangGraph](https://github.com/langchain-ai/langgraph) — ReAct agent graph
- [LangChain Anthropic](https://github.com/langchain-ai/langchain) — Claude Haiku
- [MCP (Model Context Protocol)](https://github.com/modelcontextprotocol/python-sdk) — tool server protocol
- [langchain-mcp-adapters](https://github.com/langchain-ai/langchain-mcp-adapters) — MCP ↔ LangChain bridge
- [yfinance](https://github.com/ranaroussi/yfinance) — Yahoo Finance data
- [httpx](https://www.python-httpx.org/) — CoinGecko API calls
