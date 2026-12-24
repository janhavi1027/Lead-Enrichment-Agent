"""Optional Tavily web search, used only to fill LinkedIn / leadership gaps."""
import json
import urllib.request
from typing import List


def tavily_search(api_key: str, query: str, max_results: int = 5) -> List[dict]:
    body = {"query": query, "max_results": max_results, "include_domains": ["linkedin.com"]}
    request = urllib.request.Request(
        "https://api.tavily.com/search", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}",
         "User-Agent": "lead-agent/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response).get("results", [])
