# Status and cleanup

## Contents

- Which branches are unmerged
- Delete merged branches
- Branches to keep
- Worktrees

## Which branches are unmerged

Git alone cannot answer this. A squash-merged branch still looks unmerged, and a branch with no PR looks the same as an abandoned one. Use both sources:

```bash
git fetch origin --prune
git for-each-ref --sort=-committerdate --format='%(refname:short) %(committerdate:short) %(upstream:track)' refs/heads
git branch -r --no-merged origin/<base>
gh pr list --state all --limit 100 --json number,headRefName,headRefOid,baseRefName,state
```

Answer with one table, newest first:

| Branch | What it does | PR | State | Left to do |
| --- | --- | --- | --- | --- |
| `fix/score-entry` | Empty score no longer saved as 0 | #219 → `develop` | Merged | Delete |
| `test/online-run` | Runs the suite against the live site | None | 3 commits ahead, pushed | Open a PR |

- Take "What it does" from the commits, not from the name.
- List commits that exist only on this machine (`ahead`, or no upstream) first. They have no other copy.
- Leave `dependabot/*` out of the table and give one line with the count.

## Delete merged branches

1. Build the list. A branch qualifies only when one of these is true:
   - `git branch --merged origin/<base>` lists it **and** it has had commits of its own. A branch just cut and still empty is listed too.
   - Its PR state is `MERGED` **and** the PR's `headRefOid` equals `git rev-parse <branch>`. A different sha means commits were added after the merge.
2. Remove from the list everything under "Branches to keep", and the branch checked out now.
3. Show the list, local and remote separately, and get a yes. If the user's message already named the exact branches, that is the yes.
4. Write down each sha so a mistake can be undone: `git branch <name> <sha>`.
5. Delete:

   ```bash
   git branch -d <name>              # -D only for a confirmed squash merge
   git push origin --delete <name>
   ```

6. Update the base: `git switch <base> && git pull --ff-only`.

A closed, unmerged PR is not merged work. Ask about those one by one.

## Branches to keep

- `main`, `develop`, and any open `release/*` or `hotfix/*`, which still need their back-merge.
- `ci/*` in CMAS. `ci/docker-build` is merged and kept on purpose, as the place to try workflow changes. Bring it up to date with `develop` before testing on it.
- Any branch with an open PR, or used as the base of one.

## Worktrees

Do not create a worktree unless the user asks; they prefer one folder. When one exists:

```bash
git worktree list
git -C <path> status --short --ignored
git -C <path> log --oneline origin/<base>..HEAD
```

Before removing it, tell the user which files exist only there, including ignored ones such as `.env`. Then run `git worktree remove <path>` without `--force`. A refusal means there is unsaved work: show it, do not force it.

A branch cannot be deleted or checked out elsewhere while a worktree holds it, so remove the worktree first.
