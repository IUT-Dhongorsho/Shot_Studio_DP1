"""Mouth shapes from a voice, with Rhubarb Lip Sync 1.14.0 (MIT)."""

import json
import subprocess
from pathlib import Path

RHUBARB = Path.home() / ".local/opt/rhubarb/Rhubarb-Lip-Sync-1.14.0-macOS/rhubarb"
FPS = 24
# Rhubarb's mouth shapes, https://github.com/DanielSWolf/rhubarb-lip-sync#mouth-shapes
SHAPES = {
    "X": {},
    "A": {"mouth-compression": 0.8},
    "B": {"mouth-open": 0.1, "mouth-part-later": 0.5, "mouth-retraction": 0.4},
    "C": {"mouth-open": 0.2, "mouth-part-later": 0.3, "mouth-retraction": 0.2},
    "D": {"mouth-open": 0.34, "mouth-part-later": 0.15},
    "E": {"mouth-open": 0.2, "mouth-pursing": 0.35},
    "F": {"mouth-open": 0.12, "mouth-pursing": 0.65, "mouth-protusion": 0.4},
    "G": {"mouth-compression": 0.45, "mouth-open": 0.07},
}


def listen(voice: Path, text: str, out: Path) -> list[dict]:
    """Rhubarb hears the voice and knows the words. Times are in seconds."""
    words = out.with_suffix(".txt")
    words.write_text(text)
    command = [RHUBARB, "-q", "-f", "json", "--extendedShapes", "GX", "-d", words, "-o", out, voice]
    subprocess.run(command, check=True)
    return json.loads(out.read_text())["mouthCues"]


def keys(cues: list[dict], first_frame: int) -> list[tuple[float, str]]:
    """Hold each shape, and move between shapes in about three frames."""
    found = []
    for cue in cues:
        start, end = (first_frame + cue[edge] * FPS for edge in ("start", "end"))
        if end - start > 4:
            found += [(start + 1.5, cue["value"]), (end - 1.5, cue["value"])]
        else:
            found.append(((start + end) / 2, cue["value"]))
    return found
