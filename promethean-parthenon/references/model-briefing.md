# Model briefing — instructing a current Claude model

How to phrase the brief, run a long job and read the result, so the five levers actually reach the model. [output-quality](output-quality.md) says *what* moves quality. This file covers *how to say it* to the model.

**Version:** written against **Claude Opus 5.6** (December 2026), from Anthropic's post *Getting the most out of Opus 5.6* and its prompting guide for that model. Model behaviour shifts between releases. When a newer model's guide contradicts a row here, the guide wins: update this file, don't argue with the model.

## Contents

- 1. Writing the brief
- 2. Running a long job
- 3. How much checking to ask for
- 4. Reading the result
- 5. Context to hand over
- 6. Rules worth putting in CLAUDE.md
- When not to apply

---

## 1. Writing the brief

| Do | BAD | BETTER |
| --- | --- | --- |
| **Delete thinking directives.** The model already reasons before replying. To get more depth, raise the effort level; don't add a phrase. | "Think carefully, step by step, before answering." | *(delete it; set effort `high` on the decision instead)* |
| **State the finish line.** Say what "done" looks like, as something you can observe. | "Clean up the auth module." | "Done when every route under `/api/auth` uses `requireSession` and `npm test` passes." |
| **Give a measurable target and leave the method open.** Say how the result will be scored, how to measure it, and what must stay the same. | "Make the parser faster. Use caching." | "Parsing `big.md` takes 9 s. Measure first, fix the biggest cause, keep a change only if it is clearly faster and every test passes. Show before and after times." |
| **State the stopping conditions,** meaning when to stop and ask instead of pushing on. | *(nothing, so the model decides alone)* | "Stop and ask before deleting files, changing a migration, or touching anything outside `src/auth`." |
| **Say "answer directly"** when you want a short answer. | "What's the default port?" → three paragraphs | "Answer directly: what's the default port?" |
| **Name what to avoid,** not the vibe you want. This matters most in design. | "Make it look modern and clean." | "No gradient text, no purple-to-blue hero, no three equal feature cards." |

A brief that has a finish line but no stopping condition gives the model two options: guess at the risky moment, or halt at every small choice. Write both.

---

## 2. Running a long job

| Do | Why |
| --- | --- |
| **Put the whole scope in one message:** the task, the finish line and the stopping conditions together. | A job fed in pieces gets planned for the first piece, then re-planned at every later one. |
| **Add follow-ups while the job runs;** don't stop and restart. | A restart throws away context the model already built. A mid-run message goes into the plan in progress. |
| **Fan big audits and migrations out to parallel subagents, then verify.** | Breadth goes parallel. A worker's "done" is a claim until checked. The orchestration side is in the hermes-olympus skill. |
| **Give a time budget when time matters:** "Aim for about 60 minutes." | It shortens long runs, but a few stop before they finish, so ask what was left undone. |
| **Ask for the plan in a sentence or two first,** then a short update at each major step. | Opus 5.6 can start calling tools before it says what it plans. A wrong plan is cheapest to correct before the first edit. |
| **When a requirement changes midway, mark the change** and say "don't change anything that isn't marked". Write the new version to a separate folder. | Unmarked parts stay stable, and the two versions can be compared. |
| **Keep a task checklist in version control** that updates as the work runs. | This is lever 3: a checklist on disk survives compaction and the next session. The long-horizon ledger already is one, so reuse it. |

---

## 3. How much checking to ask for

Opus 5.6 runs more checks than earlier models unless told otherwise. Say how much the job deserves.

| Job | Ask for |
| --- | --- |
| Routine feature or bug fix | The tests for what changed, once; the project's own gate once at the end (CMAS: `npm run verify`, then `npm run test:unit`) |
| Risky change (migration, auth, score calculation) or a tester's bug report | The old and new code run on the same data, one row per problem: cause, before, after |
| Work people will look at (page, document, animation) | A second review round with specific points to improve. Automated tests cannot judge how it looks, so a person looks too |
| Large or overnight work | A fresh subagent that has not seen the work critiques it, then one more full pass. Set a limit, such as "two rounds at most" |

---

## 4. Reading the result

| Ask the model for | So that |
| --- | --- |
| **Blocking items first:** what it needs from you, above the summary | you can unblock it in 10 seconds without reading 60 lines |
| **Status notes attached to actions,** not a separate essay at the end | each claim sits next to the change it describes |
| **Unconfirmed claims marked, with where to check** (`file:line`, URL, command) | "inferred" can be checked instead of trusted. This is the same rule as *measure before you theorize* |
| **A review pass on its own diff before you look** (e.g. a code-review command) | the cheap errors are gone before human attention is spent |

---

## 5. Context to hand over

- **Attach the thing, don't describe it.** The screenshot, the chart, the diagram. A description passes on your reading of it, errors included.
- **Give the whole document when details matter.** Numbers, dates and cross-references are exactly what an excerpt drops.
- **Ask what in the sources does not match.** The answer shows whether they were really read, and finds conflicts before they reach the build.

---

## 6. Rules worth putting in CLAUDE.md

Paste this and adjust the paths:

```markdown
## Working rules
- Keep going without asking on: reading, searching, running tests, edits inside the task's scope.
- Stop and ask before: deleting files, rewriting history, migrations, dependency upgrades,
  anything outward-facing (push, publish, send), or edits outside the task's scope.
- Treat answers already given in this conversation as settled unless I question them.
- Run the tests for what changed once, and the full suite once at the end. No benchmarks,
  old-versus-new comparisons or re-runs of passing tests unless I ask. Check as much as
  needed for migrations and for bugs that are hard to reproduce.
- Do what was asked. List other work worth doing at the end instead of doing it.
- Treat another agent's warning or objection as something to check, not as a rule.
- Reply in Thai, short, with tables. End with what is not proven yet and what was left alone.
- Do not commit, push, open or merge a PR until I say so, and never work on main or develop.
  "commit" does not include push, and "open a PR" does not include merge.
- "list", "review", "หาสาเหตุ" and "ยังไม่ต้องแก้" mean report only. Change nothing.
- Leave files that were already changed out of the commit, and name them. Never `git add -A`.
- The database in `.env` is shared with teammates: no seed, migration or database test on it.
- Report with the blocking items first, then status notes attached to each action.
- Mark any claim you could not confirm, and say where it can be checked (file:line or URL).
```

**Why the line about other agents:** Opus 5.6 can stop because another agent objected, even when the objection is wrong. It does not loosen a rule or an approval the user set. Put key rules in CLAUDE.md so that they do not reach the model second-hand through an agent.

**Delete stale style rules.** Lines written for older models, such as "sacrifice grammar for brevity", make replies hard to read. `/doctor prompt-audit` in Claude Code looks for them.

**Why "settled":** in a long chat, a model that re-opens decisions it already made looks thorough but is drift. This is the model-side twin of the operating rule *announce a skipped gate once, then comply*.

---

## When not to apply

- **A one-line, fully specified edit.** A stopping-condition list for a typo fix is ceremony.
- **Exploration.** A finish line works against learning what's possible. Time-box the exploration instead.
- **Permission prompts are not a briefing problem.** Keep them on for destructive actions even when the model interrupts less. The brief lowers risk, and the prompt is the backstop.
