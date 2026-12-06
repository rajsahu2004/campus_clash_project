"""Step 3 of the SignalWA pipeline: collect social posts for each news topic.

Input  : data/processed/topics.csv from topic discovery by default.
         --topics  overrides it with another topic_id, Topic, keywords CSV, or
         --news    news CSV whose Topic column holds a JSON object
                   {"id": ..., "label": ..., "keywords": [...]}  (as in AGENTS.md)
Search : --source local  searches social_pool.csv (synthetic, default for the demo)
         --source reddit searches Reddit with PRAW (needs free Reddit API keys)
         --source x      searches X with the X API v2 recent search (needs a paid X API bearer token)
         --source live   searches both Reddit and X
Output : data/processed/social_posts.csv, one row per (post, matched topic)
Demo   : --demo reads data/demo/topics.csv and data/demo/inputs/social_posts.csv,
         then writes data/demo/social_posts.csv.

Run from the repository root:
    python social_collection/collect_social.py --source live
    python social_collection/collect_social.py --topics social_collection/example_topics.csv
"""
import argparse, hashlib, json, os, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROCESSED_DIR = ROOT / "data" / "processed"
DEMO_DIR = ROOT / "data" / "demo"

# Same PII rules as the dashboard, if available
sys.path.insert(0, str(ROOT / "app"))
try:
    from utils.privacy import scrub_pii
except Exception:
    def scrub_pii(text):
        text = re.sub(r"\S+@\S+", "[REDACTED_EMAIL]", str(text))
        text = re.sub(r"(\+?61|0)[2-9](\d{8}|\d{4}\s\d{4})", "[REDACTED_PHONE]", text)
        return re.sub(r"[@u]/[A-Za-z0-9_]+", "[USER]", text)

OUTPUT_COLUMNS = ["url", "platform", "name", "text", "region", "Topic",          # shared post fields
                  "state", "topic_id", "matched_keywords", "timestamp", "post_id", "source",
                  # Optional public metadata used by the credibility audit
                  "account_created_at", "account_age_days_at_post", "num_comments",
                  "comments_within_5m", "first_comment_delay_seconds", "author_karma",
                  "author_follower_count", "author_following_count", "author_tweet_count",
                  "post_score", "reply_count", "retweet_count", "like_count", "quote_count",
                  "metadata_origin"]

# Words too broad to identify a topic on their own
GENERIC = {"ai", "artificial", "intelligence", "artificial intelligence", "australia", "australian",
           "australians", "wa", "new", "says", "said", "people", "year", "years", "use", "using",
           "technology", "tech", "government", "the", "and", "of", "in", "to", "for"}

STATE_OF = {  # region -> state, for live data
    "perth": "Western Australia", "fremantle": "Western Australia", "pilbara": "Western Australia",
    "kimberley": "Western Australia", "bunbury": "Western Australia", "karratha": "Western Australia",
    "sydney": "New South Wales", "melbourne": "Victoria", "brisbane": "Queensland",
    "adelaide": "South Australia", "hobart": "Tasmania", "darwin": "Northern Territory",
    "canberra": "Australian Capital Territory",
}


# ---------------------------------------------------------------- inputs
def load_topics(topics_csv=None, news_csv=None):
    """Return a DataFrame with topic_id, Topic, keywords (list)."""
    columns = ["topic_id", "Topic", "keywords"]
    if topics_csv:
        t = pd.read_csv(topics_csv, dtype={"topic_id": str, "keywords": str})
        missing = set(columns) - set(t.columns)
        if missing:
            raise ValueError(f"{topics_csv} is missing topic columns: {', '.join(sorted(missing))}.")
        t = t.loc[t["topic_id"].notna(), columns].copy()
        t["topic_id"] = t["topic_id"].str.strip()
        t = t.loc[~t["topic_id"].isin(["", "-1"])].copy()
        t["keywords"] = t["keywords"].fillna("").str.split(",")
    else:
        news = pd.read_csv(news_csv)
        if "Topic" not in news.columns:
            raise ValueError(f"{news_csv} has no Topic column yet. Run topic discovery first, "
                             "or pass a topics table with --topics.")
        recs = {}
        for raw in news["Topic"].dropna():
            try:
                obj = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            tid = obj.get("id", obj.get("topic_id"))
            if tid is None or str(tid) == "-1":      # BERTopic outliers have id -1
                continue
            label = obj.get("label", obj.get("name", str(tid)))
            kws = obj.get("keywords") or re.findall(r"[A-Za-z][A-Za-z-]+", label)
            recs[tid] = dict(topic_id=tid, Topic=label, keywords=list(kws))
        t = pd.DataFrame(recs.values(), columns=columns)
    t["keywords"] = t["keywords"].map(
        lambda terms: [word for term in terms if (word := term.strip()) and word.lower() not in GENERIC]
    )
    return t.loc[t["keywords"].map(bool)]


