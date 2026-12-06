# campus_clash_project

SignalWA is a Streamlit dashboard for exploring Western Australian AI policy
topics. The dashboard in `app/` currently uses mock data, and the ABC News
scraper runs as a separate Scrapy project in `scraper/newscraper/`.

See the [dashboard README](app/README.md) for the app structure.

## Set up locally

Run these commands from the repository root with Python 3 installed.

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
cd app
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually http://localhost:8501.

## Run the news scraper

In a separate terminal, activate the virtual environment and start from the
repository root. The spider exports a small sample of relevant ABC News items.

```bash
mkdir -p data/raw
cd scraper/newscraper
python -m scrapy crawl newscraper -O ../../data/raw/news.csv
```

The output is `data/raw/news.csv`, which the root `.gitignore` excludes from
Git. The `-O` flag replaces a previous export at that path.

## Data workflow

After exporting `data/raw/news.csv`, run these commands from the repository root
with the virtual environment active.

```bash
python -m pip install -r topic_modeling/requirements-bertopic.txt
python -m topic_modeling.discover --input data/raw/news.csv
python social_collection/collect_social.py --source live
```

Topic discovery writes `data/processed/news.csv` and `data/processed/topics.csv`.
Social collection reads the topic IDs and keywords from `topics.csv` and writes
`data/processed/social_posts.csv` for sentiment scoring. Processed CSVs can be
committed to Git.

See the [social collection README](social_collection/README.md) for live API
credentials, the [topic discovery README](topic_modeling/README.md) for a
synthetic demo, and [AGENTS.md](AGENTS.md) for field mappings.
