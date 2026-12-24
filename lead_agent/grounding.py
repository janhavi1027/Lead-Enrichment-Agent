"""Reject anything the LLM returns that the source text does not support."""
import re
from typing import Iterable, List, Optional, Set

from .extractors import normalize_linkedin


def _squash(text: str) -> str:
    return " ".join(text.lower().split())


def _tokens(name: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9]+", name.lower()) if len(t) > 1]


def match_profile(name: str, profiles: Iterable[str]) -> Optional[str]:
    """A personal profile whose slug contains both first and last name."""
    tokens = _tokens(name)
    if len(tokens) < 2:
        return None
    for url in sorted(profiles):
        slug = url.rsplit("/", 1)[-1].replace("-", "")
        if "/in/" in url and tokens[0] in slug and tokens[-1] in slug:
            return url
    return None


def ground_leaders(leaders: list, corpus: str, profiles: Set[str]) -> list:
    """Keep people named in the corpus and LinkedIn URLs actually seen."""
    text = _squash(corpus)
    kept, seen = [], set()
    for person in leaders:
        key = _squash(person.name)
        if not key or key in seen or not re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text):
            continue
        seen.add(key)
        url = normalize_linkedin(person.linkedin_url or "")
        if url not in profiles or "/in/" not in (url or ""):
            url = match_profile(person.name, profiles)
        person.linkedin_url = url
        kept.append(person)
    return kept


def profile_from_results(name: str, company: str, results: List[dict]) -> Optional[str]:
    """Accept a search hit only if its title has the person and it mentions the company."""
    wanted, firm = _tokens(name), _squash(company)
    if len(wanted) < 2 or not firm:
        return None
    for hit in results:
        url = normalize_linkedin(hit.get("url", ""))
        title = _squash(hit.get("title", ""))
        haystack = f"{title} {_squash(hit.get('content', ''))}"
        if url and "/in/" in url and all(t in title for t in wanted) and firm in haystack:
            return url
    return None
