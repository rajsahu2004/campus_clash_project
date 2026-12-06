import json
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import streamlit as st

from utils.privacy import scrub_pii


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
NEWS_FIELDS = {
    "Title": "title", "Article": "article", "Timestamp": "timestamp", "url": "url",
    "location": "state", "Topic": "topic", "Category": "industry", "source": "source",
}
POST_KEY = ["platform", "post_id", "topic_id", "text"]
POST_FIELDS = POST_KEY + ["state", "region", "timestamp", "source"]
# Newer collectors may provide these fields. Old CSV exports remain compatible.
POST_OPTIONAL_FIELDS = [
    "account_created_at", "account_age_days_at_post", "num_comments", "comments_within_5m",
    "first_comment_delay_seconds", "author_karma", "author_follower_count",
    "author_following_count", "author_tweet_count", "post_score", "reply_count",
    "retweet_count", "like_count", "quote_count", "metadata_origin",
]
SENTIMENT_VALUES = {"positive": 1, "neutral": 0, "negative": -1}
PUBLISHERS = {"abc.net.au": "ABC News", "smh.com.au": "The Sydney Morning Herald"}
CARD_IMAGES = {
    "Healthcare": "1576091160399-112ba8d25d1d",
    "Mining & Automation": "1578328819058-b69f3a3b0f6b",
    "Education": "1523240795612-9a054b0db644",
}


def publisher(url):
    try:
        host = (urlsplit(url).hostname or "").removeprefix("www.")
    except ValueError:
        host = ""
    if host.endswith(".invalid"):
        host = ""
    return PUBLISHERS.get(host, host or "Publisher unavailable")


@st.cache_data(show_spinner=False, max_entries=16)
def read_export(path, revision, columns):
    # The file revision is part of the cache key even though pandas only needs the path.
    return pd.read_csv(path, usecols=columns, dtype=str, keep_default_na=False)


def load_export(path, columns, *, optional=False):
    try:
        stat = path.stat()
    except FileNotFoundError:
        if optional:
            return pd.DataFrame(columns=columns, dtype=str)
        raise
    try:
        return read_export(path, (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size), tuple(columns))
    except (ValueError, OSError) as exc:
        raise ValueError(f"Could not read {path.name} in {path.parent.name}: {exc}") from exc


def parse_topic(raw):
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return "", ""
    if not isinstance(value, dict) or value.get("id") in (None, "", -1, "-1"):
        return "", ""
    return str(value["id"]), str(value.get("label") or "")


def load_dashboard_data(*, demo=False):
    directory = DATA_DIR / ("demo" if demo else "processed")
    news = load_export(directory / "news.csv", NEWS_FIELDS).rename(columns=NEWS_FIELDS)
    social_path = directory / "social_posts.csv"
    if social_path.exists():
        # Select optional metadata only when it exists, so older exports still load.
        available = set(pd.read_csv(social_path, nrows=0).columns)
        social_columns = POST_FIELDS + [field for field in POST_OPTIONAL_FIELDS if field in available]
        posts = load_export(social_path, social_columns, optional=True)
    else:
        posts = pd.DataFrame(columns=POST_FIELDS + POST_OPTIONAL_FIELDS, dtype=str)
    scores = load_export(directory / "social_posts_scored.csv", POST_KEY + ["sentiment"], optional=True)

    assignments = [parse_topic(value) for value in news.pop("topic")]
    news[["topic_id", "topic_label"]] = pd.DataFrame(assignments, index=news.index, columns=["id", "label"])
    news["id"] = news["url"].where(news["url"].ne(""), news["title"] + " | " + news["timestamp"])
    news["timestamp"] = pd.to_datetime(news["timestamp"], utc=True, errors="coerce", format="mixed")
    news["date"] = news["timestamp"].dt.tz_convert("Australia/Perth").dt.strftime("%Y-%m-%d").fillna("")
    news["industry"] = news["industry"].replace("", "Uncategorised")
    news["source_name"] = news["url"].map(publisher)
    news["source_type"] = "News article"
    news["trust_badge"] = "News Coverage"
    image_ids = news["industry"].map(CARD_IMAGES).fillna("1555066931-4365d14bab8c")
    news["image_url"] = "https://images.unsplash.com/photo-" + image_ids + "?w=800&auto=format&fit=crop&q=60"
    news["title"] = news["title"].map(scrub_pii)
    news["summary"] = news.pop("article").map(scrub_pii).str.split().str.join(" ").str.slice(0, 240)

    posts = posts.loc[posts["topic_id"].ne("") & posts["topic_id"].ne("-1")]
    posts = posts.merge(scores.drop_duplicates(POST_KEY), on=POST_KEY, how="left", validate="many_to_one")
    posts["timestamp"] = pd.to_datetime(posts["timestamp"], utc=True, errors="coerce", format="mixed")
    posts["sentiment_score"] = posts["sentiment"].map(SENTIMENT_VALUES).astype(float)
    posts["text"] = posts["text"].map(scrub_pii)

    by_topic = posts.groupby("topic_id")["sentiment_score"]
    news["popularity"] = news["topic_id"].map(by_topic.size()).fillna(0).astype(int)
    news["scored_posts"] = news["topic_id"].map(by_topic.count()).fillna(0).astype(int)
    news["sentiment_score"] = news["topic_id"].map(by_topic.mean())
    news["sentiment"] = "Unscored"
    news.loc[news["sentiment_score"].eq(0), "sentiment"] = "Neutral"
    news.loc[news["sentiment_score"].gt(0), "sentiment"] = "Positive"
    news.loc[news["sentiment_score"].lt(0), "sentiment"] = "Negative"
    return news, posts
