import csv
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from topic_modeling.discover import ROOT, category_for, load_news


class InputTests(unittest.TestCase):
    def test_scraper_mapping_deduplication_and_utc_order(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.csv"
            path.write_text(
                "url,published,title,description,categories\n"
                "https://EXAMPLE.invalid/b/#section,2026-12-06T08:00:00+08:00,B,short,WA\n"
                "https://example.invalid/b,2026-12-06T08:00:00+08:00,B,longer article text,WA\n"
                "https://example.invalid/a,2026-12-05T01:00:00Z,A,article,Australia\n"
                "https://example.invalid/empty,invalid,,,\n",
                encoding="utf-8",
            )
            rows = load_news(path)
        self.assertEqual([row["Title"] for row in rows], ["A", "B"])
        self.assertEqual(rows[1]["Article"], "longer article text")
        self.assertEqual(rows[1]["Timestamp"], "2026-12-06T00:00:00Z")
        self.assertEqual(rows[1]["SourceCategories"], "WA")

    def test_category_mapping_does_not_guess_on_ties(self):
        self.assertEqual(category_for(["nurses", "hospital"]), "Healthcare")
        self.assertEqual(category_for(["hospital", "nurses", "university", "lecturers"]),
                         "Uncategorised")
        self.assertEqual(category_for(["software", "investment"]), "Uncategorised")

    def test_input_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "news.csv"
            path.write_text("title\nExample\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "topic_modeling.discover", "--input", str(path),
                 "--output-dir", temp],
                cwd=ROOT, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("input must be separate", result.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), "title\nExample\n")


class DemoIntegrationTests(unittest.TestCase):
    def test_shared_demo_directory_passes_matches_to_sentiment_without_overwriting_inputs(self):
        from sentiment_analysis_model import score_sentiment
        from social_collection import collect_social
        from topic_modeling import discover

        with tempfile.TemporaryDirectory() as temp:
            demo_dir = Path(temp)
            inputs_dir = demo_dir / "inputs"
            inputs_dir.mkdir()
            news_input = inputs_dir / "news.csv"
            posts_input = inputs_dir / "social_posts.csv"
            news_input.write_text("Title,Article\nHospital triage,Nurses check the queue.\n", encoding="utf-8")
            posts_input.write_text(
                "post_id,platform,text,source\n001,Reddit,Triage was helpful,synthetic\n"
                "002,Reddit,It rained all day,synthetic\n", encoding="utf-8"
            )
            original_inputs = {path: path.read_bytes() for path in (news_input, posts_input)}
            topics = [{"topic_id": 7, "Topic": "Triage", "keywords": "triage",
                       "Category": "Healthcare", "article_count": 1}]

            def assign_topic(rows, *_):
                return [{**rows[0], "Topic": json.dumps({"id": 7, "label": "Triage"})}], topics

            with (patch.object(discover, "DEMO_DIR", demo_dir),
                  patch.object(discover, "discover", side_effect=assign_topic)):
                discover.main(["--demo"])
            with (patch.object(collect_social, "DEMO_DIR", demo_dir),
                  patch.object(sys, "argv", ["collect_social.py", "--demo"])):
                collect_social.main()
            with (patch.object(score_sentiment, "DEMO_DIR", demo_dir),
                  patch.object(sys, "argv", ["score_sentiment.py", "--demo"]),
                  patch.object(score_sentiment, "load_classifier"),
                  patch.object(score_sentiment, "classify_sentiment", return_value=(["positive"], [0.9]))):
                score_sentiment.main()

            for path, original in original_inputs.items():
                self.assertEqual(path.read_bytes(), original)
            self.assertEqual({path.name for path in demo_dir.glob("*.csv")},
                             {"news.csv", "topics.csv", "social_posts.csv", "social_posts_scored.csv"})
            with (demo_dir / "social_posts_scored.csv").open(encoding="utf-8", newline="") as file:
                row, = csv.DictReader(file)
            self.assertEqual((row["topic_id"], row["text"], row["sentiment"]),
                             ("7", "Triage was helpful", "positive"))

    def test_demo_discovery_and_social_handoff(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            result = subprocess.run(
                [sys.executable, "-m", "topic_modeling.discover", "--demo", "--output-dir", temp],
                cwd=ROOT, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with (d / "news.csv").open(encoding="utf-8", newline="") as file:
                news = list(csv.DictReader(file))
            with (d / "topics.csv").open(encoding="utf-8", newline="") as file:
                topics = list(csv.DictReader(file))
            self.assertEqual(len(news), 40)
            self.assertTrue(all(row["source"] == "synthetic" for row in news))
            assignments = [json.loads(row["Topic"]) for row in news]
            counts = Counter(item["id"] for item in assignments)
            self.assertEqual(len(topics), 4)
            self.assertEqual({row["Category"] for row in topics},
                             {"Healthcare", "Education", "Mining & Automation", "Privacy & Governance"})
            self.assertTrue(all(counts[int(row["topic_id"])] == 10 for row in topics))
            self.assertTrue(all(item["label"] and item["keywords"] for item in assignments))

            if not (ROOT / "social_collection" / "collect_social.py").is_file():
                self.fail("Expected the team's social_collection script in the repository")
            result = subprocess.run(
                [sys.executable, "social_collection/collect_social.py", "--processed-dir", temp],
                cwd=ROOT, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with (d / "social_posts.csv").open(encoding="utf-8", newline="") as file:
                default_matches = list(csv.DictReader(file))
            for flag, input_name in (("--news", "news.csv"), ("--topics", "topics.csv")):
                output = d / f"social-{input_name}"
                result = subprocess.run(
                    [sys.executable, "social_collection/collect_social.py", flag,
                     str(d / input_name), "--source", "local", "--out", str(output)],
                    cwd=ROOT, text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                with output.open(encoding="utf-8", newline="") as file:
                    matches = list(csv.DictReader(file))
                self.assertCountEqual(matches, default_matches)
                self.assertGreater(len(matches), 0)
                self.assertEqual({row["topic_id"] for row in matches},
                                 {row["topic_id"] for row in topics})
                self.assertTrue(all(row["source"] == "synthetic" for row in matches))

    def test_empty_default_topics_replace_previous_export_without_live_search(self):
        from social_collection import collect_social

        with tempfile.TemporaryDirectory() as temp:
            processed = Path(temp)
            output = processed / "social_posts.csv"
            output.write_text("stale export\n", encoding="utf-8")
            (processed / "topics.csv").write_text("topic_id,Topic,keywords\n", encoding="utf-8")
            with (patch.object(collect_social, "PROCESSED_DIR", processed),
                  patch.object(sys, "argv", ["collect_social.py", "--source", "live"]),
                  patch.object(collect_social, "search_reddit") as reddit,
                  patch.object(collect_social, "search_x") as x):
                collect_social.main()

            reddit.assert_not_called()
            x.assert_not_called()
            with output.open(encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                self.assertEqual(reader.fieldnames, collect_social.OUTPUT_COLUMNS)
                self.assertEqual(list(reader), [])


if __name__ == "__main__":
    unittest.main()
