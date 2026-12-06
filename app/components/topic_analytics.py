import pandas as pd
import streamlit as st
import plotly.express as px
from utils.analytics import regional_sentiment, source_breakdown, weekly_sentiment
from components.credibility_audit import render_credibility_audit

def render_topic_analytics(topic, news, posts, on_back):
    if st.button("← Back to Policy Feed"):
        on_back()
        st.rerun()

    topic_id = topic["topic_id"]
    coverage = news[news["topic_id"].eq(topic_id)] if topic_id else news[news["id"].eq(topic["id"])]
    discussion = posts[posts["topic_id"].eq(topic_id)]
    score = topic["sentiment_score"]

    st.markdown(f"## {topic['title']}")
    st.caption(f"Industry: **{topic['industry']}** · Primary Source: **{topic['source_name']}** ({topic['source_type']}) · Published: {topic['date']}")

    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Scored Social Posts", f"{topic['scored_posts']:,}", "Sentiment-scored posts", delta_color="off")
    col2.metric("Public Sentiment", topic['sentiment'], f"Score: {score:.2f}" if pd.notna(score) else "Score: —",
                delta_color="off")
    col3.metric("Credibility Weight", "—", "Source credibility", delta_color="off")
    col4.metric("Cross-Verification", "—", "News + Social match", delta_color="off")

    st.write("")

    # Graphs inside elevated cards with transparent backgrounds
    g_col1, g_col2 = st.columns(2, gap="medium")

    with g_col1:
        with st.container(border=True):
            st.markdown("#### Sentiment Shift Over Time")
            trend_df = weekly_sentiment(discussion).reset_index().rename(columns={"Week": "Date"})
            trend_df["Sentiment"] = (trend_df["Score"] + 1) * 50
            fig_trend = px.line(
                trend_df,
                x="Date",
                y="Sentiment",
                markers=True,
                hover_data={"Posts": True, "Score": False},
                color_discrete_sequence=["#2563eb"],
            )
            fig_trend.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#334155"),
                showlegend=False,
                xaxis=dict(showgrid=False),
                yaxis=dict(
                    title="Sentiment %",
                    range=[0, 100],
                    ticksuffix="%",
                    gridcolor="#e2e8f0",
                ),
            )
            if not trend_df["Sentiment"].notna().any():
                fig_trend.add_annotation(text="Trend data unavailable", x=0.5, y=0.5,
                                         xref="paper", yref="paper", showarrow=False)
            st.plotly_chart(fig_trend, use_container_width=True)

    with g_col2:
        with st.container(border=True):
            st.markdown("#### Source Origin Breakdown")
            sources = source_breakdown(coverage, discussion)
            fig_pie = px.pie(
                names=list(sources.keys()),
                values=list(sources.values()),
                hole=0.55,
                color_discrete_sequence=["#0f172a", "#2563eb", "#0ea5e9", "#94a3b8"]
            )
            fig_pie.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#334155"),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    st.write("")

    # Geographic Chart Card
    with st.container(border=True):
        st.markdown("#### Regional Sentiment & Mention Volume (Western Australia)")
        geo_data = regional_sentiment(discussion)
        fig_geo = px.bar(
            geo_data, x="Region", y="Mentions", color="Sentiment Score",
            color_continuous_scale="RdYlGn", text_auto=True
        )
        fig_geo.update_layout(
            height=280,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#334155"),
            xaxis=dict(showgrid=False),
            yaxis=dict(gridcolor="#e2e8f0")
        )
        st.plotly_chart(fig_geo, use_container_width=True)

    st.write("")

    # AI Key Takeaways Card
    with st.container(border=True):
        st.markdown("#### 🤖 AI-Generated Policy Takeaways")
        st.info("No generated policy takeaways are available for this topic.")

    st.write("")

    # Categorized Feed Tabs
    with st.container(border=True):
        st.markdown("#### 📑 Verified Evidence & Public Feed")
        tab_news, tab_expert, tab_social = st.tabs([
            "Verified News & Wires",
            "Expert & Academic Analysis",
            "Social Discussions & Trust Audit"
        ])

        with tab_news:
            st.markdown(f"**Primary Source:** {topic['source_name']}")
            st.write(topic["summary"])
            st.caption(topic["date"])

        with tab_expert:
            st.markdown("**Academic Repositories (PubMed / Google Scholar / arXiv):**")
            st.success("No academic analysis is available for this topic.")

        with tab_social:
            render_credibility_audit(discussion)
            st.divider()
            st.markdown("**Social discussions (PII-scrubbed; risk flags are for review only):**")
            for post in discussion.sort_values("timestamp", ascending=False).itertuples(index=False):
                st.markdown(f"> *\"{post.text}\"*")
                label = post.sentiment.title() if pd.notna(post.sentiment) and post.sentiment else "Unscored"
                st.caption(f"{post.platform} · {label}")
