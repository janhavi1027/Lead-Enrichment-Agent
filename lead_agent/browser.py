"""Headless Chromium fetching with retries and bot-block detection."""
import asyncio
from dataclasses import dataclass

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

BLOCK_MARKERS = ("just a moment", "verify you are human", "checking your browser",
                 "access denied", "attention required", "are you a robot")


class FetchError(Exception):
    pass


@dataclass
class Fetched:
    url: str
    html: str


def looks_blocked(title: str, text: str) -> bool:
    # Challenge pages are short; a long article may mention these phrases innocently.
    sample = f"{title}\n{text}".lower()
    return len(text) < 1500 and any(m in sample for m in BLOCK_MARKERS)


class Browser:
    """Async context manager. One fresh browser context per page keeps sites isolated."""

    def __init__(self, timeout_ms: int = 30000, retries: int = 1):
        self.timeout_ms = timeout_ms
        self.retries = retries

    async def __aenter__(self) -> "Browser":
        self._pw = await async_playwright().start()
        try:
            self._browser = await self._pw.chromium.launch(headless=True)
        except BaseException:
            await self._pw.stop()
            raise
        return self

    async def __aexit__(self, *_exc) -> None:
        await self._browser.close()
        await self._pw.stop()

    async def fetch(self, url: str) -> Fetched:
        last = "unknown error"
        for attempt in range(self.retries + 1):
            context = await self._browser.new_context(
                locale="en-US", viewport={"width": 1366, "height": 900})
            try:
                page = await context.new_page()
                await page.route("**/*", self._skip_heavy)
                response = await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                status = response.status if response else 0
                if status in (404, 410):
                    raise FetchError(f"HTTP {status}")  # retrying will not help
                try:
                    await page.wait_for_load_state("networkidle", timeout=6000)
                except PlaywrightError:
                    pass  # analytics keep some sites busy forever
                await page.evaluate("window.scrollTo(0, document.body ? document.body.scrollHeight : 0)")
                await page.wait_for_timeout(800)  # lazy-loaded sections
                title = await page.title()
                text = await page.evaluate("document.body ? document.body.innerText : ''")
                if looks_blocked(title, text):
                    last = "blocked by bot protection"
                elif status >= 400:
                    last = f"HTTP {status}"
                else:
                    return Fetched(url=page.url, html=await page.content())
            except PlaywrightError as exc:
                last = str(exc).splitlines()[0]
            finally:
                await context.close()
            if attempt < self.retries:
                await asyncio.sleep(2 * (attempt + 1))
        raise FetchError(last)

    @staticmethod
    async def _skip_heavy(route) -> None:
        if route.request.resource_type in ("image", "media", "font"):
            await route.abort()
        else:
            await route.continue_()
