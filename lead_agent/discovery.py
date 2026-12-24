"""Pick which subpages are worth visiting."""
import re
from typing import List, Tuple
from urllib.parse import urlsplit

KEYWORDS = {"about": 10, "team": 10, "leadership": 10, "founders": 10, "company": 9,
            "contact": 8, "pricing": 7, "customers": 4, "careers": 3, "enterprise": 3,
            "security": 1, "support": 2}
FALLBACK_PATHS = ["/about", "/company", "/team", "/contact", "/pricing"]
SKIP_RE = re.compile(r"\.(pdf|png|jpe?g|svg|gif|zip|mp4|xml|json)$|/(blog|docs|changelog|login|signin|signup|legal)(/|$)", re.I)


def same_site(url: str, domain: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return host == domain or host.endswith("." + domain)


def score(url: str, anchor: str) -> int:
    path = urlsplit(url).path.lower().rstrip("/")
    segments = [s for s in path.split("/") if s]
    if not segments:
        return 0
    words = set(re.split(r"[-_]", segments[-1])) | set(anchor.lower().split())
    best = max((KEYWORDS[w] for w in words if w in KEYWORDS), default=0)
    return max(best - (len(segments) - 1) * 2, 0)


def _key(url: str) -> str:
    parts = urlsplit(url)
    return (parts.hostname or "").removeprefix("www.") + parts.path.rstrip("/").lower()


def rank_subpages(links: List[Tuple[str, str]], base_url: str, domain: str, limit: int) -> List[str]:
    """Best discovered links first, then conventional paths not already covered."""
    best = {}
    for url, anchor in links:
        url = url.split("?")[0]
        if not same_site(url, domain) or SKIP_RE.search(urlsplit(url).path):
            continue
        points = score(url, anchor)
        key = _key(url)
        if points and points > best.get(key, (0, ""))[0]:
            best[key] = (points, url)
    ranked = [u for _, u in sorted(best.values(), key=lambda v: (-v[0], len(v[1])))]

    origin = "{0.scheme}://{0.netloc}".format(urlsplit(base_url))
    covered = {urlsplit(u).path.rstrip("/").lower() for u in ranked}
    ranked = ranked[:limit]
    for path in FALLBACK_PATHS:
        if len(ranked) >= limit:
            break
        if path not in covered:
            ranked.append(origin + path)
    return ranked
