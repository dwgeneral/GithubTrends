from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .utils import load_env_file


@dataclass
class WriterConfig:
    provider: str = "openai"
    model: str = "gpt-4.1-mini"
    temperature: float = 0.7


@dataclass
class AppConfig:
    languages: list[str] = field(default_factory=lambda: ["python"])
    since: str = "daily"
    top: int = 3
    database_path: Path = Path("data/githubtrend.db")
    drafts_dir: Path = Path("drafts")
    topic_keywords: list[str] = field(default_factory=list)
    blocked_repos: list[str] = field(default_factory=list)
    writer: WriterConfig = field(default_factory=WriterConfig)


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    config_path = Path(path)
    load_env_file(Path(".env.local"))
    if config_path.parent != Path("."):
        load_env_file(config_path.parent / ".env.local")
    data: dict[str, Any] = {}
    if config_path.exists():
        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    writer = WriterConfig(**(data.get("writer") or {}))
    return AppConfig(
        languages=list(data.get("languages") or ["python"]),
        since=str(data.get("since") or "daily"),
        top=int(data.get("top") or 3),
        database_path=Path(data.get("database_path") or "data/githubtrend.db"),
        drafts_dir=Path(data.get("drafts_dir") or "drafts"),
        topic_keywords=list(data.get("topic_keywords") or []),
        blocked_repos=list(data.get("blocked_repos") or []),
        writer=writer,
    )
