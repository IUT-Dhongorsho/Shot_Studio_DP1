"""Start a voice script on Kaggle. Everything stays private, and no GPU hours are used.

python3 run_kaggle.py voices           a few clips, about 8 minutes
python3 run_kaggle.py voices --full    six voices in four moods, about 80 minutes
python3 run_kaggle.py lines            takes of the final lines, in the voices of cast.json
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
# file, name on Kaggle, earlier script whose output it reads
SCRIPTS = {
    "voices": ("voice_test.py", "phase2-voice-test", None),
    "lines": ("lines.py", "phase2-lines", "phase2-voice-test"),
}


def put(code: str, old: str, new: str) -> str:
    if code.count(old) != 1:
        raise SystemExit(f"Expected one {old.strip()!r} in the script")
    return code.replace(old, new)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=SCRIPTS)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    file, title, earlier = SCRIPTS[args.name]
    config = subprocess.run(["kaggle", "config", "view"], capture_output=True, text=True, check=True).stdout
    found = re.search(r"username: (\S+)", config)
    if not found:
        raise SystemExit("The Kaggle CLI is not signed in.")
    code = (HERE / file).read_text()
    if args.full:
        code = put(code, "\nFULL = False", "\nFULL = True")
    if args.name == "lines":
        code = put(code, "\nCAST = {}", f"\nCAST = {json.loads((HERE / 'cast.json').read_text())!r}")
    path = Path(tempfile.mkdtemp(prefix="voices-"))
    (path / file).write_text(code)
    meta = {
        "id": f"{found[1]}/{title}",
        "title": title,
        "code_file": file,
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": False,
        "enable_internet": True,
        "kernel_sources": [f"{found[1]}/{earlier}"] if earlier else [],
    }
    (path / "kernel-metadata.json").write_text(json.dumps(meta))
    subprocess.run(["kaggle", "kernels", "push", "-p", str(path), "-t", str(170 * 60)], check=True)


if __name__ == "__main__":
    main()
