<!-- GENERATED FILE. Do not edit by hand. Regenerate with: python3 scripts/context-bill.py --write docs/context-bill.md -->

# Context bill

Tokens are estimated as characters divided by 4, rounded up. A real tokenizer gives different counts, and the gap can reach tens of percent per file. Compare rows with each other; do not treat them as a bill.

## Always-loaded layer

An agent loads these at session start. Rows are sorted by estimated tokens, highest first. The total adds every file; one host usually loads only its own instruction file, so read the total as an upper bound.

| Item | Kind | Tokens |
| --- | --- | ---: |
| AGENTS.md | instruction file | 6,467 |
| CLAUDE.md | instruction file | 5,050 |
| Skill catalog (50 names and descriptions) | frontmatter | 3,484 |
| .cursorrules | instruction file | 1,003 |
| GEMINI.md | instruction file | 667 |
| **Total** | | **16,671** |

## Skills

Frontmatter is the name plus description, loaded every session. Body is the SKILL.md text after the frontmatter, loaded when the skill triggers. Extra files are references and scripts inside the skill folder, read only on demand. Rows are sorted by body tokens, highest first.

| Skill | Frontmatter | Body | Invoked | Extra files | Extra tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| taste-skill | 70 | 18,195 | 18,265 | 5 | 4,041 |
| product-ui-taste | 125 | 15,815 | 15,940 | 5 | 6,454 |
| team-brief | 39 | 7,644 | 7,683 | 3 | 4,663 |
| no-ai-slop | 109 | 5,885 | 5,994 | 2 | 1,354 |
| daily-brief | 26 | 4,082 | 4,108 | 0 | 0 |
| onboarding | 33 | 3,977 | 4,010 | 2 | 2,024 |
| social-media-kit | 78 | 3,911 | 3,989 | 3 | 4,778 |
| url-dump | 29 | 3,678 | 3,707 | 0 | 0 |
| comprehensive-analysis | 32 | 3,594 | 3,626 | 0 | 0 |
| braindump | 30 | 3,550 | 3,580 | 2 | 2,797 |
| auto-research | 44 | 3,482 | 3,526 | 0 | 0 |
| weekly-checkin | 22 | 3,415 | 3,437 | 0 | 0 |
| knowledge-consolidation | 24 | 3,405 | 3,429 | 1 | 3,267 |
| ultragoal | 102 | 3,284 | 3,386 | 0 | 0 |
| update-knowledge-base | 33 | 2,684 | 2,717 | 0 | 0 |
| dream | 58 | 2,592 | 2,650 | 1 | 226 |
| release-video | 114 | 2,545 | 2,659 | 11 | 8,491 |
| museum-art | 100 | 2,508 | 2,608 | 9 | 17,221 |
| generate-release-notes | 35 | 2,452 | 2,487 | 0 | 0 |
| feature-doc | 121 | 2,305 | 2,426 | 4 | 8,002 |
| generate-prd | 29 | 2,295 | 2,324 | 0 | 0 |
| editorial-illustrations | 197 | 2,289 | 2,486 | 4 | 9,238 |
| meeting-transcript | 37 | 2,217 | 2,254 | 0 | 0 |
| lizard | 57 | 2,181 | 2,238 | 2 | 633 |
| digest | 49 | 2,148 | 2,197 | 3 | 2,387 |
| export-open-issues | 28 | 2,116 | 2,144 | 0 | 0 |
| blog-publish | 77 | 1,965 | 2,042 | 0 | 0 |
| create-user-story | 30 | 1,908 | 1,938 | 0 | 0 |
| release-comms | 102 | 1,885 | 1,987 | 0 | 0 |
| publish-to-confluence | 29 | 1,883 | 1,912 | 0 | 0 |
| best-of-n | 56 | 1,832 | 1,888 | 3 | 5,079 |
| context-audit | 88 | 1,830 | 1,918 | 1 | 245 |
| youtube-video-kit | 83 | 1,823 | 1,906 | 2 | 2,612 |
| scout | 24 | 1,767 | 1,791 | 0 | 0 |
| data-forms | 151 | 1,588 | 1,739 | 1 | 5,837 |
| vector-cover | 119 | 1,539 | 1,658 | 1 | 308 |
| slop-gate | 105 | 1,528 | 1,633 | 2 | 5,441 |
| skillify | 76 | 1,519 | 1,595 | 3 | 630 |
| content-factory | 61 | 1,471 | 1,532 | 0 | 0 |
| update-cog | 30 | 1,467 | 1,497 | 0 | 0 |
| closed-loop | 97 | 1,453 | 1,550 | 1 | 354 |
| terminal-replica | 90 | 1,444 | 1,534 | 0 | 0 |
| loop-engineering | 74 | 1,423 | 1,497 | 0 | 0 |
| review-cockpit | 147 | 1,272 | 1,419 | 1 | 168 |
| daily-journal | 119 | 1,149 | 1,268 | 0 | 0 |
| memory-hygiene | 58 | 1,140 | 1,198 | 0 | 0 |
| voice-baseline | 99 | 851 | 950 | 1 | 2,003 |
| claude-mem | 33 | 710 | 743 | 3 | 7,651 |
| harvest | 62 | 558 | 620 | 0 | 0 |
| retro | 53 | 509 | 562 | 1 | 216 |
| **Total (50 skills)** | **3,484** | **146,763** | | | |
