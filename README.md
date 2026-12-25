# Autonomous Lead Enrichment Agent

A Python pipeline that takes company domains, crawls their public websites with a headless browser and uses an LLM to return structured company intelligence.

![Architecture](docs/architecture.png)

**Sample output:** [output/output.json](output/output.json) · **Design document:** [docs/Architecture_Document.docx](docs/Architecture_Document.docx)

## What it extracts
- Two-sentence company overview and target audience
- Public contact emails
- Leadership names, roles and LinkedIn URLs
- Data confidence score (0.0 to 1.0)

## Setup

**Requirements:** Python 3.10+ and a free [Groq API key](https://console.groq.com).

### 1. Clone and install
```bash
git clone https://github.com/janhavi1027/Lead-Enrichment-Agent.git
cd Lead-Enrichment-Agent
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Set up environment variables
```bash
copy .env.example .env          # macOS/Linux: cp .env.example .env
```
Open `.env` and fill in your keys:
```
LLM_API_KEY=your_groq_key
TAVILY_API_KEY=your_tavily_key
```

| Variable | Required | Purpose |
|---|---|---|
| `LLM_API_KEY` | Yes | LLM extraction |
| `TAVILY_API_KEY` | No | Searches for missing founders and LinkedIn URLs ([tavily.com](https://tavily.com)) |
| `LLM_BASE_URL`, `LLM_MODEL` | No | Defaults to Groq and `openai/gpt-oss-120b` |
| `LLM_INPUT_PRICE_PER_M`, `LLM_OUTPUT_PRICE_PER_M` | No | Token prices for cost estimates |
| `MAX_PAGES`, `MAX_CONTEXT_CHARS` | No | Crawl and context limits |

### 3. Run
```bash
python main.py                               # postman.com, supabase.com, vapi.ai
python main.py stripe.com linear.app         # any company domains
python main.py --input domains.txt           # one domain per line
```
Results are saved to `output/output.json` and `output/output.csv`.

**Windows shortcut:** double-click `setup.bat` once, add your keys, then double-click `run.bat`.

### 4. Test
```bash
pytest -q
```

## How it works
1. **Browse:** Playwright renders the homepage, including JavaScript content.
2. **Discover:** finds about, team, company, contact and pricing pages.
3. **Clean:** removes scripts, styles, SVGs and navigation, then converts to markdown.
4. **Extract:** strict JSON Schema output, validated with Pydantic.
5. **Verify:** drops names and LinkedIn URLs not supported by the source.
6. **Search:** uses Tavily if founder details are missing.
7. **Track:** records confidence, tokens and estimated LLM cost.

## Error handling
404 pages are skipped, blocked or timed-out pages are retried and recorded, LLM rate limits and invalid JSON are retried, and one failing domain does not stop the others.

## Project structure
```
main.py          Command line entry point
lead_agent/      Browser, discovery, cleaning, LLM, verification, search, pipeline
tests/           Offline unit tests
docs/            Architecture diagram and document
output/          Sample results
```

## Limitations
- Sites that block automation are reported, not bypassed.
- Search follows fixed rules; the LLM does not choose its own tools.
- Verified names may still have outdated roles.
- Only public content is read.
