# SignalWA topic discovery

This is the batch topic-discovery step between the news scraper and social
collection. It does not scrape anything or run a model on a Streamlit page load.

## Run the demo

From the repository root, in the same Python environment as the app:

```bash
python -m pip install -r topic_modeling/requirements-bertopic.txt
python -m topic_modeling.discover --demo
python social_collection/collect_social.py --processed-dir data/processed/topic_demo --source local
```

The demo uses 24 fictional WA-shaped headlines and descriptions, not published
news or evidence of public opinion. Its files go in the
`data/processed/topic_demo/` directory, separate from the normal pipeline.

To avoid a large GPU installation on a CPU-only Linux host, first install CPU
PyTorch in a fresh environment with
`python -m pip install torch --index-url https://download.pytorch.org/whl/cpu`,
then install the topic requirements. The default demo does not download
language-model weights or need API credentials.

## Run on a news export

Run the [news scraper](../README.md#run-the-news-scraper) to create
`data/raw/news.csv`, then run these commands from the repository root.

```bash
python -m topic_modeling.discover
python social_collection/collect_social.py --source live
```

Use `--input path/to/news.csv` to model a different export.

Set the API credentials listed in the [social collection README](../social_collection/README.md)
before running live collection.

- **news.csv** carries over the scraper's `Title`, `Article`, and `location`,
  normalizes `Timestamp` to UTC, and adds `Topic` JSON with `id`, `label`,
  `keywords`, and `category`. Older exports can supply `description` as the
  article text and `published` as the timestamp. Invalid or missing timestamps
  stay blank. Duplicate canonical URLs keep the row with the longest article
  text. When a URL is absent, exact repeated title/text pairs are deduplicated.
- **topics.csv** includes labels, keywords, suggested categories and article
  counts. Social collection reads it by default and writes `social_posts.csv`
  alongside it. Use `--output-dir` for discovery and `--processed-dir` for
  social collection to run both steps in a different directory.
- Topic IDs belong to one fitting run. Regenerate downstream outputs after a
  fresh fit. Unassigned articles use topic ID `-1` and are not social queries;
  an empty topic export produces an empty social export.

## What the model does

BERTopic clusters the combined title and description with HDBSCAN, then finds
representative words with class-based TF-IDF. The default uses lexical TF-IDF
features for a fast, repeatable demo. For real articles, you can ask it to
use semantic embeddings by adding
`--embedding-model sentence-transformers/all-MiniLM-L6-v2` (downloads weights
the first time), or provide a local model path. No document text is sent to an
inference API. Use `--min-topic-size` to tune the minimum cluster size.

Topics are discovered without category labels. A separate keyword rule suggests
a broad category only if at least two terms match and one category wins clearly;
otherwise it shows **Uncategorised**. Review the representative words and
article assignments before interpreting the output.

Focused checks: `python -m unittest topic_modeling.test_discover`.
