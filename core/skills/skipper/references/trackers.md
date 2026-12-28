# Trackers

Read the section for the repo's tracker. The repo's own docs win where they differ.

If none is documented, look for ticket files (`.scratch/*/issues/`, `tickets/`, `issues/`, `TODO.md`), then at the git remote. If there are none, or two look live, ask the user which to use. This question is worth stopping for.

## In every tracker

A ticket is **ready** when all of these hold:

- it is open and not already landed on the run branch
- every ticket blocking it is closed or landed on the run branch
- it isn't a parent or spec whose sub-tickets are the actual work
- it isn't marked as needing a person: `needs-triage`, `needs-info`, `ready-for-human`, `wontfix`, or the repo's equivalents
- if the repo uses a `ready-for-agent` label or status at all, it has it

Take ready tickets lowest number first, unless the tracker sets a priority.

To list what has landed: `git log --format=%B <base>..<run branch> | grep '^Lands: '`, where the base is the branch the run started from.

## GitHub

Ticket id: `#12`. Run this from the worktree. It applies all the rules above and prints each open issue as `READY`, `WAITING` or `SKIPPED` with the reason:

```bash
python3 <this skill's directory>/scripts/ready_tickets.py --run-branch <run branch> --base <base>
```

Read, comment and open the PR with `gh`. The closing line in the PR body is `Closes #12`.

## GitLab

Ticket id: `#12`. List with `glab issue list -F json` and read with `glab issue view 12 --comments`. Blockers are `blocked_by` links from `glab api projects/:id/issues/12/links`, or a `Blocked by` line or heading in the description. Comment with `glab issue note 12 --message "..."`. The PR is a merge request (`glab mr create --draft`), and its closing line is `Closes #12`.

## Markdown files in the repo

Ticket id: the path without `.md`, relative to the repo root, such as `.scratch/billing/issues/03-refunds`. Numbers often restart in each feature folder, so a bare number is ambiguous. State is usually a `Status:` line, blockers a `Blocked by:` line or heading, and comments go under `## Comments` at the end of the file.

Where to write depends on whether git tracks the files (`git ls-files <path>`):

- **Tracked**: read and edit them in the worktree and commit to the run branch. On landing, also set the status to the repo's word for done, since that only takes effect when the user merges. Commit parking comments to the run branch too, not only to the ticket branch, or the next run won't see them.
- **Untracked or ignored**: they exist only in the user's checkout, so read and comment on them there, by absolute path. Leave the status alone and let the `Lands:` trailer record it. The implementer and the reviewer need the absolute path too.

## Anything else

For Linear, Jira and the like, use the connector or CLI available in this session. Ticket id: the tracker's own, such as `ENG-123`. Apply the rules above by hand, using the tracker's own blocking links. In the PR body, use the tracker's closing keyword if it has one, and a plain link if not. If you have no access to the tracker, tell the user what is missing and stop.
