"""Change gate: reuse successful verification on identical test-relevant trees.
A green gate-only run inherits the verified evidence of its prior green run;
a failed, cancelled, unavailable or changed comparison cannot suppress tests.
Uses only Git metadata and read-only Actions run history.
"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{40}\Z")
TRUSTED_EVENTS = {"push", "schedule", "workflow_dispatch"}


def relevant(path):
    # Research narrative is not loaded by current tests. Markdown fixtures in
    # tests/ or other code trees, machine-readable report pins, and all other
    # files remain relevant. Revisit exclusions if tests start reading docs.
    return not (path.endswith(".md") and ("/" not in path or path.startswith("reports/")))


def choose(runs, head, changed, *, force=False, event="schedule"):
    if force or event == "pull_request":
        return True, "explicit full verification or pull request", None
    previous = next((r for r in runs if r.get("event") in TRUSTED_EVENTS), None)
    if not previous or previous.get("conclusion") != "success":
        return True, "no latest successful main verification", None
    sha = previous.get("head_sha", "")
    if not SHA.fullmatch(sha):
        return True, "prior commit unavailable", None
    paths = changed(sha, head)
    if paths is None:
        return True, "prior tree unavailable", previous.get("id")
    if any(relevant(p) for p in paths):
        return True, "test-relevant content changed", previous.get("id")
    return False, "unchanged test-relevant content; reuse verified run", previous.get("id")


def git_changed(old, new):
    if not SHA.fullmatch(old) or not SHA.fullmatch(new):
        raise ValueError("invalid SHA")
    result = subprocess.run(["git", "diff", "--name-only", "-z", "--no-renames", old, new], capture_output=True)
    if result.returncode:
        return None
    return [p.decode("utf-8", errors="surrogateescape") for p in result.stdout.split(b"\0") if p]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workflow", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--event", required=True)
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if not SHA.fullmatch(head):
        raise ValueError("invalid head")
    if a.force or a.event == "pull_request":
        runs = []
    else:
        response = subprocess.check_output([
            "gh", "api", "--method", "GET",
            f"repos/{a.repo}/actions/workflows/{a.workflow}/runs",
            "-f", f"branch={a.branch}", "-f", "status=completed", "-f", "per_page=20",
        ], text=True)
        runs = json.loads(response)["workflow_runs"]
        # Defensive filtering: unknown or partial history must not create a pass.
        runs = [r for r in runs if r.get("status") == "completed"
                and r.get("head_branch") == a.branch
                and str(r.get("id")) != os.environ.get("GITHUB_RUN_ID")]
    needed, reason, previous = choose(runs, head, git_changed, force=a.force, event=a.event)
    decision = {"run_full": needed, "reason": reason, "head": head, "prior_run": previous}
    print(json.dumps(decision))
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
        f.write(f"run_full={str(needed).lower()}\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as f:
        f.write(f"### Verification gate\n{reason}.\n\nHead: `{head}`\n\nPrior run: {previous or 'none'}\n")


if __name__ == "__main__":
    main()
