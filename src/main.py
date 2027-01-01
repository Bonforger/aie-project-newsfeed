import argparse
from dataclasses import asdict
import json
from pathlib import Path

from src.collect_news import fetch_news
from src.filter_news import load_lectures, match_lectures


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Collect AI news from RSS and match it to lecture keywords."
    )
    parser.add_argument(
        "--feed-url",
        action="append",
        help="RSS or Atom feed URL (repeat to collect from multiple feeds)",
    )
    parser.add_argument("--limit", type=int, default=10, help="Maximum articles")
    parser.add_argument(
        "--lectures",
        type=Path,
        default=PROJECT_ROOT / "lectures.json",
        help="Path to lecture data JSON",
    )
    args = parser.parse_args()

    if args.limit < 0:
        parser.error("--limit must not be negative")

    lectures = load_lectures(args.lectures)
    articles = fetch_news(feed_urls=args.feed_url, limit=args.limit)
    results = []
    for article in articles:
        matching_lectures = match_lectures(article, lectures)
        results.append(
            {
                **asdict(article),
                "matching_lectures": [
                    asdict(lecture) for lecture in matching_lectures
                ],
            }
        )

    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
