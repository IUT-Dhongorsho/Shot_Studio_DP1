import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.domain.hashing import input_hash, video_hash, voice_hash
from app.domain.resolver import render_length, resolve, seconds_to_frames
from app.schemas.film import Film, LineBeat

RAW = json.loads((Path(__file__).parent / "the_visa.json").read_text())
VOICES = {"b2": 3.4, "b4": 1.5}


def film(change: Callable[[Any], object] = lambda d: None) -> Film:
    data = json.loads(json.dumps(RAW))
    change(data)
    return Film.model_validate(data)


def scene(data: Any) -> Any:
    return data["scenes"][0]


def test_the_visa_has_fixed_timing() -> None:
    result = resolve(film(), VOICES)
    beats = [(b.id, b.start, b.end) for b in result.scenes[0].beats]
    assert beats == [("b1", 0, 72), ("b2", 84, 166), ("b3", 172, 220), ("b4", 232, 268)]
    shots = [(s.id, s.start, s.edit_frames, s.render_frames) for s in result.scenes[0].shots]
    assert shots == [("sh1", 0, 72, 73), ("sh2", 72, 100, 105), ("sh3", 172, 96, 97)]
    assert [(c.film_start, c.frames) for c in result.clips] == [(0, 72), (72, 100), (172, 96)]
    assert result.frames == 268  # the extra rendered frames never make the film longer
    assert result.messages == []


def test_a_document_survives_a_round_trip() -> None:
    one = film()
    assert Film.model_validate_json(one.model_dump_json(by_alias=True)) == one


@pytest.mark.parametrize(
    ("edit", "render"), [(1, 9), (9, 9), (10, 17), (17, 17), (120, 121), (121, 121), (122, 129)]
)
def test_render_length_is_8n_plus_1(edit: int, render: int) -> None:
    assert render_length(edit) == render


def test_float_noise_does_not_add_a_frame() -> None:
    assert seconds_to_frames(0.1 + 0.2) == 8
    assert seconds_to_frames(1.0000000001) == 24
    assert seconds_to_frames(1.01) == 25


def test_a_line_without_a_voice_is_estimated() -> None:
    beat = resolve(film(), {}).scenes[0].beats[1]
    assert beat.provisional
    assert beat.end - beat.start == 87  # 9 words at 2.5 words per second


def test_a_longer_line_moves_what_follows_but_not_what_came_before() -> None:
    before, after = resolve(film(), VOICES), resolve(film(), VOICES | {"b2": 3.9})
    assert after.scenes[0].shots[0] == before.scenes[0].shots[0]
    assert after.scenes[0].shots[2].start == before.scenes[0].shots[2].start + 12
    assert after.scenes[0].shots[2].edit_frames == before.scenes[0].shots[2].edit_frames


def test_a_long_shot_asks_for_a_split() -> None:
    result = resolve(film(), VOICES | {"b2": 6})
    assert [(m.code, m.ref) for m in result.messages] == [("shot_too_long", "sh2")]


def test_a_reaction_can_overlap_a_line() -> None:
    result = resolve(film(lambda d: scene(d)["beats"][2].update(overlap_with="b2")), VOICES)
    beats = {b.id: b for b in result.scenes[0].beats}
    assert (beats["b3"].start, beats["b3"].end) == (90, 138)
    assert beats["b4"].start == beats["b2"].end + 12  # the longer line still decides


def test_an_empty_shot_is_an_error_and_leaves_the_film() -> None:
    result = resolve(film(lambda d: scene(d)["shots"][0]["to"].update(edge="start")), VOICES)
    assert [m.code for m in result.messages] == ["shot_empty"]
    assert [c.id for c in result.clips] == ["c2", "c3"]


def test_trims_and_dissolves() -> None:
    def change(d: Any) -> None:
        d["timeline"]["clips"][1].update(
            trim_in=10, trim_out=5, transition_in={"type": "dissolve", "frames": 12}
        )

    result = resolve(film(change), VOICES)
    assert (result.clips[1].film_start, result.clips[1].frames) == (60, 85)
    assert result.clips[2].film_start == 145
    assert result.frames == 241


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda d: d.update(frame_size=[1280, 720]), "divisible by 64"),
        (lambda d: scene(d)["beats"][1].update(id="b1"), "beat id 'b1' is used twice"),
        (lambda d: scene(d).update(set="garden"), "unknown set"),
        (lambda d: scene(d)["beats"][0].update(who="uncle"), "not in the scene"),
        (lambda d: scene(d)["beats"][0].update(overlap_with="b4"), "earlier beat"),
        (lambda d: scene(d)["shots"][0]["from"].update(beat="b9"), "unknown beat"),
        (lambda d: scene(d)["start_state"]["father"].update(mark="door"), "unknown mark"),
        (lambda d: d["timeline"]["clips"][0].update(shot="sh9"), "unknown shot"),
        (lambda d: d.update(pins=["/scenes/0/shots/sh1"]), "points to nothing"),
        (lambda d: d.update(colour="red"), "Extra inputs"),
    ],
)
def test_bad_documents_are_refused(change: Callable[[Any], object], problem: str) -> None:
    with pytest.raises(ValidationError, match=problem):
        film(change)


def test_hashes_ignore_key_order_and_tiny_differences() -> None:
    one = input_hash("look", "m", {"a": 1.0, "b": [0.10001, -0.0]})
    assert one == input_hash("look", "m", {"b": [0.1, 0], "a": 1})
    assert one != input_hash("look", "m2", {"a": 1, "b": [0.1, 0]})


def test_volume_keeps_the_voice_but_words_and_pace_do_not() -> None:
    def key(**delivery: float) -> str:
        line = film(lambda d: scene(d)["beats"][1]["delivery"].update(delivery)).scenes[0].beats[1]
        assert isinstance(line, LineBeat)
        return voice_hash(line, {"voice_id": "v1"}, "tts")

    assert key(volume=0.5) == key()
    assert key(pace=1.1) != key()


def test_quality_and_still_change_the_video() -> None:
    def key(look: str = "look1", **shot: str) -> str:
        changed = film(lambda d: scene(d)["shots"][0].update(shot)).scenes[0].shots[0]
        return video_hash(changed, "state", look, "prompt", "ltx")

    assert len({key(), key(quality="standard"), key(look="look2")}) == 3
