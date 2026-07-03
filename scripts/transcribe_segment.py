#!/usr/bin/env python3
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


DEFAULT_TRANSCRIBER_HOME = Path(r"C:\Users\PC\Videos\media-transcriber")


def parse_timestamp(value: str) -> float:
    parts = value.split(":")
    if len(parts) > 3:
        raise argparse.ArgumentTypeError(f"Invalid timestamp: {value}")
    try:
        numbers = [float(part) for part in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid timestamp: {value}") from exc

    seconds = 0.0
    for number in numbers:
        seconds = seconds * 60 + number
    if seconds < 0:
        raise argparse.ArgumentTypeError("Timestamps cannot be negative")
    return seconds


def timestamp_label(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}-{minutes:02d}-{secs:02d}"
    return f"{minutes:02d}-{secs:02d}"


def run(command: list[str], cwd: Path | None = None) -> None:
    print("+ " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def transcribe_via_api(audio_path: Path, language: str) -> str:
    import urllib.request

    api_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
    api_base = os.environ.get("TRANSCRIBE_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("TRANSCRIBE_MODEL", "openai/whisper-large-v3-turbo")
    prompt = os.environ.get("TRANSCRIBE_PROMPT", "")
    response_format = os.environ.get("TRANSCRIBE_REQUEST_FORMAT", "json")

    url = f"{api_base}/audio/transcriptions"
    boundary = "----FormBoundary" + os.urandom(8).hex()
    body = b""

    def add_field(name: str, value: str) -> None:
        nonlocal body
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n"
        ).encode()

    def add_file(name: str, filename: str, content: bytes, content_type: str = "audio/mpeg") -> None:
        nonlocal body
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode()
        body += content
        body += b"\r\n"

    with open(audio_path, "rb") as f:
        audio_data = f.read()

    add_file("file", audio_path.name, audio_data)
    add_field("model", model)
    add_field("language", language)
    add_field("response_format", response_format)
    if prompt:
        add_field("prompt", prompt)
    body += f"--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )

    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read())

    return result.get("text", "")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Extract an optional media range and transcribe it. "
            "Uses cloud Whisper API when OPENROUTER_API_KEY or OPENAI_API_KEY is set, "
            "otherwise falls back to the local media-transcriber."
        )
    )
    parser.add_argument("input", type=Path, help="Source media file")
    parser.add_argument("--start", type=parse_timestamp, default=0.0)
    parser.add_argument("--end", type=parse_timestamp)
    parser.add_argument("--language", default=os.environ.get("TRANSCRIBE_LANGUAGE", "ru"))
    parser.add_argument("--artifact-dir", type=Path)
    parser.add_argument(
        "--transcriber-home",
        type=Path,
        default=Path(os.environ.get("MEDIA_TRANSCRIBER_HOME", DEFAULT_TRANSCRIBER_HOME)),
    )
    args = parser.parse_args()

    source = args.input.expanduser().resolve()
    if not source.is_file():
        parser.error(f"Source file does not exist: {source}")
    if args.end is not None and args.end <= args.start:
        parser.error("--end must be greater than --start")

    ranged = args.start > 0 or args.end is not None
    suffix = ""
    if ranged:
        suffix = f"_{timestamp_label(args.start)}"
        suffix += f"-{timestamp_label(args.end)}" if args.end is not None else "-end"

    artifact_dir = (
        args.artifact_dir.expanduser().resolve()
        if args.artifact_dir
        else source.parent / f"{source.stem}{suffix}_transcript"
    )
    artifact_dir.mkdir(parents=True, exist_ok=True)

    transcription_input = source
    if ranged:
        transcription_input = artifact_dir / f"{source.stem}{suffix}.mp4"
        command = ["ffmpeg", "-y"]
        if args.start > 0:
            command.extend(["-ss", str(args.start)])
        command.extend(["-i", str(source)])
        if args.end is not None:
            command.extend(["-t", str(args.end - args.start)])
        command.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", str(transcription_input)])
        run(command)

    use_api = bool(os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY"))
    transcript_path = artifact_dir / f"{transcription_input.stem}.transcript.md"

    if use_api:
        print(f"Transcribing via API: {os.environ.get('TRANSCRIBE_API_BASE', 'https://api.openai.com/v1')}", flush=True)
        text = transcribe_via_api(transcription_input, args.language)
        transcript_path.write_text(text, encoding="utf-8")
        print(f"Transcript saved: {transcript_path}", flush=True)
    else:
        transcriber = args.transcriber_home.expanduser().resolve() / "transcribe_mp4.py"
        if not transcriber.is_file():
            parser.error(f"transcribe_mp4.py not found: {transcriber}. Set OPENROUTER_API_KEY to use cloud transcription instead.")
        run([
            sys.executable,
            str(transcriber),
            str(transcription_input),
            "--language",
            args.language,
            "--out-dir",
            str(artifact_dir),
        ], cwd=transcriber.parent)

    result = {
        "source": str(source),
        "processed_input": str(transcription_input),
        "artifact_dir": str(artifact_dir),
        "transcript": str(transcript_path),
        "language": args.language,
        "start_seconds": args.start,
        "end_seconds": args.end,
        "backend": "api" if use_api else "local",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
