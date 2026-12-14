# Resolver: Where Each Note Goes

Read this file before you create a note. It holds the filing rules for the `00-inbox` to `06-templates` folders. Every skill that writes a note follows it. Conventions for what goes inside a note live in `docs/brain-conventions.md`.

The routing idea comes from [garrytan/gbrain](https://github.com/garrytan/gbrain), which keeps one filing-rules file that every writing skill cites.

## Primary Subject Decides the Folder

Every note has one primary home. The primary subject of the content picks that home. The format of the note, the source it came from, and the skill that wrote it do not pick the folder.

- A meeting about one project goes to that project, even though a meeting skill wrote it.
- A research thread that serves one roadmap goes to that project, even though a research skill wrote it.
- A summary of what you learned about a person goes on that person's page, even though a brief produced it.

If content spans two subjects, file it under the larger one and link to the other with a wikilink. Never copy the same content into two folders.

## Decision Tree

Walk the steps in order. Stop at the first yes.

1. Is the note a profile or config file? It goes to `00-inbox/` and stays there. See "Role of 00-inbox".
2. Is it date-driven operating content, such as a daily brief, a check-in, or a journal entry? File it in `01-daily/`.
3. Is it private life content, such as health, family, or personal finance? File it in `02-personal/`.
4. Is it about one initiative, product, or deliverable? File it in `04-projects/<project-slug>/`.
5. Is it work or career content with no single project at the center? File it in `03-professional/`.
6. Is it durable knowledge that you will reuse across time and projects? File it in `05-knowledge/`.
7. Is it a blank, reusable structure? File it in `06-templates/`.
8. None of the above fits? Leave it in `00-inbox/` with a one-line note on why it is unclear.

Step 4 comes before step 5 on purpose. A note about one project is a project note, even when it also reads like career content.

## Folder Contents

| Folder | Holds | Typical subfolders |
|---|---|---|
| `00-inbox/` | Profile and config files, unsorted captures, `archive/` | `archive/` |
| `01-daily/` | Dated operating notes | `briefs/`, `checkins/`, `journal/`, `maintenance/` |
| `02-personal/` | Private life notes | `braindumps/`, `meetings/` |
| `03-professional/` | Work notes with no single project | `braindumps/`, `meetings/` |
| `04-projects/<slug>/` | Everything centered on one initiative | `braindumps/`, `meetings/`, `research/` |
| `05-knowledge/` | Durable synthesis and entity pages | `booklets/`, `consolidated/`, `patterns/`, `people/`, `timeline/`, `lizard/` (adoption notes), `organizations/` |
| `06-templates/` | Templates | none |

The `organizations/` subfolder does not exist until the first organization page passes the notability gate. Create it then.

## Tie-Breakers

### Project folder or knowledge folder
- The note mainly serves one project's roadmap or delivery: `04-projects/<project-slug>/`.
- The note stays useful after that project ends and applies to other work: `05-knowledge/`.
- When both are true, keep the evidence in the project and put the reusable conclusion in `05-knowledge/` with a link back.

### Consolidated, patterns, or timeline
- A framework or state-of-play built from many notes: `05-knowledge/consolidated/`.
- A recurring theme backed by at least three separate source notes: `05-knowledge/patterns/`.
- How one topic changed over months: `05-knowledge/timeline/`.

### Booklet or consolidated
- One captured URL or document with its own summary: `05-knowledge/booklets/<category>/`.
- Synthesis across several captures: `05-knowledge/consolidated/`.

### Personal or professional
- Private context dominates, or confidentiality is high: `02-personal/`.
- Work outcomes, teams, or business context dominate: `03-professional/`.

### Meeting notes
- The meeting centers on one project: `04-projects/<project-slug>/meetings/`.
- The meeting covers broad work topics: `03-professional/meetings/`.
- The meeting is private: `02-personal/meetings/`.

### Person pages
- Every person page lives in `05-knowledge/people/<first>-<last>.md`, whatever project the person works on. Link the person from the project notes.

## Notability Gate

A new person page or organization page must pass the gate. When in doubt, do not create the page. Write the name as unlinked text in the source note and move on.

Create a page when at least one of these holds:

1. You asked for the page.
2. The person took part in a meeting, thread, or review that you also took part in. This earns a stub (tier 3 in `05-knowledge/people/README.md`).
3. The name appears in three or more notes from at least two different sources.
4. A decision you are making depends on this person or organization.

Do not create a page for:

- A name that appears once in passing.
- A public figure that you cite once as a source. Link the source note instead.
- A person or organization known only from a second-hand mention.
- A placeholder. Never write a page that says "to be filled in". A thin page needs one real fact with a citation.

Before you create any page, run the exact-match check in `docs/brain-conventions.md` so you do not create a duplicate.

## Role of 00-inbox

`00-inbox/` holds two kinds of file.

1. **Profile and config files.** `MY-PROFILE.md`, `MY-INTERESTS.md`, and `MY-INTEGRATIONS.md` stay here for good. They are exempt from the age rule.
2. **Unsorted captures.** Anything you could not file at capture time sits here until you or the maintenance pass files it.

The exit rule: 7 days is the target for an unsorted capture, and the healthcheck flags any capture older than that. The maintenance pass applies the decision tree above and proposes the move. It moves the note only after your yes, so a declined capture stays in the inbox. If the tree still gives no answer, the note stays in `00-inbox/` with a one-line reason at the top. A note with a reason still counts as aged after 7 days and shows up in the healthcheck.

### Voice captures (drop convention)

A phone shortcut, a dictation app, or any other capture source can add a voice capture to the vault by writing one markdown file into `00-inbox/`. That folder sits under `vault_path` when `cog.local.yaml` sets one (see CLAUDE.md § Vault Location), and under the repository root otherwise. COG does not transcribe audio. The capture source does that step, and COG only reads the result. Setup recipes for an iPhone shortcut and for Wispr Flow are in `docs/voice-capture.md`. The file follows this shape:

- **File name:** `voice-YYYY-MM-DD-HHMM-<slug>.md`, with the local capture time. The slug is a short lowercase hyphenated summary, and it may be empty.
- **Required frontmatter:** `captured_at` (ISO 8601 with UTC offset) and `source`, which names the capture source: `phone-voice`, `wispr-flow`, `desktop-dictation`, or another short lowercase name. `mobile-voice` from the first version of this convention still counts.
- **Optional frontmatter:** `duration_sec`, `stt_engine` (for example `whisper.cpp distil-large-v3` or `apple-dictation`), `location` (coarse, such as a city), `context` (what you were doing), and a source id such as `wispr_note_id` that lets an importer skip notes it already wrote.
- **Body:** the transcript as plain text, with no edits from the capture source.

The maintenance pass files these like any other capture. It finds them by age, applies the decision tree above, and moves the file after your yes. A voice capture that is about one project goes to `04-projects/<slug>/braindumps/`. A capture that is a meeting goes to the matching `meetings/` folder. Any other capture follows the usual tree.

`00-inbox/archive/` holds notes that a newer note superseded or that you retired. Notes in `archive/` are exempt from the age rule. Archive a note by moving it, never by deleting it, and add a line saying why and what replaced it.

## Cross-Link Policy

- Keep one primary note per subject.
- Link related notes and entities with wikilinks.
- Never duplicate substantive content across folders.
- When a note mentions a person or organization that has a page, apply the back-link rule in `docs/brain-conventions.md`.

## Related Files

- `docs/brain-conventions.md`: page layout, citations, identity, relations, trust.
- `BRAIN-HEALTHCHECK.md`: the metrics that check these rules.
- `BRAIN-MAINTENANCE.md`: the weekly and monthly runbook.
