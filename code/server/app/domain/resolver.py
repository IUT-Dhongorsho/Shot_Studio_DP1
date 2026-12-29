"""Turns beats into exact frames (BUILD_PLAN.md, section 8.3). Only this module decides timing."""

import math
from collections.abc import Mapping
from typing import Literal

from app.schemas.film import FPS, Beat, Film, LineBeat, Model, Scene, Shot

WORDS_PER_SECOND = 2.5
MIN_RENDER_FRAMES, MAX_RENDER_FRAMES = 9, 121


class Message(Model):
    level: Literal["error", "warning"]
    code: str
    ref: str
    message: str


class ResolvedBeat(Model):
    id: str
    start: int
    end: int  # the first frame after the beat
    provisional: bool = False


class ResolvedShot(Model):
    id: str
    scene_id: str
    start: int
    edit_frames: int  # what the film uses
    render_frames: int  # what the model makes: 8n + 1, trimmed at the end


class ResolvedClip(Model):
    id: str
    shot_id: str
    film_start: int
    shot_in: int
    frames: int


class ResolvedScene(Model):
    id: str
    frames: int
    beats: list[ResolvedBeat]
    shots: list[ResolvedShot]


class ResolvedFilm(Model):
    scenes: list[ResolvedScene]
    clips: list[ResolvedClip]
    frames: int
    messages: list[Message]


def seconds_to_frames(seconds: float) -> int:
    """Round up, but do not let float noise add a frame (1.1 s * 24 is 26.400000000000002)."""
    return max(1, math.ceil(round(seconds * FPS, 6)))


def render_length(edit_frames: int) -> int:
    """The next 8n + 1 at or above the edit length."""
    return max(MIN_RENDER_FRAMES, math.ceil((edit_frames - 1) / 8) * 8 + 1)


def resolve(film: Film, voice_seconds: Mapping[str, float]) -> ResolvedFilm:
    """`voice_seconds` holds the length of the chosen voice of each line, by beat id."""
    messages: list[Message] = []
    scenes = [_scene(scene, voice_seconds, messages) for scene in film.scenes]
    shots = {shot.id: shot for scene in scenes for shot in scene.shots}
    clips, end = _clips(film, shots, messages)
    return ResolvedFilm(scenes=scenes, clips=clips, frames=end, messages=messages)


def _scene(scene: Scene, voices: Mapping[str, float], messages: list[Message]) -> ResolvedScene:
    beats: dict[str, ResolvedBeat] = {}
    end = 0
    for beat in scene.beats:
        after = end if beat.overlap_with is None else beats[beat.overlap_with].start
        start = after + beat.gap_before
        frames, provisional = _beat_length(beat, voices)
        beats[beat.id] = ResolvedBeat(
            id=beat.id, start=start, end=start + frames, provisional=provisional
        )
        end = max(end, start + frames)
    shots = [
        resolved
        for shot in scene.shots
        if (resolved := _shot(scene.id, shot, beats, end, messages)) is not None
    ]
    return ResolvedScene(id=scene.id, frames=end, beats=list(beats.values()), shots=shots)


def _beat_length(beat: Beat, voices: Mapping[str, float]) -> tuple[int, bool]:
    if not isinstance(beat, LineBeat):
        return beat.duration, False
    if beat.id in voices:
        return seconds_to_frames(voices[beat.id]), False
    return seconds_to_frames(len(beat.text.split()) / WORDS_PER_SECOND), True


def _shot(
    scene_id: str,
    shot: Shot,
    beats: Mapping[str, ResolvedBeat],
    scene_end: int,
    messages: list[Message],
) -> ResolvedShot | None:
    start, end = (
        min(max(getattr(beats[a.beat], a.edge) + a.offset, 0), scene_end)
        for a in (shot.start, shot.end)
    )
    if end <= start:
        messages.append(
            Message(level="error", code="shot_empty", ref=shot.id, message="The shot has no length")
        )
        return None
    edit = end - start
    render = render_length(edit)
    if render > MAX_RENDER_FRAMES:
        limit = MAX_RENDER_FRAMES / FPS
        text = f"The shot is {edit / FPS:.1f} s. The longest is {limit:.1f} s. Split it"
        messages.append(Message(level="error", code="shot_too_long", ref=shot.id, message=text))
    return ResolvedShot(
        id=shot.id, scene_id=scene_id, start=start, edit_frames=edit, render_frames=render
    )


def _clips(
    film: Film, shots: Mapping[str, ResolvedShot], messages: list[Message]
) -> tuple[list[ResolvedClip], int]:
    clips: list[ResolvedClip] = []
    end = 0
    for clip in film.timeline.clips:
        shot = shots.get(clip.shot)
        if shot is None:
            continue  # the shot already has an error
        frames = shot.edit_frames - clip.trim_in - clip.trim_out
        if frames < 1:
            text = "The trim removes the whole shot"
            messages.append(Message(level="error", code="clip_empty", ref=clip.id, message=text))
            continue
        overlap = clip.transition_in.frames
        if overlap and overlap >= min(frames, clips[-1].frames if clips else 0):
            text = "The dissolve is longer than the clips it joins, so it is a cut"
            messages.append(
                Message(level="warning", code="dissolve_too_long", ref=clip.id, message=text)
            )
            overlap = 0
        clips.append(
            ResolvedClip(
                id=clip.id,
                shot_id=shot.id,
                film_start=end - overlap,
                shot_in=clip.trim_in,
                frames=frames,
            )
        )
        end += frames - overlap
    return clips, end
