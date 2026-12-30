# Routing and delegation

Which capability does the job, and who runs it.

## Contents

- 1. Routing order
- 2. Delegation — inline or subagent?
- 3. Model and effort
- 4. Multi-agent patterns

---

## 1. Routing order

Take the first match.

| Priority | Route to | Because |
| --- | --- | --- |
| 1 | A skill whose trigger matches the job | it carries tested instructions for exactly this |
| 2 | A dedicated tool (built-in or MCP) for the operation | schemas, permissions and safety checks come with it |
| 3 | A generic tool (shell, web fetch) | flexible, but you own the correctness |
| 4 | A subagent | only when isolation or parallelism is worth a cold start |
| 5 | Ask the human | when the job needs a capability that is absent or unauthorised |

**BAD:** using a shell `grep` loop over a ClickUp export when a ClickUp server with a bulk-filter operation is connected.
**BETTER:** list the server's operations, run the bulk one once.

**Bulk rule:** when a job touches many objects, look for a single bulk operation before calling a single-object tool in a loop.

---

## 2. Delegation — inline or subagent?

Default is **inline**. A subagent starts with none of your context and re-derives it.

| Spawn a subagent when | Stay inline when |
| --- | --- |
| The user asked for one | You already hold the context the task needs |
| Work is independent and can run in parallel (e.g. five unrelated searches) | Steps depend on each other's results |
| A broad read-only sweep where you need only the conclusion | You need the file contents themselves |
| Isolation matters — a risky change in a separate worktree | The change is small and reviewable in place |
| A large audit or migration: many files, one rule applied to each | The "many files" are few enough to read yourself |

**Fan out, then verify.** A worker's "done" is a claim, not a result. After a fan-out, spot-check each worker's output against the rule it was given before merging or reporting. Give workers disjoint scopes (a directory each, not "half the bugs"), so their results can be checked independently.

A delegation brief must stand alone: the goal, the files, the constraints, what to return. The subagent never saw this conversation.

### Agents for large code jobs

This library ships four agents as part of its plugin. They carry tp-job's own project rules, past bugs and Thai report format, so prefer them to a general-purpose agent in CMAS, ApexOps, VAYA and nevinas. Check that they are listed in the session first; without them, give a general-purpose agent the same brief.

| Job | Agent | Writes | Give it |
| --- | --- | --- | --- |
| Understand many files, keep only the conclusion | `code-reader` | nothing | the question, and where to start |
| Restructure or clean up without changing behaviour | `code-refactorer` | source, plus tests that pin behaviour | the files it may change, the goal, the test command |
| A bug across layers, or one that survived a fix | `bug-hunter` | source and a regression test | the reproduction, the full error, what was already tried |
| Cover untested code | `unit-tester` | test files only | the modules, the test command, whether to pin current or specified behaviour |

- **Order for a big refactor:** `code-reader` maps it, `unit-tester` pins the behaviour, `code-refactorer` changes it. Each needs the one before, so run them in sequence and check each report before starting the next.
- **In parallel, only on separate files.** Several readers at once are safe. Two agents that write must never share a file. Commit first, so the starting point can be recovered.
- **An agent's objection is a finding, not a veto.** Opus 5.6 can stop because another agent objected, even wrongly. Check the claim, then decide. Only the user or a written rule can require an approval.

---

## 3. Model and effort

Reach for effort before reaching for a different model.

| Work | Effort | Model |
| --- | --- | --- |
| Routine loop iterations, mechanical edits | low | the session default, or a small fast model for subagent sweeps |
| Decomposition, design gates, anything failed twice | high / max | the most capable available |
| Broad read-only search | low–medium | a small fast model |
| Irreversible decisions | max | the most capable available, plus a human gate |

Check the current model identifiers in the client or the provider's docs rather than quoting from memory — they change.

**Start at the model's default effort** (`medium` on Claude Opus 5.6, `high` on Claude Fable 5.2). A level does not mean the same amount of thinking on two models, so re-test yours after a model change. Try `low` on work that is quick to check.

**Effort replaces thinking directives.** On Claude Opus 5.6 (December 2026), reasoning is adaptive: the model already thinks before replying. "Think carefully" in a prompt or a delegation brief adds nothing, so set the effort level instead.

**A flagged or refused message** can be retried on another model. The user switches with the client's model picker or `/model`. The orchestrator suggests it; it doesn't route around a refusal on its own.

---

## 4. Multi-agent patterns

| Pattern | Use when | Watch for |
| --- | --- | --- |
| **Orchestrator–workers** | one planner, many independent sub-tasks | workers duplicating reads; brief each one narrowly |
| **Pipeline** | stage N's output is stage N+1's input | a bad early stage poisons every later one — gate between stages |
| **Reviewer** | a second seat, with no view of how the work was made, checks it | the reviewer needs the target, not just the diff; cap the rounds, such as two at most |
| **Parallel fan-out, single merge** | many searches, one answer | merge conflicts in shared files — give workers disjoint scopes |

**When not to go multi-agent:** under ~5 independent sub-tasks, or when every step needs the previous one's result. The coordination costs more than it saves.
