from __future__ import annotations

from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

from .models import RepoCandidate
from .utils import parse_count


TRENDING_URL = "https://github.com/trending"


def fetch_trending(language: str = "", since: str = "daily", limit: int = 25) -> list[RepoCandidate]:
    language_path = f"/{quote(language)}" if language else ""
    url = f"{TRENDING_URL}{language_path}?since={quote(since)}"
    headers = {
        "Accept": "text/html",
        "User-Agent": "GitHubTrendBot/0.1 (+https://github.com/)",
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    candidates: list[RepoCandidate] = []
    for article in soup.select("article.Box-row")[:limit]:
        title = article.select_one("h2 a")
        if not title:
            continue
        repo_path = " ".join(title.get_text(" ", strip=True).split()).replace(" / ", "/")
        if "/" not in repo_path:
            continue
        owner, name = repo_path.split("/", 1)
        description_node = article.select_one("p")
        description = description_node.get_text(" ", strip=True) if description_node else ""
        language_node = article.select_one("[itemprop='programmingLanguage']")
        repo_language = language_node.get_text(" ", strip=True) if language_node else language
        links = article.select("a.Link--muted")
        stars = parse_count(links[0].get_text(" ", strip=True)) if len(links) >= 1 else 0
        forks = parse_count(links[1].get_text(" ", strip=True)) if len(links) >= 2 else 0
        stars_today_node = article.select_one("span.d-inline-block.float-sm-right")
        stars_today = parse_count(stars_today_node.get_text(" ", strip=True)) if stars_today_node else 0
        repo = f"{owner}/{name}"
        candidates.append(
            RepoCandidate(
                owner=owner,
                name=name,
                repo=repo,
                url=f"https://github.com/{repo}",
                description=description,
                language=repo_language,
                stars=stars,
                forks=forks,
                stars_today=stars_today,
            )
        )
    return candidates

