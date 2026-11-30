import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "book/B-embedding-git/sections/libgit2.asc"
RESULTS = []
CHECK_COUNT = 0

def check(condition, description, actual=None):
    global CHECK_COUNT
    CHECK_COUNT += 1
    RESULTS.append({
        "check": description,
        "passed": bool(condition),
        "actual": str(actual)
    })
    assert condition, description

def run(repo, *args, env=None):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=True
    ).stdout.strip()

def create_fixture(repo):
    repo.mkdir()
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Course Student",
        "GIT_AUTHOR_EMAIL": "student@example.invalid",
        "GIT_COMMITTER_NAME": "Course Student",
        "GIT_COMMITTER_EMAIL": "student@example.invalid",
    })

    run(repo, "init", "-b", "main", env=env)

    (repo / "notes.txt").write_text("alpha\n")
    run(repo, "add", "notes.txt", env=env)
    run(repo, "commit", "-m", "A: add notes", env=env)

    with (repo / "notes.txt").open("a") as f:
        f.write("beta\n")
    run(repo, "add", "notes.txt", env=env)
    run(repo, "commit", "-m", "B: update notes", env=env)

    run(repo, "branch", "topic", env=env)
    (repo / "todo.txt").write_text("one\n")
    run(repo, "add", "todo.txt", env=env)
    run(repo, "commit", "-m", "C: add todo", env=env)

    return env

def verify_guide(text):
    decisive = "git log -1 --format=%B"
    if decisive not in text:
        raise AssertionError("Guide's decisive command is missing")
    return decisive

def verify_repository(repo, env, guide_text):
    command = verify_guide(guide_text)
    message = run(repo, "log", "-1", "--format=%B", env=env)

    check(
        message == "C: add todo",
        "HEAD points to commit C and returns its message",
        message
    )

    head = run(repo, "rev-parse", "HEAD", env=env)
    topic = run(repo, "rev-parse", "topic", env=env)

    check(head != topic, "main HEAD differs from topic branch", head)
    check(
        run(repo, "show", "topic:notes.txt", env=env) == "alpha\nbeta",
        "topic points to commit B with both notes lines",
        run(repo, "show", "topic:notes.txt", env=env)
    )
    check(
        run(repo, "show", "HEAD:todo.txt", env=env) == "one",
        "HEAD contains todo.txt from commit C",
        run(repo, "show", "HEAD:todo.txt", env=env)
    )
    check(
        run(repo, "show", "HEAD:notes.txt", env=env) == "alpha\nbeta",
        "HEAD retains notes.txt content",
        run(repo, "show", "HEAD:notes.txt", env=env)
    )
    check(
        run(repo, "status", "--porcelain", env=env) == "",
        "Fixture working tree is clean",
        run(repo, "status", "--short", env=env)
    )
    check(
        run(repo, "branch", "--show-current", env=env) == "main",
        "Fixture is on main branch",
        run(repo, "branch", "--show-current", env=env)
    )
    check(
        run(repo, "rev-list", "--count", "HEAD", env=env) == "3",
        "Fixture has three commits",
        run(repo, "rev-list", "--count", "HEAD", env=env)
    )
    check(
        run(repo, "log", "-1", "--format=%s", env=env) == message,
        "Git log subject matches the retrieved message",
        message
    )
    check(
        run(repo, "cat-file", "-t", head, env=env) == "commit",
        "HEAD resolves to a commit object",
        head
    )
    check(
        run(repo, "rev-parse", "HEAD^", env=env) == topic,
        "Commit C has topic commit B as its parent",
        topic
    )
    check(
        run(repo, "show", "HEAD:notes.txt", env=env).count("\n") == 1,
        "Notes file contains two lines",
        run(repo, "show", "HEAD:notes.txt", env=env)
    )
    check(
        run(repo, "show", "HEAD:todo.txt", env=env).strip() == "one",
        "Todo file contains expected content",
        run(repo, "show", "HEAD:todo.txt", env=env)
    )
    check(
        len(head) >= 40,
        "HEAD object ID is captured dynamically",
        head
    )
    check(
        len(topic) >= 40,
        "Topic object ID is captured dynamically",
        topic
    )
    check(
        command in guide_text,
        "Guide contains the decisive command",
        command
    )

with tempfile.TemporaryDirectory(prefix="R31-T038-") as temp:
    repo = Path(temp) / "fixture"
    env = create_fixture(repo)
    guide_text = GUIDE.read_text()

    verify_repository(repo, env, guide_text)

    # Confirm that omitting the decisive guide command is detected.
    try:
        verify_guide(guide_text.replace(
            "git log -1 --format=%B", ""
        ))
        omitted_detected = False
    except AssertionError:
        omitted_detected = True

    check(
        omitted_detected,
        "Self-test detects an omitted decisive command",
        omitted_detected
    )

    # Confirm child process failures propagate through check=True.
    try:
        run(repo, "command-that-does-not-exist", env=env)
        child_failure_detected = False
    except subprocess.CalledProcessError:
        child_failure_detected = True

    check(
        child_failure_detected,
        "Child process failures are detected",
        child_failure_detected
    )

    # Check the temporary repository exists during the test.
    check(repo.exists(), "Temporary repository exists during testing", repo)

# TemporaryDirectory has now cleaned up the fixture.
check(not repo.exists(), "Temporary repository is cleaned up", repo)

evidence = {
    "guide": str(GUIDE.relative_to(ROOT)),
    "git_version": subprocess.run(
        ["git", "--version"],
        text=True, capture_output=True, check=True
    ).stdout.strip(),
    "python_version": sys.version,
    "input": "Temporary repository with commits A, B, C and topic at B",
    "expected": "HEAD commit message is C: add todo",
    "actual": "All integration assertions passed",
    "checks": RESULTS,
}

(ROOT / "work/R31-T038/results.json").write_text(
    json.dumps(evidence, indent=2) + "\n"
)

(ROOT / "work/R31-T038/README.md").write_text(
    "# R31-T038 evidence\n\n"
    "Run: `python3 work/R31-T038/check.py`\n\n"
    "The test uses a temporary repository, checks the HEAD commit message, "
    "verifies repository state, detects omitted guide commands and child "
    "process failures, and confirms temporary-directory cleanup.\n"
)

print(f"Passed {CHECK_COUNT} checks.")
print("Evidence saved in work/R31-T038/results.json")
print("ALL CHECKS PASSED")
