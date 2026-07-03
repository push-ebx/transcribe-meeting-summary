---
name: transcribe-meeting-summary
description: Transcribe meeting, interview, call, and screen-recording media files with the local media-transcriber and create a factual Markdown summary. Use when the user asks to transcribe an MP4 or other ffmpeg-readable recording, process a specific time range, summarize a call, extract decisions or action items, or save meeting notes in a project's docs directory.
---

# Transcribe Meeting Summary

Use the local transcriber at `C:\Users\PC\Videos\media-transcriber` and convert its transcript into structured project documentation.

## Workflow

1. Confirm that the source media exists and determine the requested time range. Treat a stated end time as an absolute timestamp, not a duration.
2. Run `scripts/transcribe_segment.py` from this skill directory. Quote all Windows paths.
3. Read the generated `.transcript.md` completely. If the recording ends at a range boundary, note any visibly truncated final phrase.
4. Resolve obvious Whisper errors only when context makes the correction unambiguous. Preserve uncertain names and terms as uncertain rather than inventing replacements.
5. Check the transcript for contradictions, changed decisions, or unresolved alternatives. If the summary cannot represent the decision safely, ask the user to clarify before treating it as final.
6. For screen recordings, if the transcript references visual context that is needed to understand the decision (for example "this formula", "this chart", "this PRD item", "this button", "this table") or if the spoken context is ambiguous without the screen, extract the necessary frames from the MP4 with `ffmpeg`, inspect them, and incorporate only verified visual facts into the summary. Record the frame paths under `Артефакты` when used.
7. Create the summary in `<current project>/docs/`. Create `docs` when it does not exist.
8. Verify that the transcript and summary files exist and report clickable absolute paths.

## Transcription Command

For a range:

```powershell
python "C:\Users\PC\.codex\skills\transcribe-meeting-summary\scripts\transcribe_segment.py" `
  "C:\path\recording.mp4" --start 00:00:00 --end 00:14:00 --language ru
```

For the whole recording, omit `--start` and `--end`.

Use `--artifact-dir` only when the user requests a particular transcript location. Use `--transcriber-home` if the local transcriber was moved. The script prints the final artifact paths as JSON.

## Summary Format

Use a concise document with sections selected from:

- `Контекст`
- `Краткое резюме`
- `Обсуждённые процессы или функции`
- `Решения`
- `Следующие шаги`
- `Риски и открытые вопросы`
- `Артефакты`

Do not force empty sections. Separate confirmed decisions from proposals and unresolved questions. Include owners and deadlines only when explicitly stated. Record the source, processed interval, transcript path, model, and language under `Артефакты`.

When contradictions or unclear visual references remain after transcript and frame review, add a concise `Требует уточнения` or `Риски и открытые вопросы` section and ask the user the minimum necessary questions.

## Output Naming

Default to `docs/YYYY-MM-DD-call-summary.md`. Add the range suffix, such as `-00-14`, when only part of a recording was processed. Avoid overwriting an existing summary unless the user explicitly requests an update; choose a more specific name instead.

## Safety

- Never modify or replace the source recording.
- Do not expose API keys or values from `.env` in output or logs.
- Keep generated media and raw transcripts beside the source or in the explicitly requested artifact directory; only write the curated summary into the project.
- Do not claim speaker identities when diarization is unavailable.
