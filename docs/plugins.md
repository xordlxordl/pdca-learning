# Native plugins and local feedback

Use [the quick start](../README.md#quick-start) to install from GitHub. The same directory in `plugins/pdca-learning` contains both manifests and the dashboard skill. The two catalogs are [Codex](../.agents/plugins/marketplace.json) and [Claude Code](../.claude-plugin/marketplace.json). Nothing is uploaded to a public plugin directory.

## Local installation and checks

From a reviewed checkout, use `python -I -B native.py --local`. Add `codex` or `claude` to select one tool. On macOS and Linux, use `python3`. Keep the checkout in place for marketplace updates. A versioned bootstrap selects the GitHub marketplace, which tracks the repository. To install an exact version, use a checked-out tag with `--local`.

- Codex requires a CLI with `codex plugin add`. Check `codex plugin list --marketplace pdca-local --json`, then review [plugin hooks](https://learn.chatgpt.com/docs/hooks) in the client. Review may be requested again after a plugin update.
- Claude Code requires a CLI with plugin support. If the one-step option is missing, run `claude plugin marketplace add xordlxordl/pdca-learning` followed by `claude plugin install pdca-learning@pdca-local`. Check `claude plugin list` and [hooks](https://code.claude.com/docs/en/hooks). The Claude command tries Python on PATH and falls back to python3. On Windows use Git Bash with Python on PATH.
- Open a fresh session. A successful install and a received event are different checks. The local page shows the last event per tool. Check that your selected profile, permissions and Python executable match the session. No model subscription or API access is needed for the page.
- From a checkout, run `python -I -B plugins/pdca-learning/pdca.py dashboard`. The server binds only to 127.0.0.1. Use `dashboard --port 19000` if the default port is busy. Stop the foreground process with Ctrl+C. The plugin does not register an OS startup service.
- Uninstall with `claude plugin uninstall pdca-learning@pdca-local` or `codex plugin remove pdca-learning@pdca-local`. Restart sessions. This leaves standalone instructions and local records intact.

## What the loop can show

1. **SessionStart** supplies the PDCA workflow and the bundled CLI path. It does not edit global instruction files.
2. **UserPromptSubmit** compares a normalized prompt with two indexes. On the first prompt in each scope it freezes the eligible lesson terms as keyed digests. For each later prompt, identical matching rules compare the frozen global and project indexes with the live ones. A key token or at least two distinct note terms must match. Terms are lexical. Synonyms and Korean particles can cause errors. At most one live suggestion goes to the assistant as untrusted context.
3. **Stop** counts a response ending. The hook does not grade the answer or read the transcript. A stopped turn, a suggestion and a verified success mean different things.
4. **Review** the time and lesson key on the dashboard. A helpful vote is a user judgment. A negative vote removes that version from automatic suggestions until all its negative votes are undone or its guidance changes. Manual search remains available. Mark false guidance as failed with the helper's `check` command. Undo older votes under muted suggestions, even beyond the latest 30 rows.
5. **Measure** objective checks separately. The assistant must still run `record` for a verified outcome. See [the first-attempt protocol](measurement.md). No transcript is classified as a pass. Fewer repeat questions can have many explanations.

The dashboard counts prompt submissions. A prompt that matches only the live index adds one to `gained`. A prompt that matches only the initial index adds one to `lost`. If you ask the same build question twice after saving one new lesson and only the live index matches both times, the dashboard shows two newly matched prompts. A positive vote records whether the suggestion helped. This comparison does not depend on which model answered. Model, project changes and task selection can still affect the work itself.

## Storage and privacy

- Data stays under the active profile's `learning/` folder. The plugin supports `CODEX_HOME` and `CLAUDE_CONFIG_DIR` and uses the nearest Git root or the working directory. Keep separate, private profile paths.
- The command reads the hook's JSON from stdin. The plugin does not save raw questions, responses, transcript paths or session IDs. It never opens transcripts. No past conversations are imported. Exact repeats are based on normalized, keyed fingerprints within the project over 28 days. A matching prompt on a new day counts again. Event timestamps and recommendation keys can still reveal patterns.
- `pdca-activity.sqlite3` contains a local key, hashed index terms and identifiers, activity dates, matching flags, suggested lesson keys and votes. This is local metadata, not anonymization. At session start, unrated events older than 90 calendar days are pruned. Rated events and the initial indexes persist so feedback continues to work. Stop the server and hooks before archiving or resetting the database. Resetting it starts a new comparison period.
- The dashboard is unauthenticated and intended for a private, single-user machine. Any local process with access to the port can read the aggregates and suggested keys. Keep the port private. No analytics or third-party assets are loaded. A suggested lesson is shared with the active assistant in context. Keep notes sanitized.
- For aggregate-only reporting without a server, use `python -I -B plugins/pdca-learning/pdca.py codex activity 28`. Replace `codex` with `claude`. Use `report --days 28 --json` in place of `activity 28` for actual task checks.
- The activity command and dashboard read an existing SQLite database in read-only mode. They return zero activity when the file is absent. An incomplete database produces a read error. Hook capture and feedback still require write access.

## Maintainers

Run `python -I -B test_plugins.py` in addition to the core suite. The plugin bundles a copy of the standalone helper for isolated marketplace caches. CI checks byte parity. Update both copies together. Validate both manifests with `claude plugin validate . --strict` and `claude plugin validate plugins/pdca-learning --strict`. Use disposable profiles for installation and hook tests. Never add real task outcomes or user data to fixtures.
