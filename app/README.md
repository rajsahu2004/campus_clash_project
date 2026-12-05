# SignalWA — AITAI Policy Intelligence & Sentiment Radar

Modular Streamlit app for aggregating verified news, academic repositories, and trust-weighted social signals for Western Australian policymakers.

## Setup

From the repository root, enter `app/` and install the dashboard dependencies.

```bash
cd app
python -m pip install -r requirements.txt
```

## Run

Run this command from inside `app/`.

```bash
python -m streamlit run app.py
```

## Project Structure

```text
app/
├── app.py                      # Main Streamlit entry point & router
├── requirements.txt
├── README.md
├── utils/
│   ├── data_engine.py          # Mock ingestion & trust scoring
│   ├── analytics.py            # Sentiment trends & takeaways
│   └── privacy.py              # PII scrubber (APP compliance)
└── components/
    ├── header.py               # Branding header
    ├── sidebar_filters.py      # Discovery filters
    ├── intro_page.py           # Topic feed
    └── topic_analytics.py      # Detailed analytics dashboard
```
