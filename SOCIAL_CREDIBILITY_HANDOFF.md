# Social credibility contribution — SignalWA

This contribution adds an explainable social-post metadata audit to the existing Streamlit app.

## What it does

- Uses each post's existing `timestamp` as the post-created time.
- Retains public account creation date and computes account age at the time of posting.
- For Reddit, records total comments plus the number observed in the first five minutes and the first observed comment delay.
- For X, records public account metrics and post engagement counters. Individual reply timestamps are not collected by this implementation, so early-reply timing is left blank for X.
- Detects near-identical post wording across different hashed author IDs on the same platform.
- Produces a transparent 0–100 automation-risk review score with the reasons shown beside it.
- Shows metadata coverage and explicitly labels posts with missing evidence as `Insufficient metadata`.
- Does not delete, suppress, or rewrite opinions. A high score means `review this activity`, not `this is a bot`.

## Files changed / added

| Path | Purpose |
|---|---|
| `app/utils/credibility.py` | Scoring rules and metadata coverage calculations |
| `app/components/credibility_audit.py` | Dashboard table, metrics, and explanation of rules |
| `app/components/topic_analytics.py` | Adds the audit to the topic's social discussion tab |
| `app/utils/data_engine.py` | Loads optional metadata columns while staying compatible with older CSV exports |
| `app/components/header.py` | Removes the unsupported claim that the dashboard already bot-filters users |
| `app/test_credibility.py` | Tests for fast bursts, new accounts, repeated wording, and missing metadata |
| `social_collection/collect_social.py` | Extracts public account and engagement metadata from Reddit/X where available |
| `social_collection/README.md`, `app/README.md` | Documents schema, limitations, and how to test |
| `data/demo/inputs/social_posts.csv`, `data/demo/social_posts.csv`, `data/processed/social_posts.csv` | Adds illustrative metadata to the existing synthetic sample data |

## Risk rules

- Account age of 1 day or less: +25.
- Account age 2–7 days: +15.
- At least 3 comments in the first five minutes: +25.
- At least 6 comments in the first five minutes: +35 instead of +25.
- First comment within 30 seconds, when there is also an early burst of at least 3: +10.
- Near-identical text from at least 2 distinct accounts: +35.
- Scores are capped at 100.

The display statuses are `Elevated review` (50+), `Needs review` (25–49), `Weak signal only` (1–24), `No strong flags` (0 with some evidence), and `Insufficient metadata` (no usable metadata). The rules are deliberately simple and must be calibrated using manually labelled examples before policymakers rely on them.

## Important limitations

- Reddit early-comment counts are best-effort. Deleted/removed comments, unavailable comment trees, and API limitations can make the observed count incomplete.
- X public metrics provide total replies but not the timestamp of each reply in this collector. Do not interpret an empty X early-comment field as zero replies.
- A young account, a fast discussion, or repeated wording can be legitimate. These are review clues, not proof of a bot or coordinated activity.
- Public account metadata should be retained only as needed for the audit. Usernames remain hashed; post text should continue through the existing PII scrubber.
- The demo CSV metadata is simulated and marked `metadata_origin = simulated_demo`. It is only there to demonstrate the dashboard; do not present it as observed platform activity.
- The collector has not been run against live Reddit/X credentials in this handoff. The live API fields need a real API smoke test before the pitch.

## Test

From the repository root, run the focused tests:

```bash
cd app
python -m unittest test_credibility -v
```

The existing dashboard data tests also check old CSV compatibility; run them in the project's normal environment after installing `requirements.txt`.

## GitHub branch workflow

The supplied project ZIP is a source snapshot and has no `.git` folder, so it cannot itself be pushed as a branch. Start from your team's actual GitHub repository clone, create a feature branch, then apply this contribution.

```bash
git switch main
git pull
git switch -c feature/social-credibility-audit
```

Copy/merge the files in this contribution into the matching paths in that clone. Then:

```bash
git status
git add app/utils/credibility.py app/components/credibility_audit.py app/components/topic_analytics.py app/components/header.py app/utils/data_engine.py app/test_credibility.py social_collection/collect_social.py social_collection/README.md app/README.md data/demo/inputs/social_posts.csv data/demo/social_posts.csv data/processed/social_posts.csv SOCIAL_CREDIBILITY_HANDOFF.md
git commit -m "Add social metadata credibility audit"
git push -u origin feature/social-credibility-audit
```

Finally, open GitHub and create a Pull Request from `feature/social-credibility-audit` into your team's main development branch. Ask a teammate to review it before merging.
