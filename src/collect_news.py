from dataclasses import dataclass
import os
from typing import Iterable
from urllib.error import URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


DEFAULT_RSS_URL = (
    "https://news.google.com/rss/search?q=AI&hl=ja&gl=JP&ceid=JP:ja"
)


@dataclass(frozen=True)
class Article:
    title: str
    url: str
    published_at: str
    description: str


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
            )
        )
        if len(articles) >= limit:
            break
    return articles


def fetch_news(feed_url: str | None = None, limit: int = 10) -> list[Article]:
    url = feed_url or os.environ.get("NEWS_RSS_URL", DEFAULT_RSS_URL)
    request = Request(url, headers={"User-Agent": "aie-project-newsfeed/0.1"})
    try:
        with urlopen(request, timeout=15) as response:
            return parse_feed(response.read(), limit=limit)
    except URLError as error:
        raise RuntimeError(f"Failed to fetch RSS feed {url}: {error}") from error
