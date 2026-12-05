"""Scan the exact Git index and distribution member bytes; no publication."""

import argparse
import re
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

ALLOWED_ROOT = {
    "AGENTS.md",
    "CLAUDE.md",
    "CONTEXT.md",
    "README.md",
    "LICENSE",
    "NOTICE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "pyproject.toml",
    "uv.lock",
    ".gitignore",
}
ALLOWED_DIR = {"src", "tests", "docs", "_tools", "_templates", ".github"}
BAD_PARTS = {".venv", "__pycache__", ".codex", ".claude", "node_modules", ".env"}
PATTERNS = [
    re.compile(rb"/(?:Users|home)/[A-Za-z0-9_.-]+/"),
    re.compile(rb"x-coredata://[0-9A-Fa-f-]{32,}"),
    re.compile(rb"codex://threads/[0-9A-Fa-f-]{32,}"),
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}"),
]


def check(name, data):
    parts = PurePosixPath(name).parts
    assert not any(p in BAD_PARTS for p in parts), f"Forbidden member: {name}"
    assert ".." not in parts and not name.startswith("/"), f"Unsafe member: {name}"
    assert not name.endswith((".pyc", ".wav", ".audio", ".sqlite", ".db", ".dylib")), name
    for pattern in PATTERNS:
        assert not pattern.search(data), f"Private content pattern in {name}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archives", action="store_true")
    args = parser.parse_args()
    if args.archives:
        archives = list(Path("dist").glob("*.whl")) + list(Path("dist").glob("*.tar.gz"))
        assert len(archives) == 2, "Expected one wheel and one source archive"
        for path in archives:
            members = {}
            if path.suffix == ".whl":
                with zipfile.ZipFile(path) as archive:
                    members = {
                        n: archive.read(n) for n in archive.namelist() if not n.endswith("/")
                    }
            else:
                with tarfile.open(path) as archive:
                    for member in archive.getmembers():
                        assert not member.issym() and not member.islnk(), "Archive link not allowed"
                        if member.isfile():
                            members[member.name] = archive.extractfile(member).read()
            for name, data in members.items():
                check(name, data)
            for resource in ("notes.js", "editor.swift"):
                assert any(n.endswith("mcp_apple_notes_direct/" + resource) for n in members), (
                    resource
                )
            assert any(n.endswith("LICENSE") for n in members), "Missing project license"
            assert any(n.endswith("NOTICE") for n in members), "Missing third-party notice"
            print(f"PASS: {path.name}, {len(members)} members")
    else:
        names = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
        names = [n for n in names if n]
        assert names, "Git index is empty; stage reviewed source first"
        folded = set()
        for name in names:
            parts = PurePosixPath(name).parts
            assert name in ALLOWED_ROOT or parts[0] in ALLOWED_DIR, f"Unapproved path: {name}"
            assert name.casefold() not in folded, f"Case-folded collision: {name}"
            folded.add(name.casefold())
            assert not Path(name).is_symlink(), f"Symlink not allowed: {name}"
            data = subprocess.check_output(["git", "show", ":" + name])
            check(name, data)
            assert data == Path(name).read_bytes(), f"Unstaged change: {name}"
        print(f"PASS: {len(names)} staged files, allowlist and content scan")


if __name__ == "__main__":
    main()
