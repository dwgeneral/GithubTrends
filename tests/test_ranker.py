from githubtrend.models import RepoCandidate
from githubtrend.ranker import score_candidate


def test_score_candidate_rewards_topic_overlap():
    repo = RepoCandidate(
        owner="a",
        name="b",
        repo="a/b",
        url="https://github.com/a/b",
        stars=1000,
        stars_today=50,
        topics=["ai", "cli"],
        readme="hello " * 1000,
    )
    scored = score_candidate(repo, ["ai"])
    assert scored.score > 0
    assert any("命中主题" in reason for reason in scored.score_reasons)

