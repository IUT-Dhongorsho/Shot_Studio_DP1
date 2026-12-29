"""Blind scoring for Phase 1.

    python score.py prepare <results folder>   makes clips named A, B, C... and one sheet per scorer
    python score.py result                     reads the filled sheets and applies the pass rule

Each clip is shown beside its grey clip. The sheet does not say which size it is.
"""

import argparse
import csv
import json
import random
import shutil
import statistics
import subprocess
from pathlib import Path

DATA = Path(__file__).parents[3] / "data/phase1"
SCORE = DATA / "score"
SHOTS = ["sh1_wide", "sh2_close", "sh3_speaking"]
COLUMNS = ["set", "clip", "looks_real_1_to_5", "same_person_in_set_yes_no", "camera_matches_yes_no"]
COLUMNS += ["mouth_matches_line_yes_no", "notes"]
REAL_ENOUGH = 4
SCORERS = 3


def prepare(results: Path) -> None:
    if SCORE.exists():
        raise SystemExit(f"{SCORE} already exists. Move it away first, so that no scores are lost.")
    found: dict[str, dict[str, Path]] = {}
    for file in results.glob("**/render_*/result.json"):
        info = json.loads(file.read_text())
        if info["status"] == "ok":
            found.setdefault(info["size"], {})[info["shot"]] = next(file.parent.glob("output.*"))
    sets = [(size, clips) for size, clips in found.items() if set(clips) == set(SHOTS)]
    if not sets:
        raise SystemExit("No size has all three shots, so there is nothing to score. That is a fail for the gate.")
    SCORE.mkdir(parents=True)
    random.shuffle(sets)
    key, rows, letters = {}, [], iter("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    for number, (size, clips) in enumerate(sets, 1):
        for shot in SHOTS:
            letter = next(letters)
            grey = DATA / f"grey/{shot}/{size}/grey.mp4"
            both = "[0]scale=-2:704,setsar=1[a];[1]scale=-2:704,setsar=1[b];[a][b]hstack"
            command = ["ffmpeg", "-loglevel", "error", "-i", str(grey), "-i", str(clips[shot])]
            command += ["-filter_complex", both, "-an", "-pix_fmt", "yuv420p", str(SCORE / f"{letter}.mp4")]
            subprocess.run(command, check=True)
            key[letter] = {"size": size, "shot": shot}
            rows.append([number, letter, "", "", "", "" if shot == "sh3_speaking" else "-", ""])
    (SCORE / "key_do_not_open.json").write_text(json.dumps(key, indent=1))
    for scorer in range(1, SCORERS + 1):
        with (SCORE / f"scorer_{scorer}.csv").open("w", newline="") as out:
            csv.writer(out).writerows([COLUMNS, *rows])
    shutil.copy(Path(__file__).parent / "SCORING.md", SCORE)
    print(f"Clips and {SCORERS} sheets are in {SCORE}")


def yes(value: str) -> bool:
    if value.strip().lower() not in {"yes", "no"}:
        raise SystemExit(f"Write yes or no, not '{value}'.")
    return value.strip().lower() == "yes"


def result() -> None:
    key = json.loads((SCORE / "key_do_not_open.json").read_text())
    rows = [row for sheet in sorted(SCORE.glob("scorer_*.csv")) for row in csv.DictReader(sheet.open())]
    rows = [row for row in rows if row["looks_real_1_to_5"].strip()]
    passed = []
    for size in sorted({k["size"] for k in key.values()}):
        good = True
        print(f"\n{size}")
        for letter, clip in key.items():
            mine = [r for r in rows if r["clip"] == letter and clip["size"] == size]
            if clip["size"] != size:
                continue
            if len(mine) < 2:
                raise SystemExit(f"Clip {letter} has {len(mine)} scores. At least 2 people must score it.")
            real = statistics.median(int(r["looks_real_1_to_5"]) for r in mine)
            same = sum(yes(r["same_person_in_set_yes_no"]) for r in mine)
            camera = sum(yes(r["camera_matches_yes_no"]) for r in mine)
            ok = real >= REAL_ENOUGH and same * 2 > len(mine) and camera * 2 > len(mine)
            good &= ok
            print(
                f"  {clip['shot']:13} real {real}  same person {same}/{len(mine)}  "
                f"camera {camera}/{len(mine)}  {'pass' if ok else 'FAIL'}"
            )
        if good:
            passed.append(size)
    print("\nGATE:", f"PASS at {', '.join(passed)}" if passed else "FAIL")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["prepare", "result"])
    parser.add_argument("results", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action == "result":
        result()
    elif args.results is None:
        parser.error("prepare needs the folder with the downloaded results")
    else:
        prepare(args.results)


if __name__ == "__main__":
    main()
