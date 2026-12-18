# Project instructions for Claude Code

This folder is a lab in Phil Carpenter's `sa-skills-labs` portfolio. Data is synthetic (`labs/sql/data`).

## Conventions
- Python 3.12, type hints, `pytest -q` must pass before you say a change is done.
- Tools in `agent/tools.py` return JSON-serialisable dicts; errors are returned as `{"error": ...}`, not raised.
- Anything that writes (drafts, sends) goes in `WRITE_TOOLS` and must stay behind human approval.
- Never print or log contact emails or names.

## Useful commands
- `pytest -q` – offline tests (fake Claude client)
- `python -m agent.cli "<question>"` – real run, needs `ANTHROPIC_API_KEY`
- `python skills/campaign-postmortem/scripts/campaign_stats.py --brand 1`
