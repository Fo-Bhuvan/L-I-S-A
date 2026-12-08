# LIZA | Windows desktop assistant

Built by Bhuvan. The original project name is L-I-S-A.

## Run on Windows 11

1. Install [Python](https://www.python.org/downloads/windows/) 3.10 or newer with Tcl/Tk and the Python launcher. No pip packages required.
2. Choose Code → Download ZIP on GitHub and extract everything.
3. Open the extracted folder containing LIZA.pyw. Double-click it or open Terminal there and run `py LIZA.pyw`. Try `python LIZA.pyw` if py is unavailable.
4. Type `help` and press Enter. Try `open calculator`, `note Study IoT`, `show notes`, or `search React tutorials`.
5. For dictation, focus the input, press Win + H, allow microphone access and review the text before pressing Enter. Windows dictation may send audio to Microsoft. Enable Speak replies for Windows speech output.

## Optional local AI

Install [Ollama](https://ollama.com/download/windows), launch it, reopen Terminal and run `ollama pull qwen2.5:1.5b`. Keep Ollama running. Ask a question in LIZA. First replies may take time on older laptops. If chat fails, check `ollama list` and restart Ollama.

Unrecognized input goes to local Ollama. Chat includes up to five previous AI exchanges in memory. Use `clear chat` to reset. Notes remain in plain text at %USERPROFILE%/LIZA-notes.txt. Searches go to Google. Avoid storing secrets.

Only listed commands trigger actions. AI responses cannot execute code. No wake word, remote power control, phone/watch integration or autonomous site building yet.

## Original project vision

# L I S A

Learning Intelligent Smart Assistant

LISA is my personal AI assistant inspired by J.A.R.V.I.S. and F.R.I.D.A.Y.

Mission:
Create an AI capable of understanding natural language, remembering context, controlling devices securely, and helping me accomplish real-world tasks.

Founder:
Bhuvan

Started:
06 August 2026
