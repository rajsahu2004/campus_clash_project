# social_collection

Step 3 of the pipeline in [AGENTS.md](../AGENTS.md): **collect social posts for each news topic.**
Owner: Ju (social media scraping).

```
News (Lachlan) → Topics + keywords (Gonzalo, BERTopic) → Social posts (this folder) → Sentiment (Lachlan) → Dashboard (Raj)
```

For the demo, all social posts are **synthetic** (`source = synthetic`). The code searches a local
post library instead of the Reddit / X APIs, so the pipeline runs end to end without API keys.

## Files

| File | What it is |
|---|---|
| `collect_social.py` | Main script. Reads topics, searches posts by keyword (local library, Reddit API or X API), writes `data/processed/social_posts.csv` |
| `social_pool.csv` | Synthetic library of 500 Australian posts about AI (Reddit and X, all states, 55% WA, 8 weeks) |
| `build_pool.py` | Script that generates `social_pool.csv`. Edit and re-run to change the library |
| `example_topics.csv` | Example input: 10 topics with keywords (same topics as `sentiment_analysis_model/example_posts.csv`) |
| `example_news_with_topics.csv` | Example input in the news format, with a `Topic` JSON object per article |
| `example_social_posts.csv` | Example output (see row count below), committed so the team can see the format |

## How to run

From the repository root, with the virtual environment active:

```bash
python -m pip install -r requirements-models.txt
python -m topic_modeling.discover
python social_collection/collect_social.py --source live
```

Collection reads `data/processed/topics.csv` and uses its labels, topic IDs,
and keywords to write `data/processed/social_posts.csv`. Processed exports
can be committed to Git. Re-run collection after each topic-model fit to keep
the topic IDs aligned. Run `python sentiment_analysis_model/score_sentiment.py`
from the repository root to score the export.

For a local demo, generate topics from the synthetic news and match posts from
`data/demo/inputs/social_posts.csv`. Collection writes `data/demo/social_posts.csv`,
which the scorer uses to produce `data/demo/social_posts_scored.csv`.

```bash
python -m topic_modeling.discover --demo
python social_collection/collect_social.py --demo
python sentiment_analysis_model/score_sentiment.py --demo
```

Live options for the pilot (same output format, `source` becomes `reddit_api` or `x_api`):

| Option | Platform | Needs |
|---|---|---|
| `--source reddit` | Reddit | Reddit API app: `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` |
| `--source x` | X | Paid X API access: `X_BEARER_TOKEN`. Recent search covers the last 7 days only |
| `--source live` | Both | Both of the above |

Set the keys as environment variables in the terminal that runs the collector.

## Input: what the script needs from the topic step

Either format works.

**A. Topics table** (default, or `--topics` for a specific file)

| topic_id | Topic | keywords |
|---|---|---|
| 0 | AI triage in WA healthcare | triage, hospital, nurses, emergency, clinic, patients |

**B. News export** (`--news`), where `Topic` holds a JSON object:
```json
{"id": 0, "label": "AI triage in WA healthcare", "keywords": ["triage", "hospital", "nurses"]}
```
- Rows with an empty `Topic` (not processed yet) are skipped.
- BERTopic outliers (`id = -1`) are skipped.
- If `keywords` is missing, the words in `label` are used.
- Very broad words (`AI`, `Australia`, `WA`, `technology`...) are ignored as keywords, otherwise every post would match.

## Output: `social_posts.csv`

All 12 columns match `sentiment_analysis_model/example_posts.csv`. The scorer
uses `text` and carries the other fields through to the scored export. New optional metadata
columns feed the dashboard credibility audit; older CSVs without them still load.

