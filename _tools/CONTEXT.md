# Tool contract — run reproducible local release gates

## Inputs
- Reference: `../pyproject.toml`
- Reference: `../docs/release.md`

## Process
Run checks from the repository root. Scripts must not publish, change client
registration, or touch Notes unless a separate native test is explicitly enabled.

## Outputs
Ignored build/reports verdicts, build/schema.json, and dist archives.

## Check
Run `uv run python _tools/release_check.py`. Every automated gate writes check.md
with pass or fail on its first line. A failed gate stops release preparation.
