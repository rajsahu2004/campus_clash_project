# SignalWA topic discovery

This is the batch topic-discovery step between the ABC scraper and social
collection. It does not scrape anything or run a model on a Streamlit page load.

## Run the demo

From the repository root, in the same Python environment as the app:

```bash
python -m pip install -r topic_modeling/requirements.txt
python -m topic_modeling.discover --demo
python social_collection/collect_social.py --news data/processed/topic_demo/news.csv --source local --out data/processed/topic_demo/social_posts.csv
```

The demo uses 24 fictional WA-shaped headlines and descriptions, not published
news or evidence of public opinion. Its files go in the ignored
`data/processed/topic_demo/` directory, separate from the normal pipeline.

To avoid a large GPU installation on a CPU-only Linux host, first install CPU
PyTorch in a fresh environment with
`python -m pip install torch --index-url https://download.pytorch.org/whl/cpu`,
then install the topic requirements. The default demo does not download
language-model weights or need API credentials.

## Run on a news export

```bash
python -m topic_modeling.discover --input data/raw/news.csv
python social_collection/collect_social.py --news data/processed/news.csv --source local
```

- **news.csv** maps scraper headings to `Title`, `Article` and `Timestamp`, preserves
  source categories separately, and includes `Topic` JSON with `id`, `label`,
  `keywords`, and `category`. The timestamp is UTC (naive inputs are treated as
  UTC; invalid or missing timestamps stay blank). Duplicate canonical URLs keep
  the row with the longest description; when a URL is absent, exact repeated
  title/text pairs are deduplicated.
- **topics.csv** includes labels, keywords, suggested categories and article
  counts, and also works with the social collector's `--topics` flag.
- Topic IDs belong to one fitting run. Regenerate downstream outputs after a
  fresh fit. Unassigned articles use topic ID `-1` and are not social queries;
  when all articles are unassigned, do not run social collection for that batch.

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