| Field | Type | Meaning |
|---|---|---|
| url | string | Link to the post (synthetic links for the demo) |
| platform | string | `Reddit` or `X` |
| name | string | **Hashed** username, e.g. `user_3f9a2c1b`. Real usernames are never stored |
| text | string | Post text, personal information removed (`app/utils/privacy.py`) |
| region | string | Place named in the post, e.g. Karratha |
| Topic | string | Topic name, same as in the topics table |
| state | string | State of the region, e.g. Western Australia. For the dashboard's State filter |
| topic_id | string | Links the post to the topic and its news articles |
| matched_keywords | string | Keywords that matched, so each match can be checked |
| timestamp | datetime (UTC) | When the post was made. Convert to Perth time for weekly charts |
| post_id | string | Unique ID per platform. Used to remove duplicates |
| source | string | `synthetic` for the demo, `reddit_api` or `x_api` for live data |

One post can match more than one topic. It then appears once per topic.

### Optional credibility metadata

| Field | Meaning |
|---|---|
| `account_created_at` / `account_age_days_at_post` | Public account creation time and account age when the post was made |
| `num_comments` | Total comment/reply count reported by the platform when collected |
| `comments_within_5m` / `first_comment_delay_seconds` | Reddit comments observed within five minutes of the post, and delay to the first observed comment |
| `author_karma`, `author_follower_count`, `author_tweet_count` | Public author activity/size indicators where the platform exposes them |
| `post_score`, `reply_count`, `retweet_count`, `like_count`, `quote_count` | Public engagement counters where available |
| `metadata_origin` | Whether the metadata came from Reddit/X public APIs or the illustrative demo dataset |

Reddit comment timing is best-effort: removed comments, unavailable comment trees, and API
limits can mean the observed early-comment count is incomplete. X currently contributes
account age and public engagement counters in this collector; it does not collect individual
reply timestamps, so X early-reply timing remains unknown. Blank fields mean unavailable,
not zero.

## Process steps

1. **Load topics** from the topic step (table or news JSON).
2. **Clean keywords**: drop broad words that would match everything.
3. **Search** posts: local library for the demo, Reddit API for the pilot.
4. **Match**: a post matches a topic if it contains at least one keyword (whole word, plurals included).
5. **Remove personal information** from the text with the dashboard's `scrub_pii`.
6. **Hash usernames** into `name`.
7. **Remove duplicates** by platform + post ID + topic.
8. **Write** `data/processed/social_posts.csv` for the sentiment step.

## Current example result

| Topic | Posts | of which WA |
|---|---|---|
| AI triage in WA healthcare | 55 | 30 |
| AI medical imaging and radiology | 35 | 20 |
| Autonomous haulage in the Pilbara | 51 | 48 |
| AI coding assistants and tech jobs | 35 | 17 |
| Generative AI in universities | 42 | 22 |
| AI data centres energy and water | 40 | 17 |
| AI privacy and facial recognition | 51 | 30 |
| AI call centres and service jobs | 46 | 27 |
| AI in schools and education policy | 51 | 24 |
| State AI policy and regulation | 28 | 13 |

434 rows from 385 different posts (a post can match more than one topic).

Posts cover 11 Oct to 5 Dec 2026, all states and territories.

## Limitations

- **Synthetic data.** Every post is invented. Say this in the demo.
- **Keyword matching** is simple. It can miss posts that use other words, or match posts that use a keyword in another sense.
- **Topics outside the library** (e.g. a news story about AI in sport) will return 0 posts. Per AGENTS.md step 4, the score is then left empty.
- **Post dates are not tied to news dates.** Posts span 8 weeks; ABC news covers recent days.
- **The live Reddit and X searches have not been run** (no API keys yet). They are written to the documented APIs and output the same columns.
- **Automation risk is not a bot verdict.** New accounts, rapid replies, and repeated wording can be legitimate. The dashboard exposes rule triggers for human review and never removes a post based on the score alone.
- **Demo credibility metadata is simulated.** Rows marked `metadata_origin = simulated_demo` illustrate the workflow and must not be presented as real platform observations.
- **X API is paid**, and its recent search only covers the last 7 days.
