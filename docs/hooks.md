# Safety Hooks

COG ships an optional pack of two Claude Code hooks. They catch destructive shell commands and credentials about to land in your notes or leave your machine. The hooks are off by default. Nothing in COG installs them for you, and `cog-update.sh` never adds them to your settings.

The hooks are a guard against mistakes. They are not a security boundary. See "Known limits".

## What the hooks do

### safety-gate

File: `.claude/hooks/safety-gate.py`. Event: `PreToolUse` on `Bash`.

The hook reads each shell command and splits it into parts on `;`, `&&`, `||`, `|` and newlines. It also looks inside `bash -c "..."`, `eval`, `$(...)` and backticks, and it skips wrappers such as `sudo`, `env` and `nohup`. Each part gets one of three results.

| Result | When it applies |
|---|---|
| Deny | `rm -r` on `/`, `~`, `$HOME`, a home folder, a system folder such as `/etc`, a variable-only target such as `$DIR` or `"${DIR}/"`, or a vault content folder (`00-inbox` to `06-templates`). Also `rm -rf *` when the working folder holds a vault content folder, and `rm --no-preserve-root`. |
| Ask | `git push` with `--force`, `-f` or `--force-with-lease`. `git reset --hard`. `git clean` with `-f` (not with `-n`). `drop database` or `drop schema` in SQL. `curl` or `wget` piped into a shell, or run through `bash <(curl ...)` or `sh -c "$(curl ...)"`. |
| No opinion | Everything else. |

Details that matter:

- `${VAR:?}` passes. The `:?` form stops the shell when the variable is empty, which is the safe idiom.
- Text inside quotes or a heredoc body is data. `git commit -m "rm -rf / notes"` passes.
- `echo`, `printf`, `grep` and `git commit` lines skip the SQL check, so a commit message that says "drop database" does not ask.
- When several parts match, the strictest result wins: deny over ask.

### secrets-guard

File: `.claude/hooks/secrets-guard.py`. Event: `PreToolUse` on `Write`, `Edit`, `MultiEdit` and `Bash`.

It blocks text that matches a common credential shape in two situations.

1. Write, Edit or MultiEdit puts the text into a file that git does not ignore. Only the new text is scanned, so an edit that removes a secret passes. A file that `.gitignore` covers passes. Outside a git repository, only files under the working folder are scanned.
2. A Bash command runs a network program (`curl`, `wget`, `nc`, `ncat`, `scp`, `sftp`, `ftp`, `gh`, `mail`, `sendmail`, `rclone`, `http`) and the command text matches a pattern.

Patterns:

- AWS access key IDs
- GitHub tokens, classic and fine-grained
- Slack tokens
- Private key headers
- Anthropic, OpenAI-style, Google and Stripe live keys
- URLs with embedded credentials
- Bearer tokens with a long value
- Assignments such as `api_key = "<long value>"`, `client_secret: ...` and `auth_token=...`

The block message names the pattern and the line number. It never prints the secret. Values with markers such as `example`, `your-key`, `xxxx`, `redacted` or `changeme`, and values that start with `$` or `{`, pass as placeholders. Generic assignments also need at least one letter and one digit in the value.

## Install

Both hooks need `python3` (standard library only). Run the installer from the repository root.

```bash
scripts/install-hooks.sh            # dry run: prints the planned change
scripts/install-hooks.sh --apply    # writes .claude/settings.json
scripts/install-hooks.sh --check    # reports what is installed
```

The installer merges into the existing JSON. It keeps your other settings and your other hooks. It saves a backup as `settings.json.cog-hooks.bak` and does nothing the second time you run it. If the settings file is not valid JSON, it stops and changes nothing.

To cover every project, point it at your user settings file.

```bash
scripts/install-hooks.sh --settings ~/.claude/settings.json --apply
```

The entries it adds look like this.

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/safety-gate.py\"" }] },
      { "matcher": "Write|Edit|MultiEdit|Bash",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/secrets-guard.py\"" }] }
    ]
  }
}
```

Restart Claude Code, or open `/hooks`, so it reloads the settings.

## Decision format

Each hook reads the Claude Code hook JSON on stdin (`tool_name`, `tool_input`, `cwd`). To deny or ask, it prints one JSON object and exits 0.

```json
{ "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "COG safety-gate: rm -r on the filesystem root" } }
```

`permissionDecision` is `deny` or `ask`. When a hook has no objection, it prints nothing and exits 0. It does not print `allow`, because an explicit `allow` would skip your normal permission prompts. With no output, your existing allow and deny rules still apply.

## Turn off

- One session: start Claude Code with `COG_HOOKS_DISABLE=1` in the environment. Both hooks then print nothing.
- Remove the entries: `scripts/install-hooks.sh --uninstall --apply`. It removes only the COG entries.
- By hand: delete the two `PreToolUse` entries whose command ends in `safety-gate.py` or `secrets-guard.py`.

## Test

```bash
bash tests/test-hooks.sh
```

The test is hermetic. It uses a temp folder and a temp `HOME`. It replays more than 40 commands against safety-gate with the expected result for each, checks every secret pattern and the ignore rules for secrets-guard, and runs the installer against temp settings files. Secret-shaped test values are assembled at run time, so the file holds no real-looking credential.

## Known limits

- A shell command can be written in more ways than any parser covers. Variables built up over several lines, `find ... -delete`, `xargs` fed from a pipe, scripts that run `rm` inside another file, and `python -c` that deletes files all pass.
- A heredoc body is treated as data. `bash <<EOF` followed by a destructive line passes.
- A variable-only target is denied even when the variable is safe. Quote it with `${VAR:?}` or use a literal path.
- The vault folder rule matches the last path component. A folder named `05-knowledge` anywhere on disk is covered, and files inside a vault folder are not.
- secrets-guard knows common token shapes. A custom token format, or a secret split across two writes, passes.
- Bash redirects such as `echo "$KEY" > note.md` do not go through the Write path, so secrets-guard does not scan them.
- Both hooks fail open. A parser error, a missing `git` binary or a malformed payload ends in no decision.
- A user-level install writes an absolute path to the hook files. If you move or delete this checkout, `python3` cannot find the script and exits with status 2. Claude Code treats that as a blocking error, so every Bash and Write call in every project is denied until you repair the entry. To repair it, open `~/.claude/settings.json` and either point the two COG entries at the new path or delete them. The `--uninstall` option only finds entries that carry the path of the checkout it runs from, so run it before you move the checkout. A project-level install uses `$CLAUDE_PROJECT_DIR`, so moving the checkout does not break it.
- Uninstall removes only the exact commands this script writes. An entry that you edited by hand stays, and so does a hook of your own that has the same file name.
- Headless runs have no one to answer an `ask`, so Claude Code treats it as a denial there.

## Credits

The two-tier ask and deny design follows the `careful` guard in [garrytan/gstack](https://github.com/garrytan/gstack), and the idea of a redaction check before data leaves comes from the same project. The code in this repository is original.
