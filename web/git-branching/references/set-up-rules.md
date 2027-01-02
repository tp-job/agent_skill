# Set up branch rules

Use when a repository gets `develop`, or when branch rules should be enforced instead of remembered.

## Checklist for adding `develop`

Creating the branch is the small part. Each line below fails silently when it is missed.

```
- [ ] develop cut from origin/main and pushed
- [ ] Default branch set to develop, so `gh pr create` and `Closes #n` work
- [ ] Workflow `branches:` filters list main AND develop, for push and pull_request
- [ ] Scheduled workflows check out `ref: develop` by name, if they must test it whatever the default branch is
- [ ] Dependabot `target-branch: develop` on every ecosystem entry
- [ ] Deploy workflow: decided what develop deploys to, if anything
- [ ] CI job from assets/branch-rules.yml added and listed in the gate job's `needs`
- [ ] Ruleset on both main and develop
- [ ] Rule written in the project's CLAUDE.md or git-rule.md
```

## CI check

A GitHub ruleset cannot filter a PR by its **source** branch, so a job does it. Copy the job in [branch-rules.yml](../assets/branch-rules.yml) into the existing `ci.yml`.

- It reads the branch name from `env`, never from `${{ }}` inside `run`. Whoever opens the PR chooses that name, and pasting it into the script would let them run commands.
- It is skipped on `push`, so the gate job has to accept `skipped` for it.
- For Trunk, delete the target check and keep the name check.
- Match the prefixes to the branches the repository already has before turning it on, or open PRs start failing.

## Ruleset

Branch protection is the user's setting: give them the list, or apply it with `gh api` only after a yes.

| Setting | Git Flow (`main` and `develop`) | Trunk (`main`) |
| --- | --- | --- |
| Require a PR | Yes | Yes |
| Approvals | 1 in a team, 0 when working alone | The same |
| Required check | The gate job only | The gate job only |
| Merge methods | Merge commit | One of them, usually squash |
| Force push, deletion | Blocked | Blocked |

- **Alone in the repository, keep approvals at 0.** GitHub does not let authors approve their own PR, so 1 locks the user out.
- **Require the gate job, not each job.** A required job that is renamed or never starts leaves every PR waiting.
- **A private repository on the free plan cannot enforce rulesets.** Write the rule in `CONTRIBUTING.md` and check the CI result by eye before merging.

## Rule text for the project

```markdown
## Git

Git Flow: every branch is cut from and merged into `develop`, never `main`. `main` takes only
`release/*` and `hotfix/*`, and both are back-merged into `develop`. Merge commits only, no squash.
Names: `<type>/<kebab-case>`, type is feat, fix, docs, test, refactor, perf, chore or ci.
```
