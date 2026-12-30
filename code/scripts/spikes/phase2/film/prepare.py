"""Turn the film document and the chosen voices into a scene that the browser can play.

python prepare.py      reads the_visa.json, writes data/phase2/film/{scene,voice}

Voices decide the timing, the resolver turns it into frames, and the acting below follows those frames.
"""

import os
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[3]
DATA = Path(os.environ.get("FILM_DATA", CODE / "data/phase2"))
OUT = DATA / "film"
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "phase1/grey"), str(CODE / "server")]
import build_scene as grey  # noqa: E402
from app.domain.resolver import ResolvedBeat, resolve  # noqa: E402
from app.schemas.film import Film, LineBeat  # noqa: E402

import lips  # noqa: E402

FPS = 24
# Metres. Every camera stays on the same side of the table, so the actors keep their screen direction.
CAMERAS = {
    ("wide", None): (33, ([3.05, 1.42, 0.55], [-0.05, 0.86, 0.0]), ([2.6, 1.36, 0.42], [-0.05, 0.88, 0.0])),
    ("close_up", "daughter"): (
        19.5,
        ([0.28, 1.22, -0.74], [0.01, 1.165, 0.55]),
        ([0.25, 1.22, -0.58], [0.01, 1.17, 0.55]),
    ),
    ("reaction", "father"): (
        19.5,
        ([0.30, 1.24, 0.76], [-0.01, 1.175, -0.5]),
        ([0.27, 1.24, 0.62], [-0.01, 1.18, -0.5]),
    ),
}


def read(file: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(file)) as sound:
        if (sound.getnchannels(), sound.getsampwidth()) != (1, 2):
            raise SystemExit(f"{file.name} is not 16-bit mono.")
        data = np.frombuffer(sound.readframes(sound.getnframes()), dtype="<i2")
        return data.astype(np.float32) / 32768, sound.getframerate()


def write(file: Path, wav: np.ndarray, rate: int) -> None:
    with wave.open(str(file), "wb") as sound:
        sound.setparams((1, 2, rate, 0, "NONE", ""))
        sound.writeframes((np.clip(wav, -1, 1) * 32767).astype("<i2").tobytes())


