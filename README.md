# campus_clash_project

SignalWA is a Streamlit dashboard for exploring Western Australian AI policy
topics using CSV exports from the data workflow. The Scrapy project in
`scraper/newscraper/` collects articles from ABC News and The Sydney Morning Herald.

See the [dashboard README](app/README.md) for the app structure.

## Set up locally

To set up the dashboard, run these commands from the repository root with
Python 3 installed.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In Windows PowerShell, use these setup commands.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the dashboard

From the repository root with the virtual environment active:

```bash
python -m streamlit run app/app.py
```

The dashboard reads `data/processed/` by default. To use the synthetic exports
from the [data demo](#run-the-data-demo), pass `--demo` after Streamlit's `--`:

```bash
python -m streamlit run app/app.py -- --demo
```

Open the local URL printed by Streamlit, usually http://localhost:8501.

## Run the news scraper

From the repository root with the virtual environment active, install the
batch workflow dependencies, run the scraper, and return to the root.

```bash
python -m pip install -r requirements-models.txt
cd scraper/newscraper
python -m scrapy crawl newscraper
cd ../..
```

Each crawl writes `data/raw/news.csv` and replaces the previous export at that
path. Git ignores this raw CSV.

## Data workflow

After installing `requirements-models.txt` and exporting `data/raw/news.csv`,
run these commands from the repository root with the virtual environment active.

```bash
python -m topic_modeling.discover
python social_collection/collect_social.py --source live
python sentiment_analysis_model/score_sentiment.py
```

Topic discovery reads `data/raw/news.csv` by default and writes
`data/processed/news.csv` and `data/processed/topics.csv`.
Social collection reads the topic IDs and keywords from `topics.csv` and writes
`data/processed/social_posts.csv`. Sentiment analysis reads that export and writes
`data/processed/social_posts_scored.csv` with two additional fields, `sentiment`
and `sentiment_confidence`. Processed CSVs can be committed to Git.

The default sentiment model downloads its weights on the first scoring run.
See the [social collection README](social_collection/README.md) for live API
credentials and [AGENTS.md](AGENTS.md) for field mappings.

## Run the data demo

Install `requirements-models.txt`, then run these commands from the repository root.

```bash
python -m topic_modeling.discover --demo
python social_collection/collect_social.py --demo
python sentiment_analysis_model/score_sentiment.py --demo
```

The demo reads its synthetic news and post inputs from `data/demo/inputs/`.
It writes `news.csv`, `topics.csv`, `social_posts.csv`, and
`social_posts_scored.csv` directly in `data/demo/`, using the same filenames
and columns as `data/processed/`. Run the three commands in order to refresh
the exports after editing either input. The sentiment model's first download
requires internet access.
