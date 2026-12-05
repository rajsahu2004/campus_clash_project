# SignalWA repository guide

## Where to work

- `app/` contains the Streamlit dashboard. The main page is rendered by
  `app/components/intro_page.py`. The app currently uses mock data from
  `app/utils/data_engine.py`.
- `scraper/newscraper/` contains the Scrapy project and the working ABC News spider.
- See the root [README](README.md) for local setup commands.

## Data workflow

1. **Collect news.** Run the ABC spider and save the raw export under `data/raw/`.
   The spider exports `url`, `published`, `title`, `description`, and
   `categories` among its fields. It reads the full article body for filtering
   and does not export that body yet.
2. **Prepare news and discover topics.** Deduplicate by canonical article URL,
   parse publication timestamps, and sort chronologically. Map `title` to
   `Title`, `published` to `Timestamp`, and `description` to `Article` until
   full text is exported. Start `Topic` at null. Run BERTopic in a batch job on
   the cleaned title and article text. Save each assignment as a JSON object
   with a topic ID and readable label in `Topic`. Keep BERTopic's unassigned
   results separate from rows waiting to be processed.
3. **Collect related social posts.** Use topic labels, representative keywords,
   and relevant entities or phrases to search permitted public sources or APIs.
   Keep each matched topic ID with the post so it can be joined to news coverage.
   Deduplicate by platform and post ID, retain the timestamp and source, and
   scrub personal information before exporting post text.
4. **Score sentiment.** Score each collected post's sentiment toward its
   matched topic. Aggregate scores by topic and Perth-local week. Include the
   number of posts scored so the dashboard can show how much evidence each
   score represents. Leave scores missing when there are no usable posts.
5. **Serve the dashboard.** Write the processed news and social tables as
   separate CSVs under `data/processed/`. Cache those reads in Streamlit and
   refresh the cache when an export changes. Paginate the story cards after
   filtering. Compute the Topic Trends chart from all matching rows, using
   separate series for news coverage and social discussion.

Steps 2–5 describe the planned pipeline. Keep scraping, BERTopic, and
sentiment inference outside Streamlit page loads. Store generated exports and
model artifacts in the ignored directories and keep local credentials in
ignored configuration files.
