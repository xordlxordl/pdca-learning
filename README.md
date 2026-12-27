# PDCA Learning

[![Windows, macOS and Linux tests](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml/badge.svg)](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml) · [한국어](README.ko.md) · [Measurement guide](docs/measurement.md) · [Release notes](CHANGELOG.md)

Give **Codex** and **Claude Code** a local notebook for verified lessons. Before a task, the assistant looks for relevant experience. After the first check it can record what worked, including failures it later fixed.

For example, if a compiler upgrade breaks a cached build, save the specific fix in that project. Next time the assistant can find it, test whether it still works, and hide it if the check fails.

## Quick start

Use the **v1.1 native plugins** for automatic lesson suggestions and the local dashboard. You need Python 3.10+, the corresponding assistant CLI and Git for marketplace downloads. The two assistants keep separate records. Existing v1.0 notes and task outcomes stay in place.

**Both tools · PowerShell**

```powershell
irm https://raw.githubusercontent.com/xordlxordl/pdca-learning/v1.1.0/native.py | python -I -
```

This executes [native.py](native.py) from the release tag and asks each CLI to install from the public GitHub marketplace. Review it first or use the individual commands below. It does not grant hook trust. Check each CLI's success output. A pipeline exit code alone can hide a failed download.

**Claude Code** · Paste into a Claude Code session with marketplace support.

```text
/plugin install pdca-learning --marketplace xordlxordl/pdca-learning
```

**Codex** · Run these commands in your terminal.

```sh
codex plugin marketplace add xordlxordl/pdca-learning
codex plugin add pdca-learning@pdca-local
```

Review the plugin commands in `/hooks` or Codex **Settings → Hooks** and approve only the ones you trust. Start a new session. Ask the assistant to **open the PDCA Learning dashboard** or use its dashboard skill. If you cloned this repository, run `python -I -B plugins/pdca-learning/pdca.py dashboard` directly. On Unix use `python3`. Open [127.0.0.1:18765](http://127.0.0.1:18765/).

**What changed?** Each incoming prompt is compared against the initial and live lesson indexes with the same deterministic rules. Review newly matched suggestions and vote on their usefulness. Negative feedback suppresses that version on future automatic lookups. Session activity, retrieval and actual first-attempt outcomes are separate measures. Read the [native plugin guide](docs/plugins.md) for setup, retention, uninstall and limitations.

## Standalone v1.0 · instructions and task records only

The following older installer does not register plugin hooks or the dashboard. You can skip this section if you installed a plugin.

Use **Python 3.10+**. Run as your normal user. The installer uses the Python standard library. It needs no Git checkout, package manager, API key or administrator account.

**Windows · PowerShell**

```powershell
python -I -c "import hashlib,sys,urllib.request as u;b=u.urlopen('https://raw.githubusercontent.com/xordlxordl/pdca-learning/v1.0.0/get.py',timeout=30).read();hashlib.sha256(b).hexdigest()=='4944566508285d776ebcebeb3a65cd07c3f92b31e09c6bf8973021052f3f5824' or sys.exit('Checksum mismatch');exec(b)"
```

**macOS · Linux · WSL**

```sh
python3 -I -c "import hashlib,sys,urllib.request as u;b=u.urlopen('https://raw.githubusercontent.com/xordlxordl/pdca-learning/v1.0.0/get.py',timeout=30).read();hashlib.sha256(b).hexdigest()=='4944566508285d776ebcebeb3a65cd07c3f92b31e09c6bf8973021052f3f5824' or sys.exit('Checksum mismatch');exec(b)"
```

Both commands install both profiles, even if an assistant is absent. To install only one, append `install codex` or `install claude` after the final double quote. On Windows you can replace `python` with `py -3`. Keep the chosen interpreter installed.

The one-liner verifies a pinned SHA-256 digest before executing [get.py](https://github.com/xordlxordl/pdca-learning/blob/v1.0.0/get.py) from the v1.0.0 tag. It checks the SHA-256 digest of each downloaded file before starting the installer. Only run commands obtained from a trusted copy of this README. For a review-first install, [download the source](https://github.com/xordlxordl/pdca-learning/archive/refs/tags/v1.0.0.zip), inspect it, and follow the local commands below.

**Verify** by appending `status both` to the same one-liner. Look for `ready` for each selected tool. Open a new session and ask “Which PDCA instructions and local helper did you load?” The status command checks files. Assistant behavior still depends on instructions, permissions and the model. This project targets coding agents with local file access.

## Manage an installation

From the extracted source directory, run these commands with `python3` on macOS or Linux. Replace `both` with `codex` or `claude` as needed.

| Goal | Command |
| --- | --- |
| Preview changes | `python -I -B install.py install both --dry-run` |
| Install or update from this checkout | `python -I -B install.py install both` |
| Check installed files | `python -I -B install.py status both` |
| Remove managed instructions and helpers | `python -I -B install.py uninstall both` |

- **Updates** — Use the new release's command or update your Git checkout and run install again. Reinstalling the same release preserves notes and avoids duplicate instructions.
- **Backups** — Before changing existing files, the installer creates timestamped sibling `.bak` files. It refuses to overwrite local edits to managed content. Compare your edits with the backup before retrying.
- **Removal** — Notes, outcome history, backups and unrelated instructions stay on disk. Uninstall with the matching profile environment. A manual legacy PDCA block is skipped. See [troubleshooting](docs/measurement.md#troubleshooting).

## Where data lives

| Profile | User instructions | Local records | Custom root |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md/) | `~/.codex/AGENTS.md` | `~/.codex/learning/` | `CODEX_HOME` |
| [Claude Code](https://code.claude.com/docs/en/memory) | `~/.claude/CLAUDE.md` | `~/.claude/learning/` | `CLAUDE_CONFIG_DIR` |

A nonempty global `AGENTS.override.md` takes priority for Codex. Use separate absolute roots. Each profile keeps global and per-project entries. Moving a project changes its path-based identifier. WSL has its own home directory.

The helper stores plain text locally. It does not sync across devices or send telemetry. Text retrieved by an assistant can enter that provider's context. Never store credentials, raw logs, source code or personal details. Keep notes and backups out of version control. Input filtering catches only some sensitive patterns.

## Does reuse help?

From PowerShell, run the following command to see the last 28 calendar days. On macOS or Linux use `python3`. For Claude Code replace `.codex` with `.claude`.

```powershell
python -I -B -S -X utf8 "$HOME/.codex/learning/learn.py" report --days 28
```

The report counts **first attempts**, including initial failures. It compares tasks with and without reused lessons inside the same project and task family. Missing comparison data shows `n/a`. A positive difference is an association. Difficulty, selection and incomplete logging can affect it.

[Daily CI](https://github.com/xordlxordl/pdca-learning/actions/workflows/test.yml) checks both profiles on three operating systems and scores ten fixed search cases. It cannot see your task history. Installation does not create a local scheduled task. See [how to record, compare and reproduce results](docs/measurement.md).

## Contributing

Reproduce a problem with disposable profiles. Include the OS, Python version, expected behavior, observed behavior and a regression test in your PR. Omit local paths, credentials and private records. Reviewers compare the result with the previous version and check for regressions before merging.

```sh
python -I -B test_pdca.py
python -I -B test_release.py
python -I -B benchmark.py --minimum 10
```

If you change a release payload, refresh the pinned hashes in `get.py` for the next release. [Release checklist](docs/measurement.md#release-checklist)
