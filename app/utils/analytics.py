import pandas as pd


def perth_weeks(timestamps):
    local = timestamps.dt.tz_convert("Australia/Perth").dt.tz_localize(None)
    return local.dt.to_period("W-SUN").dt.start_time.rename("Week")


def topic_trends(news, posts):
    coverage = perth_weeks(news["timestamp"]).value_counts().rename("News coverage")
    discussion = perth_weeks(posts["timestamp"]).value_counts().rename("Social discussion")
    return pd.concat([coverage, discussion], axis=1).fillna(0).astype(int).sort_index()


def weekly_sentiment(posts):
    return posts.groupby(perth_weeks(posts["timestamp"])).agg(
        Score=("sentiment_score", "mean"),
        Posts=("sentiment_score", "count"),
    )


def source_breakdown(news, posts):
    news_sources = news["source_name"].value_counts().add_prefix("News · ")
    social_sources = posts["platform"].replace("", "Unknown platform").value_counts().add_prefix("Social · ")
    return pd.concat([news_sources, social_sources]).to_dict()


def regional_sentiment(posts):
    wa_posts = posts.loc[posts["state"].eq("Western Australia") & posts["region"].ne("")]
    return wa_posts.groupby("region", as_index=False).agg(
        Mentions=("post_id", "size"), **{"Sentiment Score": ("sentiment_score", "mean")}
    ).rename(columns={"region": "Region"})
