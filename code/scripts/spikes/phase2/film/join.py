"""Join one video per shot and the voices into the finished film.

python join.py <folder> <film.mp4>      the folder holds <shot id>.mp4 for each shot, or <shot id>/**/*.mp4

Each video is cut to the length that the film uses. The model always makes a few frames more.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[4]
FILM = Path(os.environ.get("FILM_DATA", CODE / "data/phase2")) / "film"
FPS = 24


def probe(file: Path) -> dict:
    ask = ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-of", "json"]
    ask += ["-show_entries", "stream=width,height,r_frame_rate,nb_read_frames", str(file)]
    return json.loads(subprocess.run(ask, check=True, capture_output=True, text=True).stdout)["streams"][0]


def find(folder: Path, shot: str) -> Path:
    found = [folder / f"{shot}.mp4"] if (folder / f"{shot}.mp4").exists() else sorted((folder / shot).rglob("*.mp4"))
    found = [f for f in found if not f.name.startswith("._")]
    if len(found) != 1:
        raise SystemExit(f"Expected one video for {shot} in {folder}, found {len(found)}")
    return found[0]


def main() -> None:
    folder, target = Path(sys.argv[1]), Path(sys.argv[2])
    scene = json.loads((FILM / "scene/scene.json").read_text())
    files, steps, sizes = [], [], set()
    for i, shot in enumerate(scene["shots"]):
        file = find(folder, shot["id"])
        video = probe(file)
        if video["r_frame_rate"] != f"{FPS}/1" or int(video["nb_read_frames"]) < shot["frames"]:
            raise SystemExit(f"{file} has the wrong speed or is too short: {video}")
        sizes.add((video["width"], video["height"]))
        files += ["-i", file]
        steps.append(f"[{i}:v]trim=end_frame={shot['frames']},setpts=PTS-STARTPTS,setsar=1[v{i}]")
    if len(sizes) != 1:
        raise SystemExit(f"The videos have different sizes: {sizes}")
    count = len(scene["shots"])
    steps.append("".join(f"[v{i}]" for i in range(count)) + f"concat=n={count}:v=1:a=0[film]")
    command = ["ffmpeg", "-y", "-loglevel", "error", *files, "-i", FILM / "voice/film.wav"]
    command += ["-filter_complex", ";".join(steps), "-map", "[film]", "-map", f"{count}:a"]
    command += ["-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p"]
    command += ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", target]
    subprocess.run(command, check=True)
    made = int(probe(target)["nb_read_frames"])
    if made != scene["filmFrames"]:
        raise SystemExit(f"The film has {made} frames, expected {scene['filmFrames']}")
    print(f"{target}: {made / FPS:.1f} s")


main()
