import json
from pathlib import Path

import pandas as pd
import streamlit as st

from utils.privacy import scrub_pii


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
NEWS_FIELDS = {
    "Title": "title", "Article": "article", "Timestamp": "timestamp", "url": "url",
    "location": "state", "Topic": "topic", "Category": "industry", "source": "source",
}
POST_KEY = ["platform", "post_id", "topic_id", "text"]
POST_FIELDS = POST_KEY + ["state", "timestamp", "source"]
SENTIMENT_VALUES = {"positive": 1, "neutral": 0, "negative": -1}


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
    posts = load_export(directory / "social_posts.csv", POST_FIELDS, optional=True)
    scores = load_export(directory / "social_posts_scored.csv", POST_KEY + ["sentiment"], optional=True)

    assignments = [parse_topic(value) for value in news.pop("topic")]
    news[["topic_id", "topic_label"]] = pd.DataFrame(assignments, index=news.index, columns=["id", "label"])
    news["id"] = news["url"].where(news["url"].ne(""), news["title"] + " | " + news["timestamp"])
    news["timestamp"] = pd.to_datetime(news["timestamp"], utc=True, errors="coerce", format="mixed")
    news["date"] = news["timestamp"].dt.tz_convert("Australia/Perth").dt.strftime("%Y-%m-%d").fillna("")
    news["industry"] = news["industry"].replace("", "Uncategorised")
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
