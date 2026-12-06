# SignalWA — AITAI Policy Intelligence & Sentiment Radar

Streamlit dashboard for exploring Australian AI news coverage and related social discussion.

## Setup

From the repository root, activate your virtual environment and install the
dependencies from the root `requirements.txt`. See the [repository README](../README.md)
for virtual environment setup.

```bash
python -m pip install -r requirements.txt
```

## Run

From the repository root with the virtual environment active, run:

```bash
python -m streamlit run app/app.py
```

The dashboard reads the exports in `data/processed/`. For the synthetic data
in `data/demo/`, launch it with:

```bash
python -m streamlit run app/app.py -- --demo
```

Generate the CSVs first with the [data workflow](../README.md#data-workflow)
or [data demo](../README.md#run-the-data-demo).

## Project Structure

```text
app/
├── app.py                      # Main Streamlit entry point & router
├── README.md
├── utils/
│   ├── data_engine.py          # Cached CSV loading and topic sentiment
│   ├── analytics.py            # Weekly coverage, discussion, and sentiment
│   └── privacy.py              # PII scrubber (APP compliance)
└── components/
    ├── header.py               # Branding header
    ├── sidebar_filters.py      # Discovery filters
    ├── intro_page.py           # Topic feed
    ├── topic_analytics.py      # Detailed analytics dashboard
    └── credibility_audit.py    # Social metadata review table
```

## Social-post credibility audit

The social tab displays account age, early-comment timing (when available), engagement
metadata, repeated wording across distinct accounts, and an explainable review score.
A score is a prompt for human review, not proof of automation; no opinions are automatically
removed. The synthetic demo includes illustrative metadata and is labelled as such.

Run the focused rules tests from this directory with `python -m unittest test_credibility -v`.
