@AGENTS.md

## Working notes for Claude Code
- The prioritised MVP backlog lives in [docs/MVP_PLAN.md](docs/MVP_PLAN.md); task status lives in [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).
- Delegate to the specialist subagents in `.claude/agents/` and keep the implement → QA → security review order for every change.
- Local checks: `DATABASE_URL=sqlite:///qa_local.sqlite3 DEBUG=True SECRET_KEY=<throwaway> python manage.py test`, and in `frontend/`: `npm run typecheck && npm run lint && npm run build`.
