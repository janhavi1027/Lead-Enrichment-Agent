"""Turn raw HTML into compact markdown plus structured side-channel data."""
import re
from dataclasses import dataclass, field
from typing import List, Set, Tuple
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from markdownify import markdownify

from .extractors import EMAIL_RE, decode_cfemail, normalize_linkedin

DROP_TAGS = ["script", "style", "svg", "noscript", "template", "iframe", "canvas",
             "video", "img", "form", "nav", "footer", "pre", "code"]


@dataclass
class ParsedPage:
    url: str
    markdown: str = ""
    links: List[Tuple[str, str]] = field(default_factory=list)  # (absolute url, anchor text)
    emails: Set[str] = field(default_factory=set)
    linkedin: Set[str] = field(default_factory=set)


def parse_html(url: str, html: str) -> ParsedPage:
    soup = BeautifulSoup(html, "lxml")
    page = ParsedPage(url=url)

    # 1) Harvest links and contacts BEFORE removing nav/footer, where they usually live.
    for tag in soup.select("[data-cfemail]"):
        page.emails.add(decode_cfemail(tag["data-cfemail"]))
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = a.get_text(" ", strip=True) or a.get("aria-label", "")
        if href.lower().startswith("mailto:"):
            page.emails.add(href[7:].split("?")[0])
            continue
        try:
            absolute = urljoin(url, href)
            linkedin = normalize_linkedin(absolute)
            scheme = urlsplit(absolute).scheme
        except ValueError:  # malformed href
            continue
        if scheme not in ("http", "https"):
            continue
        page.links.append((absolute.split("#")[0], text))
        if linkedin:
            page.linkedin.add(linkedin)

    # 2) Plain-text emails (footer included), ignoring code samples and scripts.
    for tag in soup(["script", "style", "svg", "noscript", "template", "pre", "code"]):
        tag.decompose()
    page.emails.update(EMAIL_RE.findall(soup.get_text(" ")))

    # 3) Strip noise, then keep only LinkedIn links (they tie a person to a profile).
    for tag in soup(DROP_TAGS):
        tag.decompose()
    for tag in soup.select('[role="navigation"], [id*="cookie" i], [class*="cookie-banner" i]'):
        tag.decompose()
    for a in soup.find_all("a"):
        linkedin = normalize_linkedin(urljoin(url, a.get("href", ""))) if "linkedin.com" in a.get("href", "") else None
        if linkedin:
            a.string = a.get_text(" ", strip=True) or "LinkedIn"
            a["href"] = linkedin
        else:
            a.unwrap()

    root = soup.body or soup
    text = markdownify(str(root), heading_style="ATX")
    lines, previous = [], None
    for line in (re.sub(r"[ \t]+", " ", l).strip() for l in text.splitlines()):
        if line and line != previous:
            lines.append(line)
            previous = line
    page.markdown = "\n".join(lines)
    return page


def build_context(pages: List[ParsedPage], budget: int) -> str:
    """Share the character budget across pages and drop repeated boilerplate lines."""
    seen: Set[str] = set()
    blocks = []
    remaining = budget
    for index, page in enumerate(pages):
        fresh = []
        for line in page.markdown.splitlines():
            # Short lines (job titles, names) may legitimately repeat.
            if len(line) > 40 and line in seen:
                continue
            seen.add(line)
            fresh.append(line)
        share = remaining // (len(pages) - index)
        block = f"### PAGE: {page.url}\n" + "\n".join(fresh)
        block = block[:share]
        remaining -= len(block)
        blocks.append(block)
    return "\n\n".join(blocks)