def clean(source: Path, target: Path) -> float:
    """Trim silence and set an even loudness. Returns the length in seconds."""
    wav, rate = read(source)
    step = rate // 100
    level = np.sqrt((wav[: len(wav) // step * step].reshape(-1, step) ** 2).mean(axis=1))
    loud = np.flatnonzero(level > level.max() * 0.03)
    first, last = max(0, (loud[0] - 5) * step), min(len(wav), (loud[-1] + 13) * step)
    wav = wav[first:last]
    speech = np.sqrt((level[level > level.max() * 0.1] ** 2).mean())
    wav = wav * min(0.1 / speech, 0.84 / np.abs(wav).max())
    fade = np.linspace(0, 1, rate // 100, dtype=np.float32)
    wav[: len(fade)] *= fade
    wav[-len(fade) :] *= fade[::-1]
    write(target, wav, rate)
    return len(wav) / rate


def mix(voices: dict[str, Path], beats: dict[str, ResolvedBeat], frames: int, target: Path) -> None:
    rate = read(next(iter(voices.values())))[1]
    track = np.zeros(round(frames / FPS * rate), dtype=np.float32)
    for beat, file in voices.items():
        wav, found = read(file)
        if found != rate:
            raise SystemExit("The voices have different sample rates.")
        at = round(beats[beat].start / FPS * rate)
        track[at : at + len(wav)] += wav[: len(track) - at]
    write(target, track, rate)


class Acting:
    def __init__(self, beats: dict[str, ResolvedBeat], mouths: dict[str, list], accents: dict[str, list]) -> None:
        self.b, self.mouths, self.accents = beats, mouths, accents

    def mouth(self, who: str, f: int) -> dict[str, float]:
        times = [t for t, _ in self.mouths[who]]
        shapes = [lips.SHAPES[s] for _, s in self.mouths[who]]
        names = {n for shape in lips.SHAPES.values() for n in shape}
        return {n: float(np.interp(f, times, [s.get(n, 0.0) for s in shapes])) for n in names}

    def accent(self, who: str, f: int) -> float:
        return float(sum(np.exp(-(((f - a) / 5) ** 2)) for a in self.accents[who]))

    def daughter(self, actor: grey.Actor, f: int) -> tuple[dict, dict]:
        """She looks at the table, finds the courage to look up, says it, then waits for his answer."""
        line, his, happy = self.b["b2"], self.b["b4"], self.b["b5"]
        up = grey.ease(f, line.start - 22, line.start - 2)
        away = grey.ease(f, his.end - 6, his.end + 8) * (1 - grey.ease(f, happy.start, happy.start + 14))
        up *= 1 - 0.7 * away
        breath = np.sin(f / FPS * 2 * np.pi * 0.27)
        nod = 20 - 17 * up + 0.5 * breath + 2.4 * self.accent("daughter", f)
        turn, tilt = 3.0 * np.sin(f / 61), 1.6 * np.sin(f / 83 + 1)
        gaze = (0.0, 15 * (1 - up) - 1.5 * up)
        lids = max(grey.blink(f, [34, line.start - 14, line.end + 9, line.end + 74]), 0.32 * (1 - up))
        worry = 0.3 + 0.45 * up
        face = self.mouth("daughter", f) | {
            "eye-left-closure": lids,
            "eye-right-closure": lids,
            "eyebrows-left-inner-up": worry,
            "eyebrows-right-inner-up": worry,
        }
        arms = {
            "upperL": [0.32, -1, 0.5],
            "lowerL": [-0.62, 0.02, 1],
            "upperR": [-0.32, -1, 0.5],
            "lowerR": [0.62, 0.02, 1],
        }
        return face, grey.seated(actor, 5 + 0.7 * breath, nod, turn, tilt, gaze, arms, -0.24)

    def father(self, actor: grey.Actor, f: int) -> tuple[dict, dict]:
        """He listens, looks down at his cup when he understands, then looks at her and gives his blessing."""
        hers, look, soon, happy = self.b["b2"], self.b["b3"], self.b["b4"], self.b["b5"]
        lean = 4 + 4 * grey.ease(f, hers.start, hers.start + 30)
        down = grey.ease(f, look.start, look.start + 16) * (1 - grey.ease(f, soon.start - 4, soon.start + 12))
        down += 0.75 * grey.ease(f, soon.end - 4, soon.end + 5) * (1 - grey.ease(f, happy.start - 5, happy.start + 7))
        breath = np.sin(f / FPS * 2 * np.pi * 0.22 + 1)
        nod = 5 + 15 * down + 0.5 * breath + 2.0 * self.accent("father", f)
        lids = max(grey.blink(f, [22, hers.start + 20, soon.start - 2, happy.start - 4]), 0.34 * down)
        sad = 0.2 + 0.55 * grey.ease(f, look.start, soon.start)
        face = self.mouth("father", f) | {
            "eye-left-closure": lids,
            "eye-right-closure": lids,
            "eyebrows-left-inner-up": sad,
            "eyebrows-right-inner-up": sad,
            "mouth-corner-puller": 0.4 * grey.ease(f, happy.start, happy.end),
        }
        arms = {
            "upperL": [0.35, -1, 0.45],
            "lowerL": [-0.5, 0.02, 1],
            "upperR": [-0.35, -1, 0.45],
            "lowerR": [0.5, 0.02, 1],
        }
        gaze = (0.0, 12 * down + 1.5 * (1 - down))
        turns = grey.seated(actor, lean + 0.6 * breath, nod, 2 * np.sin(f / 70), 1.0, gaze, arms, -0.05)
        return face, turns


def main() -> None:
    film = Film.model_validate_json((HERE / "the_visa.json").read_text())
    scene = film.scenes[0]
    (OUT / "voice").mkdir(parents=True, exist_ok=True)
    lines = [beat for beat in scene.beats if isinstance(beat, LineBeat)]
    voices = {b.id: OUT / f"voice/{b.id}.wav" for b in lines}
    seconds = {b.id: clean(DATA / f"lines/lines/{b.voice_artifact_id}.wav", voices[b.id]) for b in lines}

    result = resolve(film, seconds)
    problems = [m.message for m in result.messages if m.level == "error"]
    if problems:
        raise SystemExit("\n".join(problems))
    resolved = result.scenes[0]
    beats = {b.id: b for b in resolved.beats}
    mix(voices, beats, result.frames, OUT / "voice/film.wav")

    mouths, accents = ({who: [] for who in scene.start_state} for _ in range(2))
    for beat in lines:
        cues = lips.listen(voices[beat.id], beat.text, OUT / f"voice/{beat.id}.json")
        first = beats[beat.id].start
        mouths[beat.who] += [(first, "X"), *lips.keys(cues, first), (beats[beat.id].end, "X")]
        accents[beat.who] += [first + c["start"] * FPS for c in cues if c["value"] == "D"]

    shots = []
    for shot, timing in zip(scene.shots, resolved.shots, strict=True):
        fov, start, end = CAMERAS[shot.camera.preset, shot.camera.subject]
        shots.append(
            {
                "id": shot.id,
                "label": shot.camera.preset.replace("_", " "),
                "start": timing.start,
                "frames": timing.edit_frames,
                "renderFrames": timing.render_frames,
                "verticalFov": fov,
                "from": dict(zip(("position", "target"), start, strict=True)),
                "to": dict(zip(("position", "target"), end, strict=True)),
            }
        )
    script = [
        {"id": b.id, "who": b.who, "text": getattr(b, "text", None), "action": b.action}
        | {"start": beats[b.id].start, "end": beats[b.id].end}
        for b in scene.beats
    ]
    acting = Acting(beats, mouths, accents)
    cast = {
        name: (*looks[:-1], getattr(acting, name)) for name, looks in grey.CAST.items() if name in scene.start_state
    }
    baked = max([result.frames, *(s["start"] + s["renderFrames"] for s in shots)])
    grey.bake(
        OUT / "scene", cast, baked, {"title": film.title, "filmFrames": result.frames, "shots": shots, "script": script}
    )
    for item in script:
        print(f"{item['id']}  {item['start']:4d} to {item['end']:4d}  {item['who']}: {item['text'] or item['action']}")
    for s in shots:
        print(f"{s['id']}  from {s['start']}, {s['frames']} frames, {s['renderFrames']} to render")
    print(f"Film: {result.frames} frames, {result.frames / FPS:.1f} s")


main()
