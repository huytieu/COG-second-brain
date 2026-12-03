# Brain Healthcheck

The healthcheck measures whether the vault follows `RESOLVER.md` and `docs/brain-conventions.md`. A script computes every metric in this file, so no model call is needed and the numbers are the same on every run.

The idea of mechanical checks beside model-written notes comes from [garrytan/gbrain](https://github.com/garrytan/gbrain).

## How to Run

`scripts/brain-lint.py` computes the metrics. It uses the Python standard library only and never modifies a note, except that `quotes --fix` appends failing quotes to the `unverified_claims` frontmatter list.

```bash
python3 scripts/brain-lint.py                # all metrics as JSON
python3 scripts/brain-lint.py inbox-age      # one check, text report
python3 scripts/brain-lint.py relations --json
python3 scripts/brain-lint.py --strict       # exit 1 when a threshold is exceeded
```

Run these from the repository root. The script finds the vault from `vault_path` in `cog.local.yaml` and uses the current folder when that file is absent. Pass `--vault "<absolute vault path>"` to lint another vault.

Run `python3 scripts/brain-lint.py --help` for every flag. The defaults are 7 days for `inbox-age` and 90 days for `stale`.

## Metrics

| Check name | Metric | Healthy | Review | Act now |
|---|---|---|---|---|
| `orphans` | Notes with no inbound link | 0 | 1 to 5 | 6 or more |
| `backlinks` | Notes that link an entity page with no matching timeline line on that page | 0 | 1 to 10 | 11 or more |
| `inbox-age` | Unsorted files in `00-inbox/` older than 7 days | 0 | 1 to 3 | 4 or more |
| `quotes` | Quoted spans that are not a verbatim slice of the note's `sources:` files, plus items already listed in `unverified_claims:` | 0 | 1 to 5 | 6 or more |
| `relations` | Broken `relations:` entries: unknown type, missing target, or malformed entry | 0 | 1 to 3 | 4 or more |
| `stale` | Notes in `05-knowledge/**` older than 90 days with no `last_verified` stamp | 0 to 10 percent of notes | 11 to 30 percent | over 30 percent |

Thresholds are starting points. A vault with 30 notes and a vault with 3,000 notes need different numbers. Edit the table to fit your vault and keep the edit in version control. The script reads its own limits from `--max-*` flags (all default to 0 under `--strict`).

## Metric Definitions

### Orphan notes
An orphan has no inbound link from any other note. Daily notes (this includes the maintenance notes in `01-daily/maintenance/`), READMEs, files whose name starts with an underscore, digest raw copies (`raw.md` under `booklets/`), `00-inbox/archive/`, and `06-templates/` are excluded because they stand alone by design.

### Missing back-links
A note that links `[[05-knowledge/people/jane-doe]]` should have a dated timeline line on that page pointing back to the note. The check compares each link to an entity page with that page's timeline zone. Each finding carries a `suggested_line` in the format that `docs/brain-conventions.md` defines. See "Back-Links" there.

### Aged inbox items
The check counts files in `00-inbox/` whose date is over 7 days old. The date comes from the `created` or `date` frontmatter field, then the filename, then the file modified time. It skips `MY-*.md` config files, `WELCOME-TO-COG.md`, everything under `00-inbox/archive/`, and notes whose `status` is `consolidated`, `filed`, `archived` or `done`. Pass `--include-done` to list those too.

### Quotes
For a note with a `sources:` list of vault paths, the check tests every quoted span over 20 characters, and every blockquote line (`> text`) of 21 or more characters or 4 or more words, against the listed files. A span that is not a verbatim slice is a failure. A failure that already sits in `unverified_claims:` shows as listed. With `--fix`, failing quotes move into that list and the body stays unchanged. A growing count means model-written summaries invent quotes faster than people clear them.

### Relations
The check reads the optional `relations:` frontmatter list. It reports an entry with an unknown type, a missing target, or no type or target. A `supersedes` target that moved to `00-inbox/archive/` still counts as present. It does not judge whether a `contradicts` pair has a resolution. The monthly review does that.

### Stale notes
A note is stale when it has no `last_verified` frontmatter field and its `updated`, `created`, or `date` field (or file modified time) is over 90 days old. Notes with `status: archived` or `deprecated` are skipped. Run `/memory-hygiene` to stamp notes that you re-checked.

## What a Script Cannot Check

These need a person or a model, so they appear in the monthly review in `BRAIN-MAINTENANCE.md` and not in the table:

- Whether the note sits in the correct primary home.
- Whether each factual line carries a `[Source: ...]` citation.
- Whether a citation supports its claim.
- Whether the summary zone matches the timeline.
- Whether a `relations:` entry points the right way, and whether a `contradicts` pair has a resolution.
- Whether a confirmed line was reworded.

## Severity

- **P0:** `quotes` in the Act now column, or a confirmed line changed without the user's approval. Fix within 1 day.
- **P1:** Any other check in the Act now column. Fix within 7 days.
- **P2:** Any check in the Review column. Batch into the next weekly pass.

## Reading the Report

Lead with the metric that moved the most since the last run. Name the notes that cause it. A report that says "orphans: 14" without paths gives the reader nothing to do. Save the monthly summary to `01-daily/maintenance/healthcheck-YYYY-MM.md` and append the date and the six numbers, so the next month has a baseline.
