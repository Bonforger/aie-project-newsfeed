from dataclasses import dataclass
import json
from pathlib import Path

from src.collect_news import Article


@dataclass(frozen=True)
class Lecture:
    id: int
    title: str
    keywords: tuple[str, ...]


def load_lectures(path: Path) -> list[Lecture]:
    with path.open(encoding="utf-8") as lecture_file:
        data = json.load(lecture_file)

    lectures: list[Lecture] = []
    for item in data:
        if not isinstance(item.get("id"), int):
            raise ValueError("Each lecture must have an integer id")
        if not isinstance(item.get("title"), str):
            raise ValueError(f"Lecture {item['id']} must have a title")
        keywords = item.get("keywords")
        if not isinstance(keywords, list) or not keywords or not all(
            isinstance(keyword, str) and keyword for keyword in keywords
        ):
            raise ValueError(f"Lecture {item['id']} must have non-empty keywords")
        lectures.append(
            Lecture(
                id=item["id"],
                title=item["title"],
                keywords=tuple(keywords),
            )
        )
    return lectures


def match_lectures(article: Article, lectures: list[Lecture]) -> list[Lecture]:
    searchable_text = f"{article.title}\n{article.description}".casefold()
    return [
        lecture
        for lecture in lectures
        if any(keyword.casefold() in searchable_text for keyword in lecture.keywords)
    ]
