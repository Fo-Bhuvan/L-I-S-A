# LIZA 5.0 Preview · Windows and phone

[Download 5.0 ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/725af90226d7d74e89d00da102e741283b1c1562.zip) · [Windows source](./LIZA5.pyw) · [Offline tests](./test_liza5.py)

1. Extract the ZIP, exit older versions and run **LIZA5.pyw** with Python 3.10+ and Tk on Windows. Keep Windows awake and signed in. Minimize LIZA to leave the remote available.
2. Open **Voice Remote**. With Tailscale connected on both devices, use the full HTTPS link reported by `tailscale serve status` on port 8443. It must forward to `http://127.0.0.1:48761`. If the phone cannot resolve the name, pairing cannot start. Check the exact hostname on the phone against the laptop. Never bypass certificate warnings.
3. On your phone enter the private five-minute code and choose **Remember this phone**. A new pairing replaces the old phone. Use **Install LIZA** if offered, or Add to Home screen. Re-pair if the installed app requests it.
4. Tap **Speak** and allow microphone access or type a command. Try “open LIZA”, “laptop pe Spotify kholo” or “volume kam karo”. Spotify needs its Windows app installed. The remote can restore a minimized window. A closed app or sleeping PC cannot receive these requests. No watch client is included.

Desktop and phone chats use local Ollama by default (`qwen2.5:1.5b`, configurable via `LIZA_MODEL`). **Enable OpenAI** optionally sends new desktop chat and up to eight recent cloud turns to OpenAI with a session-only API key. API usage can cost money. Switch back to clear cloud context. Phone chat uses five separate local turns. Browser dictation may process audio online.

Run `python test_liza5.py` for simulated checks. Real Windows actions, microphone, API access and phone installation still need device testing.

## LIZA 4.1 Black Glass · Windows assistant

[Download 4.1 ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/434fa65acb2602e16034969bfc8db46190535400.zip) · [View LIZA4.1.pyw](./LIZA4.1.pyw)

Extract the ZIP, close other LIZA windows and open **LIZA4.1.pyw** with Python on Windows. The title should show **4.1 Black Glass**. For phone pairing, open **Voice Remote** and keep the pairing code private.

**Preview limitations** — Some spoken commands may return instructions without performing the action. Phone pairing requires the phone to resolve the laptop’s private Tailscale hostname. Both issues remain under investigation.

## Version downloads

Choose **4.1** for Black Glass or **3.2** for the earlier Windows controls. Each link below preserves the project at a specific commit. Extract the ZIP into its own folder and run the listed file. Close other versions first to avoid duplicate microphone commands. Versions 2 and 3 share local memory, so switching versions does not restore old conversations.

