import streamlit as st

SENTIMENT_OPTIONS = ["Positive", "Neutral", "Negative", "Unscored"]
DEFAULT_SENTIMENTS = SENTIMENT_OPTIONS[:3]


def render_sidebar_filters(news):
    """Render discovery filters in a single full-width row."""
    st.markdown("### 🔍 Discovery & Filters")

    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        search_query = st.text_input(
            "Search Topics",
            placeholder="e.g., healthcare, radiology, pilbara...",
        )
    with c2:
        regions = sorted({region.strip() for locations in news["state"]
                          for region in locations.split(",") if region.strip()})
        state_region = st.selectbox(
            "State / Region",
            ["All Regions", *regions],
        )
    with c3:
        industry = st.selectbox(
            "Industry Focus",
            ["All Industries", *sorted(news["industry"].unique())],
        )
    with c4:
        sort_by = st.selectbox(
            "Sort & Filter By",
            [
                "Most Recent",
                "Highest Popularity (Datapoints)",
                "Sentiment (Positive First)",
                "Sentiment (Negative First)",
            ],
        )
    with c5:
        sentiment_filter = st.multiselect(
            "Sentiment Filter",
            SENTIMENT_OPTIONS,
            default=DEFAULT_SENTIMENTS,
        )

    st.caption(
        "🛡️ Multi-Layered Trust Scoring Active — Bot filtering · Cross-verification · PII Scrubbing (APP compliant)"
    )
    st.markdown("---")

    return {
        "search": search_query,
        "state": state_region,
        "industry": industry,
        "sort": sort_by,
        "sentiment": [] if set(sentiment_filter) == set(DEFAULT_SENTIMENTS) else sentiment_filter,
    }
