import streamlit as st

def render_sidebar_filters():
    """Render discovery filters in a single full-width row."""
    st.markdown("### 🔍 Discovery & Filters")

    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        search_query = st.text_input(
            "Search Topics",
            placeholder="e.g., healthcare, radiology, pilbara...",
        )
    with c2:
        state_region = st.selectbox(
            "State / Region",
            ["All Regions", "Western Australia", "New South Wales", "Victoria", "Queensland"],
        )
    with c3:
        industry = st.selectbox(
            "Industry Focus",
            ["All Industries", "Healthcare", "Mining", "Software", "Academics", "Sales"],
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
            ["Positive", "Neutral", "Negative"],
            default=["Positive", "Neutral", "Negative"],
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
        "sentiment": sentiment_filter,
    }
