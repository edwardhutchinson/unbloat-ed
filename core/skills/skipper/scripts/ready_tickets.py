#!/usr/bin/env python3
"""List open GitHub issues as READY, WAITING or SKIPPED for a skipper run.

An open blocker counts as cleared if the run branch has a commit with the
trailer "Lands: #N". Read-only. Run inside the repo; needs an authenticated gh.
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

NEEDS_USER = {"needs-triage", "needs-info", "ready-for-human", "wontfix"}
READY = "ready-for-agent"


def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"error: {' '.join(cmd)}\n{p.stderr.strip()}")
    return p.stdout


def pages(path):
    return [x for page in json.loads(run("gh", "api", "--paginate", "--slurp", path)) for x in page]


def text_blockers(body, own):
    """Issue numbers under a 'Blocked by' heading, for repos without native links."""
    m = re.search(r"^#+\s*Blocked by\s*$(.*?)(?=^#|\Z)", body or "", re.M | re.S | re.I)
    return {int(n) for n in re.findall(r"(?<![\w/])#(\d+)", m.group(1))} - {own} if m else set()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-branch", required=True)
    ap.add_argument("--base", required=True, help="branch the run branch started from")
    a = ap.parse_args()

    log = run("git", "log", "--format=%B", f"{a.base}..{a.run_branch}")
    landed = {int(n) for n in re.findall(r"^Lands: #(\d+)\s*$", log, re.M)}
    repo = json.loads(run("gh", "repo", "view", "--json", "nameWithOwner"))["nameWithOwner"]
    issues = [i for i in pages(f"repos/{repo}/issues?state=open&per_page=100") if "pull_request" not in i]
    open_nums = {i["number"] for i in issues}
    labels = {i["number"]: {l["name"] for l in i["labels"]} for i in issues}
    # If the repo uses the ready label at all, treat it as the gate.
    gated = any(READY in l for l in labels.values())

    def native(i):
        return pages(f"repos/{repo}/issues/{i['number']}/dependencies/blocked_by?per_page=100")

    with ThreadPoolExecutor(4) as ex:
        native_blockers = list(ex.map(native, issues))

    rows = []
    for i, blockers in zip(issues, native_blockers):
        n = i["number"]
        subs = i.get("sub_issues_summary") or {}
        held = labels[n] & NEEDS_USER
        waiting = set()
        for b in blockers:
            local = b["repository_url"].lower().endswith(f"/repos/{repo}".lower())
            if b["state"] == "open" and not (local and b["number"] in landed):
                waiting.add(f"#{b['number']}" if local else b["html_url"])
        waiting |= {f"#{b}" for b in text_blockers(i["body"], n) if b in open_nums - landed}

        if n in landed:
            state, why = "SKIPPED", "already landed on the run branch"
        elif subs.get("total", 0):
            state, why = "SKIPPED", "parent issue; its sub-issues are the work"
        elif held:
            state, why = "SKIPPED", "label: " + ", ".join(sorted(held))
        elif gated and READY not in labels[n]:
            state, why = "SKIPPED", f"not labelled {READY}"
        elif waiting:
            state, why = "WAITING", "blocked by " + ", ".join(sorted(waiting))
        else:
            state, why = "READY", ""
        rows.append((["READY", "WAITING", "SKIPPED"].index(state), n, state, i["title"], why))

    for _, n, state, title, why in sorted(rows):
        print(f"{state:8} #{n:<5} {title}" + (f"  [{why}]" if why else ""))
    if not rows:
        print("No open issues.")


if __name__ == "__main__":
    main()
