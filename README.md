# Autonomous Lead Enrichment Agent

Give it company domains. It crawls their public websites with a headless browser and returns
structured company intelligence: overview, target audience, contact emails, leadership
(with LinkedIn URLs) and a data confidence score.

![Architecture](docs/architecture.png)

**Sample output:** [output/output.json](output/output.json) · **Design document:** [docs/Architecture_Document.docx](docs/Architecture_Document.docx)

## Tech stack
Python · Playwright · BeautifulSoup · markdownify · Pydantic · Groq (`openai/gpt-oss-120b`) · Tavily (optional) · pytest

## How it works
1. **Browse:** Playwright loads the homepage and renders JavaScript.
2. **Discover:** internal links are ranked (about, team, company, contact, pricing) and up to 6 pages are read.
3. **Clean:** scripts, styles, SVGs, navigation and footers are removed, and the text becomes compact markdown. Emails and links are collected before footers are stripped.
4. **Extract:** the LLM returns data in a strict JSON Schema, which Pydantic validates.
5. **Verify:** people not named in the source text are dropped, as are unconfirmed LinkedIn URLs.
6. **Fill gaps:** if no founder or CEO is found, Tavily search is used. It also looks up missing LinkedIn profiles.
7. **Save:** confidence, tokens and estimated cost are recorded in JSON and CSV.

## Sample results
From one run. Results vary as websites and search results change.

| Domain | Leaders | Emails | Confidence | Est. LLM cost (USD) |
|---|---|---|---|---|
| postman.com | 3 | 3 | 0.98 | 0.0013 |
| supabase.com | 2 | 5 | 0.93 | 0.0036 |
| vapi.ai | 1 | 1 | 0.84 | 0.0022 |

**Context reduction:** 3.0 to 6.2 million characters of raw HTML per company were reduced to
about 12,000 to 16,000 characters of page text in the extraction request (over 99% smaller).

## Setup
Requires Python 3.10+.

```bash
git clone https://github.com/janhavi1027/Lead-Enrichment-Agent.git
cd Lead-Enrichment-Agent
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env               # Windows: copy .env.example .env
```

Then add your keys to `.env`:

| Key | Required | Where to get it |
|---|---|---|
| `LLM_API_KEY` | Yes | [console.groq.com](https://console.groq.com) |
| `TAVILY_API_KEY` | No (enables search) | [tavily.com](https://tavily.com) |

**Windows shortcut:** double-click `setup.bat` once, add your keys in the file that opens, then double-click `run.bat`.

## Run
```bash
python main.py                                # postman.com, supabase.com, vapi.ai
python main.py stripe.com linear.app          # any company domains
python main.py --input domains.txt            # one domain per line
python main.py --output results/leads.json    # custom output path
```
By default, results are written to `output/output.json` and `output/output.csv`, replacing the previous run.

## Output fields
| Field | Meaning |
|---|---|
| `status` | `success`, `partial` or `failed` |
| `company_name`, `company_overview`, `target_audience` | Extracted by the LLM |
| `contact_emails` | Company-domain addresses parsed from pages, never generated |
| `leadership` | Name, role, LinkedIn URL and source (`website` or `search`) |
| `company_linkedin` | Company page linked from the website |
| `data_confidence_score` | 0.0 to 1.0 |
| `pages_crawled`, `raw_html_chars`, `llm_context_chars` | Coverage and size reduction |
| `usage` | LLM calls, tokens and estimated cost |
| `errors` | Problems recorded during the run |

## Confidence score
70% measured completeness (overview, audience, emails, leaders, LinkedIn links, pages read)
and 30% the model's own estimate. It measures how complete the data is, not proven accuracy.

## Resilience
| Problem | Behaviour |
|---|---|
| Missing page (404) | Skipped |
| Bot block or timeout | Retried once, then recorded |
| LLM rate limit or server error | Retried with backoff |
| LLM returns invalid JSON | Retried, then plain JSON mode with Pydantic validation |
| One domain fails | The remaining domains still run |

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `LLM_BASE_URL` / `LLM_MODEL` | Groq / `openai/gpt-oss-120b` | OpenAI-compatible provider with JSON Schema output |
| `LLM_REASONING_EFFORT` | `low` | Used for gpt-oss models |
| `LLM_INPUT_PRICE_PER_M` / `LLM_OUTPUT_PRICE_PER_M` | 0.33 / 0.71 | USD per 1M tokens, for the estimate |
| `MAX_PAGES` | 6 | Pages per domain |
| `MAX_CONTEXT_CHARS` | 16000 | Website text sent for extraction |
| `PAGE_TIMEOUT_MS` / `DOMAIN_TIMEOUT_S` | 30000 / 420 | Time limits |

## Project structure
```
main.py              Command line entry point
lead_agent/
  config.py          Settings from .env
  browser.py         Page loading, retries, bot-block detection
  discovery.py       Subpage ranking
  cleaner.py         HTML to markdown
  extractors.py      Email and LinkedIn URL rules
  models.py          Pydantic models and JSON Schema
  llm.py             LLM client
  grounding.py       Verification of names and links
  search.py          Tavily search
  pipeline.py        Orchestration and scoring
  output.py          JSON and CSV writers
tests/               Offline unit tests
docs/                Architecture diagram and document
```

## Test
```bash
pytest -q
```

## Limitations
- Sites that block automation are reported, not bypassed.
- The search step follows fixed rules; the LLM does not choose which pages or tools to use.
- Name checks confirm that a person appears in the source, not that the role is current.
- Subpage discovery relies on English keywords, and domains are processed one at a time.
- Cost is an estimate for successful LLM calls and excludes Tavily usage.
- Only public content is read. Respect each site's terms and applicable privacy law.

## Future improvements
- LLM-guided navigation with tool calling
- Web interface and deployment
- Accuracy evaluation on a larger set of companies
- Parallel processing and caching
