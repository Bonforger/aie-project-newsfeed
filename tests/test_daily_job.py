import unittest
from unittest.mock import Mock, patch

from src.collect_news import Article
from src.daily_job import build_slack_message, lambda_handler, summarize_articles


class DailyJobTests(unittest.TestCase):
    def test_summarize_articles_uses_configured_bedrock_model(self) -> None:
        article = Article(
            "新しいAIモデル",
            "https://example.com/news",
            "2027-01-01",
            "新モデルを発表しました。",
            "Example News",
        )
        bedrock_client = Mock()
        bedrock_client.converse.return_value = {
            "output": {"message": {"content": [{"text": "新モデルが発表されました。"}]}}
        }

        summary = summarize_articles(
            [article],
            bedrock_client,
            model_id="amazon.nova-micro-v1:0",
        )

        self.assertEqual(summary, "新モデルが発表されました。")
        request = bedrock_client.converse.call_args.kwargs
        self.assertEqual(request["modelId"], "amazon.nova-micro-v1:0")
        self.assertIn("新しいAIモデル", request["messages"][0]["content"][0]["text"])

    def test_slack_message_includes_summary_and_escaped_article_link(self) -> None:
        article = Article(
            "AI <速報>",
            "https://example.com/news",
            "2027-01-01",
            "概要",
            "Example & News",
        )

        message = build_slack_message([article], "要約 <内容>")

        self.assertIn("要約 &lt;内容&gt;", message)
        self.assertIn("<https://example.com/news|AI &lt;速報&gt;>", message)
        self.assertIn("Example &amp; News", message)

    def test_slack_link_escapes_control_characters_in_article_url(self) -> None:
        article = Article(
            "AIニュース",
            "https://example.com/news?q=1|<@channel>",
            "",
            "",
        )

        message = build_slack_message([article], "要約")

        self.assertIn(
            "<https://example.com/news?q=1%7C%3C@channel%3E|AIニュース>",
            message,
        )

    def test_lambda_handler_posts_digest_to_slack(self) -> None:
        article = Article(
            "AIニュース",
            "https://example.com/news",
            "2027-01-01",
            "概要",
            "Example News",
        )
        with (
            patch(
                "src.daily_job._get_slack_webhook_url",
                return_value="https://hooks.slack.com/services/test",
            ),
            patch("src.daily_job.fetch_news", return_value=[article]),
            patch("src.daily_job._create_bedrock_client", return_value=Mock()),
            patch("src.daily_job.summarize_articles", return_value="要約"),
            patch("src.daily_job._post_to_slack") as post_to_slack,
        ):
            result = lambda_handler({}, None)

        self.assertEqual(result, {"status": "ok", "article_count": 1})
        post_to_slack.assert_called_once()
        self.assertIn("要約", post_to_slack.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
