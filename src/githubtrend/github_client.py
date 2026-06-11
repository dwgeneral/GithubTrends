from __future__ import annotations

import base64
import os
from typing import Any

import requests

from .models import RepoCandidate


class GitHubClient:
    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "User-Agent": "GitHubTrendBot/0.1",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"

    def enrich(self, candidate: RepoCandidate) -> RepoCandidate:
        repo_data = self._get_json(f"https://api.github.com/repos/{candidate.repo}")
        if repo_data:
            candidate.description = repo_data.get("description") or candidate.description
            candidate.stars = int(repo_data.get("stargazers_count") or candidate.stars)
            candidate.forks = int(repo_data.get("forks_count") or candidate.forks)
            candidate.topics = list(repo_data.get("topics") or [])
            candidate.homepage = repo_data.get("homepage") or ""
            candidate.pushed_at = repo_data.get("pushed_at") or ""
            candidate.created_at = repo_data.get("created_at") or ""
            candidate.open_issues = int(repo_data.get("open_issues_count") or 0)
            candidate.default_branch = repo_data.get("default_branch") or ""
            license_data = repo_data.get("license") or {}
            candidate.license_name = license_data.get("spdx_id") or license_data.get("name") or ""

        readme = self._get_json(f"https://api.github.com/repos/{candidate.repo}/readme")
        if readme and readme.get("content"):
            try:
                raw = base64.b64decode(readme["content"]).decode("utf-8", errors="replace")
                candidate.readme = raw[:40_000]
            except ValueError:
                candidate.readme = ""
        return candidate

    def _get_json(self, url: str) -> dict[str, Any] | None:
        response = self.session.get(url, timeout=30)
        if response.status_code in {403, 404, 429}:
            return None
        response.raise_for_status()
        return response.json()
