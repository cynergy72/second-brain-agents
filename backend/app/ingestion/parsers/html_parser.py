from __future__ import annotations

import configparser
from pathlib import Path


def parse_html(path: Path) -> str:
    import trafilatura

    raw = path.read_text(encoding="utf-8", errors="replace")
    text = trafilatura.extract(raw) or ""
    if not text.strip():
        raise ValueError("HTML text extraction failed")
    return text.strip()


def parse_url_file(path: Path) -> str:
    """A .url file points to a web page; fetch and extract its main content."""
    import trafilatura

    url = _read_url(path)
    if not url:
        raise ValueError("No URL found in .url file")
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise ValueError(f"Failed to fetch URL: {url}")
    text = trafilatura.extract(downloaded) or ""
    if not text.strip():
        raise ValueError(f"No extractable content at URL: {url}")
    return f"Source: {url}\n\n{text.strip()}"


def _read_url(path: Path) -> str | None:
    content = path.read_text(encoding="utf-8", errors="replace")
    # Windows .url files are INI: [InternetShortcut] / URL=...
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(content)
        if parser.has_option("InternetShortcut", "URL"):
            return parser.get("InternetShortcut", "URL")
    except configparser.Error:
        pass
    for line in content.splitlines():
        line = line.strip()
        if line.lower().startswith("http"):
            return line
    return None
