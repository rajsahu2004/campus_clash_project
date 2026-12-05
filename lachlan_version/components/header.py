import streamlit as st

def render_header():
    st.markdown("""
        <div style='background: linear-gradient(90deg, #1f77b4 0%, #00b4d8 100%); padding: 20px; border-radius: 10px; color: white; margin-bottom: 25px;'>
            <h1 style='margin:0; font-size: 28px;'>📡 SignalWA: AITAI Policy Intelligence & Sentiment Radar</h1>
            <p style='margin:5px 0 0 0; font-size: 14px; opacity: 0.9;'>
                Aggregating verified news, academic repositories, and trust-weighted social signals for Western Australian policymakers.
            </p>
        </div>
    """, unsafe_allow_html=True)
