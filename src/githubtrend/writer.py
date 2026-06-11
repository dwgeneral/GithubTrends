from __future__ import annotations

import json
import os
from typing import Any

from .config import WriterConfig
from .models import DraftBundle, RepoCandidate
from .utils import clean_markdown_inline, truncate_text


SYSTEM_PROMPT = """你是一个中文科技内容作者，擅长把 GitHub 开源项目写成适合 X/Twitter 发布的发现帖。
风格要求：
- 像朋友发现了一个好工具后直接推荐，克制但有兴奋感
- 不夸大，不编造 README 和元数据里没有的信息
- 结构清晰，短句多，适合移动端阅读
- 输出中文，保留项目名、英文术语和 GitHub 链接
"""


def generate_draft(repo: RepoCandidate, brief: dict[str, Any], config: WriterConfig) -> DraftBundle:
    if os.getenv("OPENAI_API_KEY"):
        try:
            return _generate_with_openai(repo, brief, config)
        except Exception as exc:  # noqa: BLE001
            fallback = _generate_template(repo, brief)
            fallback.draft += f"\n\n> AI 写作调用失败，已使用本地模板：{_summarize_error(exc)}\n"
            return fallback
    return _generate_template(repo, brief)


def _generate_with_openai(repo: RepoCandidate, brief: dict[str, Any], config: WriterConfig) -> DraftBundle:
    from openai import OpenAI

    client_kwargs = {}
    if os.getenv("OPENAI_BASE_URL"):
        client_kwargs["base_url"] = os.environ["OPENAI_BASE_URL"]
    client = OpenAI(**client_kwargs)
    prompt = f"""
请基于下面的 GitHub 仓库信息，生成一个中文 X/Twitter 开源项目介绍帖。

要求输出 JSON：
{{
  "title": "一句话标题",
  "draft": "适合直接发布的长文",
  "thread": "8-12 条 thread，用编号分隔",
  "bullets": ["用于配图的信息点 1", "信息点 2", "信息点 3", "信息点 4"]
}}

参考结构：
1. 第一段：项目名，一个能让谁完成什么事的开源工具
2. 第二段：安装/使用后能做什么
3. 列出支持场景或亮点
4. 给 GitHub 链接
5. 强调门槛、适用人群、为什么值得试

仓库信息：
{json.dumps(brief, ensure_ascii=False, indent=2)}
"""
    response = client.chat.completions.create(
        model=config.model,
        temperature=config.temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    data = json.loads(content)
    return DraftBundle(
        title=str(data.get("title") or repo.repo),
        draft=str(data.get("draft") or ""),
        thread=str(data.get("thread") or ""),
        bullets=[str(item) for item in data.get("bullets", [])][:6],
    )


def _generate_template(repo: RepoCandidate, brief: dict[str, Any]) -> DraftBundle:
    features = [clean_markdown_inline(str(item)) for item in brief.get("features", [])][:5]
    if not features:
        features = [clean_markdown_inline(str(item)) for item in brief.get("summary_source", [])][:4]
    if not features:
        features = [
            repo.description or f"{repo.repo} 是一个最近登上 GitHub Trending 的开源项目",
            "README 信息可以继续人工补充和校对",
        ]

    what = repo.description or "一个最近在 GitHub Trending 上升很快的开源项目"
    title = f"{repo.name}，{truncate_text(what, 52)}"
    feature_lines = "\n".join(f"- {truncate_text(item, 90)}" for item in features[:5])
    topic_line = "、".join(repo.topics[:8]) if repo.topics else repo.language or "开源工具"
    reasons = "\n".join(f"- {item}" for item in repo.score_reasons[:5]) or "- 最近出现在 GitHub Trending"
    stats = f"{repo.stars:,} stars"
    if repo.stars_today:
        stats += f"，今日新增约 {repo.stars_today:,} stars"

    draft = f"""{repo.name}，{what}

这是一个最近出现在 GitHub Trending 的开源项目，适合关注 {topic_line} 的开发者看看。

它比较值得注意的地方：

{feature_lines}

GitHub：{repo.url}

目前 {stats}，{repo.forks:,} forks。

我会关注它主要因为：

{reasons}

如果你正在做相关方向，可以先收藏一下 README，看看它的 examples 和安装方式。"""

    thread_items = [
        f"1/ {repo.name} 是一个最近在 GitHub Trending 上升很快的项目。\n\n{what}",
        f"2/ GitHub：{repo.url}\n\n目前 {stats}，{repo.forks:,} forks。",
        "3/ 它的几个看点：\n" + "\n".join(f"- {truncate_text(item, 70)}" for item in features[:4]),
        "4/ 适合人群：\n- 关注这个方向的开发者\n- 想找新工具/新项目的人\n- 想研究开源产品思路的人",
        "5/ 我的建议：先看 README 和 examples。如果项目和你的工作流匹配，再尝试本地跑起来。",
    ]
    return DraftBundle(title=title, draft=draft, thread="\n\n".join(thread_items), bullets=features[:6])


def _summarize_error(exc: Exception) -> str:
    message = str(exc)
    if "insufficient_quota" in message:
        return "OpenAI API quota 不足或项目未启用计费"
    if "Incorrect API key" in message or "invalid_api_key" in message:
        return "OPENAI_API_KEY 无效"
    if "404" in message and "model" in message.lower():
        return "当前 API 服务不支持配置的模型，请检查 writer.model"
    if "429" in message:
        return "OpenAI API 速率限制或额度不足"
    return exc.__class__.__name__
