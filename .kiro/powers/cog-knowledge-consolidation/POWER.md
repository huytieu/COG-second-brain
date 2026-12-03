---
name: "cog-knowledge-consolidation"
displayName: "COG Knowledge Consolidation"
description: "Build frameworks from scattered insights across all braindumps and notes"
keywords: ["consolidate knowledge", "build frameworks", "synthesize insights", "extract patterns", "knowledge consolidation", "create framework", "analyze patterns"]
---

# COG Knowledge Consolidation Power

Transform scattered insights from braindumps, daily briefs, and check-ins into coherent frameworks and "single source of truth" knowledge documents through pattern recognition and systematic synthesis.

## Vault Location

Vault paths (`00-inbox/` … `06-templates/`) resolve against `vault_path` in `cog.local.yaml` at the repository root. If the file is absent, or `vault_path` is empty or `.`, the vault is the repository root. Use the absolute vault path in double quotes in shell commands. If the folder does not exist or you cannot access it, stop and tell the user.

## When This Power Activates

- User wants to consolidate their insights
- User mentions "consolidate knowledge", "build frameworks", "synthesize insights"
- Time for periodic knowledge base maintenance
- Before major decisions that could benefit from framework consultation

## Process Flow

### 1. Data Gathering

Scan vault for unprocessed content:
- Braindumps: `02-personal/`, `03-professional/`, `04-projects/*/`, and `00-inbox/` captures (`braindump-*.md`, `url-*.md`) with `status: "captured"`
- Daily briefs: `01-daily/briefs/`
- Check-ins: `01-daily/checkins/`
- Project documents: `04-projects/*/planning/`, `04-projects/*/resources/`

Ask user: "What time period should I analyze? (last week, last month, last quarter, all time, custom?)"

### 2. Pattern Recognition

Apply systematic pattern detection:

**Frequency Analysis:** What comes up repeatedly?
- Themes across multiple documents
- Persistent questions or concerns
- Recurring action items or decisions

**Temporal Clustering:** What emerged together?
- Related insights by time period
- Thinking evolution over time
- Inflection points where thinking shifted

**Domain Correlation:** What crosses domains?
- Personal insights affecting professional thinking
- Project experiences informing personal growth
- Strategic themes spanning all domains

**Contradiction Analysis:** Where does thinking conflict?
- Contradictory thoughts or approaches
- Evolution vs. inconsistency
- Perspective shifts over time

### 3. Framework Development

Synthesize patterns into actionable frameworks:

**Identify Core Principles:** What fundamental truths emerge?
**Test Against Evidence:** Do sources support these principles?
**Define Boundaries:** When does this framework apply/not apply?
**Create Applications:** How to use this framework?

### 4. Knowledge Integration

**Update Existing Frameworks:** Add new evidence, refine principles
**Create New Frameworks:** For newly identified patterns
**Document Patterns:** Create pattern analysis files
**Create Timeline Entries:** Track thinking evolution

## Output Locations

- Frameworks: `05-knowledge/consolidated/[framework-name]-framework.md`
- Patterns: `05-knowledge/patterns/pattern-[name].md`
- Timeline: `05-knowledge/timeline/[topic]-evolution-YYYY-MM.md`
- Reports: `05-knowledge/consolidated/consolidation-YYYY-MM-DD.md`

### 5. Cleanup and Archival

- Check the optional `relations:` frontmatter (types: depends_on, supports, contradicts, supersedes). Report dangling targets, open contradictions, and superseded notes outside the archive. Report only, never rewrite
- Mark processed braindumps: `status: "consolidated"`
- Add consolidation reference: `consolidated_in: "[[consolidation-YYYY-MM-DD]]"`
- Offer to move consolidated inbox captures to the folder `RESOLVER.md` names. Ask first. The default is to leave them in place.
- Archive superseded content to `00-inbox/archive/`

## Framework Status Levels

- **Emerging:** New, needs more evidence
- **Working:** Generally useful, still refining
- **Stable:** Well-established, proven useful

## Quality Guidelines

- **Quality Over Quantity:** Don't force insights that aren't mature
- **Preserve Nuance:** Don't over-simplify complex insights
- **Maintain Traceability:** Always link back to sources
- **Living Documents:** Frameworks should evolve with new insights

## Success Metrics

- Completeness: All relevant insights processed
- Coherence: Frameworks logically consistent
- Traceability: Clear links to source material
- Actionability: Frameworks applicable to decisions
- Evolution: Documented thinking progression
