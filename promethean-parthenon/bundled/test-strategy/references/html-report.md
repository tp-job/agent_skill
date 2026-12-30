# HTML test report for any project

[build_report.py](../scripts/build_report.py) turns result files into one self-contained HTML report: header table, overall verdict, one section per suite, evidence list. Python 3.9+, standard library only. It runs no tests.

## Use it in a new project

1. Copy `scripts/build_report.py` into the project (or run it from the skill folder).
2. `python build_report.py --init` writes `test-report.json` and `test-owasp.json` in the current folder. Fill in system, owner, criteria and limits, and point each suite at its result files (paths are relative to that JSON).
3. Run the tests so they write result files (table below).
4. `python build_report.py` writes `reports/test-report.html`. Exit code: 0 pass, 1 fail, 2 inconclusive.

## Making each tool write a result file

| Tool | Command |
| --- | --- |
| Vitest | `vitest run --reporter=default --reporter=junit --outputFile=reports/unit.xml` |
| Jest | `jest --json --outputFile=reports/unit.json` (point `results` at the `.json`) |
| Playwright | set `PLAYWRIGHT_JSON_OUTPUT_NAME=reports/e2e.json`, then `playwright test --reporter=list,json` |
| pytest | `pytest --junitxml=reports/unit.xml` |
| Go | `gotestsum --junitfile reports/unit.xml` |
| Maven | already writes `target/surefire-reports/TEST-*.xml` |

Integration tests are whichever files or command the project separates for real infrastructure; give them their own result file so they get their own section.

## Performance, load and security

These have no common result format, so each is a JSON list the project's script writes:

```json
[
  { "name": "list orders p95", "n": 20, "value": 180, "limit": 500, "op": "<", "unit": "ms" },
  { "name": "50 users p95", "n": 100, "value": 900, "unit": "ms" },
  { "name": "open high-severity alerts", "value": 0, "limit": 0 }
]
```

`op` defaults to `<=`. A row without `limit` is reported and not judged. For security, count open findings from the scanner: a scan job that finished green can still have open alerts.

## Coverage and OWASP Top 10

- `coverage_min` on a suite sets the floor per metric. Below it the suite fails; a missing coverage file is No result. Without `coverage_min` the numbers are shown and not judged.
- `owasp` on the security suite points at `test-owasp.json`. All ten categories are always listed, and a pass without evidence counts as No result.

Which numbers to use and what counts as evidence: `standards.md` in this folder.

## Online beside local

Describe the local result files in a second config, and name it in the first:

```json
{ "label": "Online", "compare": "test-report.local.json", "suites": [ … ] }
{ "label": "Local", "suites": [ … ] }
```

The report gains a section listing every case or metric that failed in either run, whether the other run failed too, and where to look first; then the values measured in both and the ratio. Items are matched by suite type, suite name and item name, so keep those equal and copy the local result files somewhere the online run does not overwrite. The verdict comes from this run only. Any two runs compare the same way, such as before and after an upgrade.

How to run tests safely against a shared online database: `whole-system-tests.md` in this folder.

## How it judges

| Status | When |
| --- | --- |
| Pass | ran and met the criterion |
| Fail | any failed or flaky case, a metric outside its limit, coverage under its floor, or an open OWASP finding |
| No result | result file missing or unreadable, everything skipped, or a type in `required` with no suite |
| No criterion | only metrics without a limit |

Any Fail makes the overall result Fail; otherwise any No result makes it Inconclusive. `required` defaults to `unit`, `integration`, `e2e`.

## Limits

Old result files are read like new ones: check the "Written" column in the evidence table, or clear `reports/` before a run. The commit in the header is the commit at build time, not necessarily the one tested.
