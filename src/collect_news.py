from dataclasses import dataclass
import os
from typing import Iterable
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


def _google_news_feed(query: str) -> str:
    return "https://news.google.com/rss/search?" + urlencode(
        {"q": query, "hl": "ja", "gl": "JP", "ceid": "JP:ja"}
    )


DEFAULT_FEEDS = (
    (
        "AI company announcements",
        _google_news_feed(
            "AI (site:openai.com/news OR site:openai.com/index "
            "OR site:anthropic.com/news OR site:blog.google "
            "OR site:deepmind.google OR site:about.fb.com/news)"
        ),
    ),
    (
        "Chinese AI companies and cited sources",
        _google_news_feed(
            "AI (site:36kr.jp OR site:36kr.com OR site:deepseek.com "
            "OR site:alibabagroup.com OR site:baidu.com "
            "OR site:tencent.com OR site:bytedance.com)"
        ),
    ),
    ("36Kr Japan", "https://36kr.jp/feed/?s=AI"),
)


@dataclass(frozen=True)
class Article:
    title: str
    url: str
    published_at: str
    description: str
    source: str = ""


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child_text(element: ET.Element, names: Iterable[str]) -> str:
    wanted = set(names)
    for child in element:
        if _local_name(child.tag) in wanted:
            return "".join(child.itertext()).strip()
    return ""


def _article_link(element: ET.Element) -> str:
    for child in element:
        if _local_name(child.tag) != "link":
            continue
        href = child.attrib.get("href")
        if href:
            return href.strip()
        if child.text:
            return child.text.strip()
    return ""


def parse_feed(xml_data: bytes, limit: int = 10) -> list[Article]:
    """Parse RSS 2.0 or Atom entries and return unique articles."""
    if limit < 0:
        raise ValueError("limit must not be negative")
    if limit == 0:
        return []

    root = ET.fromstring(xml_data)
    entries = [
        element
        for element in root.iter()
        if _local_name(element.tag) in {"item", "entry"}
    ]

    articles: list[Article] = []
    seen_urls: set[str] = set()
    for entry in entries:
        url = _article_link(entry)
        title = _child_text(entry, {"title"})
        if not url or not title or url in seen_urls:
            continue
        seen_urls.add(url)
        articles.append(
            Article(
                title=title,
                url=url,
                published_at=_child_text(entry, {"pubDate", "published", "updated"}),
                description=_child_text(entry, {"description", "summary", "content"}),
                source=_child_text(entry, {"source"}),
            )
        )
        if len(articles) >= limit:
            break
    return articles


def fetch_news(
    feed_url: str | None = None,
    limit: int = 10,
    *,
    feed_urls: Iterable[str] | None = None,
) -> list[Article]:
    if limit < 0:
        raise ValueError("limit must not be negative")
    if limit == 0:
        return []
    if feed_url and feed_urls is not None:
        raise ValueError("provide either feed_url or feed_urls, not both")

    if feed_urls is not None:
        feeds = [(urlsplit(url).netloc, url) for url in feed_urls]
    elif feed_url:
        feeds = [(urlsplit(feed_url).netloc, feed_url)]
    elif os.environ.get("NEWS_RSS_URL"):
        url = os.environ["NEWS_RSS_URL"]
        feeds = [(urlsplit(url).netloc, url)]
    else:
        feeds = list(DEFAULT_FEEDS)

    articles_by_feed: list[list[Article]] = []
    errors: list[str] = []
    for source, url in feeds:
        request = Request(url, headers={"User-Agent": "aie-project-newsfeed/0.1"})
        try:
            with urlopen(request, timeout=15) as response:
                articles = parse_feed(response.read(), limit=limit)
                articles_by_feed.append(
                    [
                        article
                        if article.source
                        else Article(
                            title=article.title,
                            url=article.url,
                            published_at=article.published_at,
                            description=article.description,
                            source=source,
                        )
                        for article in articles
                    ]
                )
        except URLError as error:
            errors.append(f"{url}: {error}")

    if errors:
        raise RuntimeError("Failed to fetch RSS feeds: " + "; ".join(errors))

    combined: list[Article] = []
    seen_urls: set[str] = set()
    feed_indexes = [0] * len(articles_by_feed)
    while len(combined) < limit:
        added_article = False
        for feed_index, articles in enumerate(articles_by_feed):
            while feed_indexes[feed_index] < len(articles):
                article = articles[feed_indexes[feed_index]]
                feed_indexes[feed_index] += 1
                if article.url in seen_urls:
                    continue
                seen_urls.add(article.url)
                combined.append(article)
                added_article = True
                break
            if len(combined) >= limit:
                return combined
        if not added_article:
            break
    return combined
