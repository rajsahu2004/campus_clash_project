import streamlit as st

def render_header():
    st.markdown("""
        <div style='background: linear-gradient(135deg, #1e293b 0%, #334155 100%); padding: 24px 28px; border-radius: 12px; color: #ffffff; margin-bottom: 24px; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);'>
            <div style='display:flex; justify-content:space-between; align-items:center;'>
                <div>
                    <h1 style='margin:0; font-size: 26px; color: #ffffff !important; font-weight: 700;'>📡 SignalWA · Public Voice Intelligence Radar</h1>
                    <p style='margin:6px 0 0 0; font-size: 14px; color: #e2e8f0;'>
                        News coverage and social discussion about Australian AI policy.
                    </p>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
