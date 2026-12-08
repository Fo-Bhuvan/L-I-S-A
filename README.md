# LIZA — Windows desktop assistant

LIZA is a Python desktop assistant in the `L-I-S-A` repository. It uses Tkinter for its chat interface, handles a fixed set of built-in commands, and can send other prompts to an optional local Ollama model.

## Run on Windows 11

Install Python 3.10 or later with Tcl/Tk. Built-in commands need no pip packages or Ollama.

```powershell
git clone https://github.com/Fo-Bhuvan/L-I-S-A.git
cd L-I-S-A
py LIZA.pyw
```

If the Python launcher is unavailable, use `python LIZA.pyw`. You can also download and extract the repository ZIP, then run the script from that folder.

## Commands

| Try typing | Result |
| --- | --- |
| `help` | Show built-in commands |
| `time` or `date` | Display the computer’s local time or date |
| `open calculator`, `open notepad`, or `open explorer` | Launch the named Windows app |
| `open github`, `open youtube`, or `open google` | Open the named site in your browser |
| `search Python tutorials` | Open a Google search |
| `note Review IoT notes` and `show notes` | Append a local note and display recent notes |
| `clear chat` | Clear the chat pane and in-memory conversation history |

For dictation, focus the input and press **Win + H** to use Windows voice typing. Enable **Speak replies** to hear responses through Windows speech synthesis.

## Optional local chat

Install and start [Ollama for Windows](https://ollama.com/download/windows), then run:

```powershell
ollama pull qwen2.5:1.5b
ollama list
```

Keep Ollama running and type a question that does not match a built-in command. LIZA uses the local chat endpoint at `127.0.0.1:11434` and includes up to five previous successful exchanges. If chat is unavailable, check that Ollama is running and the model appears in `ollama list`.

## Implementation

[LIZA.pyw](LIZA.pyw) contains the Tkinter interface, command routing, Ollama client, and speech integration. A worker thread handles replies while Tkinter polls a queue for results. Built-in commands control a fixed list of apps and websites. Model responses appear as text and can be read aloud. Notes are stored in plain text at `%USERPROFILE%\LIZA-notes.txt`. Chat history is held in memory for the current session.

## Smoke check

Run `help` and `time`, open Calculator, then save and display a test note. With Ollama running, ask a general question and check that a reply appears. Run `clear chat` and confirm that the previous messages disappear.
