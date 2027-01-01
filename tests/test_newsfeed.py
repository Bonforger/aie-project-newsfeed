import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from src.collect_news import Article, fetch_news, parse_feed
from src.filter_news import Lecture, load_lectures, match_lectures


class ParseFeedTests(unittest.TestCase):
    def test_zero_limit_returns_no_articles(self) -> None:
        self.assertEqual(parse_feed(b"<rss><channel></channel></rss>", limit=0), [])

    def test_parses_atom_and_deduplicates_links(self) -> None:
        xml_data = b"""\
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <title>RAG update</title>
            <link href="https://example.com/1" />
            <published>2026-12-30T09:00:00Z</published>
            <summary>New RAG features</summary>
          </entry>
          <entry>
            <title>Duplicate</title>
            <link href="https://example.com/1" />
          </entry>
          <entry>
            <title>Ignored by limit</title>
            <link href="https://example.com/2" />
          </entry>
        </feed>
        """

        articles = parse_feed(xml_data, limit=1)

        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0].title, "RAG update")
        self.assertEqual(articles[0].published_at, "2026-12-30T09:00:00Z")
        self.assertEqual(articles[0].description, "New RAG features")

    def test_parses_rss_link_text(self) -> None:
        xml_data = b"""\
        <rss version="2.0"><channel><item>
          <title>AI tools</title>
          <link>https://example.com/tools</link>
          <pubDate>Tue, 30 Dec 2026 09:00:00 GMT</pubDate>
          <description>Tool connection</description>
          <source url="https://example.com">Example News</source>
        </item></channel></rss>
        """

        article = parse_feed(xml_data)[0]

        self.assertEqual(article.url, "https://example.com/tools")
        self.assertEqual(article.published_at, "Tue, 30 Dec 2026 09:00:00 GMT")
        self.assertEqual(article.source, "Example News")

    def test_fetches_multiple_feeds_round_robin_and_deduplicates(self) -> None:
        feed_articles = {
            b"first": [
                Article("A", "https://example.com/a", "", "", "First"),
                Article("B", "https://example.com/b", "", "", "First"),
            ],
            b"second": [
                Article("A duplicate", "https://example.com/a", "", "", "Second"),
                Article("C", "https://example.com/c", "", "", "Second"),
            ],
        }
        responses = []
        for body in feed_articles:
            response = MagicMock()
            response.__enter__.return_value.read.return_value = body
            responses.append(response)

        with patch(
            "src.collect_news.parse_feed",
            side_effect=lambda data, **_kwargs: feed_articles[data],
        ), patch("src.collect_news.urlopen", side_effect=responses):
            articles = fetch_news(
                feed_urls=[
                    "https://example.com/first",
                    "https://example.com/second",
                ],
                limit=3,
            )

        self.assertEqual(
            [article.url for article in articles],
            [
                "https://example.com/a",
                "https://example.com/c",
                "https://example.com/b",
            ],
        )
        self.assertEqual(articles[0].source, "First")
        self.assertEqual(articles[1].source, "Second")


class LectureMatchingTests(unittest.TestCase):
    def test_matches_keywords_case_insensitively_in_title_and_description(self) -> None:
        article = parse_feed(
            b"""<rss><channel><item>
            <title>New capabilities announced</title>
            <link>https://example.com/agents</link>
            <description>Supports MCP Server connections</description>
            </item></channel></rss>"""
        )[0]
        lectures = [
            Lecture(6, "Tools and MCP", ("MCP Server",)),
            Lecture(12, "Security", ("prompt injection",)),
        ]

        matches = match_lectures(article, lectures)

        self.assertEqual([lecture.id for lecture in matches], [6])

    def test_loads_all_provided_lectures(self) -> None:
        lectures_path = Path(__file__).resolve().parent.parent / "lectures.json"

        lectures = load_lectures(lectures_path)

        self.assertEqual(len(lectures), 13)
        self.assertEqual(lectures[12].title, "総括、最終課題フォローアップ")

    def test_rejects_invalid_lecture_keywords(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lectures.json"
            path.write_text(
                json.dumps([{"id": 1, "title": "Lecture", "keywords": []}]),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "non-empty keywords"):
                load_lectures(path)


if __name__ == "__main__":
    unittest.main()
