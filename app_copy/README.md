# SignalWA — AITAI Policy Intelligence & Sentiment Radar

Modular Streamlit app for aggregating verified news, academic repositories, and trust-weighted social signals for Western Australian policymakers.

## Setup

From the repository root, activate your virtual environment and install the
dependencies from the root `requirements.txt`. See the [repository README](../README.md)
for virtual environment setup.

```bash
python -m pip install -r requirements.txt
```

## Run

From the repository root with the virtual environment active, run these commands.

```bash
cd app
python -m streamlit run app.py
```

## Project Structure

```text
app/
├── app.py                      # Main Streamlit entry point & router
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
