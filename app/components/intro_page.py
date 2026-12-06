from html import escape

import streamlit as st

def render_intro_page(df, filters):
    st.markdown("### 📊 Trending Policy Topics & Sentiment Feed")
    st.caption("Filtered by trust score, cross-verified media signals, and Western Australian relevance.")

    filtered_df = df.copy()

    if filters["search"]:
        query = filters["search"].lower()
        filtered_df = filtered_df[
            filtered_df["title"].str.lower().str.contains(query, regex=False) |
            filtered_df["summary"].str.lower().str.contains(query, regex=False)
        ]

    if filters["state"] != "All Regions":
        region = filters["state"]
        matches = filtered_df["state"].map(lambda states: region in [state.strip() for state in states.split(",")])
        filtered_df = filtered_df[matches]

    if filters["industry"] != "All Industries":
        filtered_df = filtered_df[filtered_df["industry"] == filters["industry"]]

    if filters["sentiment"]:
        filtered_df = filtered_df[filtered_df["sentiment"].isin(filters["sentiment"])]

    if filters["sort"] == "Most Recent":
        filtered_df = filtered_df.sort_values(by="date", ascending=False)
    elif filters["sort"] == "Highest Popularity (Datapoints)":
        filtered_df = filtered_df.sort_values(by="popularity", ascending=False)
    elif filters["sort"] == "Sentiment (Positive First)":
        filtered_df = filtered_df.sort_values(by="sentiment_score", ascending=False)
    elif filters["sort"] == "Sentiment (Negative First)":
        filtered_df = filtered_df.sort_values(by="sentiment_score", ascending=True)

    if filtered_df.empty:
        st.warning("No topics match your current filter criteria.")
        return None

    for _, row in filtered_df.iterrows():
        with st.container(border=True):
            col1, col2 = st.columns([1, 3], gap="large")
            with col1:
                st.image(row["image_url"], use_container_width=True)
            with col2:
                badge_bg = "#dcfce7" if "Verified" in row["trust_badge"] or "Peer" in row["trust_badge"] else "#e0f2fe"
                badge_fg = "#166534" if "Verified" in row["trust_badge"] or "Peer" in row["trust_badge"] else "#075985"

                sent_color = "#16a34a" if row["sentiment"] == "Positive" else ("#dc2626" if row["sentiment"] == "Negative" else "#d97706")

                st.markdown(f"""
                    <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
                        <span style='background-color: {badge_bg}; color: {badge_fg}; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;'>
                            ✓ {row['trust_badge']}
                        </span>
                        <span style='background-color: #f1f5f9; color: #334155; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 500;'>
                            {escape(row['industry'])}
                        </span>
                        <span style='color: {sent_color}; font-size: 12px; font-weight: 700;'>
                            ● {row['sentiment']} ({row['popularity']:,} datapoints)
                        </span>
                    </div>
                """, unsafe_allow_html=True)

                st.markdown(f"#### {row['title']}")
                st.write(row["summary"])

                if st.button("Explore Topic Analytics →", key=f"btn_{row['id']}"):
                    return row["id"]

    return None
