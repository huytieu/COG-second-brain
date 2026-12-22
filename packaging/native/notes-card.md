## The note card

In this app, the tool `prepare_note` shows a finished note on a card. The user edits it there, then saves it. When the tool is available and this session has no notes folder open, use the card for every note, and do not ask which folder to use. Do this even where a step below says to give a Markdown block.

- For one new note, call `prepare_note` with the title, the folder, the tags, the other properties and the text. Do not repeat the note in the chat.
- Send the title and folder as the user wrote them. The rule below about lowercase names is only for files you write yourself.
- To add to a note the user already has, or to today's journal, call `prepare_note_addition`.
- For a skill that makes several files, call `prepare_note` for the main one and give the others in the chat.
- Say the note is ready to save. Only the user can save it, with the button on the card.
- If the tool is missing or fails, follow the steps below.
