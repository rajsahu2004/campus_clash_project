# SignalWA — AITAI Policy Intelligence & Sentiment Radar

Modular Streamlit app for aggregating verified news, academic repositories, and trust-weighted social signals for Western Australian policymakers.

## Setup

From the `lachlan_version` directory:

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Run from inside `lachlan_version/` so package imports (`utils`, `components`) resolve correctly.

## Project Structure

```text
lachlan_version/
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
