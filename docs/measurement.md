# Measuring what changed

Three measurements answer different questions. Keep their denominators separate.

| Question | Measurement | Data source |
| --- | --- | --- |
| Can a user maintain the install? | Successful maintenance operations / operations tried | Disposable user profiles |
| Does search return the expected note first? | Correct first results / 10 queries | Fixed offline fixtures |
| Are real tasks more likely to pass at first check with a lesson? | First-attempt pass rate by group and adjusted difference in percentage points | Local task events |

## Record a task

Use the installed helper, not the copy in the checkout. In a POSIX shell, for example, set `H="$HOME/.codex/learning/learn.py"`. Use your configured root when different. These examples write data. Run them only with your own real results or a disposable profile.

1. Before starting, define the acceptance check and choose one family from `build`, `test`, `fix`, `feature`, `docs`, `analysis` or `other`. Use a stable random task ID, such as a UUID. Start in the project root.
2. Look up relevant guidance. Use `reuse` only if you applied a stored lesson before the first complete acceptance check. Searching alone counts as `baseline`. Do not deliberately withhold useful guidance.
3. Record the original first result once. A later fix never turns a failed first attempt into a pass. Exclude incomplete checks, monitoring and synthetic exercises.

```sh
python3 -I -B "$H" find compiler cache --project .
python3 -I -B "$H" record --project . task-001 build baseline fail
python3 -I -B "$H" put --project . errors build-cache "Clean stale build cache after toolchain upgrades" "Clean rebuild passed"
```

On a **different task**, after using the lesson and verifying the first result, record the task and the lesson separately.

```sh
python3 -I -B "$H" record --project . task-002 build reuse pass --lesson build-cache
python3 -I -B "$H" check --project . build-cache pass "Rebuild passed after another upgrade"
python3 -I -B "$H" report --project . --days 28 --json
```

`check` tracks the latest verification of a note in `METRICS.md`. Use `fail` to hide obsolete advice. Search with `--review` to inspect hidden entries. Correct the same key using `put`. Topics are `lessons`, `errors`, `patterns` and `preferences`. Use short lowercase ASCII keys and plain single-line summaries of up to 320 characters without pipes.

`record` retains one event per task ID **per scope** in `OUTCOMES.jsonl`. Each row contains the SHA-256 of the ID, local calendar date, family, group and result. Repeating an identical result does not inflate the count. A conflicting result is rejected. A lesson key must exist for reuse. The ID is scoped to a project or the global store, so keep it in one scope even when the advice came from global notes. Never put private information in IDs or arguments.

## Read a report

Run `report --days 28` without a project flag to include global tasks and all project stores in this profile. The window includes today and the previous 27 local dates. JSON reports include group counts and raw rates for all tasks and for comparable tasks.

For each scope and family with both groups present, compute the difference between reuse and baseline pass rates. Weight each difference by the smaller group size, average across those groups, and multiply by 100 for percentage points.

For example, a build group with 3/4 reuse and 1/2 baseline gives +25 points at weight 2. A fix group with 1/2 reuse and 2/2 baseline gives −50 points at weight 2. The adjusted difference is −12.5 points. A project without overlap contributes to raw counts only.

No overlap produces `null` in JSON and `n/a` in text. A total weight below 10 triggers a small-sample caution. This threshold is a display heuristic. Even larger samples can reflect selection bias, changes in task difficulty or missing events. The assistant self-reports results. Audit against independent acceptance checks before drawing conclusions. A causal claim would require a separate controlled study.

## Reproduce the search comparison

The fixture was designed to exercise known ranking errors. It is a regression test, with no claim of generalization. It runs an isolated helper on ten synthetic queries covering exact keys, overlapping terms, checked advice, failed advice and Korean text.

From a full Git checkout on a POSIX shell, compare the old helper with this release. Only execute code you have reviewed.

```sh
tmp=$(mktemp -d)
git show 777110f61b1eccc4dec053df78c2f6f9a7e56290:learn.py > "$tmp/old.py"
python3 -I -B benchmark.py --helper "$tmp/old.py"
python3 -I -B benchmark.py --minimum 10
```

The original helper scored **4/10**. The revised helper scored **10/10** on the same cases. [Daily CI](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml) runs the current suite at 23:17 UTC on three systems. The schedule is a target and may be delayed. Public CI uses temporary directories and never reads installed user notes.

## Troubleshooting

- **Download fails** — Check Python 3.10+, HTTPS access to raw.githubusercontent.com and the pinned release. Use a trusted source ZIP if the host is blocked. Do not disable checksum or certificate checks.
- **No records** — Verify the profile path, task scope, date window and write permissions. The CLI never creates fake outcomes. Instructions guide the agent. They do not enforce data collection.
- **Manual PDCA setup** — Existing manual blocks are skipped. Back up instructions and learning files, review the old blocks, then move the manual blocks and helper aside before installing. Preserve unrelated directives. Verify with `status` and restore the backup if needed.
- **Profile changed** — Use the same interpreter and environment variables as the assistant. If Codex starts using an override after installation, uninstall the inactive managed block before reinstalling.
- **Concurrent writes** — Retry after the other writer exits. If a process crashed, confirm no writer is active before clearing a leftover `.write.lock` in the affected scope.

## Release checklist

1. Review the user reproduction, expected result and regression tests. Run the CLI against both disposable profiles. Inspect any changes to paths, backups and command quoting.
2. Update the version in `get.py` and its SHA-256 values for the exact LF bytes of `install.py`, `learn.py` and `instructions.md`. Pin the new tag URL and the digest of `get.py` in both READMEs.
3. Run all tests. Review the PR diff, verify the tested head and check the three CI jobs before merging.
4. Tag the verified main commit and smoke-test the published command in fresh profiles. Never move a published tag to repair a release. Publish a new version.
