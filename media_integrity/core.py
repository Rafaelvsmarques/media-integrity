"""Hash local, bounded media snapshots and optionally inspect them with ffprobe."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import wave
import math
import struct
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 100 * 1024 * 1024
MAX_PROBE_BYTES = 512 * 1024
TIMEOUT = 10
LIMITATION = "Byte equality and reported technical metadata do not establish authenticity, provenance, authorship, absence of editing, or legal admissibility."
SUPPORTED = {".wav": "wav", ".mp4": "mov", ".m4a": "mov", ".mov": "mov", ".webm": "matroska", ".mkv": "matroska"}


class MediaError(ValueError):
    """Input or processing failure."""


def local_path(value: str | Path) -> Path:
    name = str(value)
    if "://" in name or name.startswith(("\\\\", "//")):
        raise MediaError("Only local filesystem paths are accepted; URLs/UNC paths are blocked.")
    path = Path(name).absolute()
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise MediaError("Symbolic links are not accepted.")
    try:
        info = path.stat()
    except OSError as exc:
        raise MediaError("Input file cannot be read.") from exc
    if not stat.S_ISREG(info.st_mode):
        raise MediaError("Input must be a regular file.")
    if not 1 <= info.st_size <= MAX_BYTES:
        raise MediaError("Input size must be between 1 byte and 100 MiB.")
    if path.suffix.lower() not in SUPPORTED:
        raise MediaError("Supported media: WAV, MP4, M4A, MOV, WEBM, MKV.")
    return path


def valid_signature(demuxer: str, header: bytes) -> bool:
    if demuxer == "wav":
        return header.startswith(b"RIFF") and header[8:12] == b"WAVE"
    if demuxer == "mov":
        return header[4:8] == b"ftyp"
    return header.startswith(b"\x1a\x45\xdf\xa3")


def stamp(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def snapshot(source: Path, destination: Path, demuxer: str) -> tuple[str, int]:
    hasher = hashlib.sha256()
    copied = 0
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        pre = source.lstat()
        with os.fdopen(os.open(source, flags), "rb") as raw, destination.open("xb") as output:
            before = os.fstat(raw.fileno())
            if not stat.S_ISREG(before.st_mode) or stamp(pre) != stamp(before):
                raise MediaError("Source changed or is not a regular file.")
            if not 1 <= before.st_size <= MAX_BYTES:
                raise MediaError("Input size out of range.")
            header = raw.read(12)
            if not valid_signature(demuxer, header):
                raise MediaError("Input does not match supported container signature.")
            raw.seek(0)
            while chunk := raw.read(1024 * 1024):
                copied += len(chunk)
                if copied > MAX_BYTES:
                    raise MediaError("Input exceeded size limit during reading.")
                hasher.update(chunk)
                output.write(chunk)
            # Compare o estado do arquivo antes e depois da cópia para detectar alterações durante a leitura.
            after = os.fstat(raw.fileno())
            if copied != before.st_size or stamp(before) != stamp(after) or stamp(before) != stamp(source.lstat()):
                raise MediaError("Source changed during reading; retry with a stable copy.")
    except OSError as exc:
        raise MediaError("Unable to snapshot local media.") from exc
    return hasher.hexdigest(), copied


def select_fields(record: dict, allowed: tuple[str, ...]) -> dict:
    """Never reproduce arbitrary file tags, attachment names or source paths."""
    return {key: record[key] for key in allowed if key in record and
            isinstance(record[key], (str, int, float, bool))}


def probe_file(path: Path, demuxer: str) -> dict:
    helper = shutil.which("ffprobe")
    if not helper:
        return {"status": "unavailable", "reason": "ffprobe is not installed."}
    format_fields = ("format_name", "duration", "size", "bit_rate", "nb_streams")
    stream_fields = ("index", "codec_type", "codec_name", "duration", "width", "height", "sample_rate", "channels", "r_frame_rate")
    entries = f"format={','.join(format_fields)}:stream={','.join(stream_fields)}"
    cmd = [helper, "-v", "error", "-protocol_whitelist", "file", "-f", demuxer,
           "-show_entries", entries, "-of", "json", "-i", str(path)]
    try:
        with tempfile.TemporaryFile() as stdout:
            result = subprocess.run(cmd, stdout=stdout, stderr=subprocess.DEVNULL, cwd=path.parent,
                                    timeout=TIMEOUT, check=False)
            if result.returncode != 0:
                return {"status": "failed", "reason": "ffprobe rejected the media snapshot."}
            stdout.seek(0, os.SEEK_END)
            if stdout.tell() > MAX_PROBE_BYTES:
                return {"status": "failed", "reason": "ffprobe output exceeded allowed size."}
            stdout.seek(0)
            raw = json.load(stdout)
    except subprocess.TimeoutExpired:
        return {"status": "failed", "reason": "ffprobe exceeded its time limit."}
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"status": "failed", "reason": f"Unable to read probe result ({type(exc).__name__})."}
    if not isinstance(raw, dict):
        return {"status": "failed", "reason": "Invalid ffprobe result."}
    streams = raw.get("streams", [])
    fmt = raw.get("format", {})
    if not isinstance(fmt, dict) or not isinstance(streams, list) or len(streams) > 64 or any(not isinstance(s, dict) for s in streams):
        return {"status": "failed", "reason": "Unexpected metadata structure."}
    return {"status": "ok", "format": select_fields(fmt, format_fields),
            "streams": [select_fields(stream, stream_fields) for stream in streams]}


def inspect_file(value: str | Path, *, probe: bool = False) -> dict:
    source = local_path(value)
    demuxer = SUPPORTED[source.suffix.lower()]
    with tempfile.TemporaryDirectory(prefix="media-integrity-") as directory:
        copy = Path(directory) / ("snapshot" + source.suffix.lower())
        digest, size = snapshot(source, copy, demuxer)
        metadata = probe_file(copy, demuxer) if probe else {"status": "not_requested"}
    return {"filename": source.name, "size_bytes": size, "sha256": digest,
            "metadata": metadata, "limitation": LIMITATION}


def compare_files(first: str | Path, second: str | Path, *, probe: bool = False) -> dict:
    a = inspect_file(first, probe=probe)
    b = inspect_file(second, probe=probe)
    equal = a["sha256"] == b["sha256"] and a["size_bytes"] == b["size_bytes"]
    if a["metadata"]["status"] == b["metadata"]["status"] == "ok":
        differences = [field for field in ("format", "streams") if a["metadata"][field] != b["metadata"][field]]
    else:
        differences = None
    return {"first": a, "second": b, "sha256_and_size_match": equal,
            "metadata_sections_differing": differences, "limitation": LIMITATION}


def generate_demo(directory: str | Path) -> list[Path]:
    """Create original synthetic tones and one changed sample; never overwrite."""
    target = Path(directory)
    if target.exists() and (target.is_symlink() or not target.is_dir()):
        raise MediaError("Demo target must be a directory.")
    target.mkdir(parents=True, exist_ok=True)
    paths = [target / f"synthetic-{label}.wav" for label in ("original", "copy", "changed")]
    if any(path.exists() or path.is_symlink() for path in paths):
        raise MediaError("Synthetic demo files already exist; choose an empty directory.")
    samples = [round(2000 * math.sin(2 * math.pi * 440 * i / 8000)) for i in range(8000)]
    for path, changed in zip((paths[0], paths[2]), (False, True)):
        data = list(samples)
        if changed:
            data[100] += 100
        with path.open("xb") as file, wave.open(file, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(8000)
            output.writeframes(struct.pack(f"<{len(data)}h", *data))
    with paths[0].open("rb") as source, paths[1].open("xb") as destination:
        shutil.copyfileobj(source, destination)
    return paths


def report(payload: dict, operation: str) -> dict:
    return {"schema_version": 1, "operation": operation,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "result": payload, "scope": LIMITATION}


def write_report(payload: dict, output: str | Path | None = None) -> str:
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if output is not None:
        path = Path(output)
        if path.suffix.lower() != ".json":
            raise MediaError("Export path must end with .json.")
        try:
            with path.open("x", encoding="utf-8", newline="\n") as file:
                file.write(text)
        except OSError as exc:
            raise MediaError("Cannot create output; existing files are never overwritten.") from exc
    return text
