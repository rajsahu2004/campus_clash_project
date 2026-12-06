#!/usr/bin/env python3
"""Score social posts with the same model used in model.ipynb.

Uses cardiffnlp/twitter-roberta-base-sentiment-latest to label each post
positive / negative / neutral, then writes example_posts_scored.csv.

Run from this folder (or repo root):
    python sentiment_analysis_model/score_sentiment.py
    python score_sentiment.py --input example_posts.csv --output example_posts_scored.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import torch
from transformers import pipeline

HERE = Path(__file__).resolve().parent
MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
DEFAULT_INPUT = HERE / "example_posts.csv"
DEFAULT_OUTPUT = HERE / "example_posts_scored.csv"


def load_classifier(model_name: str = MODEL_NAME):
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
    posts = pd.read_csv(input_path)
    if "text" not in posts.columns:
        raise SystemExit(f"{input_path} must have a 'text' column")

    print(f"Loaded {len(posts)} posts from {input_path}")
    print(f"Loading model {model_name} …")
    clf = load_classifier(model_name)

    labels, scores = classify_sentiment(clf, posts["text"].fillna(""))
    scored = posts.copy()
    scored["sentiment"] = labels
    scored["sentiment_confidence"] = scores

    output_path.parent.mkdir(parents=True, exist_ok=True)
    scored.to_csv(output_path, index=False)
    print(f"Wrote {len(scored)} rows to {output_path}")
    print(scored["sentiment"].value_counts().to_string())
    return scored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Input posts CSV (default: {DEFAULT_INPUT.name})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Scored output CSV (default: {DEFAULT_OUTPUT.name})",
    )
    parser.add_argument(
        "--model",
        default=MODEL_NAME,
        help=f"Hugging Face model id (default: {MODEL_NAME})",
    )
    args = parser.parse_args()
    score_posts(args.input.resolve(), args.output.resolve(), model_name=args.model)


if __name__ == "__main__":
    main()
