"""Deterministic extraction. Emails and URLs never depend on the LLM."""
import re
from typing import Iterable, List, Optional
from urllib.parse import unquote, urlsplit

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PLACEHOLDERS = {"you", "name", "email", "user", "username", "john", "jane", "johndoe",
                "john.doe", "jane.doe", "yourname", "your.name", "someone", "test", "example"}


def decode_cfemail(encoded: str) -> str:
    """Decode Cloudflare's XOR-obfuscated email attribute."""
    try:
        data = bytes.fromhex(encoded)
        return "".join(chr(b ^ data[0]) for b in data[1:])
    except (ValueError, IndexError):
        return ""


def filter_emails(candidates: Iterable[str], domain: str) -> List[str]:
    """Keep unique addresses on the company's own domain, dropping placeholders."""
    found = set()
    for raw in candidates:
        email = unquote(raw).strip().strip(".").lower()
        if not EMAIL_RE.fullmatch(email):
            continue
        local, host = email.rsplit("@", 1)
        if (host == domain or host.endswith("." + domain)) and local not in PLACEHOLDERS:
            found.add(email)
    return sorted(found)


def normalize_linkedin(url: str) -> Optional[str]:
    """Canonical profile/company URL, or None if it is not one."""
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").lower()
    if host != "linkedin.com" and not host.endswith(".linkedin.com"):
        return None
    match = re.match(r"^/(in|company)/([^/]+)", parts.path)
    if not match:
        return None
    return f"https://www.linkedin.com/{match.group(1)}/{match.group(2).lower()}"
