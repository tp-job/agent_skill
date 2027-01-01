# Flow commands

## Contents

- Start work
- Update a branch before its PR
- Open the PR
- Release (Git Flow)
- Hotfix (Git Flow)
- Revert a merged PR
- Rename a branch

`<base>` is `develop` in Git Flow and `main` in Trunk. Every push and PR below needs the user's request first.

## Start work

```bash
git status --short
git fetch origin --prune
git switch -c feat/excel-import --no-track origin/<base>
```

`--no-track` stops a later `git push` or `git pull` from aiming at `<base>`.

If the work is already sitting uncommitted on `<base>`, the same command carries it to the new branch. When git refuses because a file would be overwritten, stop and show the user the file.

## Update a branch before its PR

| Repository's rule | Command |
| --- | --- |
| Merge (CMAS, ApexOps) | `git fetch origin && git merge origin/<base>` |
| Rebase (VAYA) | `git fetch origin && git rebase origin/<base>`, then `git push --force-with-lease` if already pushed |

Do not rebase a branch someone else has checked out or a PR that already has review comments.

## Open the PR

Run the project's own check first (`npm run verify` in CMAS; `dart format`, `flutter analyze`, `flutter test` in VAYA).

```bash
git push -u origin HEAD
gh pr create --base <base> --title "feat(import): read Excel score sheets" --body "Closes #18"
```

Always pass `--base`. Without it `gh` uses the default branch, which is not always the right target. Add `--reviewer` where the repository requires an approval; the author cannot approve their own PR.

## Release (Git Flow)

1. Cut it: `git switch -c release/1.2.0 --no-track origin/develop`
2. Commit only fixes found while preparing. New work goes to `develop` and waits for the next version.
3. PR `release/1.2.0` → `main`, merged with a **merge commit**.
4. Tag what was merged:

   ```bash
   git fetch origin
   git tag v1.2.0 origin/main
   git push origin v1.2.0
   ```

5. Back-merge: PR `release/1.2.0` → `develop`, merge commit. Delete the release branch only after this one.

Check whether a push to `main` deploys (CMAS: yes, to staging, then production after an approval) and tell the user before step 3.

## Hotfix (Git Flow)

1. `git fetch origin && git switch -c hotfix/jwt-expiry-null origin/main --no-track`
2. Fix, with a test that fails without the fix.
3. PR → `main`, merge commit, then tag the next patch version as in the release steps.
4. Back-merge through a PR, because `develop` takes no direct push:

   ```bash
   git fetch origin
   git switch -c chore/backmerge-v1.2.1 --no-track origin/develop
   git merge origin/main
   git push -u origin HEAD
   gh pr create --base develop --title "chore: back-merge v1.2.1"
   ```

5. If a `release/*` branch is open, it needs the fix as well.

Confirm the back-merge landed; this prints nothing when `develop` has everything:

```bash
git fetch origin && git log --oneline origin/develop..origin/main
```

## Revert a merged PR

```bash
git fetch origin
git switch -c revert/42-score-rounding --no-track origin/<base>
git revert <sha>            # squash commit
git revert -m 1 <sha>       # merge commit
```

After reverting a **merge commit**, merging the same branch again brings nothing back. Revert the revert first, then add the fix.

## Rename a branch

The user has done this once: `dev` → `develop`.

```bash
git branch -m dev develop
git push -u origin develop
```

Before deleting the old remote branch, move what points at it: the default branch, open PRs (`gh pr list --base dev`), workflow `branches:` filters and `ref:` values, Dependabot's `target-branch`, and the rulesets. Then, with the user's yes, run `git push origin --delete dev`.
