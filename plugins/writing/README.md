# Writing plugin: automatic copy checks

The existing writing skills still own the editorial rules. The plugin now includes local Python 3 hooks so Claude gets feedback even when it forgets to call the anti-slop skill.

- SessionStart: reminds Claude of the writing rules.
- PostToolUse: checks copy supplied in Write, Edit and MultiEdit calls. Findings go back to Claude; the hook does not undo the edit.
- Stop: checks the final assistant response using the last_assistant_message field. Hard findings request one rewrite. If the rewrite still has hard findings, the hook shows them to you and lets the turn end, so it can never loop. Warnings stay silent here, so ordinary replies aren't nagged.

Install it at user scope so it applies in every project:

```
/plugin install stride-writing --marketplace Andrewi89/Stride-skills
```

Claude Code loads the bundled hooks/hooks.json when the plugin is enabled. Update the writing plugin using the existing marketplace, restart or reload the plugin, and use /hooks to confirm that the three events are registered. Do not duplicate the same entries in project settings. Requires Python 3 available on PATH. Older Claude Code releases that do not supply last_assistant_message cannot check the final response; update Claude Code first.

The checker is read-only. It uses no external packages, network calls or transcript storage. It checks prose, a conservative subset of visible strings in common source files, HTML text and accessibility attributes, and explicit localisation JSON. It ignores recognised code fences, inline code, URLs, double-quoted quotations, block quotations, lines starting with "Avoid:" or "Bad:", fixtures, styles, configuration and anything under a skills folder. Identifiers such as `background-color` or SwiftUI's `Color` don't count as US spelling, and a follow-up clause reporting a state or place ("it's still downloading") isn't treated as a reframe. This is a heuristic: it can miss strings in complex expressions, Bash writes, unsupported formats, fenced drafts, block quotations, cross-paragraph reframes and semantic slop. Inline quotations and legitimate technical language may still produce findings. Review those manually and never change their meaning to pass. Warnings are advisory. The skill's full rules and separate editorial review remain mandatory for substantial copy.

## Run manually

From the repository root:

```sh
python3 plugins/writing/scripts/writing_check.py --text < draft.txt
python3 plugins/writing/scripts/writing_check.py --staged
PYTHONDONTWRITEBYTECODE=1 python3 plugins/writing/scripts/test_writing_check.py
```

The staged mode checks only added lines in the Git index, not all existing copy. Hard findings return 1; warnings alone return 0.

Nothing installs a Git hook for you. To gate commits in one project, add this line to that project's existing pre-commit hook (or create `.git/hooks/pre-commit` and make it executable). It finds the newest installed copy of the plugin:

```sh
python3 "$(ls -d ~/.claude/plugins/cache/stride-skills/stride-writing/*/ | sort -V | tail -1)scripts/writing_check.py" --staged || exit 1
```

For CI, or a machine without the plugin, copy `scripts/writing_check.py` into the project's tooling instead.

UK English is the default. Set STRIDE_WRITING_LOCALE=en-US for a project intentionally using US English, or pass --locale en-US to the CLI. The editorial rule always preserves exact names, quotes and an explicitly requested locale.

## Smoke test in a real Claude session

With the updated plugin enabled, ask Claude to write a disposable Markdown draft containing a contrived not-X/it-is-Y sentence and US spelling. Confirm the edit hook reports the violations. Ask for a reply containing a contrived reframe and confirm the Stop hook requests a rewrite. Check a normal factual distinction, an ordinary friendly message and code containing CSS colour properties. Delete the disposable draft after testing. A simulation of hook JSON is not a live integration test.
