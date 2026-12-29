"""Input hashes (BUILD_PLAN.md, section 9.1). Same inputs, same hash, so work is never repeated."""

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from app.schemas.film import LineBeat, Shot

PIPELINE_VERSION = 1


def canonical(value: Any) -> Any:
    """Floats are rounded to 4 decimals. 1.0, 1 and -0.0, 0 are the same number."""
    if isinstance(value, float):
        rounded = round(value, 4)
        return int(rounded) if rounded.is_integer() else rounded
    if isinstance(value, Mapping):
        return {str(k): canonical(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [canonical(v) for v in value]
    return value


def input_hash(kind: str, model_id: str, inputs: Mapping[str, Any]) -> str:
    body = {"kind": kind, "model": model_id, "pipeline": PIPELINE_VERSION, "inputs": inputs}
    text = json.dumps(
        canonical(body), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return hashlib.sha256(text.encode()).hexdigest()


def voice_hash(line: LineBeat, voice: Mapping[str, Any], model_id: str) -> str:
    """Volume belongs to the film mix, so it does not change the voice."""
    delivery = line.delivery.model_dump(exclude={"volume"})
    return input_hash("voice", model_id, {"text": line.text, "delivery": delivery, "voice": voice})


def video_hash(
    shot: Shot, grey_state_hash: str, approved_look_id: str, prompt: str, model_id: str
) -> str:
    inputs = {
        "grey_state": grey_state_hash,
        "look": approved_look_id,
        "prompt": prompt,
        "seed": shot.seed,
        "quality": shot.quality,
    }
    return input_hash("video", model_id, inputs)
