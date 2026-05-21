"""
MCP Server για μετοχές — χρησιμοποιεί yfinance.

Εκθέτει 3 tools στον agent:
  - get_stock_price     : τρέχουσα τιμή + ημερήσια μεταβολή
  - get_stock_info      : θεμελιώδη μεγέθη (P/E, market cap, κλπ)
  - get_price_history   : ιστορικές τιμές για διάστημα (1mo, 3mo, 1y, κλπ)
"""

import yfinance as yf
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("stocks-server")


@mcp.tool()
def get_stock_price(ticker: str) -> dict:
    """Get the current price and daily change for a stock ticker (e.g. AAPL, MSFT)."""
    t = yf.Ticker(ticker.upper())
    info = t.info

    price = info.get("currentPrice") or info.get("regularMarketPrice")
    prev  = info.get("previousClose")
    if price is None:
        return {"error": f"Could not fetch price for {ticker}"}

    change_pct = round((price - prev) / prev * 100, 2) if prev else None
    return {
        "ticker":        ticker.upper(),
        "price":         price,
        "currency":      info.get("currency", "USD"),
        "change_pct":    change_pct,
        "previous_close": prev,
    }


@mcp.tool()
def get_stock_info(ticker: str) -> dict:
    """Get fundamental data for a stock: P/E ratio, market cap, revenue, sector, etc."""
    t    = yf.Ticker(ticker.upper())
    info = t.info

    if not info.get("longName"):
        return {"error": f"No data found for {ticker}"}

    return {
        "ticker":           ticker.upper(),
        "name":             info.get("longName"),
        "sector":           info.get("sector"),
        "industry":         info.get("industry"),
        "market_cap":       info.get("marketCap"),
        "pe_ratio":         info.get("trailingPE"),
        "forward_pe":       info.get("forwardPE"),
        "revenue":          info.get("totalRevenue"),
        "profit_margin":    info.get("profitMargins"),
        "dividend_yield":   info.get("dividendYield"),
        "52w_high":         info.get("fiftyTwoWeekHigh"),
        "52w_low":          info.get("fiftyTwoWeekLow"),
        "analyst_target":   info.get("targetMeanPrice"),
        "recommendation":   info.get("recommendationKey"),
    }


@mcp.tool()
def get_price_history(ticker: str, period: str = "3mo") -> dict:
    """
    Get historical closing prices for a stock.
    period options: 1mo, 3mo, 6mo, 1y, 2y, 5y
    """
    valid_periods = {"1mo", "3mo", "6mo", "1y", "2y", "5y"}
    if period not in valid_periods:
        return {"error": f"Invalid period '{period}'. Choose from: {valid_periods}"}

    t   = yf.Ticker(ticker.upper())
    hist = t.history(period=period)

    if hist.empty:
        return {"error": f"No history found for {ticker}"}

    closes = hist["Close"].round(2).to_dict()
    closes_str = {str(k.date()): v for k, v in closes.items()}

    first = list(closes.values())[0]
    last  = list(closes.values())[-1]
    perf  = round((last - first) / first * 100, 2)

    return {
        "ticker":      ticker.upper(),
        "period":      period,
        "performance": perf,
        "data_points": len(closes_str),
        "prices":      closes_str,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
