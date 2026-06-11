# GitHubTrend

把 GitHub Trending 上比较火的仓库自动整理成中文 X/Twitter 草稿。

第一版是半自动内容流水线：

- 抓取 GitHub Trending
- 补充 GitHub 仓库元数据和 README
- 按热度、增长、项目完整度打分
- 生成中文长推文草稿、thread 草稿、信息卡 PNG
- 用 SQLite 记录历史，避免重复写同一个仓库

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[ai,test]"
cp config.example.yaml config.yaml
```

如果要启用 AI 写作，设置：

```bash
export OPENAI_API_KEY="sk-..."
```

也可以在项目根目录创建 `.env.local`：

```bash
OPENAI_API_KEY=sk-...
```

如果使用 NewAPI / One API 等 OpenAI 兼容中转站，再加上：

```bash
OPENAI_BASE_URL=https://your-openai-compatible-endpoint
```

没有 `OPENAI_API_KEY` 也可以运行，会使用本地模板生成草稿。

如果 GitHub API 请求遇到限流，建议设置：

```bash
export GITHUB_TOKEN="github_pat_..."
```

## 使用

生成今日草稿：

```bash
python -m githubtrend.main run --language python --top 3
```

只抓取并入库：

```bash
python -m githubtrend.main fetch --language typescript
```

查看候选项目：

```bash
python -m githubtrend.main rank --limit 10
```

输出会保存在：

```text
drafts/YYYY-MM-DD-owner-repo/
  draft.md
  thread.md
  card.png
  source.json
```

## 配置

编辑 `config.yaml`：

- `languages`：默认抓取语言
- `topic_keywords`：偏好的主题关键词
- `blocked_repos`：不想写的仓库
- `writer.model`：OpenAI 模型名

## 定时运行

可以用 cron 每天跑一次：

```cron
0 9 * * * cd /Users/weidongguo/Documents/GithubTrend && . .venv/bin/activate && python -m githubtrend.main run --top 3
```
