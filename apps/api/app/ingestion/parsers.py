import json
from pathlib import Path
from typing import Any

import feedparser  # type: ignore[import-untyped]
import pymupdf
from bs4 import BeautifulSoup

from app.ingestion.http import MAX_BYTES, ExtractError


def read_json(payload: bytes) -> Any:
    try:
        return json.loads(payload)
    except (ValueError, UnicodeError) as error:
        raise ExtractError("invalid_json") from error


def atom_entries(payload: bytes) -> list[feedparser.FeedParserDict]:
    feed = feedparser.parse(payload)
    if not feed.entries:
        raise ExtractError("empty_or_invalid_atom")
    return list(feed.entries)


def parse_local_document(path: Path) -> list[dict[str, str | int]]:
    with path.open("rb") as source:
        payload = source.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ExtractError("document_size_limit")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with pymupdf.open(stream=payload, filetype="pdf") as document:  # type: ignore[no-untyped-call]
            sections = [
                {"page": page.number + 1, "text": content}
                for page in document
                if (content := page.get_text().strip())
            ]
        if not sections:
            raise ExtractError("pdf_without_text")
        return sections
    if suffix in {".md", ".markdown"}:
        markdown = "\n".join(payload.decode("utf-8").splitlines())
        return [
            {"section": index, "text": section}
            for index, section in enumerate(markdown.split("\n\n"), 1)
            if section.strip()
        ]
    if suffix in {".html", ".htm"}:
        root = BeautifulSoup(payload, "html.parser")
        for element in root(["script", "style", "nav", "footer"]):
            element.decompose()
        return [
            {"section": index, "text": node.get_text(" ", strip=True)}
            for index, node in enumerate(root.select("p, h1, h2, h3, table"), 1)
            if node.get_text(strip=True)
        ]
    raise ExtractError("unsupported_document_type")
