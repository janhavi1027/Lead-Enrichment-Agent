"""Minimal client for any OpenAI-compatible chat API (Groq, OpenAI, Together, Ollama)."""
import json
import time
import urllib.error
import urllib.request

from .config import Settings


class LLMError(Exception):
    pass


class LLMClient:
    def __init__(self, settings: Settings):
        self.s = settings

    def complete_json(self, system: str, user: str, name: str, schema: dict):
        """Return (parsed_json, usage_dict) using strict structured output."""
        body = {
            "model": self.s.model,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "temperature": 0,
            "max_completion_tokens": self.s.max_output_tokens,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": name, "strict": True, "schema": schema}},
        }
        if self.s.reasoning_effort and "gpt-oss" in self.s.model:
            body["reasoning_effort"] = self.s.reasoning_effort
        # The model occasionally emits invalid JSON. Retry, then fall back to plain
        # JSON mode (the caller still validates the result with Pydantic).
        for attempt in range(1, 4):
            if attempt == 2:
                body["temperature"] = 0.3
            if attempt == 3:
                body["response_format"] = {"type": "json_object"}
                body["messages"][0]["content"] = (
                    f"{system}\nReply with one JSON object matching this schema:\n{json.dumps(schema)}")
            try:
                data = self._post(body)
                content = data["choices"][0]["message"]["content"]
                return json.loads(content), data.get("usage") or {}
            except LLMError as exc:
                if "json_validate_failed" not in str(exc) or attempt == 3:
                    raise
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                if attempt == 3:
                    raise LLMError(f"unreadable LLM response: {exc}") from exc

    def _post(self, body: dict, attempts: int = 4) -> dict:
        headers = {"Content-Type": "application/json", "User-Agent": "lead-agent/1.0"}
        if self.s.api_key:
            headers["Authorization"] = f"Bearer {self.s.api_key}"
        request = urllib.request.Request(
            f"{self.s.base_url}/chat/completions", json.dumps(body).encode(), headers)
        for attempt in range(1, attempts + 1):
            wait = 2 ** attempt
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    return json.load(response)
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode(errors="replace")[:300]
                if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts:
                    raise LLMError(f"HTTP {exc.code}: {detail}") from exc
                try:  # respect the provider's rate-limit hint
                    wait = min(float(exc.headers.get("retry-after") or wait) + 1, 65)
                except ValueError:
                    pass
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                if attempt == attempts:
                    raise LLMError(f"request failed: {exc}") from exc
            time.sleep(wait)
        raise LLMError("no attempts made")
