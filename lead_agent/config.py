"""All runtime settings, read from environment variables (.env supported)."""
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # optional convenience only
    def load_dotenv(*_args, **_kwargs):
        return False


@dataclass
class Settings:
    api_key: str = ""
    base_url: str = "https://api.groq.com/openai/v1"
    model: str = "openai/gpt-oss-120b"
    reasoning_effort: str = "low"
    # USD per 1M tokens. Check your provider's pricing page and update in .env.
    input_price: float = 0.33
    output_price: float = 0.71
    tavily_api_key: str = ""
    max_pages: int = 6
    # ~4 chars per token. The default keeps one request within small free-tier limits.
    max_context_chars: int = 16000
    max_output_tokens: int = 2500
    page_timeout_ms: int = 30000
    domain_timeout_s: int = 420

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        d = cls()
        return cls(
            api_key=os.getenv("LLM_API_KEY", d.api_key),
            base_url=os.getenv("LLM_BASE_URL", d.base_url).rstrip("/"),
            model=os.getenv("LLM_MODEL", d.model),
            reasoning_effort=os.getenv("LLM_REASONING_EFFORT", d.reasoning_effort),
            input_price=float(os.getenv("LLM_INPUT_PRICE_PER_M", d.input_price)),
            output_price=float(os.getenv("LLM_OUTPUT_PRICE_PER_M", d.output_price)),
            tavily_api_key=os.getenv("TAVILY_API_KEY", d.tavily_api_key),
            max_pages=int(os.getenv("MAX_PAGES", d.max_pages)),
            max_context_chars=int(os.getenv("MAX_CONTEXT_CHARS", d.max_context_chars)),
            page_timeout_ms=int(os.getenv("PAGE_TIMEOUT_MS", d.page_timeout_ms)),
            domain_timeout_s=int(os.getenv("DOMAIN_TIMEOUT_S", d.domain_timeout_s)),
        )
