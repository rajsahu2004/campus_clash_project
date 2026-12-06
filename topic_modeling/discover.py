"""Build the BERTopic news export consumed by SignalWA social collection."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
RAW_NEWS_CSV = ROOT / "data" / "raw" / "news.csv"
DEMO = Path(__file__).with_name("example_news.csv")
NEWS_COLUMNS = ["Title", "Article", "Timestamp", "url", "location", "source", "SourceCategories",
                "Topic", "Category"]
TOPIC_COLUMNS = ["topic_id", "Topic", "keywords", "Category", "article_count"]
GENERIC = {"ai", "artificial", "intelligence", "wa", "australia", "australian",
           "perth", "technology", "technologies", "trial", "trials", "tool", "tools",
           "system", "systems", "use", "using", "new", "report", "reports"}
CATEGORY_TERMS = {
    "Healthcare": {"triage", "hospital", "hospitals", "clinic", "clinics", "patients",
                   "nurses", "radiology", "radiologist", "imaging", "diagnosis"},
    "Education": {"university", "universities", "students", "lecturers", "school",
                  "schools", "teachers", "curriculum", "homework", "classroom",
                  "assessment", "assessments", "exams", "essays"},
    "Mining & Automation": {"haulage", "pilbara", "mining", "mines", "mine",
                            "trucks", "fifo", "haul", "fleet", "driverless"},
    "Jobs & Skills": {"hiring", "applicants", "recruitment", "resumes", "recruiters",
                     "candidates", "workforce", "retraining", "graduates", "employment"},
    "Privacy & Governance": {"privacy", "surveillance", "facial", "recognition",
                             "consent", "regulation", "procurement", "accountability"},
}


def category_for(terms):
    words = set(re.findall(r"[a-z]+", " ".join(terms).lower()))
    scores = sorted(((len(words & anchors), name) for name, anchors in CATEGORY_TERMS.items()),
                    reverse=True)
    best, second = scores[:2]
    return best[1] if best[0] >= 2 and best[0] > second[0] else "Uncategorised"


def canonical_url(value):
    """Ignore fragments; preserve query strings because they can identify an article."""
    parts = urlsplit(value)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(),
                       parts.path.rstrip("/"), parts.query, ""))


def timestamp_utc(value):
    if not value:
        return ""
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except ValueError:
        return ""


def load_news(path, synthetic=False):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError(f"{path} is empty. Run the news scraper and check that it collected articles.")
        if not {"title", "description", "article"} & {
                (name or "").strip().lower() for name in reader.fieldnames or []}:
            raise ValueError("CSV needs a title, description or Article column.")
        for raw in reader:
            values = {key.strip().lower(): (val or "").strip()
                      for key, val in raw.items() if key is not None}
            title = values.get("title", "")
            article = values.get("article") or values.get("description", "")
            if not title and not article:
                continue
            url = canonical_url(values.get("url", ""))
            key = (url,) if url else (title.casefold(), article.casefold())
            row = {"Title": title, "Article": article,
                   "Timestamp": timestamp_utc(values.get("timestamp") or values.get("published")),
                   "url": url, "location": values.get("location", ""),
                   "source": "synthetic" if synthetic else values.get("source", ""),
                   "SourceCategories": values.get("sourcecategories") or values.get("categories", "")}
            if key not in rows or len(article) > len(rows[key]["Article"]):
                rows[key] = row
    def order(row):
        stamp = row["Timestamp"]
        return (not stamp, datetime.fromisoformat(stamp) if stamp else None, row["url"])

    return sorted(rows.values(), key=order)


def discover(rows, min_topic_size=3, embedding_model=None):
    if min_topic_size < 2:
        raise ValueError("--min-topic-size must be at least 2.")
    if len(rows) < min_topic_size:
        raise ValueError(f"Need at least {min_topic_size} distinct, non-empty articles; found {len(rows)}.")

    try:
        from bertopic import BERTopic
        from bertopic.dimensionality import BaseDimensionalityReduction
        from sklearn.cluster import HDBSCAN
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer
        from sklearn.preprocessing import normalize
    except ImportError as exc:
        raise ValueError("Topic dependencies are missing. Install requirements-models.txt from the repository root.") from exc

    stop_words = sorted(set(ENGLISH_STOP_WORDS) | GENERIC)
    vectorizer = CountVectorizer(stop_words=stop_words)
    docs = [f'{row["Title"]}. {row["Article"]}' for row in rows]
    vocabulary = vectorizer.build_analyzer()
    usable = [i for i, document in enumerate(docs) if vocabulary(document)]
    if len(usable) < min_topic_size:
        raise ValueError(f"Need {min_topic_size} articles with usable text after removing generic words.")
    fit_docs = [docs[i] for i in usable]
    embeddings = None
    if not embedding_model:
        # A reproducible demo without a model-weight download or external inference.
        features = TfidfVectorizer(stop_words=stop_words).fit_transform(fit_docs)
        dimensions = min(48, features.shape[0] - 1, features.shape[1] - 1)
        if dimensions >= 2 and features.shape[1] > 48:
            embeddings = normalize(TruncatedSVD(
                n_components=dimensions, random_state=42).fit_transform(features))
        else:
            embeddings = features.toarray()
    model = BERTopic(embedding_model=embedding_model,
                     umap_model=BaseDimensionalityReduction(),
                     hdbscan_model=HDBSCAN(min_cluster_size=min_topic_size, min_samples=2,
                                           copy=True),
                     vectorizer_model=vectorizer, top_n_words=10, verbose=False)
    topics, _ = model.fit_transform(fit_docs, embeddings=embeddings)
    assignments = dict(zip(usable, map(int, topics)))
    counts = Counter(assignments.values())
    discovered = {}
    for topic_id in sorted(counts.keys() - {-1}):
        words = [word for word, score in (model.get_topic(topic_id) or [])
                 if word and math.isfinite(score) and score > 0]
        discovered[topic_id] = {"id": topic_id,
                                "label": " / ".join(words[:3]).title() or f"Topic {topic_id}",
                                "keywords": words, "category": category_for(words)}

    outlier = {"id": -1, "label": "Unassigned", "keywords": [], "category": "Uncategorised"}
    news = []
    for i, row in enumerate(rows):
        topic = discovered.get(assignments.get(i, -1), outlier)
        news.append({**row, "Topic": json.dumps(topic, ensure_ascii=False),
                     "Category": topic["category"]})
    summary = [{"topic_id": tid, "Topic": item["label"], "keywords": ", ".join(item["keywords"]),
                "Category": item["category"], "article_count": counts[tid]}
               for tid, item in discovered.items()]
    return news, summary


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="Use the bundled synthetic articles.")
    source.add_argument("--input", type=Path, help="Override the default Scrapy export at data/raw/news.csv.")
    parser.add_argument("--output-dir", type=Path, help="Defaults to data/processed (demo uses its own subdirectory).")
    parser.add_argument("--min-topic-size", type=int, default=3)
    parser.add_argument("--embedding-model", help="Optional SentenceTransformer model name or local model directory.")
    args = parser.parse_args(argv)
    output_dir = args.output_dir or ROOT / "data" / "processed"
    if args.demo and args.output_dir is None:
        output_dir /= "topic_demo"
    input_path = DEMO if args.demo else (args.input or RAW_NEWS_CSV)
    news_path, topics_path = output_dir / "news.csv", output_dir / "topics.csv"
    if input_path.resolve() in (news_path.resolve(), topics_path.resolve()):
        parser.error("The input must be separate from the output files. Set --output-dir.")
    if input_path == RAW_NEWS_CSV and not input_path.is_file():
        parser.error(f"Scraper export not found at {input_path}. Run the news scraper first.")
    try:
        rows = load_news(input_path, synthetic=args.demo)
        news, topics = discover(rows, args.min_topic_size, args.embedding_model)
        write_csv(news_path, NEWS_COLUMNS, news)
        write_csv(topics_path, TOPIC_COLUMNS, topics)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"Topic discovery: {exc}\n")
    unassigned = len(news) - sum(row["article_count"] for row in topics)
    print(f"{len(news)} {'synthetic ' if args.demo else ''}articles, {len(topics)} topics, {unassigned} unassigned")
    for row in topics:
        print(f'  {row["topic_id"]}: {row["Topic"]} ({row["Category"]}, {row["article_count"]})')
    print(f"Wrote {news_path} and {topics_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
