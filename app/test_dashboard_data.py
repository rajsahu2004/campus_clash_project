import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from utils import data_engine


class DashboardDataTests(unittest.TestCase):
    def test_csv_selection_refresh_and_missing_scores(self):
        with tempfile.TemporaryDirectory() as temp:
            data_dir = Path(temp)
            processed = data_dir / "processed"
            demo = data_dir / "demo"
            for directory, title in ((processed, "Processed article"), (demo, "Demo article")):
                directory.mkdir()
                self.write_news(directory, title)

            post_file = demo / "social_posts.csv"
            with post_file.open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(data_engine.POST_FIELDS)
                writer.writerow(["Reddit", "post1", "0", "Triage was helpful", "Western Australia", "Perth",
                                 "2026-12-06T16:00:00Z", "synthetic"])

            with patch.object(data_engine, "DATA_DIR", data_dir):
                news, posts = data_engine.load_dashboard_data()
                self.assertEqual(news["title"].tolist(), ["Processed article"])
                self.assertTrue(posts.empty)

                news, posts = data_engine.load_dashboard_data(demo=True)
                self.assertEqual(news["title"].tolist(), ["Demo article"])
                self.assertEqual(news["popularity"].tolist(), [1])
                self.assertEqual(news["sentiment"].tolist(), ["Unscored"])
                self.assertTrue(posts["sentiment_score"].isna().all())

                self.write_news(demo, "A revised demo headline")
                news, _ = data_engine.load_dashboard_data(demo=True)
                self.assertEqual(news["title"].tolist(), ["A revised demo headline"])

    def write_news(self, directory, title):
        with (directory / "news.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(data_engine.NEWS_FIELDS)
            writer.writerow([title, "Hospital triage pilot.", "2026-12-06T15:00:00Z",
                             "https://example.invalid/story", "Western Australia",
                             json.dumps({"id": 0, "label": "Triage"}), "Healthcare", "synthetic"])