| Version | Snapshot | Launch file | Main change |
|---|---|---|---|
| 4.1 preview | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/434fa65acb2602e16034969bfc8db46190535400.zip) | [LIZA4.1.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/434fa65acb2602e16034969bfc8db46190535400/LIZA4.1.pyw) | Black Glass and Voice Remote |
| 3.2 | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/aa5e153f346c2c46508d4fd498354664f385a11d.zip) | [LIZA3.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/aa5e153f346c2c46508d4fd498354664f385a11d/LIZA3.pyw) | Windows volume, app closing and Spotify controls |
| 3.1 | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/74ffacb90c2c09cde9e2db5798c1ca64c4edea96.zip) | [LIZA3.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/74ffacb90c2c09cde9e2db5798c1ca64c4edea96/LIZA3.pyw) | Auto-send and desktop shortcuts |
| 3.0 | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/94b98fa7945bf6fdc7a5c488105660df338b56d2.zip) | [LIZA3.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/94b98fa7945bf6fdc7a5c488105660df338b56d2/LIZA3.pyw) | Female voice and preview |
| 2.0 | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/36412adf9b89b5258210d060414004a530715706.zip) | [LIZA2.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/36412adf9b89b5258210d060414004a530715706/LIZA2.pyw) | Wake phrase and local memory |
| 1.0 | [Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/fc55620052a34086f3c05002449566fded066c7b.zip) | [LIZA.pyw](https://github.com/Fo-Bhuvan/L-I-S-A/blob/fc55620052a34086f3c05002449566fded066c7b/LIZA.pyw) | Original desktop assistant |

## Version 3.2 setup

[Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/refs/heads/main.zip), extract, close the old app and open LIZA3.pyw. Check the title says 3.2. No extra Python packages. Requires Windows PowerShell and Windows 11 for the intended setup.

## Test 3.2 on your laptop

1. Type **set volume to 25%**, then **check volume**. Compare the displayed result with the Windows output slider. Volume replies are silent. This controls the default output, separate from Spotify's own slider. Positive levels unmute. **Max volume** sets 100%, so remove headphones first.
2. Open an empty Notepad window and say **Hey Liza close Notepad**. LIZA requests a normal window close. Respond to any save prompts. Background apps may stay running. Use the process name for unfamiliar apps. Multiple matching processes or elevated windows can prevent closing.
3. Play a song in Spotify desktop. Try **Spotify next song**, **previous song on Spotify**, **pause Spotify**, and **resume Spotify**. Explicit Spotify commands require its Windows media session. Generic next/previous prefers Spotify then the current player. A player may restrict skipping or delay track metadata. Named song selection is unavailable.
4. If typing works but speech fails, check the recognized wording in the chat. Unsupported requests can reach Ollama and are labeled chat only. Chat cannot control Windows.

Run py test_liza3.py for automated logic checks. Windows device actions require local testing.

# LIZA 3.1 | Hands-free submission and Windows shortcuts

Download and extract the ZIP below, close the old app and launch the updated LIZA3.pyw. Existing notes and memory carry over.

Typed and Win + H input now submits to LIZA after four seconds without edits. Watch the countdown. Press Esc to turn off auto-send and keep your draft. Re-enable with the checkbox. For longer drafts turn it off before typing. Enter still sends immediately. Memory deletion requires manual submission. Hey Liza commands already submit directly. No external messaging accounts are connected.

| Command | Action |
|---|---|
| study mode | Launch Notepad and Calculator |
| coding mode | Launch Notepad and open GitHub |
| open downloads, open documents, open desktop, open pictures | Open standard user folders (redirected folders may differ) |
| open paint, open task manager, open snipping tool | Launch Windows utilities |
| volume up, volume down, mute | Send volume keys (mute toggles) |
| play pause, next track, previous track | Control the active media player |

# LIZA 3 | Female voice edition

[Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/refs/heads/main.zip), extract, close v2 and open **LIZA3.pyw**. Your existing notes, memory and Ollama setup carry over.

Click **Preview female voice**. Select Hindi first for a Hindi sample. Speak replies starts enabled. Turn it off for privacy. Microphone activation remains optional.

LIZA requests a slightly brighter pitch and quicker delivery. Windows voices vary in how they handle pitch. English and Roman Hinglish prefer an Indian English female desktop voice when available. Devanagari text needs a Hindi female desktop voice. If none matches, replies remain visible and silent. Try Windows Settings → Time & language → Speech → Add voices, then retry. Only voices visible to Windows System.Speech work here.

Run `py test_liza3.py` for logic tests. Preview on Windows to check actual sound.

## Earlier versions

# LIZA 2 | Personal Windows assistant

[Download ZIP](https://github.com/Fo-Bhuvan/L-I-S-A/archive/refs/heads/main.zip), extract it and double-click **LIZA2.pyw**. Alternatively run `py LIZA2.pyw` in that folder. Requires Python 3.10+ with Tk. No pip packages. LIZA.pyw still launches v1. Close v1 before testing voice.

## First conversation

1. Start Ollama for AI chat. If needed install [Ollama](https://ollama.com/download/windows) and run `ollama pull qwen2.5:1.5b`. Existing installations work. Set LIZA_MODEL to use another installed model.
2. Select English, Hindi, Hinglish or Auto for AI responses. Try “remember I study computer science”, restart and ask “What do I study?”
3. Click Enable Hey Liza. Wait for the ready message. Say “Hey Liza open calculator” or say “Hey Lisa”, wait for Listening and give a command within 15 seconds. Recognition depends on pronunciation and the default Windows desktop speech recognizer. This uses continuous local dictation and phrase matching while enabled. Anyone nearby may trigger commands. Turn the mic off when unused.
4. If recognition fails, check the default microphone, Windows microphone access for desktop apps and installed English speech recognition. For Hindi use Hindi keyboard input and Win + H in the text box, review and press Enter. Windows dictation can send audio to Microsoft. Try “यूट्यूब खोलो”. The language selector only changes AI replies.
5. Speak replies uses Windows System.Speech voices. Hindi needs a compatible Hindi desktop voice. Speech is limited to the first 600 characters and very long replies are skipped. Headphones can reduce accidental triggers.

## Controls and privacy

Type help for shortcuts. Search opens Google in your browser and sends the query there. Chat cannot read live results or run arbitrary commands. Language quality depends on the model.

The local file LIZA-memory.sqlite3 in your user folder stores the last five AI exchanges and explicitly remembered facts in plain text. The latest 20 facts inform chat. Type memories to view the latest 100, forget memories to remove facts, or clear chat to remove conversation history. These are logical deletions. Notes remain separately in LIZA-notes.txt, shared with v1. Avoid secrets.

Run `py test_liza2.py` for logic tests. Browser and model calls are simulated. Windows audio and GUI require device testing.

---

## Version 1 reference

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
