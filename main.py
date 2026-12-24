"""CLI entry point: python main.py [domains ...]"""
import argparse
import asyncio
import logging
import sys

from lead_agent.browser import Browser
from lead_agent.config import Settings
from lead_agent.llm import LLMClient
from lead_agent.output import write_results
from lead_agent.pipeline import Pipeline

DEFAULT_DOMAINS = ["postman.com", "supabase.com", "vapi.ai"]


async def run(domains: list, output: str, settings: Settings) -> list:
    results = []
    async with Browser(settings.page_timeout_ms) as browser:
        pipeline = Pipeline(settings, browser, LLMClient(settings))
        for domain in domains:
            logging.info("=== %s ===", domain)
            result = await pipeline.run(domain)
            results.append(result)
            write_results(results, output)  # save progress after every domain
            logging.info("%s: %s | pages=%d leaders=%d emails=%d confidence=%.2f | "
                         "tokens in/out=%d/%d cost=$%.5f",
                         result.domain, result.status, len(result.pages_crawled),
                         len(result.leadership), len(result.contact_emails),
                         result.data_confidence_score, result.usage.prompt_tokens,
                         result.usage.completion_tokens, result.usage.estimated_cost_usd)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Autonomous lead enrichment agent")
    parser.add_argument("domains", nargs="*", help="company domains")
    parser.add_argument("--input", help="text file with one domain per line")
    parser.add_argument("--output", default="output/output.json")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    domains = list(args.domains)
    if args.input:
        with open(args.input, encoding="utf-8") as handle:
            domains += [l.strip() for l in handle if l.strip() and not l.startswith("#")]
    settings = Settings.from_env()
    if not settings.api_key and "localhost" not in settings.base_url:
        print("LLM_API_KEY is not set. Copy .env.example to .env and add your key.", file=sys.stderr)
        return 2
    results = asyncio.run(run(domains or DEFAULT_DOMAINS, args.output, settings))
    print(f"\nSaved {len(results)} results to {args.output} (and .csv)")
    return 0 if any(r.status != "failed" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
