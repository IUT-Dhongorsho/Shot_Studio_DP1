"""Rough demo film: the three Phase 1 videos with the new voices. Not the real render of the scene.

python demo_from_old_clips.py <label.png>      the label says that the film is AI generated

Her old clip was made before the voices existed. So the clip plays 1.25 times faster and her voice a little
slower, until both phrases meet. The father is heard off screen, because no old clip shows him speaking.
"""

import subprocess
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[4] / "data"
CLIPS = DATA / "phase1/runs/render_run3/results"
VOICE = DATA / "phase2"
OUT = DATA / "phase2/demo/the_visa_demo.mp4"
WIDE, SPEAK, CLOSE = 84, 96, 121  # frames used of each clip
FAST, SLOW = 1.25, 0.87


def main() -> None:
    speak, close = WIDE / 24, (WIDE + SPEAK) / 24
    end = (WIDE + SPEAK + CLOSE) / 24
    hers = VOICE / "lines/lines/b2_daughter_take2.wav"
    clips = [CLIPS / f"render_768x448_{name}/output.mp4" for name in ("sh1_wide", "sh3_speaking", "sh2_close")]
    sounds = [hers, hers, VOICE / "film/voice/b4.wav", VOICE / "film/voice/b5.wav"]

    def at(seconds: float) -> str:
        return f"adelay={round(seconds * 1000)}:all=1"

    even = "aresample=48000,loudnorm=I=-19:TP=-2,aresample=48000"
    steps = [
        f"[0:v]trim=end_frame={WIDE},setpts=PTS-STARTPTS,setsar=1[a]",
        f"[1:v]setpts=(PTS-STARTPTS)/{FAST},fps=24,trim=end_frame={SPEAK},setpts=PTS-STARTPTS,setsar=1[b]",
        f"[2:v]trim=end_frame={CLOSE},setpts=PTS-STARTPTS,setsar=1[c]",
        f"[a][b][c]concat=n=3:v=1:a=0,fade=t=out:st={end - 0.4}:d=0.4[film]",
        "[film][3:v]overlay=format=auto,format=yuv420p[picture]",
        # her two phrases, each placed where her mouth starts to move
        f"[4:a]atrim=0.40:1.80,asetpts=PTS-STARTPTS,atempo={SLOW},{even},{at(speak + 18 / FAST / 24 - 0.05)}[p1]",
        f"[5:a]atrim=2.12:3.36,asetpts=PTS-STARTPTS,atempo={SLOW},{even},{at(speak + 78 / FAST / 24 - 0.07)}[p2]",
        f"[6:a]{even},{at(close + 0.45)}[p3]",
        f"[7:a]{even},{at(close + 3.0)}[p4]",
        # very quiet room sound, so the pauses are not completely silent
        f"anoisesrc=color=brown:amplitude=0.012:sample_rate=48000:duration={end},lowpass=f=500[room]",
        f"[room][p1][p2][p3][p4]amix=inputs=5:normalize=0,alimiter=limit=0.8:level=disabled,atrim=end={end}[sound]",
    ]
    command = ["ffmpeg", "-y", "-loglevel", "error"]
    for file in [*clips, Path(sys.argv[1]), *sounds]:
        command += ["-i", str(file)]
    command += ["-filter_complex", ";".join(steps), "-map", "[picture]", "-map", "[sound]"]
    command += ["-c:v", "libx264", "-crf", "15", "-preset", "slow", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run([*command, "-movflags", "+faststart", str(OUT)], check=True)
    print(OUT)


main()
