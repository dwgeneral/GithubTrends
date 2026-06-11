from __future__ import annotations

import re

from .models import RepoCandidate
from .utils import clean_markdown_inline, truncate_text


def build_research_brief(repo: RepoCandidate) -> dict[str, object]:
    readme = _strip_markdown_noise(repo.readme)
    first_paragraphs = _extract_paragraphs(readme, limit=5)
    install = _extract_section(readme, ["install", "installation", "quickstart", "quick start", "getting started"])
    usage = _extract_section(readme, ["usage", "example", "examples"])
    features = _extract_bullets(readme, limit=8)
    return {
        "repo": repo.repo,
        "url": repo.url,
        "description": repo.description,
        "language": repo.language,
        "topics": repo.topics,
        "homepage": repo.homepage,
        "stats": {
            "stars": repo.stars,
            "forks": repo.forks,
            "stars_today": repo.stars_today,
            "open_issues": repo.open_issues,
            "license": repo.license_name,
        },
        "summary_source": first_paragraphs,
        "features": features,
        "install": truncate_text(install, 1200),
        "usage": truncate_text(usage, 1200),
        "score_reasons": repo.score_reasons,
    }


def _strip_markdown_noise(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[!\[.*?\]\(.*?\)\]\(.*?\)", " ", text)
    text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)
    return text


def _extract_paragraphs(text: str, limit: int) -> list[str]:
    chunks = []
    for raw in re.split(r"\n\s*\n", text):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("|"):
            continue
        if len(line) < 40:
            continue
        chunks.append(truncate_text(line, 320))
        if len(chunks) >= limit:
            break
    return chunks


def _extract_section(text: str, headings: list[str]) -> str:
    pattern = re.compile(r"^(#{1,3})\s+(.+?)\s*$", re.M)
    matches = list(pattern.finditer(text))
    for index, match in enumerate(matches):
        heading = match.group(2).strip().lower()
        if any(key in heading for key in headings):
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            return text[start:end].strip()
    return ""


def _extract_bullets(text: str, limit: int) -> list[str]:
    bullets: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not re.match(r"^[-*]\s+\S", stripped):
            continue
        cleaned = re.sub(r"^[-*]\s+", "", stripped)
        if 12 <= len(cleaned) <= 180:
            bullets.append(truncate_text(clean_markdown_inline(cleaned), 140))
        if len(bullets) >= limit:
            break
    return bullets
