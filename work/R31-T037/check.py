import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = []

def git(repo, *args, env=None):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True
    )

def checked(repo, *args, env=None):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=True
    ).stdout.strip()

def check(condition, description, actual):
    RESULTS.append({
        "check": description,
        "passed": bool(condition),
        "actual": str(actual)
    })
    assert condition, description

with tempfile.TemporaryDirectory() as temp:
    repo = Path(temp) / "failure-demo"
    repo.mkdir()

    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Course Student",
        "GIT_AUTHOR_EMAIL": "student@example.invalid",
        "GIT_COMMITTER_NAME": "Course Student",
        "GIT_COMMITTER_EMAIL": "student@example.invalid",
    })

    checked(repo, "init", "-b", "main", env=env)

    (repo / "notes.txt").write_text("alpha\n")
    checked(repo, "add", "notes.txt", env=env)
    checked(repo, "commit", "-m", "A: add notes", env=env)

    with (repo / "notes.txt").open("a") as f:
        f.write("beta\n")
    checked(repo, "add", "notes.txt", env=env)
    checked(repo, "commit", "-m", "B: update notes", env=env)

    checked(repo, "branch", "topic", env=env)
    (repo / "todo.txt").write_text("one\n")
    checked(repo, "add", "todo.txt", env=env)
    checked(repo, "commit", "-m", "C: add todo", env=env)

    topic_before = checked(repo, "rev-parse", "topic", env=env)
    head_before = checked(repo, "rev-parse", "HEAD", env=env)

    # Make a working-tree change but deliberately do not stage it.
    with (repo / "notes.txt").open("a") as f:
        f.write("gamma\n")

    bad = git(repo, "commit", "-m", "Update notes", env=env)

    check(
        bad.returncode != 0,
        "Commit without staging fails",
        {"returncode": bad.returncode,
         "stdout": bad.stdout, "stderr": bad.stderr}
    )

    check(
        checked(repo, "rev-parse", "HEAD", env=env) == head_before,
        "Failed commit does not move HEAD",
        checked(repo, "rev-parse", "HEAD", env=env)
    )

    check(
        checked(repo, "diff", "--name-only", env=env) == "notes.txt",
        "Change remains modified in working tree",
        checked(repo, "status", "--short", env=env)
    )

    check(
        checked(repo, "diff", "--cached", "--name-only", env=env) == "",
        "Nothing is staged after the failed commit",
        checked(repo, "diff", "--cached", "--name-only", env=env)
    )

    # Apply the smallest correction.
    checked(repo, "add", "notes.txt", env=env)
    good = git(repo, "commit", "-m", "Update notes", env=env)

    check(
        good.returncode == 0,
        "Commit succeeds after git add",
        {"returncode": good.returncode,
         "stdout": good.stdout, "stderr": good.stderr}
    )

    head_after = checked(repo, "rev-parse", "HEAD", env=env)

    check(
        head_after != head_before,
        "Successful commit moves HEAD",
        head_after
    )

    check(
        checked(repo, "status", "--porcelain", env=env) == "",
        "Working tree is clean after correction",
        checked(repo, "status", "--short", env=env)
    )

    check(
        "gamma" in checked(repo, "show", "HEAD:notes.txt", env=env),
        "New commit contains the corrected file content",
        checked(repo, "show", "HEAD:notes.txt", env=env)
    )

    check(
        checked(repo, "rev-parse", "topic", env=env) == topic_before,
        "Topic branch remains at commit B",
        topic_before
    )

    evidence = {
        "git_version": subprocess.run(
            ["git", "--version"], text=True,
            capture_output=True, check=True
        ).stdout.strip(),
        "python_version": sys.version,
        "author": "Course Student <student@example.invalid>",
        "fixture": {
            "commit_A": "notes.txt contains alpha",
            "commit_B": "notes.txt contains alpha and beta",
            "commit_C": "todo.txt contains one",
            "topic": "points to commit B"
        },
        "input": {
            "bad_command": "git commit -m 'Update notes'",
            "correction": [
                "git add notes.txt",
                "git commit -m 'Update notes'"
            ]
        },
        "expected": {
            "bad_command": "nonzero exit; HEAD unchanged; file unstaged",
            "correction": "successful commit; HEAD moves; working tree clean"
        },
        "actual": {
            "bad_return_code": bad.returncode,
            "bad_stdout": bad.stdout,
            "bad_stderr": bad.stderr,
            "corrected_return_code": good.returncode,
            "new_head": head_after
        },
        "checks": RESULTS
    }

    (ROOT / "work/R31-T037/results.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )

print(f"Passed {len(RESULTS)} checks.")
print("Evidence saved in work/R31-T037/results.json")
print("ALL CHECKS PASSED")
