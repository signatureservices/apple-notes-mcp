"""Check the small catalog and exact-input contracts without loading all content."""

from pathlib import Path

root = Path(__file__).resolve().parents[1]
assert len((root / "AGENTS.md").read_text().splitlines()) < 60
assert (root / "CLAUDE.md").read_text().strip() == "@AGENTS.md"
for folder in ("", "src", "tests", "docs", "_tools", "_templates"):
    path = root / folder / "CONTEXT.md"
    text = path.read_text()
    for heading in ("## Inputs", "## Process", "## Outputs", "## Check"):
        assert heading in text, f"{path}: missing {heading}"
    assert len(text) < 32000, "Contract exceeds approximate 8,000-token budget"
assert not list(root.glob("_index.md")), "Do not hand-maintain a duplicate index"
print("PASS: small root catalog, one-line Claude pointer, exact-input contracts, bounded context.")
