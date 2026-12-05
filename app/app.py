import streamlit as st
from utils.data_engine import get_master_dataset
from components.header import render_header
from components.sidebar_filters import render_sidebar_filters
from components.intro_page import render_intro_page
from components.topic_analytics import render_topic_analytics

# Page Configuration
st.set_page_config(
    page_title="SignalWA | AITAI Intelligence Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

def main():
    # Initialize session state for navigation
    if "selected_topic_id" not in st.session_state:
        st.session_state.selected_topic_id = None

    render_header()
    df = get_master_dataset()

    def go_back():
        st.session_state.selected_topic_id = None

    # Routing between Intro/Feed view and Topic Analytics view
    if st.session_state.selected_topic_id is None:
        filters = render_sidebar_filters()
        clicked_id = render_intro_page(df, filters)
        if clicked_id:
            st.session_state.selected_topic_id = clicked_id
            st.rerun()
    else:
        topic_row = df[df["id"] == st.session_state.selected_topic_id]
        if not topic_row.empty:
            render_topic_analytics(topic_row.iloc[0].to_dict(), go_back)
        else:
            st.error("Topic not found.")
            if st.button("Return Home"):
                go_back()
                st.rerun()

if __name__ == "__main__":
    main()
