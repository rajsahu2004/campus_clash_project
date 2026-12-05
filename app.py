import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="SignalWA | AITAI Public Voice Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- MOCK DATA ENGINE ---
@st.cache_data
def load_mock_data():
    df_posts = pd.DataFrame([
        {
            "id": "p1", "source": "Reddit (r/perth)", "region": "Pilbara", "pillar": "Jobs & Economy",
            "theme": "Autonomous haul trucks expansion", "sentiment": "Conditional Support",
            "emotion": "Pragmatic", "sarcasm": "No", "bot_flag": False, "cluster_id": "c1",
            "text": "Nobody minds the automation if the companies actually train local apprentices to maintain the sensors instead of flying everyone in from Perth.",
            "date": "2026-12-04", "verified": True
        },
        {
            "id": "p2", "source": "News Comment (The West)", "region": "Perth Metro", "pillar": "Healthcare",
            "theme": "AI diagnostic tools in regional hospitals", "sentiment": "Supportive",
            "emotion": "Optimistic", "sarcasm": "No", "bot_flag": False, "cluster_id": "c2",
            "text": "Great step forward for country clinics as long as human doctors still review every single scan.",
            "date": "2026-12-03", "verified": True
        },
        {
            "id": "p3", "source": "Reddit (r/australia)", "region": "Perth Metro", "pillar": "Education",
            "theme": "AI grading in universities", "sentiment": "Negative",
            "emotion": "Concerned", "sarcasm": "Yes", "bot_flag": False, "cluster_id": "c3",
            "text": "Oh brilliant, because paying thousands in tuition just to be graded by an unverified LLM hallucinating feedback is exactly what we needed.",
            "date": "2026-12-02", "verified": True
        },
        {
            "id": "p4", "source": "Reddit (r/perth)", "region": "Pilbara", "pillar": "Jobs & Economy",
            "theme": "Autonomous haul trucks expansion", "sentiment": "Negative",
            "emotion": "Anxious", "sarcasm": "No", "bot_flag": True, "cluster_id": "spam_group",
            "text": "AI will destroy everything immediately click suspicious-link.com to find out how to save your job!!",
            "date": "2026-12-04", "verified": False
        },
    ])
    
    df_news = pd.DataFrame([
        {"date": "2026-11-28", "source_type": "Primary (Government Release)", "headline": "State Government announces $12M regional digital skills initiative."},
        {"date": "2026-12-01", "source_type": "Secondary (News Media)", "headline": "The West Australian: FIFO miners express job security concerns over autonomous fleet rollouts."},
    ])
    
    return df_posts, df_news

df_posts, df_news = load_mock_data()

# --- SIDEBAR CONTROLS & COMPLIANCE ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/radar.png", width=64)
    st.title("SignalWA Radar")
    st.caption("AITAI Policy Intelligence Platform")
    
    st.divider()
    st.subheader("🛡️ Trust & Integrity Controls")
    trust_filter = st.toggle("Verified Human Signal", value=True, help="F7: Filters coordinated bot swarms and duplicate posting clusters.")
    
    region_filter = st.selectbox("Geographic Filter", ["All Western Australia", "Perth Metro", "Pilbara & Kimberley", "South West"])
    pillar_filter = st.selectbox("Policy Pillar", ["All Pillars", "Jobs & Economy", "Healthcare", "Education", "Infrastructure"])
    
    st.divider()
    st.subheader("🔒 Privacy & Compliance")
    st.success("F8 PII Scrubber: Active\n- Usernames & metadata stripped\n- Quotes anonymized per APPs")
    
    st.divider()
    st.subheader("📊 Model Validation (F9)")
    st.metric("Human-LLM Agreement", "91.4%", "+2.4% this week")
    st.metric("Sarcasm Detection Accuracy", "86.2%", "Contextual prompt tested")

# Filter dataset based on sidebar
filtered_df = df_posts.copy()
if trust_filter:
    filtered_df = filtered_df[filtered_df["verified"] == True]
if region_filter != "All Western Australia":
    filtered_df = filtered_df[filtered_df["region"] == region_filter]
if pillar_filter != "All Pillars":
    filtered_df = filtered_df[filtered_df["pillar"] == pillar_filter]

# --- MAIN APP HEADER ---
st.title("📡 SignalWA: The Public Voice on AI")
st.markdown("Bridging public sentiment, media narratives, and policy action for **AITAI**.")

