from __future__ import annotations

from datetime import datetime, timezone

from .models import RepoCandidate


def score_candidate(repo: RepoCandidate, topic_keywords: list[str] | None = None) -> RepoCandidate:
    keywords = {item.lower() for item in (topic_keywords or [])}
    reasons: list[str] = []
    score = 0.0

    if repo.stars_today:
        score += min(repo.stars_today, 1000) * 1.5
        reasons.append(f"今日新增 {repo.stars_today} stars")
    if repo.stars:
        score += min(repo.stars / 100, 300)
        reasons.append(f"总 stars {repo.stars}")
    if repo.readme:
        score += min(len(repo.readme) / 600, 50)
        reasons.append("README 信息较完整")
    if repo.homepage:
        score += 20
        reasons.append("有项目主页或 Demo")
    if repo.topics:
        overlap = sorted(set(topic.lower() for topic in repo.topics) & keywords)
        if overlap:
            score += 80 + 15 * len(overlap)
            reasons.append("命中主题：" + ", ".join(overlap[:5]))

    pushed_bonus = _recent_activity_bonus(repo.pushed_at)
    if pushed_bonus:
        score += pushed_bonus
        reasons.append("近期仍在更新")

    repo.score = round(score, 2)
    repo.score_reasons = reasons
    return repo


def _recent_activity_bonus(pushed_at: str) -> float:
    if not pushed_at:
        return 0
    try:
        pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    except ValueError:
        return 0
    age_days = (datetime.now(timezone.utc) - pushed).days
    if age_days <= 7:
        return 40
    if age_days <= 30:
        return 20
    return 0

