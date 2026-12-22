# Changelog

All notable changes to COG (Cognition + Obsidian + Git) will be documented in this file.

## [Unreleased]

### Added
- `plugins-portable/cog-second-brain/`: the nine core skills in one skills-only package, with the manifests that Kiro, Google Antigravity, Kimi and MiniMax read. `packaging/native/build.py` generates it and `--check` covers it.
- Links to the privacy policy, terms and security policy in the README.

### Changed
- `.cursor-plugin/plugin.json` now passes Cursor's published schema. Its `skills` and `agents` fields name folders instead of listing every entry, so a new skill needs no edit there. It also has a logo.

### Fixed
- `scripts/validate-agent-surface.sh` fails when one of its Python checks crashes. Before, a crash in the parity check was reported as a pass.

## [3.23.0] - 2026-12-22

COG now has small plugins built for the Claude directory and the ChatGPT and Codex directory. They need no clone, no vault layout and no scripts. The 49-skill pack is unchanged.

### Added
- `plugins/cog-second-brain/`: nine core skills rewritten to stand alone (onboarding, braindump, url-dump, daily-brief, meeting-transcript, digest, daily-journal, weekly-checkin, knowledge-consolidation). When a chat cannot save files, each skill returns the finished note with the folder and file name it belongs in.
- `plugins-openai/cog-second-brain/`: the same skills packaged for ChatGPT and Codex, generated from the Claude folder.
- `.agents/plugins/marketplace.json`, so Codex can add this repository as a plugin marketplace.
- `packaging/native/build.py`: builds both packages and the upload ZIP from one source. It rejects skill text with web addresses, shell commands or paths outside the plugin. CI runs it with `--check`.
- `gemini-extension.json`, so Gemini CLI can install this repository as an extension.
- `PRIVACY.md` and `TERMS.md` for the plugin listings.

## [3.22.0] - 2026-12-16

The text every agent loads at session start is 38% smaller: an estimated 26,721 tokens before, 16,562 now. The cut comes from an audit of every agent-facing rule in the repo. Text that repeated a skill file was removed, and the budget check now holds the lower number.

### Changed
- `AGENTS.md` went from 66 KB to 26 KB. Each of the 49 commands keeps its heading, one-line description and trigger phrases, and points at its `SKILL.md` for the procedure. Before, the file repeated every skill's steps, so the two copies could drift apart.
- The ten agent definitions in `.claude/agents/` no longer repeat the Response Style block. `CLAUDE.md` already reaches subagents. 23 KB to 16 KB.
- `scripts/context-budget.txt`: `max-always` drops from 29,400 to 18,200, so CI fails if the always-loaded text grows back.

### Removed
- `.claude/IMPLEMENTATION-TODO.md` and `.claude/SKILLS-MIGRATION-PLAN.md`. Both were planning notes for work that finished long ago, and nothing referenced them.

## [3.21.0] - 2026-12-14

Voice notes can reach the vault from a phone or from Wispr Flow. A capture lands in `00-inbox/` as a `voice-*.md` file, and `/dream` files it like any other capture. COG still does not record or transcribe audio.

### Added
- `RESOLVER.md` section "Voice captures (drop convention)". It defines the file name `voice-YYYY-MM-DD-HHMM-<slug>.md`, the required frontmatter (`captured_at`, `source`), optional fields (`duration_sec`, `stt_engine`, `location`, `context`, a source id), and a plain-text transcript body. It also says where a filed capture goes when it is about one project or is a meeting. Contributed by @R316N-BD for #16.
- `docs/voice-capture.md`: an iPhone shortcut that dictates on the device and writes the capture through the Obsidian URI, and the Wispr Flow import steps.
- `.claude/skills/braindump/scripts/import_wispr_notes.py` copies Wispr Flow notes into `00-inbox/`. It opens the local database read-only, skips notes whose `wispr_note_id` is already anywhere in the vault, supports `--dry-run` and `--since`, and exits 2 with the missing column when the app changes its database. The braindump skill runs it when you say "import my Wispr notes". `test_import_wispr_notes.py` covers it in CI.

### Fixed
- `docs/context-bill.md` is regenerated. It went stale in 3.20.0 and failed the validator on main.

## [3.20.0] - 2026-12-13

COG now installs as a Claude Code plugin with two commands. Before this release `claude plugin validate` rejected `.claude-plugin/plugin.json` (the skill list and the `repository` object did not match the Claude Code schema), and the repo had no marketplace file, so the only install paths were a git clone or skills.sh.

### Added
- `.claude-plugin/marketplace.json`, so `claude plugin marketplace add huytieu/COG-second-brain` followed by `claude plugin install cog-second-brain@cog-second-brain` installs all 49 skills.
- `.claude-plugin/icon.png` (1024 px), the listing icon for the Claude plugin directory.

### Changed
- The skill catalog moved from `.claude-plugin/plugin.json` to `.claude-plugin/catalog.json`. `plugin.json` now holds only fields that Claude Code reads, and `repository` is a URL string. `validate-agent-surface.sh` checks the catalog file, and the updater installs both new files.

## [3.19.0] - 2026-12-09

The verifiers now send their verdict to a model from a different vendor. Before this release the README promised a cross-model gate, but `task-verifier` and `integration-verifier` ran on Claude and only a Claude model override was suggested, which keeps the same vendor and the same blind spots.

### Added
- `.claude/lib/cross-review.sh` sends a review prompt to the first reviewer that answers: the Codex CLI (read-only sandbox), the Gemini CLI, Antigravity (`agy`, sandboxed terminal, told not to edit files), or any command in `$CROSS_REVIEW_CMD`. Set the order in `.claude/cross-review.conf` (`ORDER="codex agy"`) or `$CROSS_REVIEW_ORDER`. A reviewer that returns a spend-cap, quota, or login error is skipped. Exit 2 means no other vendor answered.
- `tests/test-cross-review.sh` covers fall-through, the custom command, the conf file, and a long review that mentions "rate limit". It uses fake binaries and makes no model call. CI runs it.

### Changed
- `task-verifier` and `integration-verifier` write the review prompt to a file, run `cross-review.sh`, and add a `REVIEWER:` row to every verdict. With no other vendor they review on Claude and mark the verdict `SAME-VENDOR`. On a `full` lane or an irreversible step, a SAME-VENDOR verdict escalates to the user.
- `WORKFLOW.md` describes the gate as cross-vendor and says a Claude subagent on another Claude model does not count.
- The updater installs `.claude/lib/cross-review.sh`.

## [3.18.0] - 2026-12-03