# ---------------------------------------------------------------- matching
def keyword_pattern(kw):
    """Whole-word match that also accepts simple plurals (truck/trucks)."""
    stem = re.escape(kw.lower().rstrip("s")) if len(kw) > 4 else re.escape(kw.lower())
    return re.compile(rf"\b{stem}(?:s|es)?\b", re.I)


def match_posts(posts, topics, min_matches=1):
    rows = []
    for _, t in topics.iterrows():
        pats = [(k, keyword_pattern(k)) for k in t["keywords"]]
        for _, p in posts.iterrows():
            hits = [k for k, pat in pats if pat.search(p["text"])]
            if len(hits) >= min_matches:
                rows.append({**p.to_dict(), "Topic": t["Topic"], "topic_id": t["topic_id"],
                             "matched_keywords": ", ".join(hits)})
    out = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    if out.empty:
        return out
    out["text"] = out["text"].map(scrub_pii)
    return out.drop_duplicates(["platform", "post_id", "topic_id"])[OUTPUT_COLUMNS]


# ---------------------------------------------------------------- sources
def search_local(pool_csv):
    return pd.read_csv(pool_csv)


def _reddit_comment_timing(submission):
    """Return early-comment timing from the public comments currently available.

    This is best-effort: deleted/removed comments and API limits can make the
    observed count lower than the true count. An unavailable result stays blank.
    """
    try:
        submission.comments.replace_more(limit=0)
        created = sorted(float(comment.created_utc) for comment in submission.comments.list()
                         if getattr(comment, "created_utc", None) is not None)
        if not created:
            return "", ""
        delay = max(0.0, created[0] - float(submission.created_utc))
        early = sum(1 for value in created if 0 <= value - float(submission.created_utc) <= 300)
        return early, round(delay, 1)
    except Exception:
        # Do not fail the whole collection because a comment listing is unavailable.
        return "", ""


def search_reddit(topics, subreddits=("perth", "westernaustralia", "australia"), per_query=25):
    """Live version for the pilot. Needs REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT."""
    import praw
    reddit = praw.Reddit(client_id=os.environ["REDDIT_CLIENT_ID"],
                         client_secret=os.environ["REDDIT_CLIENT_SECRET"],
                         user_agent=os.environ["REDDIT_USER_AGENT"])
    rows = {}
    for _, t in topics.iterrows():
        query = " OR ".join(f'"{k}"' for k in t["keywords"][:5])
        for sub in subreddits:
            for s in reddit.subreddit(sub).search(query, sort="new", time_filter="month", limit=per_query):
                text = f"{s.title}. {s.selftext}".strip()
                region = next((r.title() for r in STATE_OF if r in text.lower()), "")
                post_created = pd.to_datetime(s.created_utc, unit="s", utc=True)
                author = s.author
                account_created = ""
                author_karma = ""
                if author is not None:
                    try:
                        account_created = pd.to_datetime(author.created_utc, unit="s", utc=True).strftime("%Y-%m-%dT%H:%M:%SZ")
                        author_karma = int(author.link_karma) + int(author.comment_karma)
                    except Exception:
                        pass
                early_comments, first_delay = _reddit_comment_timing(s)
                age_days = ""
                if account_created:
                    age_days = round((post_created - pd.to_datetime(account_created, utc=True)).total_seconds() / 86400, 2)
                rows[s.id] = dict(
                    post_id=f"rd_{s.id}", url="https://www.reddit.com" + s.permalink, platform="Reddit",
                    name="user_" + hashlib.sha256(str(s.author).encode()).hexdigest()[:8],
                    text=text[:1000], region=region, state=STATE_OF.get(region.lower(), ""),
                    timestamp=post_created.strftime("%Y-%m-%dT%H:%M:%SZ"), source="reddit_api",
                    account_created_at=account_created, account_age_days_at_post=age_days,
                    num_comments=int(s.num_comments), comments_within_5m=early_comments,
                    first_comment_delay_seconds=first_delay, author_karma=author_karma,
                    post_score=int(s.score), metadata_origin="reddit_public_api")
    return pd.DataFrame(rows.values())