# --- 4-TAB STRUCTURAL LAYOUT ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Tab 1: Policy Radar & Media Gap",
    "🗂️ Tab 2: Categories → Stories",
    "🌏 Tab 3: Inclusive Voices & Vision",
    "🔍 Tab 4: Trust Audit & Briefs"
])

# ==========================================
# TAB 1: POLICY RADAR & MEDIA GAP
# ==========================================
with tab1:
    st.subheader("Executive Macro View (AITAI Policy Dashboard)")
    
    # KPI Metrics Cards
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Analyzed Voices", len(filtered_df), "Verified human signal" if trust_filter else "Raw feed")
    col2.metric("Media Negativity Baseline", "84%", "ABC / The West (Q4)")
    col3.metric("Public Pragmatism Score", "61%", "+14% vs Media hysteria")
    col4.metric("Active Policy Shifts Flagged", "2 Pillars", "n ≥ 30 threshold met")
    
    st.divider()
    
    c_left, c_right = st.columns([2, 1])
    with c_left:
        st.markdown("### 📈 Media Narrative vs. Public Sentiment Trend")
        chart_data = pd.DataFrame({
            "Week": ["Week 1", "Week 2", "Week 3", "Week 4"],
            "Media Negativity (%)": [82, 85, 87, 84],
            "Verified Public Concern (%)": [58, 62, 59, 52] if trust_filter else [80, 84, 88, 83]
        })
        fig = px.line(chart_data, x="Week", y=["Media Negativity (%)", "Verified Public Concern (%)"], markers=True,
                      color_discrete_map={"Media Negativity (%)": "#ff4b4b", "Verified Public Concern (%)": "#00CC96"})
        fig.update_layout(margin=dict(l=20, r=20, t=20, b=20), height=320)
        st.plotly_chart(fig, use_container_width=True)
        
    with c_right:
        st.markdown("### 📰 News Event Overlay (F6)")
        for idx, row in df_news.iterrows():
            st.info(f"**{row['date']}** [{row['source_type']}]\n\n{row['headline']}")

    st.markdown("### 🗺️ AI-Discovered Policy Categories Matrix")
    st.caption("Bubble size indicates volume; color indicates anxiety vs. opportunity balance.")
    cat_matrix = pd.DataFrame({
        "Category": ["Mining Automation", "AI in University Assessment", "Regional Telehealth", "Data Center Infrastructure"],
        "Volume": [420, 310, 190, 150],
        "Sentiment Score (-1 to 1)": [-0.2, -0.6, 0.4, 0.1],
        "Policy Urgency": ["High", "Medium", "High", "Low"]
    })
    fig_bubble = px.scatter(cat_matrix, x="Category", y="Sentiment Score (-1 to 1)", size="Volume", color="Policy Urgency",
                            color_discrete_map={"High": "red", "Medium": "orange", "Low": "green"}, size_max=60)
    st.plotly_chart(fig_bubble, use_container_width=True)

# ==========================================
# TAB 2: CATEGORIES → STORIES
# ==========================================
with tab2:
    st.subheader("Drilling Down: Categories to Verified Stories (F10)")
    
    selected_pillar = st.selectbox("1. Select Pillar Focus", filtered_df["pillar"].unique())
    pillar_data = filtered_df[filtered_df["pillar"] == selected_pillar]
    
    if not pillar_data.empty:
        selected_theme = st.selectbox("2. Select Specific Story Cluster", pillar_data["theme"].unique())
        theme_data = pillar_data[pillar_data["theme"] == selected_theme]
        
        col_story_left, col_story_right = st.columns(2)
        with col_story_left:
            st.markdown("### 📰 News Context & Baseline")
            st.warning("**The West Australian Summary:** Media framing emphasizes potential job losses and lack of worker consultation in regional rollouts.")
            st.markdown("### 🔍 AI Aspect Breakdown (F4)")
            st.markdown("- **Emotion Mix:** 54% Pragmatic, 32% Anxious, 14% Optimistic")
            st.markdown("- **Sarcasm Level:** Low (8% detected)")
        
        with col_story_right:
            st.markdown("### 💬 Evidence Locker (Anonymized Verbatim Quotes)")
            for idx, row in theme_data.iterrows():
                with st.expander(f"Quote ID: {row['id']} | Region: {row['region']} | Stance: {row['sentiment']}"):
                    st.write(f'"{row["text"]}"')
                    st.caption(f"Source: {row['source']} | Sarcasm: {row['sarcasm']} | Verified Human: {row['verified']}")
                    
        st.divider()
        st.markdown("### ⚖️ Common Ground Summary (Habermas Machine Lite - F11)")
        st.success("**Synthesized Consensus:** While citizens strongly fear displacement, 74% across both regional and metro groups agree that automation is acceptable *if paired with mandatory local retraining grants*.")
    else:
        st.info("No data available for the selected filters.")

