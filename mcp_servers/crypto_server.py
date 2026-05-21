"""
MCP Server για crypto — χρησιμοποιεί CoinGecko public API (χωρίς API key).

Εκθέτει 3 tools στον agent:
  - get_crypto_price    : τρέχουσα τιμή + 24h μεταβολή
  - get_crypto_info     : market cap, volume, ATH, κλπ
  - get_crypto_history  : ιστορικές τιμές για N ημέρες
"""

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("crypto-server")

COINGECKO_BASE = "https://api.coingecko.com/api/v3"

# Χρήσιμο mapping: σύμβολο → CoinGecko id
SYMBOL_TO_ID = {
    "BTC":  "bitcoin",
    "ETH":  "ethereum",
    "BNB":  "binancecoin",
    "SOL":  "solana",
    "XRP":  "ripple",
    "ADA":  "cardano",
    "DOGE": "dogecoin",
    "DOT":  "polkadot",
    "AVAX": "avalanche-2",
    "MATIC":"matic-network",
}


def _resolve_id(coin: str) -> str:
    """Convert symbol (BTC) or name (bitcoin) to CoinGecko id."""
    upper = coin.upper()
    if upper in SYMBOL_TO_ID:
        return SYMBOL_TO_ID[upper]
    # Sanitize: only allow alphanumeric, hyphens, underscores — no path traversal
    safe = "".join(c for c in coin.lower() if c.isalnum() or c in "-_")
    return safe or "unknown"


@mcp.tool()
def get_crypto_price(coin: str) -> dict:
    """
    Get current price and 24h change for a cryptocurrency.
    Accepts symbol (BTC, ETH) or CoinGecko id (bitcoin, ethereum).
    """
    coin_id = _resolve_id(coin)
    url = f"{COINGECKO_BASE}/simple/price"
    params = {
        "ids":                  coin_id,
        "vs_currencies":        "usd",
        "include_24hr_change":  "true",
        "include_market_cap":   "true",
    }

    with httpx.Client(timeout=10) as client:
        resp = client.get(url, params=params)

    if resp.status_code != 200 or coin_id not in resp.json():
        return {"error": f"Could not fetch price for '{coin}'. Try using the CoinGecko id (e.g. 'bitcoin')."}

    data = resp.json()[coin_id]
    return {
        "coin":        coin.upper(),
        "coin_id":     coin_id,
        "price_usd":   data.get("usd"),
        "change_24h":  round(data.get("usd_24h_change", 0), 2),
        "market_cap":  data.get("usd_market_cap"),
    }


@mcp.tool()
def get_crypto_info(coin: str) -> dict:
    """
    Get detailed info for a cryptocurrency: ATH, circulating supply, developer activity, etc.
    Accepts symbol (BTC) or CoinGecko id (bitcoin).
    """
    coin_id = _resolve_id(coin)
    url = f"{COINGECKO_BASE}/coins/{coin_id}"
    params = {
        "localization":    "false",
        "tickers":         "false",
        "community_data":  "false",
        "developer_data":  "false",
    }

    with httpx.Client(timeout=10) as client:
        resp = client.get(url, params=params)

    if resp.status_code != 200:
        return {"error": f"Could not fetch info for '{coin}'."}

    d      = resp.json()
    market = d.get("market_data", {})
    return {
        "coin":                coin.upper(),
        "name":                d.get("name"),
        "symbol":              d.get("symbol", "").upper(),
        "rank":                d.get("market_cap_rank"),
        "price_usd":           market.get("current_price", {}).get("usd"),
        "market_cap":          market.get("market_cap", {}).get("usd"),
        "total_volume_24h":    market.get("total_volume", {}).get("usd"),
        "ath":                 market.get("ath", {}).get("usd"),
        "ath_change_pct":      market.get("ath_change_percentage", {}).get("usd"),
        "circulating_supply":  market.get("circulating_supply"),
        "total_supply":        market.get("total_supply"),
        "price_change_7d":     market.get("price_change_percentage_7d"),
        "price_change_30d":    market.get("price_change_percentage_30d"),
        "price_change_1y":     market.get("price_change_percentage_1y"),
    }


@mcp.tool()
def get_crypto_history(coin: str, days: int = 30) -> dict:
    """
    Get historical daily prices for a cryptocurrency.
    days: number of past days (e.g. 7, 30, 90, 365).
    """
    if not 1 <= days <= 365:
        return {"error": "days must be between 1 and 365"}

    coin_id = _resolve_id(coin)
    url = f"{COINGECKO_BASE}/coins/{coin_id}/market_chart"
    params = {"vs_currency": "usd", "days": days, "interval": "daily"}

    with httpx.Client(timeout=15) as client:
        resp = client.get(url, params=params)

    if resp.status_code != 200:
        return {"error": f"Could not fetch history for '{coin}'."}

    raw = resp.json().get("prices", [])
    # raw format: [[timestamp_ms, price], ...]
    from datetime import datetime, timezone
    prices = {
        str(datetime.fromtimestamp(ts / 1000, tz=timezone.utc).date()): round(price, 2)
        for ts, price in raw
    }

    values = list(prices.values())
    perf   = round((values[-1] - values[0]) / values[0] * 100, 2) if len(values) >= 2 else None

    return {
        "coin":        coin.upper(),
        "days":        days,
        "performance": perf,
        "data_points": len(prices),
        "prices":      prices,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
