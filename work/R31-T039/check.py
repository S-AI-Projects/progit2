import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "book/01-introduction/sections/about-version-control.asc"
RESULTS = []

def run(repo, *args):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True
    )

def git(repo, *args):
    result = run(repo, *args)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: git {' '.join(args)}\n{result.stderr}"
        )
    return result.stdout.strip()

def check(condition, description, actual):
    RESULTS.append({
        "check": description,
        "passed": bool(condition),
        "actual": str(actual)
    })
    assert condition, description

with tempfile.TemporaryDirectory(prefix="R31-T039-") as temp:
    repo = Path(temp) / "version-control-demo"
    repo.mkdir()

    git(repo, "init", "-b", "main")
    git(repo, "config", "--local", "user.name", "Course Student")
    git(repo, "config", "--local", "user.email",
        "student@example.invalid")

    # Verify repository and setup prerequisites.
    check(
        git(repo, "rev-parse", "--is-inside-work-tree") == "true",
        "Repository is initialized",
        git(repo, "rev-parse", "--show-toplevel")
    )
    check(
        git(repo, "branch", "--show-current") == "main",
        "Current branch is main",
        git(repo, "branch", "--show-current")
    )
    check(
        git(repo, "config", "--local", "user.name") == "Course Student",
        "Local author name is configured",
        git(repo, "config", "--local", "user.name")
    )
    check(
        git(repo, "config", "--local", "user.email")
        == "student@example.invalid",
        "Local author email is configured",
        git(repo, "config", "--local", "user.email")
    )

    # Commit A: create notes.txt with alpha.
    (repo / "notes.txt").write_text("alpha\n")
    git(repo, "add", "notes.txt")

    check(
        "A  notes.txt" in git(repo, "status", "--short"),
        "New file is staged before the first commit",
        git(repo, "status", "--short")
    )

    git(repo, "commit", "-m", "A: add notes")

    commit_a = git(repo, "rev-parse", "HEAD")

    check(
        git(repo, "show", "HEAD:notes.txt") == "alpha",
        "Commit A contains alpha",
        git(repo, "show", "HEAD:notes.txt")
    )

    # Commit B: append beta and create topic at B.
    with (repo / "notes.txt").open("a") as f:
        f.write("beta\n")

    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "B: update notes")
    commit_b = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "topic")

    check(
        git(repo, "show", "HEAD:notes.txt") == "alpha\nbeta",
        "Commit B contains alpha and beta",
        git(repo, "show", "HEAD:notes.txt")
    )
    check(
        git(repo, "rev-parse", "topic") == commit_b,
        "Topic branch points to commit B",
        git(repo, "rev-parse", "topic")
    )

    # Commit C: add todo.txt.
    (repo / "todo.txt").write_text("one\n")
    git(repo, "add", "todo.txt")
    git(repo, "commit", "-m", "C: add todo")
    commit_c = git(repo, "rev-parse", "HEAD")

    check(
        git(repo, "branch", "--show-current") == "main",
        "Current branch remains main",
        git(repo, "branch", "--show-current")
    )
    check(
        git(repo, "rev-parse", "HEAD") == commit_c,
        "HEAD points to commit C",
        commit_c
    )
    check(
        commit_a != commit_b != commit_c,
        "Three distinct commits were created",
        [commit_a, commit_b, commit_c]
    )
    check(
        git(repo, "rev-list", "--count", "HEAD") == "3",
        "Repository contains three commits",
        git(repo, "rev-list", "--count", "HEAD")
    )
    check(
        git(repo, "rev-parse", "HEAD^") == commit_b,
        "Commit C has commit B as its parent",
        git(repo, "rev-parse", "HEAD^")
    )
    check(
        git(repo, "rev-parse", "topic") == commit_b,
        "Topic still points to commit B after C",
        git(repo, "rev-parse", "topic")
    )
    check(
        git(repo, "show", "HEAD:todo.txt") == "one",
        "Commit C contains todo.txt",
        git(repo, "show", "HEAD:todo.txt")
    )
    check(
        git(repo, "status", "--porcelain") == "",
        "Working tree is clean after commits",
        git(repo, "status", "--short")
    )
    check(
        git(repo, "config", "--local", "user.name") == "Course Student",
        "Author configuration remains local to the fixture",
        git(repo, "config", "--local", "user.name")
    )

    # Ensure the guide documents all required prerequisites.
    guide = GUIDE.read_text()
    required = [
        "git rev-parse --show-toplevel",
        "git branch --show-current",
        "git status --short",
        "git add notes.txt",
        "git config --local user.name",
        "git config --local user.email",
        "git init -b main",
        "git commit -m"
    ]

    for item in required:
        check(
            item in guide,
            f"Guide documents: {item}",
            item in guide
        )

    evidence = {
        "guide": str(GUIDE.relative_to(ROOT)),
        "git_version": subprocess.run(
            ["git", "--version"],
            text=True, capture_output=True, check=True
        ).stdout.strip(),
        "python_version": sys.version,
        "inputs": {
            "commit_A": "notes.txt = alpha",
            "commit_B": "append beta",
            "commit_C": "todo.txt = one",
            "topic": "created at commit B",
            "author": "Course Student <student@example.invalid>"
        },
        "expected": {
            "branch": "main",
            "main": "commit C",
            "topic": "commit B",
            "working_tree": "clean"
        },
        "actual": {
            "commit_A": commit_a,
            "commit_B": commit_b,
            "commit_C": commit_c,
            "topic": git(repo, "rev-parse", "topic"),
            "status": git(repo, "status", "--short")
        },
        "checks": RESULTS
    }

    (ROOT / "work/R31-T039/results.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )

    (ROOT / "work/R31-T039/README.md").write_text(
        "# R31-T039 evidence\n\n"
        "Run `python3 work/R31-T039/check.py` from the repository root.\n\n"
        "The checker creates a temporary repository, verifies local author "
        "configuration, branch, staging, three commits, topic branch "
        "position, file contents and clean status. It also checks that "
        "the guide documents all prerequisites.\n"
    )

print(f"Passed {len(RESULTS)} checks.")
print("Evidence saved in work/R31-T039/results.json")
print("ALL CHECKS PASSED")
