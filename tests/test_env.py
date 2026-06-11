import os

from githubtrend.utils import load_env_file


def test_load_env_file_sets_missing_values(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    env_file = tmp_path / ".env.local"
    env_file.write_text(
        "OPENAI_API_KEY='test-value'\nOPENAI_BASE_URL=https://example.test\n# ignored\nEMPTY\n",
        encoding="utf-8",
    )

    assert load_env_file(env_file) is True
    assert os.environ["OPENAI_API_KEY"] == "test-value"
    assert os.environ["OPENAI_BASE_URL"] == "https://example.test"


def test_load_env_file_does_not_override_existing_values(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "existing")
    env_file = tmp_path / ".env.local"
    env_file.write_text("OPENAI_API_KEY=new\n", encoding="utf-8")

    load_env_file(env_file)
    assert os.environ["OPENAI_API_KEY"] == "existing"
