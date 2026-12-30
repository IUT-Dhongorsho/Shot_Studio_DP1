"""Rough demo film: the three Phase 1 videos with the new voices. Not the real render of the scene.

python demo_from_old_clips.py <label.png>      the label says that the film is AI generated

Her old clip was made before the voices existed. So the clip plays 1.4 times faster, until both of her phrases
start when her mouth moves. The voices are the ones of the grey film, unchanged. The father is heard off screen, because no old clip shows him speaking.
"""

import subprocess
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[4] / "data"
CLIPS = DATA / "phase1/runs/render_run3/results"
VOICE = DATA / "phase2"
OUT = DATA / "phase2/demo/the_visa_demo.mp4"
WIDE, SPEAK, CLOSE = 84, 86, 121  # frames used of each clip
FAST = 1.4


def main() -> None:
    speak, close = WIDE / 24, (WIDE + SPEAK) / 24
    end = (WIDE + SPEAK + CLOSE) / 24
    clips = [CLIPS / f"render_768x448_{name}/output.mp4" for name in ("sh1_wide", "sh3_speaking", "sh2_close")]
    sounds = [VOICE / f"film/voice/{beat}.wav" for beat in ("b2", "b4", "b5")]

    def at(seconds: float) -> str:
        return f"adelay={round(seconds * 1000)}:all=1"

    steps = [
        f"[0:v]trim=end_frame={WIDE},setpts=PTS-STARTPTS,setsar=1[a]",
        f"[1:v]setpts=(PTS-STARTPTS)/{FAST},fps=24,trim=end_frame={SPEAK},setpts=PTS-STARTPTS,setsar=1[b]",
        f"[2:v]trim=end_frame={CLOSE},setpts=PTS-STARTPTS,setsar=1[c]",
        f"[a][b][c]concat=n=3:v=1:a=0,fade=t=out:st={end - 0.4}:d=0.4[film]",
        "[film][3:v]overlay=format=auto,format=yuv420p[picture]",
        f"[4:a]{at(speak + 18 / FAST / 24 - 0.07)}[p1]",
        f"[5:a]{at(close + 0.45)}[p2]",
        f"[6:a]{at(close + 3.0)}[p3]",
        f"[p1][p2][p3]amix=inputs=3:normalize=0,apad,atrim=end={end}[sound]",
    ]
    command = ["ffmpeg", "-y", "-loglevel", "error"]
    for file in [*clips, Path(sys.argv[1]), *sounds]:
        command += ["-i", str(file)]
    command += ["-filter_complex", ";".join(steps), "-map", "[picture]", "-map", "[sound]"]
    command += ["-c:v", "libx264", "-crf", "15", "-preset", "slow", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run([*command, "-movflags", "+faststart", str(OUT)], check=True)
    print(OUT)


main()
