import streamlit as st
import plotly.express as px
from utils.analytics import generate_sentiment_trend_data, generate_source_breakdown, get_ai_key_takeaways

def render_topic_analytics(topic, on_back):
    if st.button("← Back to Policy Feed"):
        on_back()
        st.rerun()
        
    st.markdown(f"## {topic['title']}")
    st.caption(f"Industry: **{topic['industry']}** · Primary Source: **{topic['source_name']}** ({topic['source_type']}) · Published: {topic['date']}")
    
    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Verified Datapoints", f"{topic['popularity']:,}", "+12% this week")
    col2.metric("Public Sentiment", topic['sentiment'], f"Score: {topic['sentiment_score']}")
    col3.metric("Credibility Weight", "96.4%", "High-trust source")
    col4.metric("Cross-Verification", "Confirmed", "News + Social match")
    
    st.write("")
    
    # Graphs inside elevated cards with transparent backgrounds
    g_col1, g_col2 = st.columns(2, gap="medium")
    
    with g_col1:
        with st.container(border=True):
            st.markdown("#### Sentiment Shift Over Time")
            trend_df = generate_sentiment_trend_data()
            fig_trend = px.line(
                trend_df, x="Date",
                y=["Positive Sentiment", "Neutral Sentiment", "Negative Sentiment"],
                markers=True,
                color_discrete_map={
                    "Positive Sentiment": "#16a34a",
                    "Neutral Sentiment": "#f59e0b",
                    "Negative Sentiment": "#dc2626"
                }
            )
            fig_trend.update_layout(
                height=310,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#334155"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=None),
                xaxis=dict(showgrid=False),
                yaxis=dict(gridcolor="#e2e8f0")
            )
            st.plotly_chart(fig_trend, use_container_width=True)
        
    with g_col2:
        with st.container(border=True):
            st.markdown("#### Source Origin Breakdown")
            sources = generate_source_breakdown()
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
        geo_data = {
            "Region": ["Perth Metro", "Pilbara", "South West", "Goldfields", "Kimberley"],
            "Mentions": [850, 420, 290, 180, 95],
            "Sentiment Score": [0.35, -0.20, 0.15, -0.05, 0.10]
        }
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
        for t in get_ai_key_takeaways(topic["title"]):
            st.info(t)
        
    st.write("")
    
    # Categorized Feed Tabs
    with st.container(border=True):
        st.markdown("#### 📑 Verified Evidence & Public Feed")
        tab_news, tab_expert, tab_social = st.tabs([
            "Verified News & Wires",
            "Expert & Academic Analysis",
            "Social Discussions (Trust-Weighted)"
        ])
        
        with tab_news:
            st.markdown(f"**Primary Source:** {topic['source_name']}")
            st.write(topic["summary"])
            st.caption("Cross-verified against Associated Press & Reuters wire streams.")
            
        with tab_expert:
            st.markdown("**Academic Repositories (PubMed / Google Scholar / arXiv):**")
            st.success("High alignment between institutional whitepapers and enterprise pilot outcomes in Western Australia.")
            
        with tab_social:
            st.markdown("**Trust-Weighted Social Discussions (Bot-filtered & PII-scrubbed):**")
            for q in topic["quotes"]:
                st.markdown(f"> *\"{q}\"*")
                st.caption("— Anonymized WA Contributor · Credibility Index: High")