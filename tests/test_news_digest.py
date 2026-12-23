import unittest

from app.news_digest import compact_coverage, render_news_digest, select_news_items


def item(index, region="bangladesh", source="daily_star", text="Police arrested three people after a protest.", platform="RSS/Atom"):
    return {
        "id": str(index),
        "source_id": source,
        "channel_username": source,
        "publisher_name": source,
        "priority_region": region,
        "source_class": "independent_media",
        "source_type": "public_rss_article" if platform == "RSS/Atom" else "public_telegram_preview",
        "platform": platform,
        "monitoring_weight": "high",
        "published_at": f"2026-12-23T12:{index % 60:02d}:00+06:00",
        "text": text,
        "source_url": f"https://example.org/story/{index}",
    }


class NewsDigestTests(unittest.TestCase):
    def test_selects_relevant_news_and_caps_single_source(self):
        rows = [item(i, source="same_source", text=f"Police arrested {i + 1} people after protest number {i}.") for i in range(10)]
        rows += [item(20 + i, region="india", source=f"india_{i}", text=f"Police arrested {i + 1} people after an India protest number {i}.") for i in range(5)]
        selected = select_news_items(rows, limit=50)
        counts = {}
        for row in selected:
            counts[row["source_id"]] = counts.get(row["source_id"], 0) + 1
        self.assertLessEqual(counts["same_source"], 4)
        self.assertGreaterEqual(len(selected), 8)

    def test_deduplicates_identical_text(self):
        rows = [
            item(1, source="outlet_a", text="A major protest took place in Dhaka."),
            item(2, source="outlet_b", text="A major protest took place in Dhaka."),
        ]
        self.assertEqual(len(select_news_items(rows)), 1)

    def test_excludes_low_signal_chatter_instead_of_filling_digest(self):
        rows = [
            item(1, text="Good morning everyone, have a nice day."),
            item(2, text="Government announces new public health policy after dengue outbreak."),
        ]
        selected = select_news_items(rows, limit=50)
        self.assertEqual([row["id"] for row in selected], ["2"])

    def test_digest_contains_source_links_and_unverified_label(self):
        rendered = render_news_digest([item(1)])
        self.assertIn("UNVERIFIED", rendered)
        self.assertIn("https://example.org/story/1", rendered)
        self.assertIn("Police arrested", rendered)

    def test_compact_coverage_omits_per_channel_diagnostics(self):
        coverage = compact_coverage(
            [item(1), item(2, region="india", platform="Telegram")],
            [{"username": "channel_a"}],
            [{"source_id": "feed_a"}],
            {"feed_a": {"status": "ok"}},
        )
        self.assertEqual(coverage["report_date_source_posts"], 2)
        self.assertEqual(coverage["source_posts_by_region"], {"bangladesh": 1, "india": 1})
        self.assertNotIn("channel_diagnostics", coverage)


if __name__ == "__main__":
    unittest.main()