Six new skills, filing rules and note conventions for the vault, maintenance tooling with hermetic tests, and an opt-in safety hook pack. This release answers issues [#38](https://github.com/huytieu/COG-second-brain/issues/38), [#41](https://github.com/huytieu/COG-second-brain/issues/41), [#42](https://github.com/huytieu/COG-second-brain/issues/42), [#48](https://github.com/huytieu/COG-second-brain/issues/48), and [#52](https://github.com/huytieu/COG-second-brain/issues/52).

### Added

#### Filing rules and note conventions
- `RESOLVER.md` is the single filing-rules file. It holds the decision tree for the numbered folders, the tie-breakers, the notability gate for person and organization pages, and the exit rule for `00-inbox/`. `CLAUDE.md` and `AGENTS.md` point to it.
- `docs/brain-conventions.md` defines the two-zone page layout, back-links, source citations with precedence, exact-match identity, resolve-before-asking, dated relationships, typed `relations:` frontmatter, a trust rule for fetched text, protection of confirmed lines, and a staleness stamp.
- `BRAIN-HEALTHCHECK.md` lists six metrics with healthy, review, and act-now thresholds. `BRAIN-MAINTENANCE.md` is the weekly and monthly runbook.

#### Six skills
- `/dream` runs the vault upkeep in a fixed order and writes one morning note where each change has a stable id you can keep or undo. The first run only proposes changes.
- `/context-audit` is a report-only audit of the always-loaded files. It ranks findings by tokens saved and edits nothing.
- `/skillify` turns a workflow you did by hand into a tested skill, and guards edits to an existing skill with a before and after score. A skill stays only if it beats a bare prompt or ties at lower cost.
- `/digest` pre-packs a long Markdown file, writes one note per section plus a parent note, and keeps every quote checkable against the raw file ([#41](https://github.com/huytieu/COG-second-brain/issues/41)). Conversion from PDF or DOCX stays outside COG.
- `/best-of-n` is a selector that runs before a verification gate. It uses a pivot tournament of pairwise judgements, with every candidate in both slots and a weighted spread of grades.
- `/lizard` folds ideas from a repo, article, or skill into your setup. It tags each idea ADOPT, ADAPT, DECIDE, EXISTS, or REJECT against what COG already does, treats fetched text as data, and records rejections so a later run does not repeat them.

#### Scripts, all standard library, each with `--help` and a hermetic test
- `scripts/brain-lint.py` runs deterministic checks: back-links, orphans, inbox age, verbatim quotes, `relations:` targets, and stale notes. No model call.
- `scripts/context-bill.py` estimates tokens for the always-loaded layer and each skill. `docs/context-bill.md` is generated from it, and `scripts/context-budget.txt` holds the budget that CI and the validator enforce.
- `scripts/check-skill-refs.py` lists paths, slash commands, and subagent names that skills mention but that do not exist. `scripts/skill-refs-allowlist.txt` names the files that skills create at runtime.
- `.claude/skills/best-of-n/scripts/tournament.py` and `.claude/skills/digest/scripts/chunk_markdown.py` do the arithmetic and the splitting for their skills.

#### Opt-in safety hooks
`.claude/hooks/safety-gate.py` denies or asks before destructive shell commands. `.claude/hooks/secrets-guard.py` blocks credential-shaped text in files git tracks and in network commands. `scripts/install-hooks.sh` previews, installs, checks, and removes the entries, and backs up your settings first. The updater ships the files and never edits your settings. See `docs/hooks.md`.

#### Skill quality policy
`docs/skill-quality.md` sets the rule that a skill earns its place: a goal, a done-means list, a `triggers-eval.md` file, and a comparison with a bare prompt. All six new skills ship a `triggers-eval.md` marked "not yet run". None has an `eval-log.md` or a recorded bare-prompt comparison yet, so they stay on probation until the first comparison runs.

### Changed

- `00-inbox/` has one definition everywhere. It holds permanent config files and unsorted captures, and a capture should leave within 7 days. The healthcheck flags older ones, and a capture you decline to move stays. `/braindump` and `/url-dump` end with an inbox filing step, `/url-dump` marks inbox notes `status: "captured"`, and `/knowledge-consolidation` reads captured URL notes and offers to file consolidated ones. Nothing moves without a yes ([#48](https://github.com/huytieu/COG-second-brain/issues/48)).
- `/knowledge-consolidation` reads the optional `relations:` frontmatter and reports dangling targets, open contradictions, and superseded notes outside the archive. It reports and never rewrites. The consolidation and people templates carry the field ([#42](https://github.com/huytieu/COG-second-brain/issues/42)). The issue asked for extension, aggregation, subset, contradiction, and deprecation. The vocabulary has four types, `depends_on`, `supports`, `contradicts`, and `supersedes`. Extension and subset map to `depends_on`, aggregation is a list of body links, and deprecation is `supersedes`. A type stays only when a check reads it. `docs/brain-conventions.md` gives the mapping. A `supersedes` target that moved to `00-inbox/archive/` counts as present.
- `/auto-research` and `worker-researcher` read the web search provider from `00-inbox/MY-INTEGRATIONS.md`. The built-in `WebSearch` and `WebFetch` tools are the default and no provider is named. A query carries only your research question, the first use of an external provider needs your yes, and every finding keeps its source URL and an excerpt ([#52](https://github.com/huytieu/COG-second-brain/issues/52)). Phase 2 threads now run as `worker-researcher` agents that write to a file and return the path, which matches the worker table in `AGENTS.md`.
- `team-brief` routes its collectors to `worker-data-collector` and `worker-file-ops`. That landed in 3.17.0. This release adds PostHog to the `worker-data-collector` capability list, which the PostHog collector needs ([#38](https://github.com/huytieu/COG-second-brain/issues/38)).
- `ultragoal` gains a reference bar in the charter and gauntlet rounds for bar-gated phases. A fresh-context critic compares the real artifact with the bar and names the largest gap each round. The loop ends on bar parity or when you call the phase ready. `closed-loop` points to `/best-of-n` for selection before the gate.
- `scripts/validate-agent-surface.sh` also checks that every skill declares `roles` and `integrations`, that no skill or command count in the docs disagrees with the skills on disk, and that `FRAMEWORK_FILES` lists every shipped file and no missing one. With `COG_MAINTAINER=1`, which CI sets, it also runs the fast script tests, the dangling-reference check, the context budget, and the freshness of `docs/context-bill.md`.
- `scripts/brain-lint.py` defaults to 7 days for the inbox and 90 days for stale notes, matching `RESOLVER.md`. Back-link suggestions and `/dream` use the format in `docs/brain-conventions.md`: a bullet under a dated heading, newest first. `/dream` skips a mention that adds no fact. The people template carries the `<!-- timeline -->` marker.
- `scripts/brain-lint.py` finds the vault from `vault_path` in `cog.local.yaml` when you pass no `--vault`, so `/dream`, `/digest`, and the runbooks lint the real vault when it lives outside the repository. It still reads `.` when no file or key exists. A `vault_path` that does not exist is an error. The quote check also tests `>` blockquote lines, which is where `/digest` writes its passages, and it skips digest `raw.md` copies in the orphan and stale checks.
- `/digest` links the raw copy from the parent note and writes every wikilink as a full path, because section names repeat across digests. The weekly and monthly maintenance notes go to `01-daily/maintenance/`, so they do not count as orphans or go stale.
- `python3 scripts/context-bill.py --check` reads `scripts/context-budget.txt` when you pass no limits, as `CLAUDE.md` and `/context-audit` already said.
- `/lizard` asks before it applies any change that adds a shell, network, send, hook, permission, or setting step, or edits a file that every session loads. It applies nothing unattended from a source that is not yours. `/auto-research` asks for authorization to use an external search provider before it launches workers, and `worker-researcher` uses the built-in tools unless the lead's prompt states that you authorized a provider.
- `/update-cog` lists framework files by pointing to `FRAMEWORK_FILES`, runs the mirror rebuild and the validator after an update, and no longer claims that `.gitignore` excludes your content.
- Counts say 49 skills everywhere. Em dashes are gone from `README.md`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `WORKFLOW.md`, `SETUP.md`, `CONTRIBUTING.md`, `docs/SKILL-DISTILLATION.md`, and the `update-cog` skill, and the `CLAUDE.md` response style bans them.
- README gains a "When COG Is the Wrong Tool" section. A vault that fits in one context window needs only grep and a bare prompt, and COG has no embedding search.

### Fixed

- `scripts/brain-lint.py quotes --fix` appended new claims with a 2-space indent even when the existing `unverified_claims` list was flush with its key, which left the frontmatter invalid. It now copies the indent of the first existing item. It also decodes the note strictly and skips a note that is not valid UTF-8, instead of writing replacement characters, and it writes through a symlink and keeps the file mode.
- `scripts/install-hooks.sh` matches only the exact commands it writes. A hook of your own with the same file name is no longer counted as installed or removed by `--uninstall`, and a settings file with a wrong `hooks` shape exits with a clear message.
- `cog-update.sh` aborted on a seed file whose path crosses a symlink, such as a linked `05-knowledge` folder, after it had written the framework files and before the mirror rebuild and the validator. It now skips that seed file with a warning and finishes the run.
- `cog-update.sh` left files it wrote with mode 0600 (or 0711 for scripts), because `mktemp` creates private files and a bare `chmod +x` keeps them private. It now sets 644 and 755, as a checkout would.
- `lane-classify.sh` sent any task that contained "product" or "productivity" to the `full` lane, because `prod` matched as a prefix. It now matches `prod` and `production` as whole words.
- Twenty-two skills had no `roles` or `integrations` frontmatter, which `CONTRIBUTING.md` requires. They have both now.
- Dangling references: `kit.toml` (a file no checkout has) is gone from three skills, `loop-ledger.tsv` has a stated row format, `harvest` no longer points at a hook that does not ship, and the `/copy` alias is removed from `lizard`.
- `README.md` no longer claims that cross-references update automatically or quotes results that have no source in the repository. The FAQ describes the update prompts as they work.
- The README and `AGENTS.md` no longer call `fix-agent` and `harvest-curator` read-only.
- `.github/MARKETPLACE.md` is no longer listed in `.gitignore` while it is tracked and shipped.
- Two planning documents under `.claude/` no longer name the author's private vault or any competitor.
- `task-verifier`, `ultragoal`, and `museum-art` no longer name a private browser tool.

### Credits

From [garrytan/gbrain](https://github.com/garrytan/gbrain): the single filing-rules file, the notability gate, back-links, source precedence, exact-match identity, dated relationships, the trust rule for fetched text, protection of confirmed lines, the nightly maintenance cycle behind `/dream`, mechanical checks beside model-written notes, the skillify meta-skill, routing evals, and a report-only context audit. gbrain keeps its pages in a database. COG keeps plain Markdown and adopts the conventions, not the engine.

From [garrytan/gstack](https://github.com/garrytan/gstack): the published per-skill context bill, the cut list and the earn-its-place rule, the two-tier ask and deny design of the safety gate, the redaction check before data leaves the machine, and the skill-reference drift test behind `check-skill-refs.py`.

From the maintainer's own vault: `/lizard`, `/best-of-n` (the pivot tournament follows the [llm-as-a-verifier project](https://github.com/llm-as-a-verifier/TurboAgent)), and the reference bar and gauntlet rounds in `ultragoal` (from the [Gauntlet Loop](https://somethingbig.ai/gauntlet-loop)).

From issues: [#38](https://github.com/huytieu/COG-second-brain/issues/38) worker routing, [#41](https://github.com/huytieu/COG-second-brain/issues/41) `/digest`, [#42](https://github.com/huytieu/COG-second-brain/issues/42) `relations:` frontmatter, [#48](https://github.com/huytieu/COG-second-brain/issues/48) the `00-inbox/` lifecycle, and [#52](https://github.com/huytieu/COG-second-brain/issues/52) the search provider setting.

### Upgrading from 3.17.0

Run `./cog-update.sh`. The safety hooks are not installed for you. To turn them on, run `scripts/install-hooks.sh` for a preview, then `scripts/install-hooks.sh --apply`. The first `/dream` run only proposes changes.

### Upgrading from 3.16.1 or earlier

Run `./cog-update.sh` twice, and answer the prompts on the first run instead of using `--force`. The old script cannot restart itself and knows only its own file list, so the first run installs the new updater and the rewritten validator but not the six new skills, the scripts, the hooks, or the new root documents. The second run, with the new updater, installs them. The first run may end with one syntax-error or `command not found` line, because the old script replaced itself while running. The validator the old script runs may report parity or coverage findings that the first run cannot fix. The second run clears them.

## [3.17.0] - 2026-12-03

### Added

#### Notes can live outside the repository
Contributed by [@barcx](https://github.com/barcx) ([#47](https://github.com/huytieu/COG-second-brain/pull/47)).

The numbered note folders (`00-inbox/` … `06-templates/`) can now live in any folder. The framework stays in the repository, so `git add -A` there no longer reaches the notes.

- `cog.local.yaml` (ignored by Git, never overwritten by updates) holds `vault_path`. Without it, the vault is the repository root, as before. `cog.local.yaml.example` documents the key.
- `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules` and every Kiro power carry one path rule: vault paths resolve against `vault_path`; framework paths stay in the repository; a missing or unreadable vault stops the agent instead of falling back to the repository folders.
- `/onboarding` asks where the notes should live on first run, writes `cog.local.yaml`, creates the folder tree, copies the People CRM templates, and, after you confirm, grants Claude Code access through `permissions.additionalDirectories`. It refuses `/`, the home folder, drive roots and system folders as the vault path. In update mode it can move an existing vault, asking before any delete.
- `cog-update.sh` reads `vault_path`. A leading `~/` is expanded, and the absolute path of the repository itself counts as `.`. With an external vault, the People CRM templates are copied into it without a prompt, only when missing, never overwritten.
- `docs/AGENT-SUPPORT.md` documents the vault location, and `tests/test-vault-location.sh` covers it.

#### Updater path safety, trust boundaries, and a test suite
Contributed by [@imMamdouhaboammar](https://github.com/imMamdouhaboammar) ([#24](https://github.com/huytieu/COG-second-brain/pull/24)).

`cog-update.sh` overwrites framework files inside a user's vault, so it now refuses the inputs that could make that write land somewhere else.

- Backups refuse a destination that already exists or is a symlink, and directories are created only after the nearest existing ancestor is confirmed inside the checkout.
- Every framework path is checked before a write: no absolute paths, no `..` components, no symlink anywhere in the chain, and the parent directory must resolve inside the physical checkout root. Writes go through `mktemp` and `mv`. The upstream executable bit is preserved and compared, so a lost `+x` counts as drift.
- `ensure_remote` refuses to fetch when the existing `cog-upstream` remote no longer matches the trusted URL. `COG_UPSTREAM_URL` exists for the deliberate case.
- An updater that replaces itself restarts once to load the new file list, then rebuilds the plugin mirror and runs the validator.
- A failed plugin-mirror rebuild fails the update. Validator findings after an update print as warnings, because a private skill in your vault can fail the parity checks and the update has already been applied. `./cog-update.sh --validate` and CI fail on any finding.
- `scripts/validate-agent-surface.sh` is rewritten. It checks parity between the Claude, Antigravity, Cursor, and Agent Plugins surfaces, `FRAMEWORK_FILES` coverage, and version alignment across every manifest, `COG-VERSION`, and `.github/MARKETPLACE.md`.
- `checkpoint.sh` validates the result token and removes tab and newline characters from ledger fields. `lane-classify.sh` explain mode matches its decision output.
- `scripts/render-harness-report.py` renders the harness HTML report from a JSON contract. It HTML-escapes every field and accepts only validated base64 image data URIs. `closed-loop` and `ultragoal` point at it instead of asking the agent to fill template tokens by hand.
- 16 hermetic tests under `tests/` use local `git init` fixtures and make no network call. A GitHub Actions workflow runs them with `contents: read` on push and pull request.

### Changed

- The CI workflow and `tests/` stay maintainer-side. They are not in `FRAMEWORK_FILES`: COG users clone this repository as a personal vault, and `./cog-update.sh --force` should not install CI that checks a private vault out onto a hosted runner.
- Harness templates stay inside `.claude/skills/closed-loop/references/`. The renderer's template replaces the manual-fill one at the same path. The duplicate `04-projects/harness/templates/` directory does not ship.
- `team-brief` routes its six collectors to `worker-data-collector` and `worker-file-ops` instead of `general-purpose`, says "team brief" where it still said "daily brief", and saves to `team-brief-YYYY-MM-DD.md`. That matches `AGENTS.md` and no longer collides with the `daily-brief` news skill ([#38](https://github.com/huytieu/COG-second-brain/issues/38)).
- `.cursor-plugin/plugin.json` joins the version alignment check, and its description now states the real skill count.
- `WORKFLOW.md` drops the `04-projects/harness/BACKLOG.md` row, which pointed at a file no checkout has.

### Fixed

- `.gitignore` now ignores `cog-update.sh` backups. The old rule `*.backup.* # created by cog-update.sh` matched nothing: Git does not allow trailing comments, and backups are named `<file>.backup-YYYYMMDD-HHMMSS`. (contributed by @barcx, #47)
- `cog-update.sh --force` and interactive mode stopped after the first updated file. Under `set -e`, `((updated++))` with a zero counter returns status 1 and ends the script. Counters now use `updated=$((updated + 1))`. (contributed by @barcx, #47)
- `cog-update.sh` on Windows (Git Bash, MSYS2) skipped every file whose path starts with a dot, including `.gitignore`, `.claude/skills/*` and `.kiro/*`. MSYS rewrote `cog-upstream/main:.gitignore` into `cog-upstream\main;.gitignore`, so those files looked absent upstream. Upstream reads now go through `upstream_show`, which disables that rewrite for the `git show` call only. (contributed by @barcx, #47)
- `cog-update.sh --force` aborted on macOS system bash 3.2 when only new files were available, because an empty array expanded under `set -u`.
- After an updater restart, the second pass printed "Everything is up to date" and skipped the plugin-mirror rebuild and the validator. It now finishes both.

### Upgrading from 3.16.1 or earlier

Run `./cog-update.sh` twice. The old script does not know the two new files, `scripts/render-harness-report.py` and `cog.local.yaml.example`, so the second run, with the new script, installs them. On the first run, answer the prompts instead of using `--force`: the old force mode aborts on macOS system bash 3.2 with `new_files[@]: unbound variable` when no new file is available. The old script may also print one harmless `command not found` or syntax-error line at the very end, because it replaced itself while running. Later updates restart the new script cleanly.

## [3.16.1] - 2026-11-15

### Fixed

- Correct the team brief orchestration command to `/team-brief` on both skill surfaces. (#37)

## [3.16.0] - 2026-10-23

### Added

#### PM release and content skills
Seven skills that cover what happens after code ships: the release note, the docs article, the demo media, and the posts that announce it. Each one came from a real release cycle and was generalized; product names, channels, repos, and brand values now come from config.

- `release-comms` turns a deployment runsheet and a GitHub milestone into a customer release note with real screenshots and videos from the issues and PRs, docs updates (including older articles the release makes stale), and a Slack announcement draft. Nothing posts without your approval.
- `feature-doc` drives the live app, captures screenshots and a screen recording, and writes a docs article with how-to steps and use cases. A read-only verifier checks it against acceptance criteria before it is done.
- `blog-publish` runs a post from draft to live: bulleted TL;DR, embedded links, ASCII art, a markdown twin for agents, your deploy command, a fetch of the live URL, then social distribution.
- `social-media-kit` makes card images, a terminal banner, and a teaser video or GIF for every post, with upload steps per platform and a screenshot check of the live post.
- `youtube-video-kit` renders a thumbnail and an animated opening title from your brand settings, composes a music bed with ElevenLabs, and writes the upload metadata.
- `terminal-replica` captures your real terminal theme, font, prompt, and statusline before drawing any terminal in a graphic, so agent screenshots look like the real tool.
- `vector-cover` renders flat vector cover illustrations from an HTML and SVG template to a 2400x960 PNG with headless Chrome.

### Changed

- `release-video` gains `plain_demo.py` for demos without a window frame and `human_input.py` for a visible cursor, typing, and corrections, so recorded demos read as a person using the product. `compose_demo.py`, `engine.js`, and `render.py` carry matching fixes.
- `product-ui-taste` gains `references/house-ui-rules.md` (rules for status indicators, external objects rendered in their source's anatomy, controls that never wrap, no hidden overflow menus) and `references/semantic-zoom.md` (management views where zooming in shows richer detail per level).
- `editorial-illustrations` gains a blog figure kit (`assets/blog-figure-kit.html`, `references/blog-figure-kit.md`).
- `no-ai-slop` syncs its eval and source notes with the maintainer's copy.

### Fixed

- `cog-update.sh` now registers files that had never shipped to installed users: `editorial-illustrations/assets/gallery.html` and the `no-ai-slop` `LICENSE`, `SOURCE.md`, and `eval.md`.
- `.cursor-plugin/plugin.json` was three releases behind (3.12.0, 33 skills); it now lists all 43 skills.
- Skill count in README, CLAUDE.md, and AGENT-SUPPORT.md updated from 33 to 43.

## [3.15.0] - 2026-10-02

### Added

#### Controlled-language writing target and output format ladder
Adapted from [Andrej Karpathy's post of 2026-10-02](https://x.com/karpathy/status/2105819303471976479) on how to read model output faster.

- `no-ai-slop` gains a **Controlled-language target**: agent-authored text aims for about 80% of ASD-STE100, the controlled English from aerospace maintenance manuals. Instructions are 20 words max with one action each, descriptive sentences 25 words max, paragraphs 6 sentences max, active voice, one term per meaning, noun clusters three words max, articles kept. Technical terms, code, quotes, and the writer's own voice in edits stay outside the limits.
- `no-ai-slop` gains **ELI5 first for explanations**: an explanation for someone who did not build the thing opens with three sentences of everyday words and one analogy, then the technical detail in STE.
- `no-ai-slop` gains an **Output format ladder**: when the goal is understanding, the agent picks the richest rung the content and medium support (prose, diagram, HTML page, explainer video via `release-video`) and offers the next rung in one line instead of building it unasked.
- `eval.md` gains four checks for sentence limits, term consistency, the ELI5 opener, and format choice.
- `CLAUDE.md` and `.cursorrules` Response Style carry both rules, so agents that never load the skill still follow them.

## [3.14.0] - 2026-09-28

### Added

#### release-video: a release becomes a recap reel and explained demos
A product release goes in as its list of shipped items plus real recordings, and comes out as a 45-75 s motion recap (one scene per feature) and a 30-60 s explained demo per feature. The pipeline came out of one real release video built end to end with Opus 5.5 in a single session of 252 tool calls, then generalized: brand colors, fonts and product names were removed and now live in theme tokens.

- `engine.js` makes every frame a pure function of time, so renders are identical, split across workers, and any frame can be pulled as a still for review before the full render. A 22 s test recap renders 660 frames in about 9 s on six workers.
- Sound effects are declared on the element that moves (`data-sfx`) and land on its animation start. `mix_sfx.py` builds the effects track from those cues.
- Music is generated from a sectioned plan matched to the scene timeline, and `music_check.py` scores candidates for tempo, beat phase and repetition so a looping track is easy to spot and drop.
- `mix_final.sh` ducks music under every effect, normalizes toward -18 LUFS (one loudnorm pass lands within about 1 LU) with true peak under -1.5 dBTP, writes a web copy, and lists silences.
- `compose_demo.py` turns a recording into a demo with a window frame, step captions, labeled speed-ups, and eased zoom plus a highlight ring on the payoff.
- The skill carries seven rules from reviewing the first cut, including sound from motion, no reused ideas from a reference video, complete shapes only, and 6-8 s per feature scene.
- For narrated footage it points to [browser-use/video-use](https://github.com/browser-use/video-use) and treats its own clips as B-roll there.

#### slop-gate: compare models against the gate
`scripts/model_compare.py` replays your Claude Code transcripts through `scan.py` and reports, per model, the share of chat replies and Markdown writes the gate would have refused, the hit rate per rule, workload per human prompt, and punctuation per 10k words. On the maintainer's transcripts from September 15 to 28, with the same rules for every model, the gate would have refused 30.5% of Opus 5 chat replies, 2.4% of Fable 5.1 replies and 3.2% of Opus 5.5 replies.

### Changed

#### no-ai-slop: model-era tells for Opus 5.5
- New section with the measured refusal rates and the tells that replaced the em dash on Opus 5.5: parenthetical stuffing, semicolon chains, bullet-and-bold replies, colon lead-ins. `eval.md` gains a check for them.
- Two structural patterns synced from the maintainer's copy: announcement preambles that restate a visible structure, and meta-narration about the document.

## [3.13.0] - 2026-09-14

### Added

#### slop-gate: the anti-slop rules stop depending on being remembered
`no-ai-slop` is an editor you invoke. `slop-gate` is a scan that runs whether or not anyone remembers it: it reads outgoing text, exits non-zero on a tell, and prints the hit list with surrounding context so the rewrite is targeted.

The gap it closes came from a real failure. A slide deck built by an agent carried paragraphs that passed every rule in the file, under slide titles reading "One harness, four swappable sides", "Four walls, seven accounts", "Five calls to make this month". The rules were filed under writing; the titles were produced in a step the agent treated as layout, where the rules never ran. Every surface nobody named explicitly sat on the unchecked side: table headers, diagram labels, chart legends, button copy, commit messages, memory-file descriptions.

- `scripts/scan.py` works as a CLI (`scan.py FILE`, stdin, glob), as a CI step (exit 1 on a tell), and with `--hook` as a Claude Code PreToolUse/Stop hook. COG still ships no hooks; the wiring is a snippet in the skill for anyone who wants it.
- Two tiers: hard tells fail on one hit (em dash, honesty framing, "not X, it's Y" and its trailing "X, not Y" form, rhetorical headings, "The \<Noun\>" headings, verdict kickers, fake-profound closers, throat-clearing, sycophancy, recap endings, emoji headings). Filler words are counted and fail at three, on the reading that density means decoration.
- Quoted and backticked spans are stripped before scanning, so a style guide can quote the tells it blocks. `slop-ok: <reason>` exempts a whole file.
- Stated limit: regular expressions cannot see invented frameworks, uniform rhythm, or restatement. The skill says so and routes those to `no-ai-slop` detect mode plus a reviewer from a different model family.

#### voice-baseline: measure your own tics before an agent turns them into a style
An agent writing in your voice samples the median of you, not only the median of the internet, and regresses toward your most frequent choices. A generic ban list misses it because the words are yours.

- `scripts/census.py` walks a corpus of your finished writing and reports word counts with a per-file rate, paragraph-ending verdict sentences, kicker closers, endings that ask the reader a question, sentence openers, and heading first words.
- `--check DRAFT` prints only what sits above your corpus rate and exits 1 when anything does, so it fits a pre-publish script.
- Run on a real 27-file archive it found 53 headings starting with "The" and 387 of 2,288 sentences opening the same way: the exact shape people name as an AI tell, learned from the author's own archive rather than from the model.

### Changed

#### no-ai-slop gains scope, measured reader data, and the voice-mode section
- **Scope: every medium.** The rules now name slide titles, kickers, tile and card labels, table headers, diagram labels, chart legends, button copy, alt text, chat and email drafts, issue and PR bodies, commit messages, code comments and memory files, plus the three failing title shapes (number pairing, metaphor for the noun, question as title).
- **Reader-cited tells.** Ranked from a hand-audited sample of 600 posts drawn from 89,239 across 47 subreddits: em dash 7.1%, uniform sentence rhythm 4.0%, "not just X, it's Y" 2.8%, five-paragraph shape and sycophancy 2.5% each, diction memes 1.3%. Two corrections ride along: a keyword scanner ranks "however/thus/hence" first at 6.3% of posts where readers cite them zero times, and the tells readers rank highest cannot be keyword-matched at all.
- **Malicious compliance** named as the failure mode of a ban list: ban the dash and the model reaches for a semicolon or a colon reveal, because the driver underneath is over-explanation and restatement.
- **Voice-mode tells** with the caps that hold in any voice: one verdict sentence per piece, zero kicker closers, no default question ending, one narrative heading pattern, a distinct verb for each action.

## [3.12.0] - 2026-08-25

### Changed

#### The verification harness is opt-in, not mandated
Reported in [#43](https://github.com/huytieu/COG-second-brain/issues/43): `CLAUDE.md` carried four **ALWAYS APPLY** sections mandating the V-model harness on every task, while `WORKFLOW.md` opened by asserting that "every non-`tiny` task walks the V." Nothing in a normal COG session does that, and a mandate no session honors teaches the model to discount every other rule in the file. The harness is good machinery for the runs that want it and pure ceremony on a braindump.

- `CLAUDE.md`: the four sections (V-Model Checkpoints, Closed-Loop Execute, Risk Lanes, Ultragoal) collapse into one **Verification Harness (opt-in, off by default)**. It names the three ways to turn the harness on and states plainly that a session which never invoked it owes no checkpoints, no lane classification, and no evidence ledger. Two rules survive as always-on because they cost nothing: verification observes the artifact, and a worker never grades its own homework.
- `WORKFLOW.md`: new **Scope: opt-in only** section at the top. The V-model text now reads "inside a harness run, every non-`tiny` task walks the V."
- Third opt-in path: `verification_harness: on` in `00-inbox/MY-PROFILE.md` makes the `normal`-lane pipeline the default for build tasks. Absent or `off` means per-request. Added to the onboarding profile template.
- `AGENTS.md`, `README.md`: the harness section leads with opt-in; per-skill trigger lists no longer claim the loop fires "automatically, whenever a task mutates external state".

### Fixed

#### Harness references that pointed at files COG never shipped
Also from [#43](https://github.com/huytieu/COG-second-brain/issues/43): the skills instructed the model to copy templates from `04-projects/harness/templates/`, a directory that does not exist in a COG checkout, and `WORKFLOW.md` closed with an **Install** block calling `.claude/lib/install-harness.sh`, a script that does not exist either. `checkpoint.sh init` would have failed on the same missing template path.

- Templates now ship with the skills, so `/update-cog` keeps them current: `closed-loop/references/spec-template.md`, `closed-loop/references/report-template.html` (self-contained, theme-aware), `retro/references/retro-template.md`, `review-cockpit/references/session-review-template.md`. All four added to the updater's framework file list.
- `checkpoint.sh init` writes the evidence-ledger header inline instead of copying a missing file.
- The Install block is replaced by **No install step**: the two `.claude/lib` scripts ship executable, run directories are created on demand, and COG ships no hooks. The `harvest` nightly block no longer calls the phantom installer, and the `harvest` trigger list no longer claims a SessionEnd hook stages automatically.
- `/execute` never existed as a command; every reference now points at `/closed-loop`. `WORKFLOW.md`'s domain-routing and self-enhancement tables listed skills COG does not ship (`dogfood-release`, `aut-skill-capture`, gstack, lizard) and now list the ones it does.
- Vault-specific leakage removed from the harness surface: the `browser-harness` Python helpers in `closed-loop`, and the `Agent(model="fable")` call shape in `WORKFLOW.md`.
- `CLAUDE.md` said `.claude/agents/` holds 6 agents; it holds 10, and `.claude/lib/` was missing from the framework file list.

## [3.11.0] - 2026-08-24

### Added

#### Structural slop: composition-level anti-slop rules
Word bans catch surface slop ("delve", em dashes); the deeper LLM tell is composition — predictable rhetorical structure with low information gain. Community evidence converged on this: large-scale analyses of perceived AI writing found flat rhythm and polished-but-empty paragraphs outrank word-level tells, and recurring complaints target invented frameworks ("the gate: four decisions"), rhetorical-function headings ("What this is not", "Why this matters"), and straw-man contrasts ("It's not X, it's Y").

- `no-ai-slop` skill: new **Structural slop** section — frameworkification, rhetorical-function headings, negative runway, straw-man corrections, symmetrical exposition, section scaffolding over thin content, artificial resolution, and the master check of marginal information density per paragraph. Composition order: finding → evidence → reasoning → decision, not principle → framework → exposition → takeaway.
- `no-ai-slop` eval: six matching structural checks.
- CLAUDE.md + .cursorrules: **Response Style (ALWAYS APPLY)** section so the rules govern every response, not only draft-editing runs (same hoisting rationale as 3.10.1 — behavioral rules cannot live only in a lazily-loaded skill).
- All 10 agent definitions: compact Response Style block, so subagent reports follow the same composition rules as the lead.

## [3.10.2] - 2026-08-18

### Changed

#### Oversized skill bodies split into bundled `references/`
Everything after a skill's frontmatter loads into context the moment the skill triggers. Five SKILL.md bodies ran past the 500-line figure in the Agent Skills best-practices guidance, the largest at 87 KB, so a task that never touched the appendix material paid for it anyway. Lookup tables and document templates now live in `references/` files the model reads only when it needs them, following the shape `museum-art`, `data-forms` and `editorial-illustrations` already use.

| skill | body before | body after |
|---|---|---|
| `knowledge-consolidation` | 870 | 293 |
| `onboarding` | 553 | 304 |
| `team-brief` | 886 | 473 |
| `product-ui-taste` | 649 | 515 |
| `taste-skill` | 1204 | 786 |

Every move is verbatim. `product-ui-taste` lands just above the guideline and `taste-skill` well above it: what remains in both is live instruction rather than lookup material, and condensing it would be an editorial rewrite with real behavioral risk, not a mechanical move. Stated plainly rather than forced under the number.

### Fixed

#### Bundled reference files now actually ship to installed users
`cog-update.sh` enumerates individual files in `FRAMEWORK_FILES`, and no `references/*.md` had ever been listed. The 13 files under `museum-art/references/`, `data-forms/references/` and `editorial-illustrations/references/` therefore never reached anyone who installed COG — `museum-art`'s own `## References` section pointed at files those users did not have. All 27 reference files are now registered.

**Existing installs: run `./cog-update.sh` twice for this release.** Your local copy of the updater carries the old `FRAMEWORK_FILES` array, so the first run delivers the trimmed skills and the new updater but not the reference files the new array names; the second run picks them up.

Reported in #29, with the measurements reproduced exactly.

## [3.10.1] - 2026-08-18

### Fixed

#### The daily journal is actually ambient now
`daily-journal` described itself as an automatic, passive log the agent keeps for you, but it logged nothing until you invoked it. The cause was architectural, not a missing instruction: the behavioral trigger ("append after finishing a meaningful unit of work") lived inside `SKILL.md`, and a skill body is lazily loaded, so the instruction telling the agent to act ambiently was itself locked behind the manual trigger.

A behavioral trigger cannot live in a lazily loaded file. The trigger now lives on the always-loaded surfaces and the skill body keeps the procedure.

- **`CLAUDE.md`** gains a `## Daily Journal (ALWAYS APPLY)` section carrying the trigger, the do-not-log list, and an explicit opt-out.
- **`.cursorrules`** gains the same rule in its own register, since Cursor does not read `CLAUDE.md`.
- **`AGENTS.md`** names `CLAUDE.md` as the trigger's home so the surfaces agree.
- **`SKILL.md`** stops claiming to be its own trigger and points at where the trigger actually lives.
- `01-daily/journal/` now ships with a `.gitkeep` so the destination exists on a fresh clone.

Also fixes a dangling reference in `daily-journal`'s purpose line: it compared itself to `/daily-checkin`, which this repo does not ship. The skill is `/weekly-checkin`.

Reported in #26, with the correct diagnosis.

## [3.10.0] - 2026-08-07

### Added

#### Agent Plugins standard adoption
COG now conforms to the [Agent Plugins specification 1.0.0](https://agent-plugins.org), the open, vendor-neutral plugin format governed by a Technical Steering Committee with representatives from Amazon, Cursor, Microsoft, OpenAI, and Vercel. Any standard-conformant client can load COG as a plugin directly from a checkout.

- **`plugin.json`** at the repo root: the standard manifest, validated against the published 1.0.0 schema.
- **`skills/`** at the repo root: generated mirror of `.claude/skills/` (the spec's fixed skill location; skills follow the [Agent Skills](https://agentskills.io) format). `.claude/skills/` stays canonical: regenerate with `./scripts/build-agent-plugin.sh`, never edit `skills/` by hand.
- **`scripts/build-agent-plugin.sh`**: one-command mirror rebuild, wired into `cog-update.sh` so framework updates regenerate the surface automatically.
- **Validator coverage**: `validate-agent-surface.sh` now checks the manifest declares the 1.0.0 schema, the mirror matches `.claude/skills/` exactly, and the version is aligned across all four packaging manifests.

### Changed
- Version alignment check now spans `.claude-plugin/plugin.json`, `plugin.json`, `marketplace-entry.json`, and `COG-VERSION`.

## [3.9.0] - 2026-07-29

### Added

#### Antigravity agent format support
A full native surface for Antigravity (agy CLI + IDE), matching Claude Code's coverage: all 33 skills and all 10 agents (6 workers + 4 verifiers).

- **`.agents/skills/<name>/SKILL.md`** — one pointer stub per skill. Each stub carries the same `name`/`description` frontmatter as its Claude Code counterpart, then delegates: "Read `.claude/skills/<name>/SKILL.md` and execute it exactly as written — that file is the authoritative playbook." `.claude/skills/` stays the single source of truth; the Antigravity surface never forks the playbook content.
- **`.agents/agents/<name>.md`** — one pointer stub per agent, same pattern. Read-only verification gates (`task-verifier`, `integration-verifier`) get accurate, non-templated pointer text rather than the generic worker "Output Rule" line, since they don't write files.
- **`.agents/rules/cog.md`** — the Antigravity operating-policy entry point. Reads `CLAUDE.md` at the repo root and applies it, with explicit substitutions: `.claude/agents/<name>` workers → `.agents/agents/<name>.md` via `invoke_subagent`; the Model Routing table's `sonnet` → `model: flash`.

### Changed
- **Agent Support Matrix** (`README.md`, `docs/AGENT-SUPPORT.md`) now lists Antigravity as a full surface alongside Claude Code and `AGENTS.md`.
- `cog-update.sh` `FRAMEWORK_FILES` gained all 44 `.agents/*` paths, so `/update-cog` keeps the Antigravity surface current going forward.
- Packaging rule 2 in `docs/AGENT-SUPPORT.md` now requires updating the matching Antigravity stub whenever a Claude Code skill changes.

### Known follow-up
- `scripts/validate-agent-surface.sh` does not yet check `.agents/` parity against `.claude/skills/` — drift between the two surfaces would currently go undetected by the validator. Left out of this change to keep it scoped to adding the surface itself.

## [3.8.1] - 2026-07-27

### Added

#### Paired anti-slop design skills (2)
The two skills held back from v3.8.0 pending a provenance check, now confirmed original and shipped. They are a **pair with a hard boundary**, because the two surfaces fail in opposite ways and a single "make it look good" skill gets both wrong.

- **`taste-skill`**: landing pages, portfolios, marketing, editorial. Most model design output is bad because it jumps to a default aesthetic instead of reading the room, so this forces a one-line **Design Read** (page kind, audience, vibe signals, existing brand assets, quiet constraints) before any code. Explicit variance/motion/density dials, real design systems where they apply, audit-first on redesigns, strict pre-flight check.
- **`product-ui-taste`**: dashboards, data tables, forms, wizards, settings, list/detail, admin consoles, app shells. Marketing UI lives on first impression; product UI lives on the hundredth use, under real data, by someone doing a job. The failure mode is not a templated aesthetic, it is a prototype that dies on contact with real data. Forces a **Product Read** and three dials (`DENSITY`, `DATA_COMPLEXITY`, `CONSEQUENCE`), budgets the frame in pixels top-down before content, and enforces the anti-defaults: rows instead of card-soup, correct scroll ownership, sticky headers, frozen-column offsets, z-index tiers, plus the states marketing UI never has (read-only, permission-denied, plan-locked).

**The boundary is the point.** `taste-skill` hands dense product UI to `product-ui-taste`; never run both on the same component. On a mixed brief (a landing page with an embedded live dashboard), `taste-skill` takes the hero and `product-ui-taste` takes the product surface.

Both resolve the host design system's **real** API before writing UI rather than inventing component props, and map across Carbon, Polaris, Atlaskit, Fluent, Primer, Material 3, Radix/shadcn, and Ant.

### Changed
- **Skill count 31 → 33** across all manifests, `AGENTS.md`, `README.md`, `SETUP.md`, `.github/MARKETPLACE.md`, and `docs/AGENT-SUPPORT.md`.
- `.gitignore` now covers harness runtime artifacts (`.claude/logs/`, `04-projects/harness/runs/`), which `checkpoint.sh` and `/execute` write per-user and which should never land in a user's commits.
- `.github/MARKETPLACE.md` release checklist gained the three steps that were being done by hand: refresh the packaged-version line, cut a GitHub Release, re-index the directories.

## [3.8.0] - 2026-07-27

### The Closed-Loop Harness

v3.7.0 made trust a runtime decision for stored facts and mutations. v3.8.0 asks the harder question: **who checks the checker?**

The unit of work in v3.7.0 was a skill run. A skill run reports success. Nothing above it decides whether that success was real, because the only thing that ever looked at the result was the agent that produced it. That is not a verification problem, it is a *structural* one. The worker grades its own homework.

v3.8.0 replaces the flat skill run with a **V-model lifecycle**. Work descends the left arm (goal → falsifiable criteria → tasks), builds at the apex, and ascends the right arm through gates that each demand **evidence traced back to a criterion ID**. A criterion with no evidence row does not ship. An evidence row with no criterion is noise. The verifier is a separate agent, read-only, with fresh context and no access to the worker's narrative. It looks at the artifact.

Two ideas do most of the work:

- **The worker never grades its own homework.** Verification is a different agent, observing the artifact (curl the URL, re-read the file on disk, screenshot the page), never the summary the worker wrote about it.
- **Ceremony scales with blast radius.** Five risk lanes mean a one-line fix doesn't pay for a spec and an integration verifier, while a publish does.

Closed-loop execution and the risk-lane concept are adapted from [dwarves-kit](https://github.com/dwarvesf/dwarves-kit); the V-model framing comes from SDLC practice.

### Added

#### New Skills: Verification Harness (5)
- **`closed-loop`**: the execute pipeline is CP-2 plan → CP-3 build → CP-3v component verify → CP-4 integration verify → CP-5 acceptance. Dispatches a fresh-context, read-only `task-verifier`, routes `FAIL:fixable` to `fix-agent` (max 2 retries), escalates otherwise. Every verify step emits `EVIDENCE <AC-id> | <CP> | PASS|FAIL | <observation> | <artifact>`.
- **`ultragoal`**: for goals too big to ship in one session. One spec with a north-star and `AC-n` criteria, decomposed into phases, each phase a complete closed-loop run with its own evidence bundle. A living `STATUS.md` lets a cold session resume without re-reading history. Two acceptance gates: per-phase, and a final north-star verifier that checks every criterion has a PASS row. Ultragoals never downgrade the lane, because wrongness compounds across sessions.
- **`harvest`**: captures durable session learnings (corrections, rejected outputs, non-obvious discoveries, repeated friction) at the session boundary and **stages** them. Auto-promoting session noise into durable knowledge poisons the well, so nothing reaches `05-knowledge/` without approval.
- **`retro`**: CP-7. Audits not just whether checkpoints passed but whether the **evidence was any good**: did each row observe an artifact, or restate a tool return value? Identifies which gates caught real problems and which were ceremony.
- **`review-cockpit`**: one living review doc per multi-item session. Cockpit header (Progress / Working folder / Context) plus per-item cards with a **🗒 Your call** approval slot you edit in place. The doc is the interaction surface, not a summary of it.

#### New Skills: Craft (5)
- **`no-ai-slop`**: edit a draft sharper while preserving voice, or detect slop without rewriting. Guards both failure directions: leaving AI patterns in, and stripping distinctive voice out along with them. Vendored from [petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop) (MIT, with `LICENSE` and `SOURCE.md`).
- **`editorial-illustrations`**: a generative guide, not a template gallery. Teaches the **claim → geometry** method: extract what the text argues, find where the point is, derive the right geometry from the claim's shape, then render a self-contained, theme-aware, reduced-motion-safe HTML/SVG figure with a grayscale ramp and exactly one accent.
- **`data-forms`**: 20+ chart and diagram forms with when-to-use and failure modes, plus the encoding decisions that carry across all of them (takeaway headline, direct labels, kill the axis, highlight-and-mute, show the caveat). Style-agnostic: a repertoire, not a palette.
- **`museum-art`**: source real public-domain artwork from museum open-access APIs (Met, Cleveland, SMK, Rijksmuseum, NGA, Art Institute of Chicago, Getty, Smithsonian) instead of AI-generated or stock imagery. Keyless recipes per institution, licensing rules included, fetched fresh so visuals don't repeat.
- **`daily-journal`**: a passive work journal the agent keeps *for* you. Appends entries after meaningful work; the record exists even on days you'd never sit down to write one.

#### New Agents (4)
All read-only except `fix-agent`, all fresh-context, none can mutate external state:
- **`task-verifier`** (CP-3v): checks worker output against acceptance criteria by observing the artifact.
- **`integration-verifier`** (CP-4): cross-task wiring and global acceptance for multi-task specs.
- **`fix-agent`**: targeted fixes after a `FAIL:fixable` verdict; implements only what the verifier flagged, max 2 attempts.
- **`harvest-curator`** (CP-7): shapes session learnings into adoption notes; propose-only.

#### New Framework Files
- **`WORKFLOW.md`**: the V-model lifecycle covers checkpoint table, gate classes (blocking vs advisory), the evidence row contract, risk-lane checkpoint depth, the verification pipeline, and file homes for specs, evidence bundles, and retro output.
- **`.claude/lib/checkpoint.sh`**: records checkpoint results to a run's evidence ledger.
- **`.claude/lib/lane-classify.sh`**: classifies a task into a risk lane (`classify` for the verdict, `explain` for the reasoning).

#### New Protocols in CLAUDE.md
- **V-Model Checkpoints**: CP-1 through CP-7 with per-lane blocking rules, the two-way verification requirement, and the **cross-model flagship gate**: on high-stakes runs, overlay a flagship model that is *not* the lead's own as advisor at CP-1 and critic at CP-4/5/6. Same-family verifiers share the lead's blind spots; a different family catches a different error class.
- **Closed-Loop Execute**: the pipeline, the five lanes, and when a verifier subagent is actually warranted. Notably: on `normal`-lane read-only work the lead verifies inline, because spawning an agent to re-read a file the lead just wrote buys nothing.
- **Risk Lanes**: `tiny` / `normal` / `full` / `bug` / `backfill`, classified before executing.
- **Ultragoal**: one spec, phases as full closed-loop runs, a living status ledger, two acceptance gates.
- **Visual Verification**: UI/UX work is not verified by a DOM check. The DOM can be present and the pixels still wrong. Capture the render, *read the image*, name the discrepancy, fix it, re-capture.
- **Delegation Cap**: delegation costs context re-establishment on both ends. Fan out only for genuinely independent, sizeable tracks; if one subagent can do it, use one.

### Changed
- **Skill count 21 → 31**, **agents 6 → 10** across `plugin.json`, `.cursor-plugin/plugin.json`, `marketplace-entry.json`, `AGENTS.md`, `README.md`, `SETUP.md`, `.cursorrules`, `.github/MARKETPLACE.md`, and `docs/AGENT-SUPPORT.md`.
- **Model Routing table** extended with the four new agents (all Sonnet).
- **`cog-update.sh`**: `FRAMEWORK_FILES` now covers the 10 new skills, 4 new agents, `WORKFLOW.md`, and both `.claude/lib/` scripts.
- Version bumped to **3.8.0** across `COG-VERSION` and all manifests.

## [3.7.1] - 2026-07-10

### Added

#### Engineering Discipline protocol in CLAUDE.md
Operating rules for agents doing engineering work through COG:

- **Code comments** — no decorative comment separator blocks (`// ====`, `/* ==== Section ==== */`, full-line dividers); plain comments and blank lines separate sections.
- **Git** — never `git reset --hard` or `git commit --amend` unless explicitly asked; new commits only, recover via `git reflog`. Commitlint / Conventional Commits standards. Non-interactive flags (`GIT_EDITOR=true`, `--no-edit`) for commands that would prompt.
- **Pull requests** — check for and follow the repo's PR template; review replies in-thread via `gh api .../pulls/comments/{id}/replies` (never a new parent comment), resolve threads via GraphQL `resolveReviewThread`, no pleasantries — state what changed, which commit, and why.
- **Interaction** — read every user-provided file before responding; answer explanatory questions verbally before invoking tools, and wait for an explicit request before investigating or changing code.

### Changed
- Version bumped to **3.7.1** across `COG-VERSION` and all plugin manifests.

## [3.7.0] - 2026-07-10

### Runtime Trust

v3.6.0 taught iterative skills to trust mechanical checks over self-report. v3.7.0 extends the same philosophy to everything COG stores and everything COG publishes: **trust is a runtime decision, not a property of a stored item or a returned status code.** Two failure modes drive this release (adapted from "From Model Scaling to System Scaling: Scaling the Harness in Agentic AI", Gu, UC Berkeley, arXiv:2605.26112):

- **stale-but-confident** — a memory that was correct when written silently drifts after the environment changes, yet still ranks high at recall and gets acted on.
- **confident-but-unchecked** — a mutation step returns plausible output that no downstream layer validates.

### Added

#### New Skills
- **`memory-hygiene`** (`.claude/skills/memory-hygiene/SKILL.md`) — periodic trust sweep of persistent memory and durable knowledge notes. Classifies claims (environment-dependent vs preference/judgment), re-verifies the former against the live environment with cheap checks (`ls`, `curl`, `gh`), stamps `last_verified` + `confidence` into frontmatter, fixes verified-wrong facts in place, and proposes (never auto-applies) archiving obsolete entries. One sweep report per run with a drift scorecard and deltas vs the previous sweep.
- **`content-factory`** (`.claude/skills/content-factory/SKILL.md`) — autonomous content pipeline designed for unattended scheduled runs: scout → triage (scored 1-5 on trend momentum, beat fit, unique angle) → produce (format ladder decided by substance) → publish (environment gate + mandatory post-condition check) → ledger. Ledger-based dedup, hard per-night volume caps shared across runs, and a voice checklist where any failure deletes the draft. An empty run is a valid run.

#### New Protocols in CLAUDE.md
- **Skill Post-Condition Rule** — every skill run that mutates external state must end by observing the mutated *artifact* (curl the URL, re-fetch the ticket, screenshot the post), never just the tool's return value. Read-only skills exempt. New mutating skills must ship a "Verify" step.
- **Citation Verbatim & Verifier Pass** — for skills producing auditable claims about external sources: (1) every citation carries the actual line text in backticks — if you can't quote it verbatim, drop the claim; (2) opt-in adversarial verifier pass that re-fetches each cited URL and tags claims `Verified | Weakened | Falsified` before publishing.
- **Fresh-Context Isolation** — when fanning out parallel workers, pass each only the digested context it needs; pasting a prior worker's raw output induces *narrativisation* (the worker classifies the orchestrator's framing instead of independently reading the source).
- **Single-File Deliverable Rule** — one deliverable file per run: fan-out staging is fine mid-run, but the final step consolidates (synthesis on top, appendix of sources) and deletes staging files.

#### New Documentation
- **`docs/SKILL-DISTILLATION.md`** — the "explore once, execute cheap" meta-pattern: one expensive exploration by a strong model distilled into a layered skill artifact (router / recipes / healing tree / map shards) that a small model executes at a fraction of the cost. Includes the PASS / FAIL-REAL / FAIL-STALE / BLOCKED verdict taxonomy that routes "the world changed" to skill maintenance and "the world is wrong" to real reporting. Field-validated: $4.63 exploration once → $0.11 per execution on a Haiku-class model.

### Changed
- Skill count 19 → **21** across README, SETUP, AGENTS.md, CLAUDE.md, MARKETPLACE.md, docs/AGENT-SUPPORT.md, and all plugin manifests.
- CONTRIBUTING.md skill guidelines: mutating skills must ship a Verify step; don't write "show your reasoning" instructions into skills (reasoning models handle it internally — state goals and constraints instead).
- Version bumped to **3.7.0** across `COG-VERSION`, `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, and `marketplace-entry.json`; added runtime-trust keywords for marketplace discoverability.

## [3.6.0] - 2026-06-22

### Loop Engineering for Iterative Skills

Skills whose work is genuinely iterative now carry explicit loop-engineering structure: a named loop, a deterministic verifier, layered termination conditions, and in-loop context management. This extends COG's verification-first philosophy from "sources required" to "trust mechanical checks, never the agent's own self-report."

### Added

#### New Skill
- **`loop-engineering`** (`.claude/skills/loop-engineering/SKILL.md`) — canonical COG loop vocabulary and design aid: the act-observe-verify cycle, the five termination conditions (deterministic verifier, hard cap, budget guard, no-progress detection, human escalation), in-loop context management (compaction, pruning, externalize-to-vault, sub-agent isolation), a named-pattern table, and failure modes. Documented in AGENTS.md and registered across all marketplace manifests.

#### Per-Skill Loop Sections
- **daily-brief**: verify-retry loop. Search → fetch → deterministic verify (7-day window + source tier + 2-source minimum + dedup) → re-search until enough verified items or stop condition. No-progress detection replaces backfilling with stale news.
- **knowledge-consolidation**: loop-until-dry extraction with a completeness critic. Traceability and coverage are mechanical checks; per-domain worker isolation in team mode.
- **url-dump**: fetch-retry loop with a quality gate. Retry failed fetches a different way, gate on extraction quality and confidence, escalate to the user instead of filing low-confidence guesses.
- **weekly-checkin**: per-domain scan loop plus human-in-the-loop reflection, gated by a coverage checklist over active projects and domains.

### Fixed

#### Marketplace Manifest Consistency
- **`scout`** skill is now registered in `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, and `cog-update.sh` (it shipped as a skill but was missing from the manifests, which failed `scripts/validate-agent-surface.sh`).
- Skill count corrected to **19** across plugin.json, cursor manifest, MARKETPLACE.md, and architecture metadata.
- `marketplace-entry.json` version realigned with `plugin.json` and `COG-VERSION`.

### Changed
- Version bumped to **3.6.0** across `COG-VERSION`, `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, and `marketplace-entry.json`.
- Added `loop-engineering` / `agent-loop` keywords to manifests for marketplace discoverability (skills.sh, agentskill.sh, cursor.directory).

### Skills Skipped (loops add little)
- **braindump** (linear capture), **onboarding** (already conversational human-in-the-loop).

## [3.5.0] - 2026-04-16

### Specialist Sessions, People CRM & Worker Agents

COG now includes a worker agent architecture (inspired by [garrytan/gstack](https://github.com/garrytan/gstack) specialist sessions and [garrytan/gbrain](https://github.com/garrytan/gbrain) knowledge patterns), a people CRM system with tiered enrichment for progressive team knowledge, and operational protocols that make multi-agent workflows faster and more reliable.

### Added

#### Worker Agent Architecture (`.claude/agents/`)
- **`worker-data-collector`** — Structured extraction from GitHub, Slack, Jira, Linear, or file system (Sonnet)
- **`worker-researcher`** — Web research with source citations and evidence extraction (Sonnet)
- **`worker-file-ops`** — Vault file operations, metadata updates, profile maintenance (Sonnet)
- **`worker-executor`** — Pre-approved mutations: Jira transitions, Linear updates, API calls (Sonnet)
- **`worker-publisher`** — Publishing to Slack, Confluence, Notion, webhooks (Sonnet)
- **`brief-people-updater`** — Batch-update people profiles from meetings, briefs, and Slack data (Sonnet)

#### People CRM System
- **`05-knowledge/people/README.md`** — People CRM documentation with design principles, file naming, citation format
- **`06-templates/people-profile-template.md`** — Two-layer profile template (Compiled Truth + append-only Timeline)
- Progressive, evidence-based profiles built from meetings, Slack, PRs, and daily interactions
- Mandatory source citations with confidence levels (high/medium/low)

#### Operational Protocols in CLAUDE.md
- **Model Routing** — Sonnet workers for data collection/publishing, Opus lead for reasoning/synthesis
- **Worker Output Rule** — Workers write to `/tmp/` files and return only a status + path (eliminates slow token generation)
- **Brain-First Knowledge Protocol** — Read `05-knowledge/` before answering people/project/strategy questions
- **Citation Rule** — Source attribution required for factual statements in durable notes

### Changed (includes v3.4.1 packaging fixes)

- **`README.md`** — Added Worker Agents section, People CRM section, updated vault structure and mermaid diagrams, added agent support matrix
- **`AGENTS.md`** — Added Worker Agents documentation, People CRM commands, updated vault structure with people/ and agents/
- **`SETUP.md`** — Added worker agents and people CRM to directory structure, updated skill counts
- **`CLAUDE.md`** — Major additions: model routing, worker output rule, brain-first protocol, citation rule, knowledge system in vault structure
- **`CONTRIBUTING.md`** — Added agent contribution guidelines and coding conventions for `.claude/agents/`
- **`.claude-plugin/plugin.json`** — Bumped version, added agents metadata, updated architecture description
- **`marketplace-entry.json`** — Bumped version to 3.5.0
- **`cog-update.sh`** — Added 8 new framework files (6 agents + people README + profile template)
- **`COG-VERSION`** — Bumped 3.4.0 → 3.5.0
- **`docs/AGENT-SUPPORT.md`** — Canonical support matrix for all agent surfaces
- **`scripts/validate-agent-surface.sh`** — Release/install validator
- **`.github/MARKETPLACE.md`** — Rewritten for current package model

### Design Decisions
- **gstack-inspired specialist lanes**: Capture, Synthesis, Publishing, Team Intelligence, Repo Maintenance — clear operating gears instead of one generic agent session
- **Sonnet for I/O, Opus for thinking**: Workers handle data-heavy tasks cheaply and in parallel; the lead session does reasoning and editorial judgment
- **File-based worker output**: Writing to `/tmp/` then reading is instant; generating thousands of tokens as agent output takes minutes
- **People profiles are append-only**: Timeline history is never rewritten — only the Compiled Truth section updates as understanding evolves
- **Citation-first culture**: Every factual claim in knowledge notes traces to a source with confidence level

## [3.4.0] - 2026-03-12

### PM Workflow Skills & Auto-Research

COG now includes a complete product management workflow (6 skills) and a deep strategic research engine. PM skills cover the full lifecycle from PRD to release notes to knowledge base maintenance, with multi-tracker support (Linear, GitHub Issues, Jira) and optional Confluence/Notion publishing.

### Added

#### Auto-Research Skill
- **`auto-research`** — Deep strategic research engine inspired by Karpathy's autoresearch
  - Decomposes strategic questions into 5-7 parallel research threads
  - Spawns parallel agents (team mode) for simultaneous web research
  - Synthesizes into actionable analysis with scenarios, options, and recommendations
  - Always includes emerging tech thread for pre-mainstream concepts
  - Saves to `05-knowledge/research/`

#### PM Workflow Skills (6 new skills)
- **`create-user-story`** — Create user stories with duplicate checking
  - Multi-tracker: Linear (MCP), GitHub Issues (`gh` CLI), Jira (API)
  - Standard As a/I want/So that format with Given/When/Then acceptance criteria
  - Automatic duplicate detection before creation
- **`generate-prd`** — Draft product requirement documents
  - Standard sections: Problem, Goals, Non-goals, User workflows, Requirements, Risks, Metrics
  - Approval gate before any external publishing
  - Saves to `04-projects/[project]/PRDs/`
- **`generate-release-notes`** — Generate release notes from any source
  - GitHub milestones, Linear cycles, or manual input
  - Auto-categorizes: Enhancements, Technical Improvements, Bug Fixes
  - Saves to `04-projects/[project]/releases/`
- **`export-open-issues`** — Audit and export open issues
  - Multi-tracker support with stale issue detection
  - Priority distribution and assignee load analysis
  - Saves structured report to `04-projects/[project]/audits/`
- **`publish-to-confluence`** — Publish vault markdown to Confluence
  - Create or update pages with approval gate
  - Requires Confluence integration active
- **`update-knowledge-base`** — Maintain product knowledge base
  - Accepts feature updates, release data, or both
  - Cross-references PRDs and release notes
  - Optional Confluence/Notion sync with approval

#### Skill Metadata
- All 7 new skills have `roles` and `integrations` fields in YAML frontmatter
- PM skills: `roles: [product-manager, engineering-lead, founder]`
- Auto-research: `roles: [product-manager, engineering-lead, founder, all]`

### Changed

#### Documentation
- **`README.md`** — Added PM Workflow Skills section, Strategic Research section, updated mermaid diagrams, vault structure (17 skills), roadmap
- **`AGENTS.md`** — Added 7 new skill commands with full documentation, PM Workflow lifecycle description
- **`SETUP.md`** — Updated skill counts (10 → 17), updated directory structure
- **`GEMINI.md`** — Updated available skills list
- **`CLAUDE.md`** — Updated skill count to 17
- **`CONTRIBUTING.md`** — No structural changes needed (existing conventions apply)
- **`CHANGELOG.md`** — This entry

#### Version & Metadata
- **`COG-VERSION`** — Bumped 3.3.0 → 3.4.0
- **`.claude-plugin/plugin.json`** — Bumped version, updated skill count to 17, added 7 new skills
- **`marketplace-entry.json`** — Bumped version to 3.4.0
- **`cog-update.sh`** — Added 7 new skills to FRAMEWORK_FILES array

### Design Decisions
- **Multi-tracker architecture**: PM skills check `MY-INTEGRATIONS.md` and work with Linear, GitHub, or Jira — graceful degradation when trackers are unavailable
- **Approval gates**: Publishing to external services (Confluence, Notion) always requires explicit user confirmation
- **Vault-first output**: All PM artifacts save to vault (`04-projects/`, `05-knowledge/`) before any external publishing
- **PM lifecycle flow**: Skills designed as a pipeline: Research → PRD → Stories → Development → Release Notes → KB Update

---

## [3.3.0] - 2026-02-25

### Role Packs & Integration Discovery

COG now matches your role during onboarding to personalize skill recommendations and integration suggestions. A PM and an engineer see different skill priorities. New roles can be added by dropping a file.

### Added

#### Role Packs (`.claude/roles/`)
- **7 role pack files** — each defines per-role skill recommendations and integration needs:
  - `_template.md` — starter for custom roles
  - `product-manager.md` — skills: team-brief, comprehensive-analysis, meeting-transcript, daily-brief, braindump, etc. Integrations: GitHub, Linear, Slack, PostHog, Notion, HackMD
  - `engineering-lead.md` — engineering-focused with team management emphasis. Integrations: GitHub, Linear, Slack, PostHog
  - `engineer.md` — individual contributor focus. Integrations: GitHub
  - `designer.md` — design and UX research focus. Integrations: Slack, Notion
  - `founder.md` — all skills, all integrations recommended
  - `marketer.md` — growth and content focus. Integrations: Slack, Notion, PostHog
- Each role pack contains YAML frontmatter with `role_id`, `display_name`, and `aliases` for fuzzy matching during onboarding

#### Onboarding Enhancements
- **Step 5.5 — Role Pack Matching**: After extracting role text, scans `.claude/roles/*.md` for matching `role_id` or `aliases`. Presents role-specific skill and integration recommendations
- **Step 5.6 — Integration Discovery**: Presents role pack's recommended integrations with role-specific explanations. Generates `00-inbox/MY-INTEGRATIONS.md` with Active/Disabled sections
- **Updated MY-PROFILE.md template**: Now includes `role_pack` in YAML frontmatter
- **Updated WELCOME-TO-COG.md template**: New "Skills for Your Role" section with role-ordered skills, and "Your Integrations" section

#### Skill Metadata
- All 10 skills now have `roles` and `integrations` fields in YAML frontmatter
  - Core skills (onboarding, braindump, daily-brief, etc.): `roles: [all]`
  - Team skills (team-brief, comprehensive-analysis): `roles: [product-manager, engineering-lead, founder]`
  - Meeting-transcript: `roles: [product-manager, engineering-lead, founder, designer]`

#### Framework Configuration
- **`CLAUDE.md`** rewritten as universal framework file with Role Packs and Integration Preferences sections (no longer personal config)

### Changed

#### Documentation
- **`README.md`** — Added "Role Packs" section, updated vault structure diagram with `.claude/roles/`, updated roadmap
- **`SETUP.md`** — Updated skill counts, added role packs to onboarding output, added MY-INTEGRATIONS.md
- **`AGENTS.md`** — Updated onboarding command with role matching and integration discovery, added team intelligence skills, updated vault structure and configuration section
- **`GEMINI.md`** — Updated vault structure with role packs and integrations file
- **`CONTRIBUTING.md`** — Updated skill frontmatter convention to include `roles` and `integrations` fields, added role pack contribution guidelines
- **`CHANGELOG.md`** — This entry

#### Version & Metadata
- **`COG-VERSION`** — Bumped 3.2.0 → 3.3.0
- **`.claude-plugin/plugin.json`** — Bumped version, updated skill count to 10, added `rolePacks: 7` metadata
- **`marketplace-entry.json`** — Bumped version to 3.3.0
- **`cog-update.sh`** — Added 7 role pack files, CLAUDE.md, and 3 team intelligence skills to FRAMEWORK_FILES array

### Design Decisions
- **File-based role packs**: New roles added by dropping a `.md` file — no code changes needed
- **Alias-based matching**: Fuzzy matching via aliases handles variations like "PM", "product lead", "head of product"
- **Integration discovery during onboarding**: Rather than skills failing at runtime, integrations are configured upfront
- **CLAUDE.md as framework file**: Moves from personal config to universal instructions that work for any user

---

## [3.2.0] - 2026-02-09

### Upstream Update System

Users who fork or clone COG can now safely pull framework updates (skills, docs, scripts) without risking merge conflicts with their personal content.

### Added

#### Update Tooling
- **`cog-update.sh`** — Interactive bash script for updating framework files
  - `--check`: See available updates without making changes
  - `--dry-run`: Preview what would change
  - `--force`: Update all framework files at once
  - Interactive mode: Per-file prompts with diff, backup, and skip options
- **`/update-cog` skill** — Available in all 4 agent formats:
  - `.claude/skills/update-cog/SKILL.md` (Claude Code)
  - `.kiro/powers/cog-update/POWER.md` (Kiro)
  - `.gemini/commands/update-cog.toml` + `.gemini/skills/update-cog.md` (Gemini CLI)
  - `AGENTS.md` updated with `/update-cog` command (OpenAI Codex, others)
- **`COG-VERSION`** — Single-line version tracking file (currently `3.2.0`)

#### Content/Framework Separation
- **`.gitkeep` files** in all 15 content directories — preserves directory structure in upstream while `.gitignore` excludes user content
- **`.gitignore` rewrite** — Content folder ignores now active by default with `.gitkeep` whitelisting

#### Directory Structure Preservation
- `.gitkeep` added to: `00-inbox/`, `01-daily/`, `01-daily/briefs/`, `01-daily/checkins/`, `02-personal/`, `02-personal/braindumps/`, `03-professional/`, `03-professional/braindumps/`, `04-projects/`, `05-knowledge/`, `05-knowledge/consolidated/`, `05-knowledge/patterns/`, `05-knowledge/timeline/`, `05-knowledge/booklets/`, `06-templates/`

### Changed

#### Documentation
- **`README.md`** — Added "Keeping COG Updated" section, FAQ entries for updates, updated roadmap
- **`SETUP.md`** — Added comprehensive "Keeping COG Updated" section with all 3 update methods
- **`AGENTS.md`** — Added `/update-cog` command, version & updates configuration section
- **`GEMINI.md`** — Added `/update-cog` to available skills list
- **`CONTRIBUTING.md`** — Added version bump protocol to "Before You Start" section
- **`CHANGELOG.md`** — This entry

#### Integration
- **`.claude-plugin/plugin.json`** — Added update-cog skill, bumped version to 3.2.0
- **`marketplace-entry.json`** — Bumped version to 3.2.0
- **`.claude/skills/onboarding/SKILL.md`** — Added "Keeping COG Updated" to welcome guide template
- **`.kiro/powers/cog-onboarding/POWER.md`** — Added update mention to wrap-up section

### Removed
- **`example-vault/`** — Removed empty directory (contained only `.DS_Store`), replaced by `.gitkeep` files

### Design Decisions
- **Remote name `cog-upstream`**: Works for both fork and clone users without conflicting with `origin`
- **`git checkout <remote>/<branch> -- <file>`**: Surgical file replacement with zero conflict risk
- **Self-updating script**: `cog-update.sh` is in the framework file list, so it updates itself
- **Active .gitignore**: Content folder ignores are on by default so new users get safe defaults

---

## [3.1.0] - 2026-02-03

### Obsidian Tasks Plugin Integration

Tasks generated by COG skills now use the Obsidian Tasks emoji format, making them queryable in Tasks dashboards, daily notes, and date-based filters.

### Added

#### Obsidian Tasks Emoji Format
- All task items now include `📅 YYYY-MM-DD` due dates calculated from context
- **braindump**: "Immediate (24-48 hours)" → tomorrow's date, "Short-term (1-2 weeks)" → +1 week
- **daily-brief**: "Immediate Actions (Today/This Week)" → today or end of week
- **url-dump**: Practical takeaways → +1 week, Evaluation tasks → progressive dates (3 days to 2 weeks)
- **weekly-checkin**: Next steps and carry forward items → next week dates

### Changed

#### Skill Templates Updated
- `.claude/skills/braindump/SKILL.md` - Action Items section with calculated due dates
- `.claude/skills/daily-brief/SKILL.md` - Opportunities & Recommendations with due dates
- `.claude/skills/url-dump/SKILL.md` - Practical Takeaways and Evaluation Status with due dates
- `.claude/skills/weekly-checkin/SKILL.md` - Next Steps and Carry Forward Items with due dates

#### Kiro Powers Updated
- `.kiro/powers/cog-braindump/POWER.md` - Matching emoji date format
- `.kiro/powers/cog-daily-brief/POWER.md` - Matching emoji date format
- `.kiro/powers/cog-url-dump/POWER.md` - Matching emoji date format
- `.kiro/powers/cog-weekly-checkin/POWER.md` - Matching emoji date format

#### Documentation Updated
- `agents.md` - Universal documentation now mentions Obsidian Tasks format
- `README.md` - Added Obsidian Tasks compatibility to features
- `SETUP.md` - Added optional Obsidian Tasks plugin recommendation

### Example Output

Before:
```markdown
### Immediate (24-48 hours)
- [ ] Check regional availability
```

After:
```markdown
### Immediate (24-48 hours)
- [ ] Check regional availability 📅 2026-02-04
```

### Benefits

- Tasks now appear in Obsidian Tasks dashboard queries
- "Due today", "Due this week" filters work correctly
- Daily notes can pull in relevant tasks automatically
- Full compatibility with Tasks plugin workflows

### Reference

- [Obsidian Tasks Emoji Format](https://publish.obsidian.md/tasks/Reference/Task+Formats/Tasks+Emoji+Format)

---

## [3.0.0] - 2026-01-19

### Multi-Agent Support - COG Goes Agentic

This release transforms COG from a Claude Code-only system to a truly agent-agnostic second brain that works with multiple AI platforms.

### Added

#### Multi-Agent Architecture
- **`agents.md`** - Universal agent documentation for OpenAI and other agents
  - Documents all 6 skills with triggers, purposes, and outputs
  - Works with any AI that reads markdown
  - Includes vault structure and quick start guide

- **`.kiro/powers/`** - Native Kiro support with 6 powers
  - `cog-onboarding/POWER.md` - Profile setup
  - `cog-braindump/POWER.md` - Thought capture
  - `cog-daily-brief/POWER.md` - News intelligence
  - `cog-weekly-checkin/POWER.md` - Weekly reflection
  - `cog-knowledge-consolidation/POWER.md` - Framework building
  - `cog-url-dump/POWER.md` - URL bookmarking

#### New Skill
- **url-dump** - Quick capture URLs with automatic content extraction
  - Fetches and extracts content from URLs
  - Auto-categorizes into booklets (articles, tools, reference, etc.)
  - Generates insights and key takeaways
  - Saves to `05-knowledge/booklets/` or project resources

### Changed

#### Rebranding
- **COG = Cognition + Obsidian + Git** (previously Claude + Obsidian + Git)
- Positioned as "agentic second brain" rather than Claude-specific
- Updated all documentation to reflect multi-agent support

#### Documentation Updates
- **README.md** - Complete rewrite for multi-agent support
  - New prerequisites section with agent options
  - Updated directory structure showing all agent formats
  - Agent-agnostic installation instructions
  - FAQ updated for multi-agent questions

- **SETUP.md** - Multi-agent setup instructions
  - Separate setup steps for Claude Code, Kiro, and other agents
  - Updated troubleshooting for each agent type
  - Skill customization guide for all formats

- **CONTRIBUTING.md** - Multi-format contribution guidelines
  - How to add skills in all agent formats
  - Coding conventions for each format
  - Keep-in-sync guidance

### Architecture

#### Skill Formats
COG skills are now defined in three parallel formats:

| Format | Location | Agent |
|--------|----------|-------|
| SKILL.md | `.claude/skills/[name]/` | Claude Code |
| POWER.md | `.kiro/powers/cog-[name]/` | Kiro |
| agents.md | Root directory | OpenAI, others |

#### Benefits
- **Agent flexibility**: Use whichever AI agent you prefer
- **Future-proof**: Easy to add support for new agents
- **Consistent experience**: Same 6 skills across all platforms
- **No lock-in**: Switch agents without losing functionality

### Migration Guide

If upgrading from v2.x:

1. **Pull new files**:
   ```bash
   git pull origin main
   ```

2. **New files added automatically**:
   - `agents.md` - Universal documentation
   - `.kiro/powers/` - Kiro support
   - `.claude/skills/url-dump/` - New skill

3. **No breaking changes** - All existing skills and content remain compatible

---

## [2.0.0] - 2025-10-17

### Major Architecture Overhaul

This release represents a complete restructuring of COG to follow proven subagent architecture patterns, emphasizing separation of concerns and configuration-as-knowledge principles.

### Added

#### Onboarding System
- **New `/onboarding` command** - First-run setup that personalizes COG in ~2 minutes
  - Asks 6 essential questions: name, role, interests, news sources, projects, competitive watchlist
  - Creates readable markdown profile files in vault
  - No JSON configuration files - everything is human-readable markdown

#### Configuration as Knowledge
- **`00-inbox/MY-PROFILE.md`** - User's basic info, role, and active projects
- **`00-inbox/MY-INTERESTS.md`** - Topics of interest and preferred news sources
- **`03-professional/COMPETITIVE-WATCHLIST.md`** - Companies/people to track
- **`04-projects/[project]/PROJECT-OVERVIEW.md`** - Per-project overview documents
- **`00-inbox/WELCOME-TO-COG.md`** - Personalized welcome guide (auto-generated)

All configuration is now part of the knowledge base - searchable, linkable, and editable like any other note.

#### Subagent Architecture
- **`.claude/subagents/brain-dump-analyst.md`** - Specialized subagent for braindump analysis
  - Stream-of-consciousness processing
  - Domain classification
  - Theme extraction
  - Competitive intelligence detection
  - Structured output generation

- **`.claude/subagents/news-curator.md`** - Specialized subagent for news curation
  - Verified news research (7-day freshness requirement)
  - Multi-source cross-referencing
  - Strategic relevance analysis
  - Personalized briefing generation

### Changed

#### Command Architecture
Commands are now **thin orchestration layers** that delegate to specialized subagents:

**`/braindump` - Redesigned**
- Collects user's stream-of-consciousness input
- Asks for domain classification
- **Delegates ALL processing to brain-dump-analyst subagent**
- Confirms completion and shows summary
- No longer handles analysis directly

**`/daily-brief` - Redesigned**
- Reads user profile files (MY-PROFILE.md, MY-INTERESTS.md)
- **Delegates ALL news curation to news-curator subagent**
- Confirms completion and shows executive summary
- No longer searches or curates news directly

**`/weekly-checkin` - Simplified**
- Guided conversational reflection
- Direct document generation based on user responses
- Pattern identification through conversation
- No template dependency

#### Configuration Philosophy
- **Before**: Hidden JSON config files (`.claude/config/user-config.json`)
- **After**: Markdown notes in vault that are part of knowledge base
- Benefits:
  - Human-readable and directly editable
  - Searchable in Obsidian
  - Linkable from other notes
  - Version controlled with Git
  - Can include personal notes and context

### Removed

- **Deleted `templates/` directory entirely**
  - `templates/braindump-template.md`
  - `templates/daily-brief-template.md`
  - `templates/weekly-checkin-template.md`

- **Removed JSON configuration system**
  - `.claude/config/` directory and all JSON files

- **Eliminated template dependencies**
  - All content now dynamically generated based on context
  - Templates were static; dynamic generation is more flexible

### Architecture Benefits

#### Separation of Concerns
- **Commands**: Simple orchestrators that handle user interaction and delegation
- **Subagents**: Complex processors with detailed analysis frameworks and verification protocols
- Clear responsibility boundaries make system easier to understand and extend

#### Maintainability
- Commands are now < 200 lines (vs 250+ before)
- Complex logic isolated in specialized subagents
- Changes to analysis logic don't affect command structure
- Easy to add new subagents without modifying commands

#### Transparency
- All configuration visible and editable as markdown notes
- No hidden JSON files to debug
- User can see exactly what COG knows about them
- Configuration becomes part of their thinking/knowledge

#### Extensibility
- New subagents can be added by creating new `.md` files in `.claude/subagents/`
- Commands can delegate to multiple subagents as needed
- Subagents can collaborate by reading each other's outputs

### Documentation

- **README.md** - Updated to reflect:
  - Subagent architecture explanation
  - Simplified installation (no templates to copy)
  - 2-minute onboarding flow
  - Configuration-as-knowledge philosophy

- **New CHANGELOG.md** - This file, documenting all changes

### Migration Guide

If upgrading from v1.x:

1. **Remove old configuration**:
   ```bash
   rm -rf .claude/config/
   ```

2. **Remove templates**:
   ```bash
   rm -rf templates/
   ```

3. **Pull new structure**:
   ```bash
   git pull origin main
   ```

4. **Run onboarding**:
   ```
   /onboarding
   ```
   This will create your new markdown-based profile.

5. **Your existing notes are safe** - Only `.claude/` structure changed, all your braindumps, briefs, and check-ins remain unchanged.

### Technical Details

#### File Changes
- Modified: `.claude/commands/braindump.md`
- Modified: `.claude/commands/daily-brief.md`
- Modified: `.claude/commands/weekly-checkin.md`
- Modified: `README.md`
- Added: `.claude/commands/onboarding.md`
- Added: `.claude/subagents/brain-dump-analyst.md`
- Added: `.claude/subagents/news-curator.md`
- Deleted: `templates/` (entire directory)
- Deleted: `.claude/config/` (entire directory)

#### Breaking Changes
- **Configuration format changed** - Old JSON configs no longer used
- **Template system removed** - Commands that relied on templates now generate content dynamically
- **Subagent delegation required** - Commands expect subagents to exist in `.claude/subagents/`

#### Backward Compatibility
- **Existing markdown files unchanged** - All your notes, briefs, braindumps remain compatible
- **Command names unchanged** - `/braindump`, `/daily-brief`, etc. work the same from user perspective
- **Directory structure unchanged** - `00-inbox/`, `01-daily/`, etc. remain the same

### Philosophy

This release embraces two key principles:

1. **Configuration is Knowledge** - Your preferences, interests, and setup are part of your second brain, not hidden config files.

2. **Commands Orchestrate, Subagents Process** - Commands handle user interaction and context gathering; specialized subagents handle complex analysis, verification, and generation.

These principles make COG more transparent, maintainable, and aligned with the "second brain" philosophy of making all knowledge visible and editable.

---

## [1.0.0] - 2025-10-15

### Initial Release

- Basic COG structure with commands and templates
- Brain dump, daily brief, and weekly check-in functionality
- Template-based content generation
- JSON configuration system

---

**Note**: This changelog follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format and [Semantic Versioning](https://semver.org/).
