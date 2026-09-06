"""Pure bounded lexical helpers shared by episodic storage and segmentation."""
from __future__ import annotations

import re
import unicodedata


_TOKEN_RE = re.compile(r"[a-z0-9_\-]{2,}|[\u3400-\u9fff]+", re.IGNORECASE)


def canonical_text(value: str) -> str:
    if type(value) is not str:
        raise TypeError("value must be str")
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def lexical_tokens(*values: str) -> tuple[str, ...]:
    tokens: set[str] = set()
    for value in values:
        normalized = canonical_text(value)
        for match in _TOKEN_RE.findall(normalized):
            if re.fullmatch(r"[\u3400-\u9fff]+", match):
                tokens.add(match[:64])
                tokens.update(
                    match[index:index + 2]
                    for index in range(max(0, len(match) - 1))
                )
            else:
                tokens.add(match[:64])
            if len(tokens) >= 256:
                break
        if len(tokens) >= 256:
            break
    return tuple(sorted(token for token in tokens if token))[:256]


def topic_overlap(
    left: tuple[str, ...],
    right: tuple[str, ...],
) -> tuple[int, float]:
    if type(left) is not tuple or type(right) is not tuple:
        raise TypeError("topic terms must be tuples")
    left_set = set(left)
    right_set = set(right)
    overlap = len(left_set & right_set)
    denominator = max(1, min(len(left_set), len(right_set)))
    return overlap, round(overlap / denominator, 6)
