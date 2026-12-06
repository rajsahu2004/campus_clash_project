#!/usr/bin/env python3
"""Score posts exported by SignalWA social collection.

Uses cardiffnlp/twitter-roberta-base-sentiment-latest to label each post
positive / negative / neutral, then writes a separate scored CSV.

Run from the repository root:
    python sentiment_analysis_model/score_sentiment.py
    python sentiment_analysis_model/score_sentiment.py --demo
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROCESSED_DIR = HERE.parent / "data" / "processed"
DEMO_DIR = HERE.parent / "data" / "demo"
MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
DEFAULT_INPUT = PROCESSED_DIR / "social_posts.csv"
DEFAULT_OUTPUT = PROCESSED_DIR / "social_posts_scored.csv"


def load_classifier(model_name: str = MODEL_NAME):
    import torch
    from transformers import pipeline

    device = 0 if torch.cuda.is_available() else -1
    return pipeline(
        "sentiment-analysis",
        model=model_name,
        tokenizer=model_name,
        device=device,
        truncation=True,
        max_length=512,
    )


def classify_sentiment(sentiment_pipeline, texts):
    """Return lowercase positive/negative/neutral labels and confidence scores."""
    results = sentiment_pipeline(list(texts), batch_size=16)
    labels = [r["label"].lower() for r in results]
    scores = [float(r["score"]) for r in results]
    return labels, scores


def score_posts(input_path: Path, output_path: Path, model_name: str = MODEL_NAME) -> pd.DataFrame:
    if input_path.resolve() == output_path.resolve():
        raise ValueError("The scored output must be separate from the social posts input.")
    try:
        posts = pd.read_csv(input_path, dtype={"text": str, "topic_id": str, "post_id": str},
                            keep_default_na=False)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Social posts input not found: {input_path}. "
            "Run social_collection/collect_social.py first (with --demo for demo data)."
        ) from exc
    if "text" not in posts.columns:
        raise ValueError(f"{input_path} must have a 'text' column.")

    print(f"Loaded {len(posts)} posts from {input_path}")
    texts = posts["text"].str.strip()
    texts = texts.loc[texts.ne("")]
    labels, scores = [], []
    if not texts.empty:
        print(f"Loading model {model_name} …")
        labels, scores = classify_sentiment(load_classifier(model_name), texts)
    scored = posts.copy()
    scored["sentiment"] = pd.Series(labels, index=texts.index, dtype="string")
    scored["sentiment_confidence"] = pd.Series(scores, index=texts.index, dtype=float)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    scored.to_csv(output_path, index=False)
    print(f"Wrote {len(scored)} rows to {output_path}")
    if labels:
        print(scored["sentiment"].value_counts().to_string())
    return scored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="Score matched demo posts in data/demo.")
    source.add_argument(
        "--processed-dir",
        type=Path,
        default=PROCESSED_DIR,
        help="Directory containing the collection export (default: data/processed)",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help=f"Override the input CSV (default: {DEFAULT_INPUT.name} in the processed directory)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=f"Override the output CSV (default: {DEFAULT_OUTPUT.name} in the processed directory)",
    )
    parser.add_argument(
        "--model",
        default=MODEL_NAME,
        help=f"Hugging Face model id (default: {MODEL_NAME})",
    )
    args = parser.parse_args()
    processed_dir = DEMO_DIR if args.demo else args.processed_dir
    input_path = args.input or processed_dir / DEFAULT_INPUT.name
    output_path = args.output or processed_dir / DEFAULT_OUTPUT.name
    try:
        score_posts(input_path, output_path, model_name=args.model)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
