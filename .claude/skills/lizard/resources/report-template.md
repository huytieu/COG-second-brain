# Lizard adoption note template

Load this file at step 7 of the workflow, when you are ready to write the note.

Save to: `05-knowledge/lizard/YYYY-MM-DD-<source-slug>.md`

```markdown
---
date: YYYY-MM-DD
source: <URL or path>
source_type: article | repo | skill | pasted
status: applied | partial | report-only
---

# Lizard: <short title>

## Source
- Ref: <URL or path>
- Ingested: <YYYY-MM-DD HH:MM>
- Summary: <one to three lines on what the source covers>
- Instruction-like text found: <none | quoted text and where it appeared>

## Ideas extracted

1. **<one-line claim>** - <TAG> - ours: <file or none>; <source wins on X | ours wins on X | equivalent>
2. ...

## Applied (<n>)
- `<path/to/edited/file>` - <one-line description of the change>
  - Why: idea <number>, <TAG>
- ...

## Rejected (<n>)
- **<idea>** - <reason that names the dimension> (REJECT or EXISTS)
- ...

## Needs your decision (<n>)
- **<idea>** (DECIDE) - <what it would change, the trade-off, the recommended option>
- ...
```

## Filling rules

- Use these tags exactly: ADOPT, ADAPT, DECIDE, EXISTS, REJECT.
- The number in each section header is the literal count. For zero, write the header with `(0)` and one line: `- none`.
- Each `Why:` line under Applied names an idea number and its tag, so the note can be compared with the Ideas list.
- Add `[Source: <ref> | YYYY-MM-DD | confidence: high|medium|low]` next to any durable fact written into `05-knowledge/**`.
- Quote the reference sparingly. One short quote per idea at most. Write the rest in your own words.
- Keep the note readable in five minutes. A longer note means the extraction was too broad, so re-classify and cut.
