from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class RepoCandidate:
    owner: str
    name: str
    repo: str
    url: str
    description: str = ""
    language: str = ""
    stars: int = 0
    forks: int = 0
    stars_today: int = 0
    topics: list[str] = field(default_factory=list)
    readme: str = ""
    homepage: str = ""
    pushed_at: str = ""
    created_at: str = ""
    open_issues: int = 0
    default_branch: str = ""
    license_name: str = ""
    score: float = 0.0
    score_reasons: list[str] = field(default_factory=list)
    fetched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RepoCandidate":
        return cls(**data)


@dataclass
class DraftBundle:
    draft: str
    thread: str
    title: str
    bullets: list[str]

