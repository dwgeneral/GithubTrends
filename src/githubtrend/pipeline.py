from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .config import AppConfig
from .db import TrendDatabase
from .github_client import GitHubClient
from .image_card import render_card
from .ranker import score_candidate
from .researcher import build_research_brief
from .trending import fetch_trending
from .utils import ensure_dir, slugify, today_slug
from .writer import generate_draft


def fetch_and_store(config: AppConfig, language: str, limit: int = 25) -> list[str]:
    db = TrendDatabase(config.database_path)
    github = GitHubClient()
    saved: list[str] = []
    blocked = {item.lower() for item in config.blocked_repos}
    try:
        for candidate in fetch_trending(language=language, since=config.since, limit=limit):
            if candidate.repo.lower() in blocked:
                continue
            enriched = github.enrich(candidate)
            scored = score_candidate(enriched, config.topic_keywords)
            db.upsert_repo(scored)
            saved.append(scored.repo)
    finally:
        db.close()
    return saved


def rank_candidates(config: AppConfig, limit: int, include_drafted: bool = False):
    db = TrendDatabase(config.database_path)
    try:
        return db.list_ranked(limit=limit, include_drafted=include_drafted)
    finally:
        db.close()


def generate_drafts(config: AppConfig, top: int) -> list[Path]:
    db = TrendDatabase(config.database_path)
    output_dirs: list[Path] = []
    try:
        candidates = db.list_ranked(limit=top, include_drafted=False)
        for repo in candidates:
            brief = build_research_brief(repo)
            bundle = generate_draft(repo, brief, config.writer)
            draft_dir = ensure_dir(config.drafts_dir / f"{today_slug()}-{slugify(repo.owner)}-{slugify(repo.name)}")
            (draft_dir / "draft.md").write_text(bundle.draft + "\n", encoding="utf-8")
            (draft_dir / "thread.md").write_text(bundle.thread + "\n", encoding="utf-8")
            (draft_dir / "source.json").write_text(
                json.dumps({"repo": repo.to_dict(), "brief": brief}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            render_card(repo, bundle, draft_dir / "card.png")
            db.mark_drafted(repo.repo, datetime.now(timezone.utc).isoformat())
            output_dirs.append(draft_dir)
    finally:
        db.close()
    return output_dirs

