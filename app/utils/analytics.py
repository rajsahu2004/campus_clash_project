import pandas as pd
import numpy as np

def generate_sentiment_trend_data():
    dates = pd.date_range(end=pd.Timestamp.today(), periods=7).strftime("%Y-%m-%d").tolist()
    return pd.DataFrame({
        "Date": dates,
        "Positive Sentiment": [45, 50, 48, 55, 60, 58, 62],
        "Neutral Sentiment": [30, 28, 32, 25, 20, 24, 22],
        "Negative Sentiment": [25, 22, 20, 20, 20, 18, 16]
    })

def generate_source_breakdown():
    return {
        "Mainstream News & Press Wires": 40,
        "Academic & Research Repositories": 25,
        "Industry-Specific Publications": 20,
        "Verified Social Discussions": 15
    }

def get_ai_key_takeaways(topic_title: str):
    return [
        "**Conditional Public Acceptance:** High demand for automation efficiency is consistently paired with requests for mandatory human oversight.",
        "**Regional Disparity:** Metro regions report optimism regarding productivity, whereas regional sectors focus heavily on workforce transition and upskilling support.",
        "**Regulatory Urgency:** Stakeholders across industries emphasize the need for clear state-level policy frameworks before widespread operational integration."
    ]
