"""Run release gates, stopping at failure. Never publishes or touches Notes."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
REPORTS = ROOT / "build/reports"


def gate(name, command, cwd=ROOT):
    folder = REPORTS / name
    folder.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (folder / "output.txt").write_bytes(result.stdout)
    verdict = "pass" if result.returncode == 0 else "fail: command exited " + str(result.returncode)
    (folder / "check.md").write_text(verdict + "\n\n" + name + "\n")
    print(name + ": " + verdict, flush=True)
    if result.returncode:
        (REPORTS / "check.md").write_text("fail: " + name + "\n")
        sys.stdout.buffer.write(result.stdout[-12000:])
        raise SystemExit(result.returncode)


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "check.md").write_text("fail: checks still running\n")
    py = sys.executable
    gate("lint", [py, "-m", "ruff", "check", "."])
    gate("tests", [py, "-m", "pytest", "-q"])
    gate("links", [py, "-I", "_tools/links.py", "--skip", "build", "dist"])
    gate("walk", [py, "-I", "_tools/walk.py"])
    gate("source-scan", [py, "_tools/check_public_tree.py"])
    gate("schema", [py, "_tools/export_schema.py"])
    gate("build", ["uv", "build", "--no-sources"])
    archives = sorted((ROOT / "dist").glob("*.whl")) + sorted((ROOT / "dist").glob("*.tar.gz"))
    gate("metadata", [py, "-m", "twine", "check", *[str(p) for p in archives]])
    gate("archive-scan", [py, "_tools/check_public_tree.py", "--archives"])
    with tempfile.TemporaryDirectory(prefix="notes-wheel-check-") as directory:
        tmp = Path(directory)
        gate("wheel-env", ["uv", "venv", "--python", py, str(tmp / "venv")])
        interpreter = tmp / "venv/bin/python"
        wheel = next((ROOT / "dist").glob("*.whl"))
        gate("wheel-install", ["uv", "pip", "install", "--python", str(interpreter), str(wheel)])
        gate("wheel-smoke", [str(interpreter), str(ROOT / "_tools/wheel_smoke.py")], cwd=tmp)
    checksums = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in archives}
    (REPORTS / "artifact-sha256.json").write_text(json.dumps(checksums, indent=2) + "\n")
    (REPORTS / "check.md").write_text(
        "pass\n\nAutomated release gates passed. Native/client acceptance and publication approval are separate.\n"
    )


if __name__ == "__main__":
    main()
