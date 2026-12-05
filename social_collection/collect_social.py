"""Step 3 of the SignalWA pipeline: collect social posts for each news topic.

Input  : topics from the BERTopic step (Gonzalo), either
         --topics  CSV with columns topic_id, Topic, keywords   (keywords comma-separated), or
         --news    news CSV whose Topic column holds a JSON object
                   {"id": ..., "label": ..., "keywords": [...]}  (as in AGENTS.md)
Search : --source local  searches social_pool.csv (synthetic, default for the demo)
         --source reddit searches Reddit with PRAW (needs free Reddit API keys)
         --source x      searches X with the X API v2 recent search (needs a paid X API bearer token)
         --source live   searches both Reddit and X
Output : data/processed/social_posts.csv, one row per (post, matched topic)

Run from the repository root:
    python social_collection/collect_social.py --topics social_collection/example_topics.csv
    python social_collection/collect_social.py --news data/processed/news.csv
"""
import argparse, hashlib, json, os, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# Same PII rules as the dashboard, if available
sys.path.insert(0, str(ROOT / "app"))
try:
    from utils.privacy import scrub_pii
except Exception:
    def scrub_pii(text):
        text = re.sub(r"\S+@\S+", "[REDACTED_EMAIL]", str(text))
        text = re.sub(r"(\+?61|0)[2-9](\d{8}|\d{4}\s\d{4})", "[REDACTED_PHONE]", text)
        return re.sub(r"[@u]/[A-Za-z0-9_]+", "[USER]", text)

OUTPUT_COLUMNS = ["url", "platform", "name", "text", "region", "Topic",          # template columns
                  "state", "topic_id", "matched_keywords", "timestamp", "post_id", "source"]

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
    if topics_csv:
        t = pd.read_csv(topics_csv)
        t["keywords"] = t["keywords"].fillna("").map(lambda s: [k.strip() for k in str(s).split(",") if k.strip()])
    else:
        news = pd.read_csv(news_csv)
        if "Topic" not in news.columns:
            sys.exit(f"{news_csv} has no Topic column yet. Run the BERTopic step first, "
                     "or pass a topics table with --topics.")
        recs = {}
        for raw in news["Topic"].dropna():
            try:
                obj = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                continue
            tid = obj.get("id", obj.get("topic_id"))
            if tid is None or str(tid) == "-1":      # BERTopic outliers have id -1
                continue
            label = obj.get("label", obj.get("name", str(tid)))
            kws = obj.get("keywords") or re.findall(r"[A-Za-z][A-Za-z-]+", label)
            recs[tid] = dict(topic_id=tid, Topic=label, keywords=list(kws))
        t = pd.DataFrame(recs.values())
    t["keywords"] = t["keywords"].map(lambda ks: [k for k in ks if k.lower() not in GENERIC])
    return t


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
                rows[s.id] = dict(
                    post_id=f"rd_{s.id}", url="https://www.reddit.com" + s.permalink, platform="Reddit",
                    name="user_" + hashlib.sha256(str(s.author).encode()).hexdigest()[:8],
                    text=text[:1000], region=region, state=STATE_OF.get(region.lower(), ""),
                    timestamp=pd.to_datetime(s.created_utc, unit="s", utc=True).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    source="reddit_api")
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
                                 "tweet.fields": "created_at,author_id"})
        r.raise_for_status()
        for tw in r.json().get("data", []):
            text = tw["text"]
            region = next((x.title() for x in STATE_OF if x in text.lower()), "")
            rows[tw["id"]] = dict(
                post_id=f"x_{tw['id']}", url=f"https://x.com/i/web/status/{tw['id']}", platform="X",
                name="user_" + hashlib.sha256(str(tw.get("author_id")).encode()).hexdigest()[:8],
                text=text, region=region, state=STATE_OF.get(region.lower(), ""),
                timestamp=pd.to_datetime(tw["created_at"], utc=True).strftime("%Y-%m-%dT%H:%M:%SZ"),
                source="x_api")
    return pd.DataFrame(rows.values())


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--topics", help="CSV with topic_id, Topic, keywords")
    src.add_argument("--news", help="news CSV with Topic JSON objects")
    ap.add_argument("--source", choices=["local", "reddit", "x", "live"], default="local")
    ap.add_argument("--pool", default=str(HERE / "social_pool.csv"))
    ap.add_argument("--out", default=str(ROOT / "data" / "processed" / "social_posts.csv"))
    ap.add_argument("--min-matches", type=int, default=1)
    a = ap.parse_args()

    topics = load_topics(a.topics, a.news)
    print(f"{len(topics)} topics loaded")
    if topics.empty:
        sys.exit("No topics with an ID found. Nothing to search.")
    if a.source == "local":
        posts = search_local(a.pool)
    elif a.source == "reddit":
        posts = search_reddit(topics)
    elif a.source == "x":
        posts = search_x(topics)
    else:  # live: both platforms
        posts = pd.concat([search_reddit(topics), search_x(topics)], ignore_index=True)
    result = match_posts(posts, topics, a.min_matches)

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(a.out, index=False)
    counts = result.groupby("Topic").size() if not result.empty else pd.Series(dtype=int)
    for _, t in topics.iterrows():
        print(f"  {t['topic_id']:>4}  {counts.get(t['Topic'], 0):>4} posts  {t['Topic']}")
    print(f"Saved {len(result)} rows to {a.out}")


if __name__ == "__main__":
    main()
