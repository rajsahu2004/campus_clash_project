"""Streamlit view for reviewing social-post automation-risk signals."""
import pandas as pd
import streamlit as st

from utils.credibility import audit_social_posts


def render_credibility_audit(posts: pd.DataFrame) -> None:
    st.markdown("#### Social-post credibility checks")
    st.caption(
        "Rule-based indicators for human review—not a bot detector. Posts and opinions "
        "are not automatically removed. Missing metadata is shown as unknown."
    )
    if posts.empty:
        st.info("No social posts are available for this topic.")
        return

    audited = audit_social_posts(posts)
    unique = audited.drop_duplicates([c for c in ("platform", "post_id") if c in audited.columns])
    reviewed = unique[unique["automation_risk_level"].isin(["Needs review", "Elevated review"])]
    insufficient = unique[unique["automation_risk_level"].eq("Insufficient metadata")]

    metric_cols = st.columns(4)
    metric_cols[0].metric("Unique posts", f"{len(unique):,}")
    metric_cols[1].metric("Flagged for review", f"{len(reviewed):,}")
    metric_cols[2].metric("Insufficient metadata", f"{len(insufficient):,}")
    metric_cols[3].metric(
        "Average metadata coverage",
        f"{unique['metadata_coverage_pct'].mean():.0f}%" if len(unique) else "—",
    )

    source_values = set(unique.get("source", pd.Series(dtype=str)).astype(str).str.lower())
    if "synthetic" in source_values:
        st.info(
            "Demo dataset: collection and account/comment metadata are synthetic or illustrative. "
            "These values demonstrate the audit logic and are not observations of real users."
        )

    display_columns = [
        "platform", "timestamp", "account_age_days", "num_comments", "comments_within_5m",
        "first_comment_delay_seconds", "duplicate_text_authors", "metadata_coverage_pct",
        "automation_risk_score", "automation_risk_level", "automation_risk_reasons",
    ]
    available = [column for column in display_columns if column in unique.columns]
    view = unique[available].copy()
    rename = {
        "platform": "Platform", "timestamp": "Post created (UTC)",
        "account_age_days": "Account age (days)", "num_comments": "Total comments",
        "comments_within_5m": "Comments in first 5 min",
        "first_comment_delay_seconds": "First comment delay (sec)",
        "duplicate_text_authors": "Accounts with same wording",
        "metadata_coverage_pct": "Metadata coverage (%)",
        "automation_risk_score": "Review score (0–100)",
        "automation_risk_level": "Review status", "automation_risk_reasons": "Why it was flagged",
    }
    view = view.rename(columns=rename)
    st.dataframe(view, use_container_width=True, hide_index=True)
    with st.expander("How the review score works"):
        st.markdown(
            "- Account age of 1 day or less: **+25**; 2–7 days: **+15**.\n"
            "- At least 3 comments in the first 5 minutes: **+25**; 6 or more: **+35**.\n"
            "- First comment within 30 seconds, alongside an early burst: **+10**.\n"
            "- Near-identical wording across at least 2 distinct accounts: **+35**.\n\n"
            "Scores are capped at 100. A high score means **review this activity**, not that the "
            "account is a bot. Legitimate news events can also cause rapid replies or repeated wording. "
            "The thresholds must be checked against human-labelled examples before policy use."
        )
