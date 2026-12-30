"""Voice test: can Qwen3-TTS make a unique voice, keep it the same, and still show emotion?

Runs on Kaggle (see run_kaggle.py), with or without a GPU. With FULL = False it makes a few real clips to prove
that every step works. Each clip is saved when it is finished, so a stopped run keeps its work.

1. VoiceDesign makes a main clip and three emotion clips for each voice, from a description.
2. Base copies the voice and speaks the film's line, in three ways:
   main    only the main clip (calm)
   clip    only the emotion clip
   mixed   who is speaking from the main clip, how it is spoken from the emotion clip
3. A separate speaker-recognition model compares every clip with the voice's main clip.
"""

import gc
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

FULL = False  # run_kaggle.py --full changes this
MAX_MINUTES = 150
OUT = Path("/kaggle/working/voices")
MODELS = {  # all Apache 2.0, checked 2026-12-30
    "design": ("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "5ecdb67327fd37bb2e042aab12ff7391903235d3"),
    "base": ("Qwen/Qwen3-TTS-12Hz-1.7B-Base", "fd4b254389122332181a7c3db7f27e918eec64e3"),
    "speaker": ("speechbrain/spkrec-ecapa-voxceleb", "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286"),
}
LINES = {"daughter": "I got the visa, Dad. I leave in March.", "father": "March. That is soon."}
VOICES = {
    "daughter_1": "A woman in her late twenties. Soft, slightly husky, warm voice with a medium-low pitch.",
    "daughter_2": "A woman in her late twenties. Clear, light voice with a gentle, careful way of speaking.",
    "daughter_3": "A woman in her early thirties. Low, smooth, quiet voice with a little breath in it.",
    "father_1": "A man in his sixties. Deep, rough, tired voice. He speaks slowly.",
    "father_2": "A man in his late fifties. Warm, low, gentle voice, slightly hoarse.",
    "father_3": "A man in his sixties. Dry, thin, slightly cracked voice with a plain way of speaking.",
}
STYLE = "Natural conversation at a kitchen table, like a real person in a quiet film drama. Not a narrator."
CALM = "Calm and relaxed."
MAIN_TEXT = (
    "I went to the market this morning, before it got busy. I bought some bread, and a few oranges. "
    "Then I walked home the long way, past the river."
)
# emotion: (how it is spoken, words that suit it)
EMOTIONS = {
    "nervous": (
        "Nervous and hesitant, trying to hide it. Slightly unsteady, with small pauses.",
        "There is something I have to tell you. I, um, I wanted to wait for the right moment. Please don't be upset.",
    ),
    "sad": (
        "Sad and quiet, holding back tears. Slow, with a heavy breath.",
        "The house is going to be so quiet. I keep thinking about all the things we never said.",
    ),
    "angry": (
        "Hurt and angry, but controlled. Tense and firm, not shouting.",
        "You knew about this for weeks, and you said nothing. How could you keep that from me?",
    ),
}
# The user changes a voice later: how much of the person is left?
EDIT = ("father_1", "A man in his late seventies. Deep, very rough, tired, older voice. He speaks slowly.")

start = time.time()


def used() -> float:
    return (time.time() - start) / 60


def install() -> None:
    wanted = ["qwen-tts==0.1.1", "speechbrain==1.1.2"]
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *wanted], check=True)


install()
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from huggingface_hub import snapshot_download  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

GPU = torch.cuda.is_available()


def load(name: str) -> Qwen3TTSModel:
    repo, revision = MODELS[name]
    path = snapshot_download(repo, revision=revision)
    # float32 fits, and the T4 has no native bfloat16
    return Qwen3TTSModel.from_pretrained(
        path, device_map="cuda:0" if GPU else "cpu", dtype=torch.float32, attn_implementation="sdpa"
    )


def free() -> None:
    gc.collect()
    if GPU:
        torch.cuda.empty_cache()


