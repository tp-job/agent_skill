---
name: git-branching
description: >-
  Picks, names, merges and cleans up Git branches by the repository's own flow (main, develop, feat,
  release, hotfix). Trigger for: "git flow", "which branch", "สร้าง branch", "branch ไหนยังไม่ merge",
  "ลบ branch ที่ merge แล้ว". Not for plain commits, sprint reports or a failing CI job.
license: MIT
metadata:
  author: tp-job (enhanced by Claude)
  version: "1.0.0"
  source: >-
    Git rules, CI branch checks and branch history of CMAS, VAYA and ApexOps (compiled 2026)
---

# Git Branching

The user's repositories do not share one flow. The same step that is required in one is forbidden in another, so find the flow before the first git command.

| Need | Read |
| --- | --- |
| Exact commands: feature, release, hotfix, back-merge, revert, rename | [flow-commands](references/flow-commands.md) |
| "Which branches are unmerged?", "delete the merged ones", worktrees | [status-and-cleanup](references/status-and-cleanup.md) |
| Add `develop` or branch rules to a repository | [set-up-rules](references/set-up-rules.md) |

---

## Step 1: Find the flow

Read, in this order, and stop at the first that answers:

1. The project's `CLAUDE.md`, `CONTRIBUTING.md`, or a `git-rule.md` under `docs/`.
2. `.github/workflows/`: a job that checks the branch name or the PR target, and the `branches:` filters.
3. The default branch and the last merges: `git remote show origin`, `git log --merges --oneline -10`.

Known repositories. Confirm against the files above, because rules change:

| Repository | Flow | Cut from → PR into | Merge with | Update a branch by |
| --- | --- | --- | --- | --- |
| CMAS | Git Flow | `develop` → `develop` | Merge commit, never squash | Merging `develop` in; no rebase once the PR is open |
| VAYA | Trunk | `main` → `main` | Squash only | `git rebase origin/main`, then `--force-with-lease` |
| ApexOps | Trunk with a CI-checked prefix | `main` → `main`, unless the user says the work is on `develop` | Merge commit | Merging `main` in |
| Coursework labs | `main` only | No branch, no PR | n/a | n/a |

For a repository with no rule: use **Git Flow** when the user asks for `develop` or the project ships numbered versions, otherwise **Trunk**. Say which one was chosen and why in one line.

---

## Step 2: Pick the branch

| Branch | Cut from | PR into | For |
| --- | --- | --- | --- |
| `main` | | | Released code. In Git Flow every merge gets a tag `vX.Y.Z` |
| `develop` | `main`, once | | Integration. Git Flow only |
| `feat/` `fix/` `docs/` `test/` `refactor/` `perf/` `chore/` `ci/` | `develop` (Git Flow) or `main` (Trunk) | The same branch it was cut from | One piece of work |
| `release/X.Y.Z` | `develop` | `main`, then back into `develop` | Fixes found while preparing; no new features |
| `hotfix/<bug>` | `main` | `main`, then back into `develop` | A bug in released code |
| `revert/<what>` | The branch it went into | The same | Undoing one merged PR |

**Name:** `<type>/<short-kebab-case>`, lowercase English, no Thai and no spaces.

- Put the issue number first where the repository does: VAYA uses `feat/18-trip-request-form`.
- Use the prefix the repository already has. CMAS says `feature/`, ApexOps CI **rejects** `feature/` and accepts `feat/`. New repositories use `feat/`.
- A sprint or phase is not a type: `sprint-8/…` fails the ApexOps check.

| BAD | BETTER |
| --- | --- |
| `fix/แก้คะแนน` | `fix/score-empty-not-zero` |
| `feat/new-branch-2` | `feat/excel-import` |
| `fix/login` cut from `main` in CMAS | `fix/login` cut from `develop` |

---

## Step 3: Rules

- **Fetch first and cut from `origin/<base>`.** Local `main` in these projects is often weeks behind.
- **Look at `git status` before switching.** Uncommitted work stays with its own branch; ask where it belongs, and do not stash it silently.
- **"บน branch เดิม" means the branch already checked out.** Add a new commit there; do not open a new branch.
- **Stage files by name.** `git add -A` once committed private plan files in VAYA.
- **Commit, push and open a PR only when the user asked for that step.** "Create a branch" is not permission to push.
- **The user merges.** Merge only when they name the PR or the branch ("merge PR 183 เข้า develop"). Auto-fix on a PR does not include merging.
- **Never push straight to `main` or `develop`**, hotfixes included. Coursework repositories are the exception.
- **Never force-push a shared branch.** On your own branch use `--force-with-lease`.
- **In Git Flow, never squash a release, a hotfix or a back-merge.** `main` and `develop` then hold the same change as different commits, and the next PR conflicts on it again.
- **A release or hotfix is finished only after the back-merge.** Without it the bug returns with the next release.
- **A conflict in a teammate's code is theirs to decide.** Show both sides and ask; do not drop one.

---

## Traps

| Symptom | Cause and fix |
| --- | --- |
| `'<branch>' is already used by worktree at …` | It is checked out in another folder. Run `git worktree list` and work there, or remove that worktree after the checks in [status-and-cleanup](references/status-and-cleanup.md) |
| PR opened into `main` instead of `develop` | Do not close it: `gh pr edit <n> --base develop` |
| `Closes #12` did not close the issue | It works only on a merge into the **default** branch. Close it by hand, or make `develop` the default |
| `git branch -d` says "not fully merged" after a merged PR | The PR was squashed. Confirm it is merged on GitHub, then use `-D` |
| Files vanished from `develop` after a merge | `git log --diff-filter=D --name-status <before>..develop` names the commit that removed them; report it before restoring |
| A new `develop` gets no checks | The workflow filters only list `main`. See [set-up-rules](references/set-up-rules.md) |

---

## Report

End branch work with this, in the user's language:

```
Branch:  <name> (cut from <base> at <sha>)
State:   <committed / pushed / PR #n into <target> / merged>
Next:    <the one step left, and who does it>
```
