import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = []

def run(repo, *args, capture=True):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=capture,
        check=True
    ).stdout.strip()

def make_repo(path):
    path.mkdir()
    run(path, "init", "-b", "main")
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Course Student",
        "GIT_AUTHOR_EMAIL": "student@example.invalid",
        "GIT_COMMITTER_NAME": "Course Student",
        "GIT_COMMITTER_EMAIL": "student@example.invalid",
    })

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=path, env=env,
            text=True, capture_output=True, check=True
        ).stdout.strip()

    (path / "notes.txt").write_text("alpha\n")
    git("add", "notes.txt")
    git("commit", "-m", "A: add notes")

    with (path / "notes.txt").open("a") as f:
        f.write("beta\n")
    git("add", "notes.txt")
    git("commit", "-m", "B: update notes")
    git("branch", "topic")

    (path / "todo.txt").write_text("one\n")
    git("add", "todo.txt")
    git("commit", "-m", "C: add todo")

    return git

def check(condition, message):
    RESULTS.append({"check": message, "passed": bool(condition)})
    assert condition, message

with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    hash_repo = base / "hash-workflow"
    add_repo = base / "add-workflow"

    hash_git = make_repo(hash_repo)
    add_git = make_repo(add_repo)

    for repo in (hash_repo, add_repo):
        (repo / "comparison.txt").write_text("same content\n")

    hash_oid = hash_git("hash-object", "-w", "comparison.txt")
    add_git("add", "comparison.txt")
    add_oid = add_git("hash-object", "comparison.txt")

    check(hash_oid == add_oid, "Both workflows produce the same blob ID")
    check(
        hash_git("cat-file", "-t", hash_oid) == "blob",
        "hash-object creates a readable blob object"
    )
    check(
        hash_git("ls-files", "--error-unmatch", "comparison.txt") == "",
        "hash-object does not stage the file"
    ) if False else check(
        "comparison.txt" not in hash_git("ls-files").splitlines(),
        "hash-object leaves the index unchanged"
    )
    check(
        "comparison.txt" in add_git("ls-files").splitlines(),
        "git add places the file in the index"
    )
    check(
        "?? comparison.txt" in hash_git("status", "--short"),
        "hash-object leaves the file untracked"
    )
    check(
        "A  comparison.txt" in add_git("status", "--short"),
        "git add stages the new file"
    )
    check(
        hash_git("rev-parse", "HEAD") == add_git("rev-parse", "HEAD"),
        "Both workflows keep the same HEAD commit"
    )
    check(
        hash_git("rev-parse", "topic") == add_git("rev-parse", "topic"),
        "Both fixtures keep topic at commit B"
    )
    check(
        (hash_repo / "comparison.txt").read_text()
        == (add_repo / "comparison.txt").read_text(),
        "Both working-tree files contain identical content"
    )

    evidence = {
        "git_version": subprocess.run(
            ["git", "--version"], text=True, capture_output=True, check=True
        ).stdout.strip(),
        "python_version": os.sys.version,
        "hash_object_blob_id": hash_oid,
        "git_add_blob_id": add_oid,
        "hash_object_status": hash_git("status", "--short"),
        "git_add_status": add_git("status", "--short"),
        "checks": RESULTS,
    }

    (ROOT / "work/R31-T036/results.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )

print(f"Passed {len(RESULTS)} checks.")
print("Evidence saved to work/R31-T036/results.json")
print("ALL CHECKS PASSED")
