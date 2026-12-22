# COG save card

The server behind the COG plugin for ChatGPT. It turns a finished note into a card in the chat. The user edits the note there, then saves it to Obsidian, downloads it or copies it.

It stores nothing, needs no account and writes no note text to its log.

## Tools

| Tool | Use |
|---|---|
| `prepare_note` | A new note, with title, folder, tags, properties and text |
| `prepare_note_addition` | Text for today's daily note or a note the user names |

Both only prepare the card. The note is saved when the user presses a button.

## Path of a note

1. ChatGPT sends the note to `/mcp`. The server checks the file name, the folder and the properties, and returns the card.
2. The save button opens `/save#…`. The note sits after the `#`, so the browser does not send it to the server.
3. That page opens Obsidian, downloads the file or copies the text.

## Local run

Needs Node 20 or later.

```
npm install
npm run build
npm start
```

| Variable | Meaning | Default |
|---|---|---|
| `PORT` | Port | `8788` |
| `PUBLIC_ORIGIN` | Public address, with no slash at the end | `http://localhost:8788` |
| `OPENAI_CHALLENGE` | Domain check token from the OpenAI portal | none |

`src/server.js` exports a standard fetch handler, so it can also run on hosts other than Node.
