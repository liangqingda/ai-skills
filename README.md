# AI Skills

This repository stores the user-maintained Codex skills that are installed under:

```text
/Users/lqd/.codex/skills
```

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
- `review-note`
- `take-notes`

## Sync Back To Codex

After editing skills in this repository, sync them back to Codex with:

```bash
rsync -a --delete --exclude='.git/' --exclude='.DS_Store' --exclude='.system/' --exclude='.gitignore' --exclude='README.md' /Users/lqd/projects/ai-skills/ /Users/lqd/.codex/skills/
```

The `.system` skills are managed by Codex and are intentionally not stored here.