def save(name: str, seed: int, make) -> Path:
    """Make one clip, unless it exists already."""
    file = OUT / f"{name}.wav"
    if file.exists():
        return file
    if used() > MAX_MINUTES:
        raise SystemExit(f"Stopped at the {MAX_MINUTES} minute limit. Finished clips are saved.")
    torch.manual_seed(seed)
    begin = time.time()
    wavs, rate = make()
    wav = np.asarray(wavs[0], dtype=np.float32)
    seconds = len(wav) / rate
    if not np.isfinite(wav).all() or np.abs(wav).max() < 0.01 or seconds < 0.5:
        raise RuntimeError(f"{name}: the model returned no usable sound ({seconds:.1f} s)")
    part = file.with_suffix(".part.wav")
    sf.write(part, wav, rate)
    part.rename(file)
    took = time.time() - begin
    note = {"seed": seed, "seconds": round(seconds, 2), "made_in": round(took, 1), "gpu": GPU}
    file.with_suffix(".json").write_text(json.dumps(note))
    print(f"{used():5.1f} min  {name}: {seconds:.1f} s of sound, made in {took:.0f} s", flush=True)
    return file


def design_clips(voices: dict, emotions: dict) -> None:
    model = load("design")

    def clip(name: str, text: str, how: str) -> None:
        save(name, 1, lambda: model.generate_voice_design(text=text, language="English", instruct=how))

    for voice, description in voices.items():
        clip(f"{voice}__main", MAIN_TEXT, f"{description} {STYLE} {CALM}")
        for emotion, (how, text) in emotions.items():
            clip(f"{voice}__clip_{emotion}", text, f"{description} {STYLE} {how}")
    if EDIT[0] in voices:
        clip(f"{EDIT[0]}__edited", MAIN_TEXT, f"{EDIT[1]} {STYLE} {CALM}")


def speak_lines(voices: dict, emotions: dict) -> None:
    model = load("base")

    def prompt(clip: str, text: str):
        return model.create_voice_clone_prompt(ref_audio=str(OUT / f"{clip}.wav"), ref_text=text)[0]

    for voice in voices:
        line = LINES[voice.split("_")[0]]

        def speak(name: str, item, line=line) -> None:
            save(name, 2, lambda: model.generate_voice_clone(text=line, language="English", voice_clone_prompt=[item]))

        main = prompt(f"{voice}__main", MAIN_TEXT)
        speak(f"{voice}__line_calm_main", main)
        for emotion, (_, text) in emotions.items():
            item = prompt(f"{voice}__clip_{emotion}", text)
            speak(f"{voice}__line_{emotion}_clip", item)
            speak(f"{voice}__line_{emotion}_mixed", replace(item, ref_spk_embedding=main.ref_spk_embedding))


def compare(voices: dict) -> None:
    """1.0 means the same voice. The scores between different voices show what "different" looks like."""
    from speechbrain.inference.speaker import EncoderClassifier

    repo, revision = MODELS["speaker"]
    path = snapshot_download(repo, revision=revision)
    model = EncoderClassifier.from_hparams(source=path, savedir=path, overrides={"pretrained_path": path})

    def voiceprint(file: Path) -> np.ndarray:
        wav, _ = librosa.load(file, sr=16000, mono=True)
        found = model.encode_batch(torch.from_numpy(wav)[None]).squeeze().detach().cpu().numpy()
        return found / np.linalg.norm(found)

    prints = {f.stem: voiceprint(f) for f in sorted(OUT.glob("*.wav")) if not f.name.endswith(".part.wav")}
    same = {n: float(v @ prints[f"{n.split('__')[0]}__main"]) for n, v in prints.items() if not n.endswith("__main")}
    names = list(voices)
    different = {
        f"{a} / {b}": float(prints[f"{a}__main"] @ prints[f"{b}__main"])
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if a.split("_")[0] == b.split("_")[0]
    }
    print("\nCompared with the voice's own main clip")
    for name, score in same.items():
        print(f"  {score:.2f}  {name}")
    print("Between different voices of one character")
    for name, score in different.items():
        print(f"  {score:.2f}  {name}")
    peak = torch.cuda.max_memory_allocated() / 1e9 if GPU else None
    report = {"same": same, "different": different, "minutes": used(), "gpu_peak_gb": peak, "models": MODELS}
    (OUT / "report.json").write_text(json.dumps(report, indent=1))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("GPU:", torch.cuda.get_device_name(0) if GPU else "none", "| full set:", FULL)
    voices = VOICES if FULL else {"daughter_1": VOICES["daughter_1"]}
    emotions = EMOTIONS if FULL else {"nervous": EMOTIONS["nervous"]}
    design_clips(voices, emotions)
    free()
    speak_lines(voices, emotions)
    free()
    compare(voices)
    print(f"Finished in {used():.1f} minutes.")


main()
