# SignalWA repository guide

## Where to work

- `app/` contains the Streamlit dashboard. The main page is rendered by
  `app/components/intro_page.py`. The loader in `app/utils/data_engine.py`
  reads `data/processed/` by default and `data/demo/` when launched with `--demo`.
- `scraper/newscraper/` contains the Scrapy project for ABC News and The Sydney Morning Herald.
- See the root [README](README.md) for local setup commands.

## Data workflow

1. **Collect news.** The `newscraper` spider writes `data/raw/news.csv` with
   `Title`, `Article`, `Timestamp`, `url`, `location`, and a blank `Topic`.
2. **Prepare news and discover topics.** Read `data/raw/news.csv` by default.
   Deduplicate by canonical article URL, normalize publication timestamps to
   UTC, and sort chronologically. Run BERTopic on the title and full article
   text, and preserve the location in the processed news CSV. Save each assignment as a JSON object
   with a topic ID and readable label in `Topic`. Keep BERTopic's unassigned
   results separate from rows waiting to be processed. Topic discovery writes
   `data/processed/news.csv` and `data/processed/topics.csv`.
3. **Collect related social posts.** Read `data/processed/topics.csv` and use
   its topic labels, representative keywords,
   and relevant entities or phrases to search permitted public sources or APIs.
   Keep each matched topic ID with the post so it can be joined to news coverage.
   Deduplicate by platform and post ID, retain the timestamp and source, and
   scrub personal information before writing `data/processed/social_posts.csv`.
4. **Score sentiment.** Score each collected post's sentiment toward its
   matched topic. Aggregate scores by topic and Perth-local week. Include the
   number of posts scored so the dashboard can show how much evidence each
   score represents. Leave scores missing when there are no usable posts.
5. **Serve the dashboard.** Write the processed news and social tables as
   separate CSVs under `data/processed/`. Cache those reads in Streamlit and
   refresh the cache when an export changes. Paginate the story cards after
   filtering. Compute the Topic Trends chart from all matching rows, using
   separate series for news coverage and social discussion.

Keep scraping, BERTopic, and sentiment inference outside Streamlit page loads.
Processed exports under `data/processed/` can be committed. Raw exports and
model artifacts go in the ignored `data/raw/` and `models/` directories. Keep
local credentials in ignored configuration files.
