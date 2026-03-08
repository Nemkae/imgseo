"""Slug generation and duplicate output_name numbering."""

import re
from typing import Dict, List


def slugify(text: str) -> str:
    """Convert a string to a URL-safe slug."""
    text = text.lower().strip()
    # Replace spaces and common separators with hyphens
    text = re.sub(r"[\s_]+", "-", text)
    # Remove characters that aren't alphanumeric or hyphens
    text = re.sub(r"[^\w-]", "", text)
    # Collapse multiple hyphens
    text = re.sub(r"-{2,}", "-", text)
    # Strip leading/trailing hyphens
    text = text.strip("-")
    return text


def resolve_output_names(rows: List[Dict]) -> List[str]:
    """
    Assign unique output filenames (without extension) for each row.

    Rules:
    - If output_name is provided, use it; otherwise slugify from title.
    - Duplicate base names get a counter suffix: name-1, name-2, name-3 ...
    - Returns a list of resolved stem names (no .jpg extension).
    """
    stems: List[str] = []
    for row in rows:
        raw = (row.get("output_name") or "").strip()
        if raw:
            stems.append(slugify(raw))
        else:
            stems.append(slugify(row.get("title", "image")))

    # Count occurrences
    counts: Dict[str, int] = {}
    for stem in stems:
        counts[stem] = counts.get(stem, 0) + 1

    # Track how many times we've seen each stem so far
    seen: Dict[str, int] = {}
    resolved: List[str] = []

    for stem in stems:
        if counts[stem] == 1:
            resolved.append(stem)
        else:
            seen[stem] = seen.get(stem, 0) + 1
            resolved.append(f"{stem}-{seen[stem]}")

    return resolved
