import streamlit as st

from utils.analytics import topic_trends


PAGE_SIZE = 10
SORT_COLUMNS = {
    "Most Recent": ("timestamp", False),
    "Most Social Matches": ("popularity", False),
    "Sentiment (Positive First)": ("sentiment_score", False),
    "Sentiment (Negative First)": ("sentiment_score", True),
}


def render_intro_page(news, posts, filters):
    st.markdown("### Policy Topics & Sentiment Feed")

    if filters["search"]:
        query = filters["search"].strip()
        searchable = news[["title", "summary", "topic_label"]]
        news = news[searchable.apply(lambda text: text.str.contains(query, case=False, regex=False)).any(axis=1)]

    region = filters["state"]
    if region != "All Regions":
        news = news[news["state"].map(lambda locations: region in [part.strip() for part in locations.split(",")])]
        posts = posts[posts["state"].eq(region)]

    if filters["industry"] != "All Industries":
        news = news[news["industry"].eq(filters["industry"])]
    if filters["sentiment"]:
        news = news[news["sentiment"].isin(filters["sentiment"])]
    if news.empty:
        st.info("No stories match the current filters.")
        return None

    trends = topic_trends(news, posts[posts["topic_id"].isin(news["topic_id"])])
    if not trends.empty:
        st.markdown("#### Topic Trends")
        st.bar_chart(trends)

    column, ascending = SORT_COLUMNS[filters["sort"]]
    news = news.sort_values(column, ascending=ascending, kind="stable")
    page_count = (len(news) + PAGE_SIZE - 1) // PAGE_SIZE
    page = st.selectbox("Story page", range(1, page_count + 1)) if page_count > 1 else 1
    start = (page - 1) * PAGE_SIZE
    for row in news.iloc[start:start + PAGE_SIZE].itertuples(index=False):
        with st.container(border=True):
            st.markdown(f"#### {row.title}")
            details = [row.industry, row.topic_label or "Unassigned", row.state, row.date]
            st.caption(" · ".join(detail for detail in details if detail))
            st.write(row.summary)
            st.caption(f"{row.sentiment} · {row.popularity:,} matching posts · {row.scored_posts:,} scored")
            if st.button("Explore Topic Analytics →", key=f"story_{row.id}"):
                return row.id
    return None
