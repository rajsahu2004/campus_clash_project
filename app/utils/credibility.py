"""Transparent, metadata-based checks for suspicious social-post activity.

These rules identify posts for human review. They do not prove that an account
is automated, and they never remove opinions or posts from the dataset.
"""
from __future__ import annotations

import re
from typing import Iterable

import pandas as pd

# Thresholds are deliberately simple and visible so a reviewer can challenge
# them. They should be calibrated against a hand-labelled sample before use in
# policy reporting.
NEW_ACCOUNT_DAYS = 7
VERY_NEW_ACCOUNT_DAYS = 1
EARLY_COMMENT_BURST = 3
LARGE_COMMENT_BURST = 6
NEAR_INSTANT_REPLY_SECONDS = 30
DUPLICATE_AUTHOR_THRESHOLD = 2

ACCOUNT_DATE_FIELDS = ("account_created_at", "author_created_at", "account_created_utc", "author_created_utc")
ACCOUNT_AGE_FIELDS = ("account_age_days_at_post", "account_age_days")
COMMENT_BURST_FIELDS = ("comments_within_5m", "replies_within_5m")
ENGAGEMENT_FIELDS = ("num_comments", "reply_count", "post_score", "like_count", "retweet_count", "quote_count")
AUTHOR_ACTIVITY_FIELDS = ("author_karma", "author_follower_count", "author_tweet_count", "author_following_count")
RAW_METADATA_FIELDS = tuple(dict.fromkeys(
    ACCOUNT_DATE_FIELDS + ACCOUNT_AGE_FIELDS + COMMENT_BURST_FIELDS
    + ("first_comment_delay_seconds",) + ENGAGEMENT_FIELDS + AUTHOR_ACTIVITY_FIELDS
))


