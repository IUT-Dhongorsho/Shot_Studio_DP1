"""The film document (BUILD_PLAN.md, section 8.2). It holds creative choices only."""

from collections import Counter
from collections.abc import Iterable
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

FPS = 24

Id = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
Vec3 = tuple[float, float, float]
Frames = Annotated[int, Field(ge=0)]
Unit = Annotated[float, Field(ge=0, le=1)]
Volume = Annotated[float, Field(ge=0, le=2)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Style(Model):
    prompt: str = ""
    grade: str = "neutral"


class CastMember(Model):
    character_id: str
    character_version: Annotated[int, Field(ge=1)]


class Prop(Model):
    id: Id
    asset_id: str
    position: Vec3
    yaw_deg: float = 0


class Mark(Model):
    position: Vec3
    yaw_deg: float = 0
    posture: Literal["stand", "sit"] = "stand"


class Light(Model):
    id: Id
    type: Literal["area", "point", "directional"]
    position: Vec3
    intensity: Annotated[float, Field(ge=0)] = 1.0


class Set(Model):
    look_prompt: str = ""
    props: list[Prop] = []
    marks: dict[Id, Mark] = {}
    lights: list[Light] = []


class Lighting(Model):
    time: Literal["morning", "day", "evening", "night"] = "day"
    main_light: Literal["left", "right", "front", "back"] = "right"
    brightness: Volume = 1.0


class StartState(Model):
    mark: Id
    offset: Vec3 = (0, 0, 0)


class Delivery(Model):
    emotion: str = "neutral"
    intensity: Unit = 0.5
    pace: Annotated[float, Field(ge=0.5, le=2)] = 1.0
    volume: Volume = 1.0


class BeatBase(Model):
    id: Id
    who: Id
    gap_before: Frames = 0
    look_at: Id | None = None
    overlap_with: Id | None = None


class LineBeat(BeatBase):
    type: Literal["line"]
    text: Annotated[str, Field(min_length=1, pattern=r"\S")]
    delivery: Delivery = Delivery()
    voice_artifact_id: str | None = None
    action: Id | None = None


class ActionBeat(BeatBase):
    type: Literal["action"]
    action: Id
    duration: Annotated[int, Field(ge=1)]


Beat = Annotated[LineBeat | ActionBeat, Field(discriminator="type")]


class Anchor(Model):
    beat: Id
    edge: Literal["start", "end"]
    offset: int = 0


class CameraOverrides(Model):
    lens_mm: Annotated[float, Field(gt=0)] | None = None
    height_m: float | None = None
    side_m: float | None = None


class Camera(Model):
    preset: Literal[
        "wide", "two_shot", "medium", "close_up", "over_shoulder", "reaction", "insert", "free"
    ]
    subject: Id | None = None
    angle: Literal["low", "eye", "high"] = "eye"
    side: Literal["A", "B"] = "A"
    move: Literal["static", "push_in", "pull_out", "pan", "orbit", "track"] = "static"
    move_amount: Unit = 0
    overrides: CameraOverrides = CameraOverrides()


class Shot(Model):
    id: Id
    start: Annotated[Anchor, Field(alias="from")]
    end: Annotated[Anchor, Field(alias="to")]
    camera: Camera
    quality: Literal["draft", "standard", "full_hd"] = "draft"
    look_prompt: str = ""
    seed: Annotated[int, Field(ge=0)]


class Scene(Model):
    id: Id
    set: Id
    lighting: Lighting = Lighting()
    start_state: dict[Id, StartState]
    beats: Annotated[list[Beat], Field(min_length=1)]
    shots: list[Shot]


class Transition(Model):
    type: Literal["cut", "dissolve"] = "cut"
    frames: Frames = 0

    @model_validator(mode="after")
    def length_fits_type(self) -> Self:
        if (self.type == "cut") != (self.frames == 0):
            raise ValueError("a cut has 0 frames, and a dissolve has at least 1")
        return self


class Clip(Model):
    id: Id
    shot: Id
    trim_in: Frames = 0
    trim_out: Frames = 0
    transition_in: Transition = Transition()


class Music(Model):
    id: Id
    asset_id: str
    start: Frames = 0
    volume: Volume = 0.3
    duck: bool = True


class Timeline(Model):
    clips: list[Clip] = []
    music: list[Music] = []
    fade_in: Frames = 0
    fade_out: Frames = 0
    voice_volume: Volume = 1.0


class Film(Model):
    schema_version: Literal[1]
    title: str
    fps: Literal[24]
    frame_size: tuple[int, int]
    style: Style = Style()
    cast: dict[Id, CastMember]
    sets: dict[Id, Set]
    scenes: list[Scene]
    timeline: Timeline = Timeline()
    pins: list[str] = []

    @model_validator(mode="after")
    def references_exist(self) -> Self:
        problems = list(_problems(self))
        if problems:
            raise ValueError("; ".join(problems))
        return self


def _repeated(kind: str, ids: Iterable[str]) -> Iterable[str]:
    return (f"{kind} id '{i}' is used twice" for i, n in Counter(ids).items() if n > 1)


def _problems(film: Film) -> Iterable[str]:
    if any(side <= 0 or side % 64 for side in film.frame_size):
        yield "frame_size must be positive and divisible by 64"
    shots = [shot.id for scene in film.scenes for shot in scene.shots]
    yield from _repeated("scene", (s.id for s in film.scenes))
    yield from _repeated("beat", (b.id for s in film.scenes for b in s.beats))
    yield from _repeated("shot", shots)
    yield from _repeated("clip", (c.id for c in film.timeline.clips))
    yield from _repeated("music", (m.id for m in film.timeline.music))
    for name, place in film.sets.items():
        yield from _repeated(
            f"{name}: prop or light", [p.id for p in place.props] + [x.id for x in place.lights]
        )
    for scene in film.scenes:
        yield from _scene_problems(film, scene)
    for clip in film.timeline.clips:
        if clip.shot not in shots:
            yield f"clip '{clip.id}' uses unknown shot '{clip.shot}'"
    document = film.model_dump(by_alias=True)
    for pin in film.pins:
        if not _pin_exists(document, pin):
            yield f"pin '{pin}' points to nothing"


def _scene_problems(film: Film, scene: Scene) -> Iterable[str]:
    place = film.sets.get(scene.set)
    if place is None:
        yield f"scene '{scene.id}' uses unknown set '{scene.set}'"
        return
    actors = scene.start_state.keys()
    targets = actors | {prop.id for prop in place.props}
    for who, state in scene.start_state.items():
        if who not in film.cast:
            yield f"scene '{scene.id}' uses unknown cast member '{who}'"
        if state.mark not in place.marks:
            yield f"'{who}' starts at unknown mark '{state.mark}'"
    earlier: set[str] = set()
    for beat in scene.beats:
        if beat.who not in actors:
            yield f"beat '{beat.id}': '{beat.who}' is not in the scene"
        if beat.look_at is not None and beat.look_at not in targets:
            yield f"beat '{beat.id}' looks at unknown '{beat.look_at}'"
        if beat.overlap_with is not None and beat.overlap_with not in earlier:
            yield f"beat '{beat.id}' must overlap an earlier beat of its scene"
        earlier.add(beat.id)
    for shot in scene.shots:
        for anchor in (shot.start, shot.end):
            if anchor.beat not in earlier:
                yield f"shot '{shot.id}' uses unknown beat '{anchor.beat}'"
        if shot.camera.subject is not None and shot.camera.subject not in targets:
            yield f"shot '{shot.id}' films unknown '{shot.camera.subject}'"


def _pin_exists(document: Any, pin: str) -> bool:
    """Pins use ids, not list positions: /scenes/sc1/shots/sh1/camera/preset"""
    if not pin.startswith("/"):
        return False
    here = document
    for part in pin[1:].split("/"):
        if isinstance(here, dict) and part in here:
            here = here[part]
        elif isinstance(here, list):
            here = next((x for x in here if isinstance(x, dict) and x.get("id") == part), None)
            if here is None:
                return False
        else:
            return False
    return True
