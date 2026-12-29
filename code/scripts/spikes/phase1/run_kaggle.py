"""Run a Phase 1 notebook on Kaggle through the official CLI. Everything stays private.

python3 run_kaggle.py batch                         upload the batch (again)
python3 run_kaggle.py portrait                      dry run, no GPU
python3 run_kaggle.py portrait --gpu
python3 run_kaggle.py stills --gpu --set PORTRAIT=2
"""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "data/phase1"
# notebook file, earlier notebook whose output it reads, time limit in minutes
NOTEBOOKS = {
    "portrait": ("1_portrait.ipynb", None, 70),
    "stills": ("2_stills.ipynb", "portrait", 160),
    "render": ("3_render.ipynb", "stills", 310),
}


def kaggle(*args: str) -> str:
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True)
    print(done.stdout + done.stderr)
    done.check_returncode()
    return done.stdout


def owner() -> str:
    found = re.search(r"username: (\S+)", kaggle("config", "view"))
    if not found:
        raise SystemExit("The Kaggle CLI is not signed in.")
    return found[1]


def folder(name: str) -> Path:
    """On the internal disk, because macOS adds ._ files on exFAT drives."""
    return Path(tempfile.mkdtemp(prefix=f"phase1-{name}-"))


def upload_batch(user: str) -> None:
    path = folder("batch")
    shutil.copyfile(DATA / "phase1_batch.zip", path / "phase1_batch.zip")
    meta = {"title": "phase1-batch", "id": f"{user}/phase1-batch", "licenses": [{"name": "other"}]}
    (path / "dataset-metadata.json").write_text(json.dumps(meta))
    if "phase1-batch" in kaggle("datasets", "list", "--mine", "--search", "phase1-batch"):
        kaggle("datasets", "version", "-p", str(path), "-m", "update")
    else:
        kaggle("datasets", "create", "-p", str(path))


def run(user: str, name: str, gpu: bool, settings: list[str]) -> None:
    file, earlier, minutes = NOTEBOOKS[name]
    path = folder(name)
    notebook = json.loads((HERE / "kaggle" / file).read_text())
    for setting in settings:
        key, value = setting.split("=", 1)
        hits = 0
        for cell in notebook["cells"]:
            text, n = re.subn(
                rf"(?m)^{key} = [^#\n]*", lambda _, k=key, v=value: f"{k} = {v}  ", "".join(cell["source"])
            )
            hits += n
            cell["source"] = text.splitlines(keepends=True)
        if hits != 1:
            raise SystemExit(f"{key} is not a setting of {file}")
    (path / file).write_text(json.dumps(notebook))
    meta = {
        "id": f"{user}/phase1-{name}",
        "title": f"phase1-{name}",
        "code_file": file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_internet": True,
        "dataset_sources": [f"{user}/phase1-batch"],
        "kernel_sources": [f"{user}/phase1-{earlier}"] if gpu and earlier else [],
    }
    (path / "kernel-metadata.json").write_text(json.dumps(meta))
    command = ["kernels", "push", "-p", str(path), "-t", str((minutes if gpu else 30) * 60)]
    kaggle(*command, *(["--accelerator", "NvidiaTeslaT4"] if gpu else []))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=["batch", *NOTEBOOKS])
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    args = parser.parse_args()
    if args.name == "batch":
        upload_batch(owner())
    else:
        run(owner(), args.name, args.gpu, args.set)


if __name__ == "__main__":
    main()
