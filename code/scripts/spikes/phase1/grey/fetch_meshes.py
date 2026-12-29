"""Download the CC0 MakeHuman mesh, skeleton and shape targets used by the grey actors."""

import json
import urllib.request
from pathlib import Path

COMMIT = "a8bc2d54ff0ac92e78ff71431b1023eda42bf482"
BASE = f"https://raw.githubusercontent.com/makehumancommunity/makehuman/{COMMIT}/makehuman/data"
OUT = Path(__file__).resolve().parents[4] / "data/phase1/makehuman"

EXPRESSIONS = [
    "mouth-open",
    "mouth-part-later",
    "mouth-pursing",
    "mouth-protusion",
    "mouth-compression",
    "mouth-retraction",
    "mouth-corner-puller",
    "mouth-depression",
    "eye-left-closure",
    "eye-right-closure",
    "eyebrows-left-inner-up",
    "eyebrows-right-inner-up",
]
FILES = ["3dobjs/base.obj", "rigs/default.mhskel", "rigs/default_weights.mhw"]
FILES += [f"targets/expression/units/caucasian/{name}.target" for name in EXPRESSIONS]
for body in ("female-young", "male-old"):
    FILES += [f"targets/macrodetails/{group}-{body}.target" for group in ("african", "asian", "caucasian")]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = OUT / Path(name).name
        if not path.exists():
            with urllib.request.urlopen(f"{BASE}/{name}", timeout=30) as response:
                path.write_bytes(response.read())
    json.loads((OUT / "default.mhskel").read_text())
    print(f"{len(FILES)} files in {OUT}")


if __name__ == "__main__":
    main()