def search_x(topics, per_query=50):
    """Live X search for the pilot. Needs X_BEARER_TOKEN (X API v2, paid tier).
    Recent search only returns posts from the last 7 days."""
    import requests
    headers = {"Authorization": f"Bearer {os.environ['X_BEARER_TOKEN']}"}
    rows = {}
    for _, t in topics.iterrows():
        terms = " OR ".join(f'"{k}"' if " " in k else k for k in t["keywords"][:5])
        query = f"({terms}) (AI OR \"artificial intelligence\") lang:en -is:retweet"
        r = requests.get("https://api.x.com/2/tweets/search/recent", headers=headers, timeout=30,
                         params={"query": query, "max_results": min(max(per_query, 10), 100),
                                 "tweet.fields": "created_at,author_id,public_metrics",
                                 "expansions": "author_id",
                                 "user.fields": "created_at,public_metrics,verified"})
        r.raise_for_status()
        payload = r.json()
        users = {user["id"]: user for user in payload.get("includes", {}).get("users", [])}
        for tw in payload.get("data", []):
            text = tw["text"]
            region = next((x.title() for x in STATE_OF if x in text.lower()), "")
            user = users.get(tw.get("author_id"), {})
            user_metrics = user.get("public_metrics", {})
            post_metrics = tw.get("public_metrics", {})
            account_created = user.get("created_at", "")
            post_created = pd.to_datetime(tw["created_at"], utc=True)
            age_days = ""
            if account_created:
                age_days = round((post_created - pd.to_datetime(account_created, utc=True)).total_seconds() / 86400, 2)
            rows[tw["id"]] = dict(
                post_id=f"x_{tw['id']}", url=f"https://x.com/i/web/status/{tw['id']}", platform="X",
                name="user_" + hashlib.sha256(str(tw.get("author_id")).encode()).hexdigest()[:8],
                text=text, region=region, state=STATE_OF.get(region.lower(), ""),
                timestamp=post_created.strftime("%Y-%m-%dT%H:%M:%SZ"), source="x_api",
                account_created_at=account_created, account_age_days_at_post=age_days,
                author_follower_count=user_metrics.get("followers_count", ""),
                author_following_count=user_metrics.get("following_count", ""),
                author_tweet_count=user_metrics.get("tweet_count", ""),
                reply_count=post_metrics.get("reply_count", ""),
                retweet_count=post_metrics.get("retweet_count", ""),
                like_count=post_metrics.get("like_count", ""), quote_count=post_metrics.get("quote_count", ""),
                metadata_origin="x_public_api")
    return pd.DataFrame(rows.values())


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Search social posts for discovered news topics.")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--demo", action="store_true", help="Match the synthetic posts in data/demo against demo topics.")
    src.add_argument("--topics", type=Path, help="Use a custom topic CSV (default: data/processed/topics.csv).")
    src.add_argument("--news", type=Path, help="Use a news CSV with Topic JSON objects.")
    src.add_argument("--processed-dir", type=Path, help="Read topics.csv and write social_posts.csv in this directory.")
    ap.add_argument("--source", choices=["local", "reddit", "x", "live"], default="local")
    ap.add_argument("--pool", type=Path, help="Override the CSV used for local posts.")
    ap.add_argument("--out", type=Path, help="Override the social_posts.csv output path.")
    ap.add_argument("--min-matches", type=int, default=1)
    a = ap.parse_args()

    if a.demo and a.source != "local":
        ap.error("--demo uses only the local source.")
    processed_dir = a.processed_dir or (DEMO_DIR if a.demo else PROCESSED_DIR)
    topics_csv = a.topics or (processed_dir / "topics.csv" if a.news is None else None)
    input_path = a.news or topics_csv
    pool_path = a.pool or (DEMO_DIR / "inputs" / "social_posts.csv" if a.demo else HERE / "social_pool.csv")
    output_path = a.out or processed_dir / "social_posts.csv"
    if output_path.resolve() == input_path.resolve():
        ap.error("The social output must be separate from the topic or news input.")
    if a.source == "local" and output_path.resolve() == pool_path.resolve():
        ap.error("The social output must be separate from the local posts input.")
    try:
        topics = load_topics(topics_csv, a.news)
    except FileNotFoundError:
        demo_flag = " --demo" if a.demo else ""
        ap.error(f"Topic input not found: {input_path}. Run "
                 f"python -m topic_modeling.discover{demo_flag} first.")
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    print(f"{len(topics)} topics loaded")
    if topics.empty:
        print("No topics with usable keywords. Writing an empty export.")
        posts = pd.DataFrame()
    elif a.source == "local":
        try:
            posts = search_local(pool_path)
        except (OSError, ValueError) as exc:
            ap.error(str(exc))
    elif a.source == "reddit":
        posts = search_reddit(topics)
    elif a.source == "x":
        posts = search_x(topics)
    else:  # live: both platforms
        posts = pd.concat([search_reddit(topics), search_x(topics)], ignore_index=True)
    result = match_posts(posts, topics, a.min_matches)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_path, index=False)
    counts = result.groupby("topic_id").size()
    for _, t in topics.iterrows():
        print(f"  {t['topic_id']:>4}  {counts.get(t['topic_id'], 0):>4} posts  {t['Topic']}")
    print(f"Saved {len(result)} rows to {output_path}")


if __name__ == "__main__":
    main()
