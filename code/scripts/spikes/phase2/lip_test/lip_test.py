"""Lip test: put a real voice on the grey daughter in shot 3 and join picture and sound.

python lip_test.py <voice.wav> <name>      needs Rhubarb 1.14.0, bun, Chrome and ffmpeg
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE1 = HERE.parents[1] / "phase1"
DATA = HERE.parents[3] / "data/phase2/lips"
RHUBARB = Path.home() / ".local/opt/rhubarb/Rhubarb-Lip-Sync-1.14.0-macOS/rhubarb"
TEXT = "I got the visa, Dad. I leave in March."
VOICE_START = 10  # the voice starts at this frame of the shot

sys.path.insert(0, str(PHASE1 / "grey"))
import build_scene as grey  # noqa: E402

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


def keys(cues: list[dict]) -> list[tuple[float, str]]:
    """Hold each shape, and move between shapes in about three frames."""
    found = []
    for cue in cues:
        start, end = (VOICE_START + cue[edge] * grey.FPS for edge in ("start", "end"))
        if end - start > 4:
            found += [(start + 1.5, cue["value"]), (end - 1.5, cue["value"])]
        else:
            found.append(((start + end) / 2, cue["value"]))
    return found


def main() -> None:
    voice, name = Path(sys.argv[1]).resolve(), sys.argv[2]
    work = DATA / name
    work.mkdir(parents=True, exist_ok=True)
    (work / "line.txt").write_text(TEXT)
    command = [RHUBARB, "-q", "-f", "json", "--extendedShapes", "GX", "-d", work / "line.txt"]
    subprocess.run([*command, "-o", work / "cues.json", voice], check=True)
    cues = json.loads((work / "cues.json").read_text())["mouthCues"]
    if VOICE_START + cues[-1]["end"] * grey.FPS > grey.SHOT_FRAMES:
        raise SystemExit("The voice is longer than the shot.")
    grey.MOUTH = SHAPES
    grey.LINE = keys(cues)
    grey.ACCENTS = [VOICE_START + c["start"] * grey.FPS for c in cues if c["value"] == "D"]
    grey.OUT = work / "scene"
    grey.main()
    clips = ["bun", "grey/render.ts", "--shot", "sh3_speaking", "--width", "768"]
    subprocess.run(clips, cwd=PHASE1, env={**os.environ, "GREY_DATA": str(work)}, check=True)
    delay = round(VOICE_START / grey.FPS * 1000)
    join = ["ffmpeg", "-y", "-loglevel", "error", "-i", work / "grey/sh3_speaking/768x448/grey.mp4", "-i", voice]
    join += ["-af", f"adelay={delay}:all=1,apad", "-shortest", "-c:v", "copy", "-c:a", "aac", work / "with_sound.mp4"]
    subprocess.run(join, check=True)
    print(work / "with_sound.mp4")


main()
