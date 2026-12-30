"""Speak the final lines of "The Visa" in the locked voices, several takes each.

Runs on Kaggle (see run_kaggle.py) without a GPU, and reads the clips that voice_test.py made.
Who is speaking comes from the main clip. How it is spoken comes from the emotion clip.
"""

import hashlib
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

CAST = {}  # run_kaggle.py puts cast.json here
LINES = [  # beat, who, emotion, words
    ("b2", "daughter", "nervous", "I got the visa, Dad. I leave in March."),
    ("b4", "father", "sad", "March. That is soon."),
    ("b5", "father", "sad", "I'm happy for you."),
]
SEEDS = [11, 12, 13, 14]
BASE = ("Qwen/Qwen3-TTS-12Hz-1.7B-Base", "fd4b254389122332181a7c3db7f27e918eec64e3")
OUT = Path("/kaggle/working/lines")

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "qwen-tts==0.1.1"], check=True)
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from huggingface_hub import snapshot_download  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402


def locked(clip: dict) -> Path:
    found = list(Path("/kaggle/input").rglob(clip["file"]))
    if not found:
        raise SystemExit(f"{clip['file']} is missing. Run voice_test.py first.")
    if hashlib.sha256(found[0].read_bytes()).hexdigest() != clip["sha256"]:
        raise SystemExit(f"{clip['file']} is not the approved clip.")
    return found[0]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    clips = {
        (who, how): (locked(clip), clip["text"])
        for who, voice in CAST.items()
        for how, clip in {"main": voice["main"], **voice["emotions"]}.items()
    }
    path = snapshot_download(BASE[0], revision=BASE[1])
    model = Qwen3TTSModel.from_pretrained(path, device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
    notes = []
    for beat, who, emotion, words in LINES:
        main_clip, mood = (
            model.create_voice_clone_prompt(ref_audio=str(file), ref_text=text)[0]
            for file, text in (clips[who, "main"], clips[who, emotion])
        )
        item = replace(mood, ref_spk_embedding=main_clip.ref_spk_embedding)
        for take, seed in enumerate(SEEDS, 1):
            begin = time.time()
            torch.manual_seed(seed)
            wavs, rate = model.generate_voice_clone(text=words, language="English", voice_clone_prompt=[item])
            wav = np.asarray(wavs[0], dtype=np.float32)
            if not np.isfinite(wav).all() or np.abs(wav).max() < 0.01:
                raise RuntimeError(f"{beat} take {take}: no usable sound")
            name = f"{beat}_{who}_take{take}"
            sf.write(OUT / f"{name}.wav", wav, rate)
            notes.append({"name": name, "text": words, "emotion": emotion, "seed": seed, "seconds": len(wav) / rate})
            (OUT / "lines.json").write_text(json.dumps({"model": BASE, "cast": CAST, "takes": notes}, indent=1))
            print(f"{name}: {len(wav) / rate:.1f} s of sound, made in {time.time() - begin:.0f} s", flush=True)


main()
