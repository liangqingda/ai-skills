# AI Skills

用户自建 Skill 的唯一源码仓库。所有自定义 Skill 都放这里，宿主目录只放指向本仓库的软链接。

## Skills

- `best-docs`
- `best-markdown-editing`
- `best-nodejs-code`
- `best-postgres-practices`
- `best-react-code`
- `best-ui-interactions`
- `find-skills`
- `frontend-design`
- `generate-express-service-repo`
- `generate-zod-schema-repo`
- `gov-job-screening`
- `review-note`
- `take-notes`

## 安装方式：软链接，不复制

新建或修改 Skill 后，只在宿主目录建/保留软链接：

```bash
# 豆包（Doubao）
ln -sfn /Users/lqd/projects/ai-skills/<skill-name> \
  "/Users/lqd/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills/<skill-name>"

# Codex
ln -sfn /Users/lqd/projects/ai-skills/<skill-name> /Users/lqd/.codex/skills/<skill-name>
```

不要在宿主目录里放实体副本：副本会和源码分叉，改一份忘一份。

## 约定

- 新增自定义 Skill 一律在本仓库创建，再软链到宿主目录；宿主目录里的实体目录视为待迁移项。
- 仅属于某个项目的 Skill 留在该项目仓库（如 `study-fullstack/.agents/skills/study-demo`），用软链挂到宿主目录，不进本仓库。
- `.system` 等宿主内置 Skill 由宿主管理，不进本仓库。
- 本项目可用 `git status` 确认改动只含本次任务涉及的文件。
