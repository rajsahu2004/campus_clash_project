import unittest

import pandas as pd

from utils.credibility import audit_social_posts


class CredibilityAuditTests(unittest.TestCase):
    def test_flags_new_account_and_fast_comment_burst(self):
        posts = pd.DataFrame([{
            "platform": "Reddit", "post_id": "p1", "name": "user_a",
            "text": "A representative post about AI policy and public services.",
            "timestamp": "2026-12-06T10:00:00Z",
            "account_created_at": "2026-12-05T10:00:00Z",
            "num_comments": 12, "comments_within_5m": 6,
            "first_comment_delay_seconds": 12, "source": "reddit_api",
        }])
        result = audit_social_posts(posts).iloc[0]
        self.assertEqual(result["automation_risk_level"], "Elevated review")
        self.assertGreaterEqual(result["automation_risk_score"], 50)
        self.assertIn("first 5 minutes", result["automation_risk_reasons"])

    def test_duplicate_text_across_distinct_authors_is_a_signal(self):
        posts = pd.DataFrame([
            {"platform": "X", "post_id": "x1", "name": "user_a", "text": "The exact same repeated message about AI policy in Western Australia.", "timestamp": "2026-12-06T10:00:00Z"},
            {"platform": "X", "post_id": "x2", "name": "user_b", "text": "The exact same repeated message about AI policy in Western Australia.", "timestamp": "2026-12-06T10:01:00Z"},
        ])
        result = audit_social_posts(posts)
        self.assertTrue((result["duplicate_text_authors"] == 2).all())
        self.assertTrue((result["automation_risk_score"] >= 35).all())

    def test_missing_metadata_is_not_reported_as_low_risk(self):
        posts = pd.DataFrame([{
            "platform": "Reddit", "post_id": "p1", "name": "user_a",
            "text": "An ordinary post with no platform metadata attached.",
            "timestamp": "2026-12-06T10:00:00Z",
        }])
        result = audit_social_posts(posts).iloc[0]
        self.assertEqual(result["automation_risk_level"], "Insufficient metadata")
        self.assertEqual(result["metadata_coverage_pct"], 0)

    def test_topic_duplicates_do_not_inflate_distinct_author_count(self):
        posts = pd.DataFrame([
            {"platform": "X", "post_id": "x1", "topic_id": "0", "name": "user_a", "text": "Same text repeated across different people in WA about artificial intelligence."},
            {"platform": "X", "post_id": "x1", "topic_id": "1", "name": "user_a", "text": "Same text repeated across different people in WA about artificial intelligence."},
            {"platform": "X", "post_id": "x2", "topic_id": "0", "name": "user_b", "text": "Same text repeated across different people in WA about artificial intelligence."},
        ])
        result = audit_social_posts(posts)
        self.assertTrue((result["duplicate_text_authors"] == 2).all())


if __name__ == "__main__":
    unittest.main()
