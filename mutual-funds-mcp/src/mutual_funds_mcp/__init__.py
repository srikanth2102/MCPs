"""
Mutual Funds MCP Server
Exposes Indian mutual fund data from mfapi.in as MCP tools.
Base URL: https://api.mfapi.in
"""

from typing import Optional
import httpx
from fastmcp import FastMCP

BASE_URL = "https://api.mfapi.in"

mcp = FastMCP(
    name="Mutual Funds MCP",
    instructions=(
        "This server provides access to Indian mutual fund data via mfapi.in. "
        "Use search_mutual_fund_schemes to find scheme codes, then use those codes "
        "with get_latest_nav or get_nav_history to fetch NAV data. "
        "Dates must be in DD-MM-YYYY format."
    ),
)


# ---------------------------------------------------------------------------
# Tool 1 — List all schemes
# ---------------------------------------------------------------------------

@mcp.tool
async def list_mutual_fund_schemes(
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> list[dict]:
    """
    Returns a list of all available Indian mutual fund schemes registered with AMFI.

    Each entry contains the scheme code, scheme name, and ISIN identifiers (growth
    and dividend reinvestment variants). Use the scheme code with other tools to
    fetch NAV data.

    Args:
        limit:  Maximum number of schemes to return. Omit to get all schemes.
        offset: Number of schemes to skip (use with limit for pagination).

    Returns:
        A list of dicts with keys: schemeCode, schemeName, isinGrowth, isinDivReinvestment.
    """
    params = {}
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset

    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/mf", params=params, timeout=30)
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Tool 2 — Search schemes by keyword
# ---------------------------------------------------------------------------

@mcp.tool
async def search_mutual_fund_schemes(query: str) -> list[dict]:
    """
    Searches for mutual fund schemes by name keyword.

    Use this to discover scheme codes before fetching NAV data. You can search
    by fund house name (e.g. "HDFC", "SBI", "Mirae"), scheme type (e.g. "Liquid",
    "ELSS"), or any part of the scheme name.

    Args:
        query: Search keyword, e.g. "HDFC", "Parag Parikh", "Small Cap".

    Returns:
        A list of matching schemes with keys: schemeCode, schemeName.
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{BASE_URL}/mf/search",
            params={"q": query},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Tool 3 — Get full NAV history (with optional date range)
# ---------------------------------------------------------------------------

@mcp.tool
async def get_nav_history(
    scheme_code: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict:
    """
    Fetches the NAV (Net Asset Value) history for a mutual fund scheme.

    Returns scheme metadata and all NAV data points, sorted newest-first.
    Optionally filter to a specific date range to avoid fetching the entire history.

    Args:
        scheme_code: Unique scheme identifier. Obtain via search_mutual_fund_schemes.
        start_date:  Start of date range in DD-MM-YYYY format, e.g. "01-01-2024".
        end_date:    End of date range in DD-MM-YYYY format, e.g. "31-12-2024".

    Returns:
        A dict with:
          - meta: fund_house, scheme_type, scheme_category, scheme_code,
                  scheme_name, isin_growth, isin_div_reinvestment
          - data: list of {date, nav} records (nav is a string — parse to float for maths)
          - status: "SUCCESS" on a valid response
    """
    params = {}
    if start_date is not None:
        params["startDate"] = start_date
    if end_date is not None:
        params["endDate"] = end_date

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{BASE_URL}/mf/{scheme_code}",
            params=params,
            timeout=60,
        )
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Tool 4 — Get latest NAV only
# ---------------------------------------------------------------------------

@mcp.tool
async def get_latest_nav(scheme_code: int) -> dict:
    """
    Fetches only the most recent NAV for a mutual fund scheme.

    This is faster and lighter than get_nav_history. Use it when you only need
    the current value rather than historical data.

    Args:
        scheme_code: Unique scheme identifier. Obtain via search_mutual_fund_schemes.

    Returns:
        A dict with:
          - meta: fund_house, scheme_type, scheme_category, scheme_code,
                  scheme_name, isin_growth, isin_div_reinvestment
          - data: list with exactly one {date, nav} entry (the latest available NAV)
          - status: "SUCCESS" on a valid response
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{BASE_URL}/mf/{scheme_code}/latest",
            timeout=30,
        )
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
