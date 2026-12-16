# AI Skills

用户自建 Skill 的唯一源码仓库。所有自定义 Skill 都放这里，宿主目录只放指向本仓库的软链接。

## Skills

Skill 清单以仓库一级目录中的 `SKILL.md` 为准。

## 共享软链同步

Codex、Claude Code 和豆包共用本仓库的 Skill 源码。各宿主发现目录只保存软链。同步范围为本仓库下含 `SKILL.md` 的一级目录。

```bash
# 预览变更
python3 scripts/sync_host_skills.py
# 同步新增和删除
python3 scripts/sync_host_skills.py --apply
# 检查是否一致
python3 scripts/sync_host_skills.py --check
```

本机可安装 Git 钩子，使提交、切换分支和合并后自动同步

```bash
sh scripts/install-skill-sync-hooks.sh
```

已有同名钩子时安装器会停止，保留原钩子。同步遇到同名实体目录或指向其他来源的软链时会报错并保留原文件。删除仅清理指向本仓库同名目录的软链。其他来源的 Skill 不在同步范围内。

## 约定

- 新增自定义 Skill 一律在本仓库创建，再软链到宿主目录；宿主目录里的实体目录视为待迁移项。
- 仅属于某个项目的 Skill 留在该项目仓库（如 `study-fullstack/.agents/skills/study-demo`），用软链挂到宿主目录，不进本仓库。
- `.system` 等宿主内置 Skill 由宿主管理，不进本仓库。
- 本项目可用 `git status` 确认改动只含本次任务涉及的文件。
