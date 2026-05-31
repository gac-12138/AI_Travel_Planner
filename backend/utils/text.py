from __future__ import annotations

import re


_TOKEN_SPLIT_RE = re.compile(r"[\s,，。.!！?？;；:：/\\|、]+")


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return value.strip().lower()


def split_keywords(value: str | None) -> list[str]:
    text = normalize_text(value)
    if not text:
        return []

    tokens = [token for token in _TOKEN_SPLIT_RE.split(text) if token]
    return list(dict.fromkeys(tokens))


def contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)
