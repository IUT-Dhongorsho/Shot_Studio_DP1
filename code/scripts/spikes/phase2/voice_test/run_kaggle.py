"""Start the voice test on Kaggle, as a private script.

python3 run_kaggle.py           a few clips, about 8 minutes
python3 run_kaggle.py --full    the full set

Both run without a GPU, so they use no GPU hours. Add --gpu to use one.
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    gpu = args.gpu
    config = subprocess.run(["kaggle", "config", "view"], capture_output=True, text=True, check=True).stdout
    found = re.search(r"username: (\S+)", config)
    if not found:
        raise SystemExit("The Kaggle CLI is not signed in.")
    path = Path(tempfile.mkdtemp(prefix="voice-test-"))
    code = (HERE / "voice_test.py").read_text()
    if args.full:
        code = code.replace("\nFULL = False", "\nFULL = True")
    (path / "voice_test.py").write_text(code)
    meta = {
        "id": f"{found[1]}/phase2-voice-test",
        "title": "phase2-voice-test",
        "code_file": "voice_test.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_internet": True,
    }
    (path / "kernel-metadata.json").write_text(json.dumps(meta))
    command = ["kaggle", "kernels", "push", "-p", str(path), "-t", str(170 * 60)]
    subprocess.run([*command, *(["--accelerator", "NvidiaTeslaT4"] if gpu else [])], check=True)


if __name__ == "__main__":
    main()
