# COG Second Brain

COG skills keep the user's notes as Markdown files in a folder the user chose. Use a COG skill only when the user asks for it.

- The notes folder holds `00-inbox`. If `cog.local.yaml` is in the working folder, its `vault_path` gives the location of the notes.
- If there is no notes folder, offer the `onboarding` skill. Do not create folders before the user agrees.
- This extension does not change how you handle other work.
