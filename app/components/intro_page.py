import streamlit as st

def render_intro_page(df, filters):
    st.markdown("### 📊 Trending Policy Topics & Sentiment Feed")
    
    # Apply filters
    filtered_df = df.copy()
    
    if filters["search"]:
        query = filters["search"].lower()
        filtered_df = filtered_df[
            filtered_df["title"].str.lower().str.contains(query) | 
            filtered_df["summary"].str.lower().str.contains(query)
        ]
        
    if filters["state"] != "All Regions":
        filtered_df = filtered_df[filtered_df["state"] == filters["state"]]
        
    if filters["industry"] != "All Industries":
        filtered_df = filtered_df[filtered_df["industry"] == filters["industry"]]
        
    if filters["sentiment"]:
        filtered_df = filtered_df[filtered_df["sentiment"].isin(filters["sentiment"])]
        
    # Sorting logic
    if filters["sort"] == "Most Recent":
        filtered_df = filtered_df.sort_values(by="date", ascending=False)
    elif filters["sort"] == "Highest Popularity (Datapoints)":
        filtered_df = filtered_df.sort_values(by="popularity", ascending=False)
    elif filters["sort"] == "Sentiment (Positive First)":
        filtered_df = filtered_df.sort_values(by="sentiment_score", ascending=False)
    elif filters["sort"] == "Sentiment (Negative First)":
        filtered_df = filtered_df.sort_values(by="sentiment_score", ascending=True)
        
    if filtered_df.empty:
        st.warning("No topics match your current filter criteria. Try broadening your search.")
        return None
        
    selected_topic_id = None
    
    for _, row in filtered_df.iterrows():
        with st.container():
            col1, col2 = st.columns([1, 3])
            with col1:
                st.image(row["image_url"], use_container_width=True)
            with col2:
                # Trust Badge Color Coding
                badge_color = "#2b9348" if "Verified" in row["trust_badge"] or "Peer" in row["trust_badge"] else "#0077b6"
                st.markdown(f"""
                    <span style='background-color: {badge_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: bold;'>
                        {row['trust_badge']}
                    </span> &nbsp; 
                    <span style='color: gray; font-size: 12px;'>Industry: <b>{row['industry']}</b> | Datapoints: {row['popularity']}</span>
                """, unsafe_allow_html=True)
                
                st.markdown(f"### {row['title']}")
                st.write(row["summary"])
                
                if st.button("🔍 View Full Analytics & Feed", key=f"btn_{row['id']}"):
                    return row["id"]
            st.markdown("---")
            
    return None