def _first_existing(frame: pd.DataFrame, names: Iterable[str]) -> pd.Series:
    """Return the first non-empty value across candidate column names."""
    result = pd.Series(pd.NA, index=frame.index, dtype="object")
    for name in names:
        if name not in frame.columns:
            continue
        values = frame[name].replace(r"^\s*$", pd.NA, regex=True)
        result = result.where(result.notna(), values)
    return result


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _normalise_text(value: object) -> str:
    text = str(value or "").lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def audit_social_posts(posts: pd.DataFrame) -> pd.DataFrame:
    """Add transparent automation-risk indicators to a social-post dataframe.

    Expected existing columns include platform, post_id, name, text, timestamp.
    Optional platform metadata is used only when present. Topic-expanded copies
    of the same post are deduplicated when deriving repeated-text signals.
    """
    if posts is None:
        posts = pd.DataFrame()
    audited = posts.copy()
    if audited.empty:
        for column in (
            "account_age_days", "duplicate_text_authors", "metadata_coverage_pct",
            "automation_risk_score", "automation_risk_level", "automation_risk_reasons",
            "metadata_fields_available",
        ):
            audited[column] = pd.Series(dtype="object")
        return audited

    post_time = pd.to_datetime(_first_existing(audited, ("timestamp", "post_created_at")), utc=True, errors="coerce")
    account_age = _numeric(_first_existing(audited, ACCOUNT_AGE_FIELDS))
    account_created = pd.to_datetime(_first_existing(audited, ACCOUNT_DATE_FIELDS), utc=True, errors="coerce")
    derived_age = (post_time - account_created).dt.total_seconds() / 86400
    # Prefer the supplied age field, otherwise calculate from the creation date.
    audited["account_age_days"] = account_age.where(account_age.notna(), derived_age)
    audited.loc[audited["account_age_days"].lt(0), "account_age_days"] = pd.NA

    for field in ("comments_within_5m", "first_comment_delay_seconds", "num_comments",
                  "author_karma", "author_follower_count", "author_following_count",
                  "author_tweet_count", "reply_count", "retweet_count", "like_count",
                  "quote_count", "post_score"):
        audited[field] = _numeric(_first_existing(audited, (field,)))

    # Count identical wording across distinct authors on the same platform.
    # Each post is counted once even when it matches multiple topics.
    base = audited.copy()
    base["_normalised_text"] = base.get("text", pd.Series("", index=base.index)).map(_normalise_text)
    base["_author"] = base.get("name", pd.Series(pd.NA, index=base.index)).astype("string")
    base["_platform"] = base.get("platform", pd.Series("", index=base.index)).astype("string")
    dedupe_keys = [key for key in ("platform", "post_id") if key in base.columns]
    if dedupe_keys:
        base = base.drop_duplicates(dedupe_keys)
    meaningful = base[base["_normalised_text"].str.len().ge(25)]
    duplicate_counts = meaningful.groupby(["_platform", "_normalised_text"])["_author"].nunique(dropna=True)
    duplicate_lookup = {
        (platform, text): int(count)
        for (platform, text), count in duplicate_counts.items()
    }
    audited["_normalised_text"] = audited.get("text", pd.Series("", index=audited.index)).map(_normalise_text)
    audited["_platform"] = audited.get("platform", pd.Series("", index=audited.index)).astype("string")
    audited["duplicate_text_authors"] = [
        duplicate_lookup.get((platform, text), 0)
        for platform, text in zip(audited["_platform"], audited["_normalised_text"])
    ]

    # Metadata coverage is the proportion of four evidence groups available:
    # account age, early-comment timing, engagement, and author activity.
    account_known = audited["account_age_days"].notna()
    comment_known = audited["comments_within_5m"].notna() | audited["first_comment_delay_seconds"].notna()
    engagement_known = audited[list(ENGAGEMENT_FIELDS)].notna().any(axis=1)
    author_known = audited[list(AUTHOR_ACTIVITY_FIELDS)].notna().any(axis=1)
    coverage_groups = pd.concat([account_known, comment_known, engagement_known, author_known], axis=1)
    audited["metadata_coverage_pct"] = (coverage_groups.sum(axis=1) / 4 * 100).round(0).astype(int)
    audited["metadata_fields_available"] = [
        ", ".join(field for field in RAW_METADATA_FIELDS if field in audited.columns and pd.notna(audited.iloc[i][field]))
        for i in range(len(audited))
    ]

    scores: list[int] = []
    levels: list[str] = []
    reasons_list: list[str] = []
    for row in audited.itertuples(index=False):
        score = 0
        reasons: list[str] = []
        age = getattr(row, "account_age_days", float("nan"))
        burst = getattr(row, "comments_within_5m", float("nan"))
        first_delay = getattr(row, "first_comment_delay_seconds", float("nan"))
        duplicate_authors = getattr(row, "duplicate_text_authors", 0)

        if pd.notna(age):
            if age <= VERY_NEW_ACCOUNT_DAYS:
                score += 25
                reasons.append(f"Account was about {max(0, int(age))} day(s) old when posted")
            elif age <= NEW_ACCOUNT_DAYS:
                score += 15
                reasons.append(f"Account was {int(age)} days old when posted")

        if pd.notna(burst):
            if burst >= LARGE_COMMENT_BURST:
                score += 35
                reasons.append(f"{int(burst)} comments/replies arrived in the first 5 minutes")
            elif burst >= EARLY_COMMENT_BURST:
                score += 25
                reasons.append(f"{int(burst)} comments/replies arrived in the first 5 minutes")

        if pd.notna(first_delay) and first_delay <= NEAR_INSTANT_REPLY_SECONDS and pd.notna(burst) and burst >= EARLY_COMMENT_BURST:
            score += 10
            reasons.append(f"First comment arrived after only {int(first_delay)} seconds")

        if pd.notna(duplicate_authors) and duplicate_authors >= DUPLICATE_AUTHOR_THRESHOLD:
            score += 35
            reasons.append(f"Near-identical wording appeared across {int(duplicate_authors)} distinct accounts")

        score = min(score, 100)
        raw_fields_present = getattr(row, "metadata_coverage_pct", 0) > 0
        if score >= 50:
            level = "Elevated review"
        elif score >= 25:
            level = "Needs review"
        elif score > 0:
            level = "Weak signal only"
        elif raw_fields_present or (pd.notna(duplicate_authors) and duplicate_authors >= DUPLICATE_AUTHOR_THRESHOLD):
            level = "No strong flags"
        else:
            level = "Insufficient metadata"
        scores.append(score)
        levels.append(level)
        reasons_list.append("; ".join(reasons) if reasons else "No rule triggered")

    audited["automation_risk_score"] = scores
    audited["automation_risk_level"] = levels
    audited["automation_risk_reasons"] = reasons_list
    audited = audited.drop(columns=["_normalised_text", "_platform"], errors="ignore")
    return audited