# ==========================================
# TAB 3: INCLUSIVE VOICES & VISION
# ==========================================
with tab3:
    st.subheader("Closing Demographic Blind Spots & Gathering Policy Vision")
    st.warning("⚠️ **Coverage Notice:** Online forums skew young and metro. The micro-poll widget below captures regional, older, and offline perspectives.")
    
    col_blind_left, col_blind_right = st.columns(2)
    
    with col_blind_left:
        st.markdown("### 📊 Demographic Representation Gauge")
        st.progress(0.72, text="Perth Metro Representation (High)")
        st.progress(0.38, text="Regional WA (Pilbara/Kimberley) Representation (Medium)")
        st.progress(0.21, text="65+ Age Cohort Representation (Low — Addressed via QR Polls)")

    with col_blind_right:
        st.markdown("### 📋 Have Your Say: Micro-Poll Portal (F2)")
        with st.form("micro_poll_form"):
            st.markdown("**AITAI Citizen Consultation Widget**")
            p_region = st.selectbox("Your Region", ["Perth Metro", "Pilbara", "Kimberley", "Great Southern", "South West"])
            p_age = st.selectbox("Age Band", ["18-29", "30-44", "45-60", "60+"])
            p_outcome = st.text_area("What specific outcome do you want WA's AI policy to deliver for your job or community?")
            p_submit = st.form_submit_button("Submit Anonymously")
            if p_submit:
                st.success("✅ Submitted! PII scrubbed and added to AITAI's Desired Outcomes dataset.")

# ==========================================
# TAB 4: TRUST AUDIT & BRIEFS
# ==========================================
with tab4:
    st.subheader("Trust Audit Log & 1-Click AITAI Policy Brief Generator (F7, F8, F12, F14)")
    
    col_audit1, col_audit2 = st.columns(2)
    with col_audit1:
        st.markdown("### 🛑 Coordination & Bot Quarantining Log (F7)")
        audit_table = pd.DataFrame({
            "Cluster ID": ["c_spam_99", "c_coord_12"],
            "Reason Quarantined": ["Duplicate burst (50 posts in 4s)", "Suspicious low-karma coordination"],
            "Status": ["Quarantined", "Quarantined"]
        })
        st.dataframe(audit_table, use_container_width=True)
        
    with col_audit2:
        st.markdown("### 📝 Human Review & Flagging Queue (F14)")
        st.info("Users can flag misclassified quotes or missed sarcasm. Human reviewers inspect flags weekly without altering raw public opinion.")

    st.divider()
    
    st.markdown("### 📄 1-Click Executive Policy Brief Export (F12)")
    st.markdown("Generate an official policy brief ready for AITAI to present to government stakeholders.")
    
    if st.button("🚀 Generate AITAI Policy Brief (Markdown)"):
        brief_content = f"""# AITAI Policy Intelligence Brief
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  
**Target Audience:** Western Australian Policymakers & Researchers  

## Executive Summary
SignalWA has analyzed {len(filtered_df)} verified human voices across Western Australia, cross-referenced with primary and secondary news baselines. 

## Key Findings
1. **The Media-Public Divergence:** While media coverage remains 84% negative regarding AI in workplaces, verified WA public sentiment shows 61% conditional pragmatism.
2. **Core Consensus:** Citizens across regional and metro sectors support technological integration provided retraining guarantees are legally mandated.

## Methodology & Limitations
- **Bot Mitigation:** F7 coordination filters removed suspected automated spikes.
- **Privacy Compliance:** F8 PII scrubber applied under Australian Privacy Principles.
- **Demographic Caveat:** Online data weighted with QR micro-poll inputs to mitigate regional skew.
"""
        st.download_button("📥 Download Brief (.md)", data=brief_content, file_name="AITAI_AI_Policy_Brief_WA.md", mime="text/markdown")