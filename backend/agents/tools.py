"""
Tools used by agents:
  - tavily_search: web search via Tavily API
  - wikipedia_search: domain background via Wikipedia
  - calculate_unit_economics: calculator for LTV, CAC, payback period
"""
import asyncio
import re
import structlog

from config import get_settings
from utils.cache import cache_get, cache_set

log = structlog.get_logger()

_tavily_client = None


def _get_tavily():
    global _tavily_client
    if _tavily_client is None:
        from tavily import TavilyClient
        settings = get_settings()
        if not settings.tavily_api_key:
            return None
        _tavily_client = TavilyClient(api_key=settings.tavily_api_key)
    return _tavily_client


async def tavily_search(query: str, max_results: int = 5) -> list[dict]:
    """Search the web using Tavily. Returns list of {url, title, content}."""
    cached = await cache_get("tavily", query)
    if cached:
        return cached

    client = _get_tavily()
    if not client:
        log.warning("tavily_search.skipped", reason="TAVILY_API_KEY not set")
        return []
    try:
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None, lambda: client.search(query, max_results=max_results)
        )
        results = response.get("results", [])
        log.info("tavily_search.done", query=query, results=len(results))
        formatted = [
            {"url": r.get("url", ""), "title": r.get("title", ""), "content": r.get("content", "")}
            for r in results
        ]
        await cache_set("tavily", formatted, 21600, query)  # 6h TTL
        return formatted
    except Exception as e:
        log.error("tavily_search.error", query=query, error=str(e))
        return []


async def wikipedia_search(query: str, sentences: int = 6) -> str:
    """Fetch a Wikipedia summary for domain background."""
    try:
        import wikipedia as wiki

        def _fetch():
            # Search first to find the best matching article title
            results = wiki.search(query, results=3)
            if not results:
                return ""
            # Try each result until one succeeds
            for title in results:
                try:
                    return wiki.summary(title, sentences=sentences, auto_suggest=False)
                except wiki.DisambiguationError as de:
                    try:
                        return wiki.summary(de.options[0], sentences=sentences, auto_suggest=False)
                    except Exception:
                        continue
                except Exception:
                    continue
            return ""

        loop = asyncio.get_running_loop()
        summary = await loop.run_in_executor(None, _fetch)
        if summary:
            log.info("wikipedia_search.done", query=query)
        else:
            log.warning("wikipedia_search.no_result", query=query)
        return summary
    except Exception as e:
        log.warning("wikipedia_search.error", query=query, error=str(e))
        return ""


def _parse_dollar(value: str) -> float:
    """Parse '$1,200' or '$1.2M' or '1200' into a float."""
    if not value:
        return 0.0
    s = str(value).replace("$", "").replace(",", "").strip().upper()
    multiplier = 1.0
    if s.endswith("M"):
        multiplier = 1_000_000
        s = s[:-1]
    elif s.endswith("K"):
        multiplier = 1_000
        s = s[:-1]
    try:
        return float(s) * multiplier
    except ValueError:
        nums = re.findall(r"[\d.]+", s)
        return float(nums[0]) * multiplier if nums else 0.0


def calculate_unit_economics(
    arpu_str: str,
    cac_str: str,
    monthly_churn: float = 0.05,
) -> dict:
    """
    Given ARPU and CAC as dollar strings, return calculated unit economics.
    Uses LTV = ARPU / monthly_churn_rate.
    """
    arpu = _parse_dollar(arpu_str)
    cac = _parse_dollar(cac_str)

    if arpu <= 0:
        return {}

    ltv = arpu / monthly_churn if monthly_churn > 0 else arpu * 24
    ltv_cac = round(ltv / cac, 2) if cac > 0 else 0.0
    payback_months = round(cac / arpu, 1) if arpu > 0 else 0.0

    return {
        "ltv_calculated": f"${ltv:,.0f}",
        "ltv_cac_ratio_calculated": f"{ltv_cac}:1",
        "payback_period_calculated": f"{payback_months} months",
    }


def format_search_results(results: list[dict], max_chars: int = 2000) -> str:
    """Format Tavily results into a compact string to inject into prompts."""
    if not results:
        return "No web search results available."
    lines = []
    total = 0
    for r in results:
        snippet = f"- {r['title']}: {r['content'][:300]}"
        if total + len(snippet) > max_chars:
            break
        lines.append(snippet)
        total += len(snippet)
    return "\n".join(lines)
