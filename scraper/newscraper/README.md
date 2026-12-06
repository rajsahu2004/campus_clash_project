# newscraper

Step 1 of the pipeline in [AGENTS.md](../../AGENTS.md): **collect Australian AI-related news articles.**
Owner: Lachlan (news scraping).

```
News (this folder) → Topics + keywords (Gonzalo, BERTopic) → Social posts (Ju) → Sentiment (Lachlan) → Dashboard (Raj)
```

The spider reads public sitemaps / RSS from **ABC News** and **SMH**,
keeps only AI-related stories that clearly relate to Australia, and exports structured
rows for the next pipeline steps. No Zyte / Scrapy Cloud account is required — it is
plain Scrapy.

## Sources

| Outlet | Discovery feeds |
|---|---|
| ABC News | `https://www.abc.net.au/sitemaps/sitemap-news-0.xml.gz` |
| SMH | `https://www.smh.com.au/sitemaps/news/brands/smh`, technology RSS |

## Files

| File | What it is |
|---|---|
| `scrapy.cfg` | Scrapy project entry point |
| `setup.py` | Package metadata (scaffold leftover; local crawl does not need `shub`) |
| `newscraper/settings.py` | Politeness, caching, large-sitemap limits, and default `news.csv` feed |
| `newscraper/items.py` | Output schema: `Title`, `Article`, `Timestamp`, `url`, `location`, `Topic` |
| `newscraper/spiders/newscraper.py` | Multi-source spider (ABC, SMH) |
| `newscraper/pipelines.py` | Placeholder pipeline (items pass through unchanged) |
| `news.csv` | Generated export (not committed) |

## How to run

From the repository root, with the virtual environment active:

```bash
cd scraper/newscraper
python -m scrapy crawl newscraper
```

Output: `scraper/newscraper/news.csv` (overwritten on each run; ignored by Git).

Useful options:

| Option | Effect |
|---|---|
| `-a limit=25` | Stop after this many matching articles (default `10`) |
| `-a sources=abc,smh` | Which outlets to crawl (default both) |
| `-O news.json` | Write JSON in this folder instead of the default CSV |

```bash
python -m scrapy crawl newscraper -a limit=25

# One outlet only
python -m scrapy crawl newscraper -a sources=smh -a limit=10
```

Install Scrapy if it is missing from the root environment:

```bash
python -m pip install scrapy
```

## Output: `news.csv`

These fields are what the spider writes today. `Topic` stays empty until the
BERTopic step (step 2) fills it.

| Field | Type | Meaning |
|---|---|---|
| Title | string | Article headline |
| Article | string | Full article body text scraped from the page |
| Timestamp | datetime | Publication time (timezone-aware when available) |
| url | string | Canonical article URL (ABC or SMH) |
| location | string | Australian state/territory when the story is clearly local (e.g. `Western Australia`), `Australia` for national pieces, or `Global` for international focus. Incidental city mentions (e.g. one Sydney protest in a foreign-influence story) do not force a state |
| Topic | null / object | Always `null` from this spider. Step 2 writes a JSON object with topic id and label |

Example row shape after the topic step (not produced here):

```json
{"id": 0, "label": "AI triage in WA healthcare", "keywords": ["triage", "hospital", "nurses"]}
```

## Process steps

1. **Start from each outlet’s sitemap / RSS** (ABC news sitemap, SMH news sitemap + tech RSS).
2. **Prefetch by URL or feed title**: only follow links that look AI-related (`ai`, `openai`, `data-centre`, …, or matching headlines in the feed).
3. **Parse each article** from JSON-LD metadata plus outlet-specific body HTML (SMH body is read from `window.APOLLO_STATE`).
4. **Filter by title keywords**: keep stories whose headline mentions AI / related terms.
5. **Australia-only gate**: drop anything without a clear Australia / state / major-city signal.
6. **Detect `location`**: match state and territory names (and major cities) in URL, title, description, and body.
7. **Yield the item** with `Topic = null` for the BERTopic batch job.
8. **Stop** when the item limit is reached (`CLOSESPIDER_ITEMCOUNT` / `-a limit=`).

## Filters in plain language

| Filter | Keeps |
|---|---|
| URL / feed-title keywords | Feed links that look AI-related before downloading the page |
| Title keywords | Headlines about AI, OpenAI, Anthropic, data centres, etc. |
| Australia relevance | Stories that mention Australia, a state/territory, or a major Australian city |
| Article metadata | Pages with a usable publish time (JSON-LD `NewsArticle` / `Article` or `article:published_time`) |

## Limitations

- **Two outlets only.** Other publishers are out of scope for this spider.
- **Publisher terms.** SMH robots.txt / terms discourage AI-training use of their content. This project uses short, polite research crawls for a policy dashboard — do not republish full text or use exports to train models.
- **Keyword gates can miss stories** that discuss AI without those terms in the URL or title, and can keep borderline matches.
- **`location` is heuristic.** Short abbreviations are avoided where possible, but multi-state or national pieces may still be imprecise.
- **SMH body depends on `APOLLO_STATE`.** If Nine changes that page payload, body extraction may need an update.
- **Default sample is small** (`limit=10`) for quick demos. Raise `-a limit=` for a fuller export.
- **Be polite.** Settings already use `ROBOTSTXT_OBEY`, a download delay, and HTTP caching — do not hammer the sites.
- **Downstream cleanup still needed.** Deduplicate by URL, normalise timestamps, and run BERTopic outside Streamlit before social collection (see AGENTS.md steps 2–3).
