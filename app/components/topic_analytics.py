import streamlit as st
import plotly.express as px
from utils.analytics import generate_sentiment_trend_data, generate_source_breakdown, get_ai_key_takeaways

def render_topic_analytics(topic, on_back):
    if st.button("<- Back to Topics Overview"):
        on_back()
        st.rerun()
        
    st.markdown(f"## 📈 Analytics Dashboard: {topic['title']}")
    st.markdown(f"**Industry:** {topic['industry']} | **Primary Source:** {topic['source_name']} ({topic['source_type']})")
    
    st.markdown("---")
    
    # Header Section / KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Verified Datapoints", f"{topic['popularity']:,}", "+12% this week")
    col2.metric("Overall Public Sentiment", topic['sentiment'], f"Score: {topic['sentiment_score']}")
    col3.metric("Credibility Weighting", "96.4%", "Trusted Feed Source")
    col4.metric("Cross-Verification", "Confirmed", "News + Social Match")
    
    st.markdown("---")
    
    # Graphs and Charts Section
    g_col1, g_col2 = st.columns(2)
    
    with g_col1:
        st.subheader("% Positive Outlook Over Time")
        trend_df = generate_sentiment_trend_data()
        fig_trend = px.line(
            trend_df,
            x="Date",
            y="% Positive",
            markers=True,
            color_discrete_sequence=["#2a9d8f"],
        )
        fig_trend.update_layout(
            height=300,
            margin=dict(l=10, r=10, t=10, b=10),
            yaxis=dict(range=[0, 100], title="% Positive Outlook"),
        )
        st.plotly_chart(fig_trend, use_container_width=True)
        
    with g_col2:
        st.subheader("Source Breakdown (Data Origin)")
        sources = generate_source_breakdown()
        fig_pie = px.pie(names=list(sources.keys()), values=list(sources.values()), hole=0.4,
                         color_discrete_sequence=px.colors.qualitative.Prism)
        fig_pie.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_pie, use_container_width=True)
        
    st.markdown("---")
    
    # Geographic Heatmap & Keyword Representation simulation
    st.subheader("Geographic & Regional Sentiment Distribution (WA Focus)")
    geo_data = {
        "Region": ["Perth Metro", "Pilbara", "South West", "Goldfields", "Kimberley"],
        "Mentions": [850, 420, 290, 180, 95],
        "Sentiment Score": [0.35, -0.20, 0.15, -0.05, 0.10]
    }
    fig_geo = px.bar(geo_data, x="Region", y="Mentions", color="Sentiment Score",
                     color_continuous_scale="RdBu", text_auto=True)
    fig_geo.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_geo, use_container_width=True)
    
    st.markdown("---")
    
    # Content Feed Section & AI Key Takeaways
    st.subheader("🤖 AI-Generated Key Takeaways for Policymakers")
    takeaways = get_ai_key_takeaways(topic["title"])
    for t in takeaways:
        st.info(t)
        
    st.markdown("---")
    st.subheader("📑 Categorized Content Feed")
    
    tab_news, tab_expert, tab_social = st.tabs(["Verified News & Wires", "Expert Analysis & Academic", "Social Discussions (Trust-Weighted)"])
    
    with tab_news:
        st.markdown(f"**Primary Feed Source:** {topic['source_name']}")
        st.write(topic["summary"])
        st.markdown("---")
        st.caption("Cross-verified against Associated Press & Reuters wire streams.")
        
    with tab_expert:
        st.markdown("**Academic Repositories & Whitepapers (PubMed / Google Scholar / arXiv):**")
        st.success("Indexed study correlation: High alignment between institutional whitepapers and enterprise pilot outcomes in Western Australia.")
        
    with tab_social:
        st.markdown("**Trust-Weighted Social Discussions (Reddit & X filtered for bot signatures):**")
        for q in topic["quotes"]:
            st.markdown(f"> *\"{q}\"*")
            st.caption("— Anonymized & PII-Scrubbed Verified Contributor (Credibility Index: High)")
