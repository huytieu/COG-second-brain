# Brain Healthcheck

The healthcheck measures whether the vault follows `RESOLVER.md` and `docs/brain-conventions.md`. A script computes every metric in this file, so no model call is needed and the numbers are the same on every run.

The idea of mechanical checks beside model-written notes comes from [garrytan/gbrain](https://github.com/garrytan/gbrain).

## How to Run

`scripts/brain-lint.py` computes the metrics. It uses the Python standard library only and never modifies a note.

```bash
python3 scripts/brain-lint.py --vault .            # all checks, text report
python3 scripts/brain-lint.py --vault . --json     # all checks, JSON
python3 scripts/brain-lint.py --vault . --check inbox-age
```

Flags: `--vault <path>`, `--json`, `--check <name>`. Run `python3 scripts/brain-lint.py --help` for the authoritative list of check names. The names below are the ones this file expects.

## Metrics

| Check name | Metric | Healthy | Review | Act now |
|---|---|---|---|---|
| `orphans` | Notes in `01` to `05` with no inbound and no outbound wikilink | 0 | 1 to 5 | 6 or more |
| `backlinks` | Notes that link an entity page with no matching timeline line on that page | 0 | 1 to 10 | 11 or more |
| `inbox-age` | Unsorted files in `00-inbox/` older than 7 days | 0 | 1 to 3 | 4 or more |
| `citations` | Notes in `05-knowledge/**` with factual lines and no `[Source: ...]` citation | 0 | 1 to 5 | 6 or more |
| `stale` | Notes in `05-knowledge/**` older than 90 days with no verification stamp | 0 to 10 percent of notes | 11 to 30 percent | over 30 percent |
| `unverified` | Total items across all `unverified_claims:` lists | 0 | 1 to 5 | 6 or more |

Thresholds are starting points. A vault with 30 notes and a vault with 3,000 notes need different numbers. Edit the table to fit your vault and keep the edit in version control.

## Metric Definitions

### Orphan notes
An orphan has no link to any other note and no note links to it. Daily briefs, check-ins, journal entries, and `06-templates/` are excluded because they stand alone by design.

### Missing back-links
A note that links `[[05-knowledge/people/jane-doe]]` should have a timeline line on that page pointing back to the note. The check compares each wikilink to an entity page with that page's timeline zone. See "Back-Links" in `docs/brain-conventions.md`.

### Aged inbox items
The check counts files in `00-inbox/` whose modified date is over 7 days old. It skips `MY-PROFILE.md`, `MY-INTERESTS.md`, `MY-INTEGRATIONS.md`, and everything under `00-inbox/archive/`.

### Notes without citations
The check looks for lines in `05-knowledge/**` that read as factual claims (bullets under a summary or timeline zone) and have no `[Source: ...]` pattern. It reports the note and the line number. It does not judge whether a citation is correct.

### Stale notes
A note is stale when the newest of its `metadata.last_verified` and `updated` frontmatter dates is over 90 days old. A note with neither field uses its file modified date. Run `/memory-hygiene` to refresh stamps on notes that you re-checked.

### Unverified claims
The check sums the items in every `unverified_claims:` frontmatter list. A growing count means model-written summaries are inventing quotes or numbers faster than people clear them.

## What a Script Cannot Check

These need a person or a model, so they appear in the monthly review in `BRAIN-MAINTENANCE.md` and not in the table:

- Whether the note sits in the correct primary home.
- Whether a citation supports its claim.
- Whether the summary zone matches the timeline.
- Whether a `relations:` entry points the right way, and whether a `contradicts` pair has a resolution.
- Whether a confirmed line was reworded.

## Severity

- **P0:** Any check in the Act now column for `citations` or `unverified`, or a confirmed line changed without the user's approval. Fix within 1 day.
- **P1:** Any other check in the Act now column. Fix within 7 days.
- **P2:** Any check in the Review column. Batch into the next weekly pass.

## Reading the Report

Lead with the metric that moved the most since the last run. Name the notes that cause it. A report that says "orphans: 14" without paths gives the reader nothing to do. Save the monthly summary to `05-knowledge/consolidated/healthcheck-YYYY-MM.md` and append the date and the six numbers, so the next month has a baseline.
