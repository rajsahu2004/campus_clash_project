from urllib.parse import urlsplit

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.analytics import topic_trends, weekly_sentiment


def render_topic_analytics(story, news, posts, on_back):
    if st.button("← Back to Policy Feed"):
        on_back()
        st.rerun()

    topic_id = story["topic_id"]
    coverage = news[news["topic_id"].eq(topic_id)] if topic_id else news[news["id"].eq(story["id"])]
    discussion = posts[posts["topic_id"].eq(topic_id)]
    st.markdown(f"## {story['topic_label'] or story['title']}")
    st.caption(story["industry"])

    first, second, third = st.columns(3)
    first.metric("News articles", len(coverage))
    second.metric("Matching social posts", len(discussion))
    score = story["sentiment_score"]
    third.metric("Social sentiment", story["sentiment"], f"Score: {score:.2f}" if pd.notna(score) else None)

    weekly_counts = topic_trends(coverage, discussion)
    if not weekly_counts.empty:
        st.markdown("#### Topic Trends")
        st.bar_chart(weekly_counts)

    weekly_scores = weekly_sentiment(discussion)
    if weekly_scores["Posts"].any():
        st.markdown("#### Weekly Social Sentiment")
        figure = px.line(weekly_scores.reset_index(), x="Week", y="Score", markers=True,
                         hover_data=["Posts"], range_y=[-1, 1],
                         labels={"Week": "Week starting (Perth)", "Posts": "Posts scored"})
        st.plotly_chart(figure, use_container_width=True)
    else:
        st.caption("No dated sentiment scores for this topic.")

    news_tab, posts_tab = st.tabs(["News coverage", "Social discussion"])
    with news_tab:
        for article in coverage.sort_values("timestamp", ascending=False).itertuples(index=False):
            st.markdown(f"**{article.title}**")
            st.write(article.summary)
            st.caption(" · ".join(part for part in (article.date, article.state) if part))
            try:
                source = urlsplit(article.url)
            except ValueError:
                continue
            if article.source != "synthetic" and source.scheme in {"http", "https"} and source.hostname:
                st.link_button(f"Read on {source.hostname}", article.url)

    with posts_tab:
        if discussion.empty:
            st.caption("No social posts matched this topic.")
        for post in discussion.sort_values("timestamp", ascending=False).itertuples(index=False):
            st.write(post.text)
            provenance = "Synthetic sample" if post.source == "synthetic" else post.platform
            sentiment = post.sentiment.title() if pd.notna(post.sentiment) and post.sentiment else "Unscored"
            st.caption(f"{provenance} · {sentiment}")
