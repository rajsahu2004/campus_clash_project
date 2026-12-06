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

The planned pipeline is news collection, BERTopic topic discovery, social
collection using topic keywords, and sentiment scoring on the matched posts.
See [AGENTS.md](AGENTS.md) for field mappings and how the dashboard will use the
processed exports.

## Run BERTopic topic discovery

For the optional batch step, including a synthetic demo and the handoff to
social collection, see [SignalWA topic discovery](topic_modeling/README.md).
