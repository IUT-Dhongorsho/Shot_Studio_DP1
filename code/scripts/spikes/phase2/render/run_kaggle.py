"""Pack the film's grey clips, upload them privately, and start a notebook on Kaggle.

python3 run_kaggle.py stills             check without a GPU
python3 run_kaggle.py stills --gpu       two versions of each new still
python3 run_kaggle.py render             check without a GPU

The videos need the HF_TOKEN secret, which only Kaggle's page can attach. So after the check, open
phase2-render on Kaggle, tick HF_TOKEN, choose GPU T4 x2, and press Save & Run All.
Approved stills are the files data/phase2/looks/<shot>.png. Without all of them, render refuses to pack.
"""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE1 = HERE.parents[1] / "phase1/kaggle"
DATA = HERE.parents[3] / "data/phase2"
CODE = ["phase1.py", "graphs.py", "conditioning_nodes.py"]
SIZES = {"stills": "1280x704", "render": "768x448"}
MINUTES = {"stills": 60, "render": 120}


def kaggle(*args: str) -> str:
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True)
    print(done.stdout + done.stderr)
    done.check_returncode()
    return done.stdout


def pack(name: str, target: Path) -> None:
    plan = json.loads((HERE / "shots.json").read_text())
    files = {file: PHASE1 / file for file in CODE}
    clips = DATA / "film/clips"
    if name == "stills":
        for shot, still in plan["stills"].items():
            files[f"grey/{shot}.png"] = clips / shot / SIZES[name] / "first.png"
            files[still["person"]] = DATA / "people" / still["person"]
    else:
        for shot in plan["videos"]:
            files[f"grey/{shot}.mp4"] = clips / shot / SIZES[name] / "grey.mp4"
            files[f"looks/{shot}.png"] = DATA / "looks" / f"{shot}.png"
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise SystemExit("Missing:\n" + "\n".join(missing))
    plan["sha256"] = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in files.items()}
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("batch.json", json.dumps(plan, indent=1))
        for key, path in files.items():
            out.write(path, key)


def upload(user: str, title: str, name: str) -> None:
    path = Path(tempfile.mkdtemp(prefix=f"{title}-"))
    pack(name, path / f"{title}.zip")
    meta = {"title": title, "id": f"{user}/{title}", "licenses": [{"name": "other"}]}
    (path / "dataset-metadata.json").write_text(json.dumps(meta))
    if title in kaggle("datasets", "list", "--mine", "--search", title):
        kaggle("datasets", "version", "-p", str(path), "-m", "update")
    else:
        kaggle("datasets", "create", "-p", str(path))
    time.sleep(10)
    for _ in range(30):  # a notebook started too early would read the old files
        if "ready" in kaggle("datasets", "status", f"{user}/{title}"):
            return
        time.sleep(5)
    raise SystemExit("The upload is not ready yet. Try again later.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=SIZES)
    parser.add_argument("--gpu", action="store_true")
    args = parser.parse_args()
    if args.gpu and args.name == "render":
        raise SystemExit("Start the videos from Kaggle's page, because they need the HF_TOKEN secret.")
    found = re.search(r"username: (\S+)", kaggle("config", "view"))
    if not found:
        raise SystemExit("The Kaggle CLI is not signed in.")
    user, title, file = found[1], f"phase2-{args.name}", f"{args.name}.ipynb"
    upload(user, f"{title}-batch", args.name)
    path = Path(tempfile.mkdtemp(prefix=f"{title}-"))
    (path / file).write_text((HERE / file).read_text())
    meta = {
        "id": f"{user}/{title}",
        "title": title,
        "code_file": file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": args.gpu,
        "enable_internet": True,
        "dataset_sources": [f"{user}/{title}-batch"],
    }
    (path / "kernel-metadata.json").write_text(json.dumps(meta))
    command = ["kernels", "push", "-p", str(path), "-t", str(MINUTES[args.name] * 60)]
    kaggle(*command, *(["--accelerator", "NvidiaTeslaT4"] if args.gpu else []))


if __name__ == "__main__":
    main()
