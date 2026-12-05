---
status: maintained
---
# Repository contract — maintain a local Notes connector

## Inputs
- Reference: `pyproject.toml`
- Reference: `docs/architecture.md`
- Reference: `docs/release.md`

## Process
Use the root router to load only the contract relevant to the task. Source,
tests, docs, and templates are the factory. Ignored build reports and packages
are run products. Keep installed client deployments outside this repository.

This is a deliberately thin ICM catalog with a release sequence, not a system-map
vault. Conventional Python folder names replace numbered source stages; order
matters only in the release checklist. Stable references stay near their code
instead of a duplicate _shared shelf. Child test folders share tests/CONTEXT.md;
client documents share docs/CONTEXT.md. These are intentional ICM adaptations.

## Outputs
Reviewed source and local distribution archives; no automatic publication.

## Check
Run `uv run python _tools/release_check.py`. Read each generated check.md under
build/reports. Publication requires a separate owner decision even when checks pass.
