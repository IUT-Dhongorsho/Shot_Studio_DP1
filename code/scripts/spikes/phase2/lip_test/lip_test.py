"""Lip test: put a real voice on the grey daughter in shot 3 and join picture and sound.

python lip_test.py <voice.wav> <name>      needs Rhubarb 1.14.0, bun, Chrome and ffmpeg
"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE1 = HERE.parents[1] / "phase1"
DATA = HERE.parents[3] / "data/phase2/lips"
TEXT = "I got the visa, Dad. I leave in March."
VOICE_START = 10  # the voice starts at this frame of the shot

sys.path[:0] = [str(PHASE1 / "grey"), str(HERE.parent)]
import build_scene as grey  # noqa: E402

import lips  # noqa: E402


def main() -> None:
    voice, name = Path(sys.argv[1]).resolve(), sys.argv[2]
    work = DATA / name
    work.mkdir(parents=True, exist_ok=True)
    cues = lips.listen(voice, TEXT, work / "cues.json")
    if VOICE_START + cues[-1]["end"] * grey.FPS > grey.SHOT_FRAMES:
        raise SystemExit("The voice is longer than the shot.")
    grey.MOUTH = lips.SHAPES
    grey.LINE = lips.keys(cues, VOICE_START)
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
