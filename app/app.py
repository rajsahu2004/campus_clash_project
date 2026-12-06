import argparse

import streamlit as st
from utils.data_engine import load_dashboard_data
from components.header import render_header
from components.sidebar_filters import render_sidebar_filters
from components.intro_page import render_intro_page
from components.topic_analytics import render_topic_analytics

st.set_page_config(
    page_title="SignalWA | AITAI Policy Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- EXECUTIVE LIGHT DESIGN SYSTEM ---
st.markdown("""
<style>
    /* Soft Daylight Canvas */
    .stApp {
        background-color: #f4f6f9;
        color: #1e293b;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Elevated White Cards for Topic Containers */
    div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        transition: all 0.2s ease;
    }
    div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #93c5fd;
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.08);
    }

    /* Crisp KPI Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #2563eb;
        padding: 18px 20px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetric"] label {
        color: #64748b !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #0f172a !important;
        font-size: 28px !important;
        font-weight: 700 !important;
    }

    /* Clean Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e2e8f0;
    }

    /* Primary Buttons */
    .stButton button {
        background-color: #0f172a;
        color: #ffffff;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.1rem;
        transition: all 0.2s ease;
    }
    .stButton button:hover {
        background-color: #2563eb;
        color: #ffffff;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
    }

    /* Pill Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: transparent;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 0;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #64748b;
        border: none;
        padding: 10px 18px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #2563eb !important;
        border-bottom: 3px solid #2563eb !important;
        border-radius: 8px 8px 0 0;
    }

    /* Headings */
    h1, h2, h3 {
        color: #0f172a !important;
        letter-spacing: -0.02em;
    }
</style>
""", unsafe_allow_html=True)

def main():
    parser = argparse.ArgumentParser(description="Run the SignalWA dashboard.")
    parser.add_argument("--demo", action="store_true", help="Read data/demo instead of data/processed.")
    args = parser.parse_args()

    if "selected_story_id" not in st.session_state:
        st.session_state.selected_story_id = None

    render_header()
    if args.demo:
        st.info("Demo mode · Synthetic news and social posts")
    try:
        news, posts = load_dashboard_data(demo=args.demo)
    except FileNotFoundError:
        folder = "data/demo" if args.demo else "data/processed"
        demo_flag = " --demo" if args.demo else ""
        st.warning(f"No news export found in `{folder}`. Run `python -m topic_modeling.discover{demo_flag}` first.")
        return
    except (OSError, ValueError) as exc:
        st.error(str(exc))
        return
    if news.empty:
        st.info("The news export contains no articles.")
        return
    if not args.demo and posts["source"].eq("synthetic").any():
        st.caption("The social export includes synthetic sample posts.")

    def go_back():
        st.session_state.selected_story_id = None

    if st.session_state.selected_story_id is None:
        filters = render_sidebar_filters(news)
        clicked_id = render_intro_page(news, posts, filters)
        if clicked_id is not None:
            st.session_state.selected_story_id = clicked_id
            st.rerun()
    else:
        story = news[news["id"] == st.session_state.selected_story_id]
        if not story.empty:
            render_topic_analytics(story.iloc[0], news, posts, go_back)
        else:
            st.error("Story not found in the current export.")
            if st.button("Return Home"):
                go_back()
                st.rerun()

if __name__ == "__main__":
    main()
