# Autonomous Lead Enrichment Agent

Give it company domains; it crawls their public websites with a headless browser and returns
structured, verifiable company intelligence: overview, target audience, contact emails,
leadership (with LinkedIn URLs) and a confidence score.

![Architecture](docs/architecture.png)

**Sample output:** [output/output.json](output/output.json)

## Features
- Playwright rendering for JavaScript-heavy sites, with retries and bot-block detection
- Subpage discovery (about, team, company, contact, pricing) with fallback paths
- HTML to compact markdown, under a fixed context budget
- Strict JSON Schema output from the LLM, validated with Pydantic
- Anti-hallucination: emails and URLs come from page parsing; names must appear in the source text
- Optional Tavily search to fill missing leaders and LinkedIn URLs
- Token and cost tracking per domain; one failing site never stops the batch

## Setup
Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env               # Windows: copy .env.example .env
```

Put your [Groq API key](https://console.groq.com) in `.env` as `LLM_API_KEY`.
`TAVILY_API_KEY` is optional.

### Windows shortcut
Double-click `setup.bat` once, add your key to `.env`, then double-click `run.bat`.

## Run
```bash
python main.py                                # postman.com, supabase.com, vapi.ai
python main.py stripe.com linear.app          # any domains
python main.py --input domains.txt --output output/output.json
```
Results are written to `output/output.json` and `output/output.csv`.

## Test
```bash
pytest -q
```

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `LLM_BASE_URL` / `LLM_MODEL` | Groq / `openai/gpt-oss-120b` | Any OpenAI-compatible provider with JSON Schema output |
| `LLM_INPUT_PRICE_PER_M` / `LLM_OUTPUT_PRICE_PER_M` | 0.33 / 0.71 | USD per 1M tokens, used for the estimate |
| `MAX_PAGES` | 6 | Pages per domain |
| `MAX_CONTEXT_CHARS` | 16000 | Text sent to the LLM; lower it if you hit rate or size limits |
| `PAGE_TIMEOUT_MS` / `DOMAIN_TIMEOUT_S` | 30000 / 420 | Time limits |

## Layout
```
main.py            CLI
lead_agent/        browser, discovery, cleaner, llm, grounding, search, pipeline, output
tests/             offline unit tests
docs/              architecture document
```

## Limitations
- Sites that block automation are reported, not bypassed.
- Only public page content is read. Respect each site's terms and applicable privacy law.
- Cost is an estimate from token counts and the prices in `.env`.
