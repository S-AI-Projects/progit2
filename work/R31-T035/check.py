import json
import subprocess
import tempfile
import platform
from pathlib import Path

def git(repo, *args):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True
    )

results = {}

try:
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)

        def run(*args):
            result = git(repo, *args)
            if result.returncode:
                raise AssertionError(result.stderr)
            return result.stdout.strip()

        run("init", "-b", "main")
        run("config", "user.name", "Course Student")
        run("config", "user.email", "student@example.invalid")

        (repo / "notes.txt").write_text("alpha\n")
        run("add", "notes.txt")
        run("commit", "-m", "A")

        (repo / "notes.txt").write_text("alpha\nbeta\n")
        run("add", "notes.txt")
        run("commit", "-m", "B")

        commit_b = run("rev-parse", "HEAD")
        run("branch", "topic")

        (repo / "todo.txt").write_text("one\n")
        (repo / "release notes.txt").write_text("Release notes for v1\n")
        (repo / "sample data").mkdir()
        (repo / "sample data" / "README.txt").write_text("Sample data\n")
        (repo / "topic").write_text("This is a file, not a branch.\n")

        run("add", ".")
        run("commit", "-m", "C")

        commit_c = run("rev-parse", "HEAD")

        checks = {
            "main points to commit C": (
                run("rev-parse", "main"), commit_c
            ),
            "topic points to commit B": (
                run("rev-parse", "topic"), commit_b
            ),
            "notes.txt contains both lines": (
                run("show", "main:notes.txt"), "alpha\nbeta"
            ),
            "quoted filename works": (
                run("show", "main:release notes.txt"),
                "Release notes for v1"
            ),
            "directory with spaces works": (
                run("show", "main:sample data/README.txt"),
                "Sample data"
            ),
            "revision and filename are distinguishable": (
                run("show", "main:topic"),
                "This is a file, not a branch."
            )
        }

        for name, (actual, expected) in checks.items():
            assert actual == expected, (
                f"{name}: expected {expected!r}, got {actual!r}"
            )
            results[name] = {
                "expected": expected,
                "actual": actual,
                "passed": True
            }

    evidence = {
        "task": "R31-T035",
        "python": platform.python_version(),
        "git": subprocess.run(
            ["git", "--version"], capture_output=True, text=True
        ).stdout.strip(),
        "results": results
    }

    Path("work/R31-T035/evidence.json").write_text(
        json.dumps(evidence, indent=2)
    )

    print("ALL CHECKS PASSED")
    for name in results:
        print("PASS:", name)
    print("Evidence saved in work/R31-T035/evidence.json")

except Exception as error:
    print("CHECK FAILED:", error)
    raise SystemExit(1)
