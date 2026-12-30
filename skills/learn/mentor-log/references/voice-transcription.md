# Transcribing a voice note locally

Use this only when the user's voice message has no text yet. Voice files arrive as `.ogg` under the Hermes cache.

## Procedure

1. Find the Hermes venv that has `faster_whisper` installed: search for a `faster_whisper` directory under `~/.hermes/installs/*/environments/*/venv/lib/*/site-packages/`. Use that venv's `bin/python`.
2. Run the transcription with model `turbo`, `device='cpu'`, `compute_type='int8'`, `language='fa'`, and `vad_filter=True`. Print the duration first, then each segment with its start second.
3. Give the command a long timeout. A roughly 100-second voice took a few minutes on CPU. Run it in the foreground with a 500-second limit.

## Pitfalls

- Whisper's Persian output keeps some half-spaces wrong and drops or garbles some English terms and names. Read it as a draft, and repeat the understood meaning to the user before acting on it.
- Run the transcription through a script file or a short inline call. Persian text with a half-space inside a shell command is blocked by the terminal, so keep the Persian out of the command line itself.
- Keep the transcript out of the vault until the user has confirmed who spoke it.