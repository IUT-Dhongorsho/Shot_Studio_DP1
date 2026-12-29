"""Pack the grey clips, prompts and Kaggle code into one zip to upload to Kaggle."""

import hashlib
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "data/phase1"
CODE = ["phase1.py", "graphs.py", "conditioning_nodes.py"]


def main() -> None:
    layout = json.loads((HERE / "grey/shots.json").read_text())
    batch = json.loads((HERE / "kaggle/prompts.json").read_text())
    batch["sizes"] = layout["sizes"]
    batch["shots"] = [{"id": s["id"], **batch["shots"][s["id"]]} for s in layout["shots"]]
    files = {name: HERE / "kaggle" / name for name in CODE}
    for shot in batch["shots"]:
        for width, height in batch["sizes"]:
            for name in ("grey.mp4", "first.png"):
                path = f"grey/{shot['id']}/{width}x{height}/{name}"
                files[path] = DATA / path
    # The picture the user chose for the daughter. Notebook 2 uses it when PORTRAIT is 0.
    files["reference.png"] = DATA / "reference/reference.png"
    batch["sha256"] = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in files.items()}
    target = DATA / "phase1_batch.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("batch.json", json.dumps(batch, indent=1))
        for name, path in files.items():
            out.write(path, name)
    print(f"{target}  {target.stat().st_size / 1e6:.1f} MB, {len(files) + 1} files")


if __name__ == "__main__":
    main()
