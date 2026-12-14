# Voice Capture

Talk into your phone or your dictation app, and the words land in your vault as a note. COG does not record or transcribe audio. Your phone or app does that, writes a small markdown file into `00-inbox/`, and `/dream` files it later like any other capture.

Every capture uses the drop convention in `RESOLVER.md` § "Voice captures (drop convention)": a file named `voice-YYYY-MM-DD-HHMM-<slug>.md` with `captured_at` and `source` in the frontmatter and the transcript as the body. Any tool that can write that file works. This page has two routes.

## iPhone or iPad shortcut

This route uses Apple's on-device dictation and the Obsidian URI, so it writes through the Obsidian app. It works for a vault that syncs with iCloud, Obsidian Sync, or Git, because Obsidian itself saves the file.

Build a shortcut in the Shortcuts app with these actions, in order:

1. **Dictate Text.** Set the language, and set "Stop Listening" to "After Pause" or "On Tap".
2. **Current Date**, then **Format Date** with the format "ISO 8601" and "Include ISO 8601 Time" on. Rename the result to `Stamp`.
3. **Format Date** on the same **Current Date** with a custom format `yyyy-MM-dd-HHmm`. Rename the result to `FileStamp`.
4. **Text** with this content, where the variables come from steps 1 to 3:

   ```
   ---
   captured_at: [Stamp]
   source: phone-voice
   stt_engine: apple-dictation
   ---

   [Dictated Text]
   ```

5. **URL Encode** the text from step 4.
6. **Open URLs** with:

   ```
   obsidian://new?vault=<your vault name>&file=00-inbox/voice-[FileStamp]&content=[URL Encoded Text]&silent=true
   ```

   Replace `<your vault name>` with the vault name that Obsidian shows, URL-encoded (a space becomes `%20`). If `cog.local.yaml` sets a `vault_path`, use the vault that Obsidian opens at that path.

Add the shortcut to the Home Screen, the Action Button, or Back Tap. The slug is empty in this route, which the convention allows. `/dream` names the note when it files it.

For long recordings, a transcription app that saves markdown into your synced vault folder also works. Have it write the same frontmatter, and set `source` and `stt_engine` to its own names.

## Wispr Flow

Wispr Flow keeps the notes you dictate in its Notes view in a local database on your computer. The braindump skill ships a script that copies them into `00-inbox/`. It opens the database read-only and makes no change to Wispr Flow.

```bash
python3 .claude/skills/braindump/scripts/import_wispr_notes.py --vault . --dry-run
python3 .claude/skills/braindump/scripts/import_wispr_notes.py --vault . --since 2026-12-01
```

You can also ask the agent: "import my Wispr notes". The braindump skill runs the dry run first and shows you the list.

- Each note becomes `voice-<date>-<time>-<slug>.md` with `source: wispr-flow` and a `wispr_note_id`. The slug comes from the note title, or from the first words when the note has no title.
- A second run adds only new notes. The script looks for each `wispr_note_id` anywhere in the vault, so a note that `/dream` already filed is skipped.
- Deleted notes and empty notes are skipped. A note you edit in Wispr Flow after the import keeps its old text in the vault.
- The database is at `~/Library/Application Support/Wispr Flow/flow.sqlite` on macOS and `%APPDATA%\Wispr Flow\flow.sqlite` on Windows. Pass `--db <path>` for another location.
- The database is an internal file of Wispr Flow with no published format. When an app update changes a column the script reads, the script stops with exit 2, names the missing column, and writes no notes.

The script imports Notes only. Dictation that Wispr Flow types into other apps already lives where you typed it.

## After the capture

Run `/dream`, or let the next maintenance pass find the new `voice-*` files. It applies the decision tree in `RESOLVER.md` and moves each file after your yes. A capture about one project goes to `04-projects/<slug>/braindumps/`, and a meeting goes to the matching `meetings/` folder.
