"""naqi-market-mcp: exposes the 7 typed Naqi DAX tools over stdio MCP.

Run: python mcp/naqi_mcp.py   (requires pbip/Naqi Intelligence.pbip open in Power BI Desktop)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
import tools as T  # noqa: E402
from model import DaxError, ModelOffline  # noqa: E402

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:
    from mcp.server.fastmcp import FastMCP
    from mcp.server.fastmcp.exceptions import ToolError

mcp = FastMCP("naqi-market-mcp")
DOC = {d["name"]: d["description"] for d in T.DECLARATIONS}


def _run(name: str, **kw):
    try:
        c = T.run(name, {k: v for k, v in kw.items() if v not in (None, "", [])})
    except (ModelOffline, DaxError) as exc:
        raise ToolError(str(exc)) from exc
    if c.error:
        raise ToolError(c.error)
    return c.result


def _doc(f):
    f.__doc__ = DOC[f.__name__]
    return f


@mcp.tool()
@_doc
def search_share(category: str = "", governorate: str = "", brand: str = "", top_n: int = 5) -> dict:
    return _run("search_share", category=category, governorate=governorate, brand=brand, top_n=top_n)


@mcp.tool()
@_doc
def search_trend(brands: list[str] | None = None, category: str = "", start: str = "2021-01", end: str = "2026-12",
                 every: int = 1, compare: bool = False) -> dict:
    return _run("search_trend", brands=brands, category=category, start=start, end=end, every=every, compare=compare)


@mcp.tool()
@_doc
def company_financials(company: str, unit: str = "SAR") -> dict:
    return _run("company_financials", company=company, unit=unit)


@mcp.tool()
@_doc
def forecast(company: str, horizon: int = 6) -> dict:
    return _run("forecast", company=company, horizon=horizon)


@mcp.tool()
@_doc
def get_kpis(page: str = "overview") -> dict:
    return _run("get_kpis", page=page)


@mcp.tool()
@_doc
def where_sold(top_n: int = 6) -> dict:
    return _run("where_sold", top_n=top_n)


@mcp.tool()
@_doc
def sources(ids: list[str] | None = None) -> dict:
    return _run("sources", ids=ids)


if __name__ == "__main__":
    mcp.run()
