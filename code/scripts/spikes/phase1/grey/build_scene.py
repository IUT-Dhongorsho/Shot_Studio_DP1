"""Bake one continuous performance of two seated actors into vertex positions per frame.

Every shot films the same performance (BUILD_PLAN.md, section 1). Units are metres, Y is up
and actors face +Z before they are placed. The output is deterministic.
"""

import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[4] / "data/phase1"
SRC = DATA / "makehuman"
OUT = DATA / "scene"
FPS = 24
SHOT_FRAMES = 121
FRAMES = 3 * SHOT_FRAMES
Array = np.ndarray

# The daughter's line in shot 3: "I got the visa, Dad. I leave in March."
# (frame inside the shot, mouth shape). The timing is set by hand; there is no voice yet.
LINE = [
    (14, "rest"),
    (17, "ah"),
    (20, "ee"),
    (23, "k"),
    (26, "ah"),
    (29, "t"),
    (32, "th"),
    (35, "f"),
    (39, "ee"),
    (44, "s"),
    (48, "ah"),
    (53, "t"),
    (57, "ah"),
    (62, "t"),
    (67, "rest"),
    (76, "rest"),
    (79, "ah"),
    (82, "ee"),
    (85, "t"),
    (89, "ee"),
    (93, "f"),
    (96, "ee"),
    (98, "t"),
    (100, "m"),
    (104, "ah"),
    (108, "r"),
    (112, "sh"),
    (117, "rest"),
]
ACCENTS = [17, 44, 57, 89, 104]  # small nods on the stressed words
MOUTH = {
    "rest": {},
    "ah": {"mouth-open": 0.3, "mouth-part-later": 0.15},
    "ee": {"mouth-open": 0.12, "mouth-retraction": 0.7, "mouth-part-later": 0.45},
    "k": {"mouth-open": 0.16, "mouth-part-later": 0.3},
    "t": {"mouth-open": 0.13, "mouth-part-later": 0.4},
    "th": {"mouth-open": 0.13, "mouth-part-later": 0.35},
    "s": {"mouth-open": 0.08, "mouth-part-later": 0.55, "mouth-retraction": 0.35},
    "f": {"mouth-compression": 0.45, "mouth-open": 0.07},
    "m": {"mouth-compression": 0.8},
    "r": {"mouth-open": 0.14, "mouth-pursing": 0.45},
    "sh": {"mouth-open": 0.14, "mouth-pursing": 0.6, "mouth-protusion": 0.4},
}


def read_target(name: str) -> tuple[Array, Array]:
    rows = [r.split() for r in (SRC / f"{name}.target").read_text().splitlines()]
    data = np.array([r for r in rows if len(r) == 4], dtype=float)
    return data[:, 0].astype(int), data[:, 1:]


def read_obj() -> tuple[Array, dict[str, list[list[int]]]]:
    verts, faces, group = [], {}, ""
    for line in (SRC / "base.obj").read_text().splitlines():
        kind, _, rest = line.partition(" ")
        if kind == "v":
            verts.append([float(x) for x in rest.split()[:3]])
        elif kind == "g":
            group = rest.strip()
        elif kind == "f":
            faces.setdefault(group, []).append([int(t.split("/")[0]) - 1 for t in rest.split()])
    return np.array(verts), faces


def triangles(polygons: list[list[int]]) -> Array:
    return np.array([[p[0], p[i], p[i + 1]] for p in polygons for i in range(1, len(p) - 1)])


def rot(axis: str, degrees: float) -> Array:
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    return {
        "x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
        "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
        "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]),
    }[axis]


def align(a: Array, b: Array) -> Array:
    """The smallest rotation that turns direction a into direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v = np.cross(a, b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + a @ b)


def normals(v: Array, tris: Array) -> Array:
    face = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
    out = np.zeros_like(v)
    for corner in range(3):
        np.add.at(out, tris[:, corner], face)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def smooth(v: Array, tris: Array, rounds: int) -> Array:
    """Average each point with its neighbours. Open edges stay where they are."""
    edges = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    pairs, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    moving = np.ones(len(v), bool)
    moving[pairs[count == 1].ravel()] = False
    degree = np.zeros(len(v))
    np.add.at(degree, pairs.ravel(), 1)
    moving &= degree > 0
    for _ in range(rounds):
        total = np.zeros_like(v)
        np.add.at(total, pairs[:, 0], v[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], v[pairs[:, 0]])
        v = np.where(moving[:, None], total / np.maximum(degree, 1)[:, None], v)
    return v


def covered(points: Array, tris: Array) -> Array:
    """Is there a surface directly in front (+Z) of each point?"""
    a, b, c = (tris[:, i] for i in range(3))
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    tris_ok = np.abs(area) > 1e-12
    a, b, c, area = a[tris_ok], b[tris_ok], c[tris_ok], area[tris_ok]
    out = np.zeros(len(points), bool)
    for i, p in enumerate(points):
        u = ((b[:, 0] - p[0]) * (c[:, 1] - p[1]) - (b[:, 1] - p[1]) * (c[:, 0] - p[0])) / area
        v = ((c[:, 0] - p[0]) * (a[:, 1] - p[1]) - (c[:, 1] - p[1]) * (a[:, 0] - p[0])) / area
        w = 1 - u - v
        depth = u * a[:, 2] + v * b[:, 2] + w * c[:, 2]
        out[i] = ((u >= 0) & (v >= 0) & (w >= 0) & (depth > p[2] + 0.002)).any()
    return out


def sphere(centre: Array, radii: Array, rings: int = 14, sides: int = 24) -> tuple[Array, Array]:
    a = np.linspace(0, np.pi, rings)[:, None]
    b = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None]
    unit = np.stack([np.sin(a) * np.cos(b), np.repeat(np.cos(a), sides, 1), np.sin(a) * np.sin(b)], -1)
    quads = [
        [r * sides + i, r * sides + (i + 1) % sides, (r + 1) * sides + (i + 1) % sides, (r + 1) * sides + i]
        for r in range(rings - 1)
        for i in range(sides)
    ]
    return unit.reshape(-1, 3) * radii + centre, triangles(quads)


def loose_hair(eye: Array, back: float) -> tuple[Array, Array]:
    """Long hair falling behind the shoulders: stacked ovals, closed at the bottom."""
    drop = np.array([0.03, -0.02, -0.07, -0.12, -0.18, -0.24, -0.30, -0.35, -0.37])
    width = np.array([0.070, 0.077, 0.077, 0.074, 0.076, 0.078, 0.074, 0.058, 0.030])
    depth = np.array([0.045, 0.046, 0.042, 0.036, 0.032, 0.030, 0.028, 0.024, 0.012])
    behind = np.array([0.035, 0.032, 0.026, 0.020, 0.012, 0.006, 0.004, 0.004, 0.006])
    sides = 28
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None]
    points = np.stack(
        [
            width[:, None] * np.cos(turn),
            np.repeat((eye[1] + drop)[:, None], sides, 1),
            (back + behind)[:, None] + depth[:, None] * np.sin(turn),
        ],
        -1,
    )
    quads = [
        [r * sides + i, r * sides + (i + 1) % sides, (r + 1) * sides + (i + 1) % sides, (r + 1) * sides + i]
        for r in range(len(drop) - 1)
        for i in range(sides)
    ]
    last = (len(drop) - 1) * sides
    end = [[last, last + i, last + i + 1] for i in range(1, sides - 1)]
    return points.reshape(-1, 3), np.concatenate([triangles(quads), np.array(end)])


def ease(frame: float, start: float, end: float) -> float:
    t = float(np.clip((frame - start) / (end - start), 0, 1))
    return t * t * (3 - 2 * t)


VERTS, FACES = read_obj()
SKELETON = json.loads((SRC / "default.mhskel").read_text())
WEIGHTS = json.loads((SRC / "default_weights.mhw").read_text())["weights"]


class Actor:
    def __init__(self, body: str, height: float, hair: str) -> None:
        v = VERTS.copy()
        for group in ("african", "asian", "caucasian"):
            index, delta = read_target(f"{group}-{body}")
            v[index] += delta / 3
        skin = np.unique(np.concatenate([np.ravel(f) for f in FACES["body"]]))
        self.scale = height / np.ptp(v[skin, 1])
        self.rest = v * self.scale
        self.bones = SKELETON["bones"]
        joints = {k: self.rest[i].mean(axis=0) for k, i in SKELETON["joints"].items()}
        self.head = {b: joints[d["head"]] for b, d in self.bones.items()}
        self.tail = {b: joints[d["tail"]] for b, d in self.bones.items()}
        self.order: list[str] = []
        while len(self.order) < len(self.bones):
            self.order += [
                b
                for b, d in self.bones.items()
                if b not in self.order and (d["parent"] is None or d["parent"] in self.order)
            ]
        total = np.zeros(len(v))
        for pairs in WEIGHTS.values():
            for i, w in pairs:
                total[i] += w
        self.weights = {
            b: (np.array([i for i, _ in p]), np.array([w / total[i] for i, w in p])) for b, p in WEIGHTS.items() if p
        }
        self.parts = self._parts(hair)

    def _parts(self, hair: str) -> dict[str, Array]:
        body = triangles(FACES["body"])
        collar, wrist = self.head["neck01"][1] + 0.022, self.head["wrist.L"][0]
        y, x = self.rest[:, 1], np.abs(self.rest[:, 0])
        # Loose clothes: smooth the body-shaped helper surface, then push it outwards.
        cloth = triangles(FACES["helper-tights"])
        torso = (y > self.head["root"][1] - 0.02) & (x < self.head["upperarm01.L"][0])
        loose = np.where(torso[:, None], smooth(self.rest, cloth, 60), smooth(self.rest, cloth, 8))
        cloth_points = np.unique(cloth)
        push = np.where(torso, np.interp(y, [collar - 0.09, collar - 0.01], [0.026, 0.007]), 0.014)[:, None]
        self.rest[cloth_points] = smooth(loose + normals(loose, cloth) * push, cloth, 3)[cloth_points]
        self.rest[cloth_points, 1] = np.minimum(self.rest[cloth_points, 1], collar)  # an even collar
        # Skin shows only at the head, neck and hands.
        chin = self.tail["jaw"][1]
        below = np.where(self.rest[:, 2] < self.head["neck02"][2], 0.0, 0.02)
        shown = (y > chin) | ((y > collar - below) & (x < 0.06)) | (x > wrist - 0.02)
        scalp_tris, points = self._scalp(body, hair)
        first = self._add(points, np.unique(scalp_tris))
        lookup = np.zeros(len(self.rest), int)
        lookup[np.unique(scalp_tris)] = first + np.arange(len(points))
        hair_tris = lookup[scalp_tris]
        if hair == "bun":
            back = self.rest[np.unique(scalp_tris)]
            centre = np.array([0, self.eye[1] + 0.005, back[:, 2].min() - 0.022])
            ball, ball_tris = sphere(centre, np.array([0.046, 0.043, 0.038]))
            hair_tris = np.concatenate([hair_tris, ball_tris + self._add(ball)])
        # The inside of the mouth is its own part, so it can be dark.
        teeth = np.unique(np.concatenate([np.ravel(FACES[f"helper-{k}-teeth"]) for k in ("upper", "lower")]))
        low, high = self.rest[teeth].min(axis=0), self.rest[teeth].max(axis=0)
        skin = self.rest[: len(VERTS)]
        inside = (x < high[0] + 0.006) & (y > low[1] - 0.012) & (y < high[1] + 0.016)
        inside &= (skin[:, 2] < high[2] + 0.012) & (skin[:, 2] > low[2] - 0.04)
        inside[inside] = covered(skin[inside], skin[body])
        shown_body = body[shown[body].all(axis=1)]
        in_mouth = inside[shown_body].sum(axis=1) >= 2
        if hair == "long":
            back_z = self.rest[np.unique(scalp_tris), 2].min()
            fall, fall_tris = loose_hair(self.eye, back_z)
            hair_tris = np.concatenate([hair_tris, fall_tris + self._add(fall)])
        return {
            "skin": shown_body[~in_mouth],
            "mouth": shown_body[in_mouth],
            "clothes": cloth[(self.rest[cloth][:, :, 1] < collar).any(axis=1)],
            "eyes": triangles(FACES["helper-l-eye"] + FACES["helper-r-eye"]),
            "teeth": triangles(FACES["helper-upper-teeth"] + FACES["helper-lower-teeth"]),
            "hair": hair_tris,
        }

    def _scalp(self, body: Array, hair: str) -> tuple[Array, Array]:
        """The scalp, lifted a little. Its edge sinks into the skin, which gives a clean hairline."""
        self.eye = (self.head["eye.L"] + self.head["eye.R"]) / 2
        y, z = self.rest[:, 1] - self.eye[1], self.rest[:, 2] - self.eye[2]
        front = 0.085 if hair == "short" else 0.062
        nape = -0.03 if hair == "short" else -0.06
        line = np.interp(z, [-0.12, -0.085, -0.05, 0.0, 0.03], [nape, 0.012, 0.03, front, front])
        above = y - line
        tris = body[(above[body] > 0).any(axis=1)]
        used = np.unique(tris)
        depth = 0.007 if hair == "short" else 0.016
        lift = np.interp(above[used], [-0.02, 0, 0.03], [-0.006, 0.0005, depth])
        return tris, self.rest[used] + normals(self.rest, body)[used] * lift[:, None]

    def _add(self, points: Array, follow: Array | None = None) -> int:
        """Add points. Each follows one body point, or the head and back."""
        first = len(self.rest)
        self.rest = np.concatenate([self.rest, points])
        new = np.arange(first, first + len(points))
        for b, (index, weight) in self.weights.items():
            if follow is None:
                # Long hair follows the head at the top and lies on the back lower down.
                on_head = np.clip((points[:, 1] - self.head["neck01"][1]) / 0.10, 0, 1)
                part = {"head": on_head, "spine01": 1 - on_head}
                extra, w = (new, part[b]) if b in part else (new[:0], np.zeros(0))
            else:
                at = np.searchsorted(follow, index)
                at = np.minimum(at, len(follow) - 1)
                hit = follow[at] == index
                extra, w = new[at[hit]], weight[hit]
            self.weights[b] = (np.concatenate([index, extra]), np.concatenate([weight, w]))
        return first

    def pose(self, face: dict[str, float], turns: dict[str, Array], root: Array) -> Array:
        """turns holds world rotations. A bone without one follows its parent."""
        v = self.rest.copy()
        for name, amount in face.items():
            if amount:
                index, delta = TARGETS[name]
                v[index] += delta * amount * self.scale
        world: dict[str, tuple[Array, Array]] = {}
        out = np.zeros_like(v)
        for b in self.order:
            parent = self.bones[b]["parent"]
            if parent is None:
                turn, at = turns.get(b, np.eye(3)), root
            else:
                p_turn, p_at = world[parent]
                turn = turns.get(b, p_turn)
                at = p_at + p_turn @ (self.head[b] - self.head[parent])
            world[b] = (turn, at)
            if b in self.weights:
                i, w = self.weights[b]
                out[i] += w[:, None] * ((v[i] - self.head[b]) @ turn.T + at)
        self.world = world
        return out

    def limb(self, bones: list[str], direction: list[float]) -> dict[str, Array]:
        rest = self.tail[bones[-1]] - self.head[bones[0]]
        turn = align(rest, np.array(direction, dtype=float))
        return {b: turn for b in bones}


TARGETS = {
    p.stem: read_target(p.stem) for p in sorted(SRC.glob("[a-z]*.target")) if p.stem.startswith(("mouth", "eye"))
}


def mouth_at(frame: float) -> dict[str, float]:
    times = [t for t, _ in LINE]
    names = {n for shape in MOUTH.values() for n in shape}
    return {n: float(np.interp(frame, times, [MOUTH[s].get(n, 0.0) for _, s in LINE])) for n in names}


def blink(frame: int, at: list[int]) -> float:
    shape = {-2: 0.35, -1: 0.85, 0: 1.0, 1: 0.8, 2: 0.45, 3: 0.15}
    return max((shape.get(frame - a, 0.0) for a in at), default=0.0)


def seated(
    actor: Actor,
    lean: float,
    nod: float,
    turn: float,
    tilt: float,
    gaze: tuple[float, float],
    arms: dict[str, list[float]],
    thigh: float,
) -> dict[str, Array]:
    torso = rot("x", lean)
    head = rot("y", turn) @ rot("x", nod) @ rot("z", tilt)
    neck = rot("y", turn * 0.5) @ rot("x", (lean + nod) / 2) @ rot("z", tilt * 0.5)
    eyes = head @ rot("y", gaze[0]) @ rot("x", gaze[1])
    turns = {
        "root": rot("x", -6),
        "spine05": rot("x", lean * 0.3),
        "spine03": torso,
        "neck01": neck,
        "head": head,
        "eye.L": eyes,
        "eye.R": eyes,
    }
    for side, sign in (("L", 1), ("R", -1)):
        turns |= actor.limb([f"upperleg01.{side}", f"upperleg02.{side}"], [sign * 0.12, thigh, 1])
        turns |= actor.limb([f"lowerleg01.{side}", f"lowerleg02.{side}"], [0, -1, -0.08])
        turns[f"foot.{side}"] = np.eye(3)
        upper, lower = arms[f"upper{side}"], arms[f"lower{side}"]
        turns |= actor.limb([f"upperarm01.{side}", f"upperarm02.{side}"], upper)
        turns |= actor.limb([f"lowerarm01.{side}", f"lowerarm02.{side}"], lower)
    return turns


def daughter(actor: Actor, f: int) -> tuple[dict[str, float], dict[str, Array]]:
    """She looks at the table, finds the courage to look up, then speaks."""
    look_up = ease(f, 60, 92)
    down_again = ease(f, 141, 160) * (1 - ease(f, 186, 212))
    up = look_up * (1 - down_again)
    speak = f - 2 * SHOT_FRAMES
    talk = ease(speak, 8, 20) * (1 - ease(speak, 116, 120))
    breath = np.sin(f / FPS * 2 * np.pi * 0.27)
    accent = sum(np.exp(-(((speak - a) / 5) ** 2)) for a in ACCENTS) if speak > 0 else 0
    nod = 20 - 17 * up + 0.5 * breath + 2.6 * accent
    turn = 3.0 * np.sin(f / 61) + 2.5 * talk * np.sin(speak / 23)
    tilt = 1.6 * np.sin(f / 83 + 1)
    gaze = (0.0, 15 * (1 - up) - 1.5 * up)
    face = mouth_at(speak) if speak >= 0 else {}
    lids = max(blink(f, [58, 63, 142, 188, 226, 258, 311, 340]), 0.32 * (1 - up))
    face |= {"eye-left-closure": lids, "eye-right-closure": lids}
    worry = 0.25 + 0.45 * up
    face |= {"eyebrows-left-inner-up": worry, "eyebrows-right-inner-up": worry}
    smile = 0.35 * ease(speak, 100, 118)
    face["mouth-corner-puller"] = smile
    arms = {
        "upperL": [0.32, -1, 0.5],
        "lowerL": [-0.62, 0.02, 1],
        "upperR": [-0.32, -1, 0.5],
        "lowerR": [0.62, 0.02, 1],
    }
    return face, seated(actor, 5 + 0.7 * breath, nod, turn, tilt, gaze, arms, -0.24)


def father(actor: Actor, f: int) -> tuple[dict[str, float], dict[str, Array]]:
    """He watches her and leans in a little when she looks up."""
    lean = 4 + 5 * ease(f, 78, 118)
    breath = np.sin(f / FPS * 2 * np.pi * 0.22 + 1)
    lids = blink(f, [30, 88, 170, 250, 330])
    face = {"eye-left-closure": lids, "eye-right-closure": lids}
    arms = {
        "upperL": [0.35, -1, 0.45],
        "lowerL": [-0.5, 0.02, 1],
        "upperR": [-0.35, -1, 0.45],
        "lowerR": [0.5, 0.02, 1],
    }
    nod = 7 - 3 * ease(f, 78, 118)
    return face, seated(actor, lean + 0.6 * breath, nod, 2 * np.sin(f / 70), 1.0, (0, 4), arms, -0.05)


CAST = {
    # name: body target, height, hair, seat position, yaw, acting
    "daughter": ("female-young", 1.64, "long", [0.0, 0.0, 0.72], 180, daughter),
    "father": ("male-old", 1.74, "short", [0.0, 0.0, -0.72], 0, father),
}
SEAT_HEIGHT = 0.47


def bake(out: Path, cast: dict, frames: int, meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    meta = {**meta, "fps": FPS, "frames": frames, "actors": {}}
    for name, (body, height, hair, seat, yaw, act) in cast.items():
        actor = Actor(body, height, hair)
        place = rot("y", yaw)
        used = np.unique(np.concatenate([p.ravel() for p in actor.parts.values()]))
        lookup = np.full(len(actor.rest), -1)
        lookup[used] = np.arange(len(used))
        hip_drop = actor.head["root"][1] - actor.rest[used, 1].min()
        root = np.array([0, SEAT_HEIGHT + 0.10 * height / 1.7, 0.0])
        positions = np.zeros((frames, len(used), 3), dtype=np.float32)
        eyes = np.zeros((frames, 2, 12), dtype=np.float32)
        heads = []
        for f in range(frames):
            face, turns = act(actor, f)
            v = actor.pose(face, turns, root)
            positions[f] = v[used] @ place.T + seat
            for i, side in enumerate(("L", "R")):
                turn, _ = actor.world[f"eye.{side}"]
                ball = np.unique(np.ravel(FACES[f"helper-{side.lower()}-eye"]))
                centre = v[ball].mean(axis=0) @ place.T + seat
                eyes[f, i] = np.concatenate([centre, (place @ turn).ravel(order="F")])
            heads.append((v[ball].mean(axis=0) @ place.T + seat).tolist())
        positions.tofile(out / f"{name}.positions.f32")
        eyes.tofile(out / f"{name}.eyes.f32")
        ball = np.unique(np.ravel(FACES["helper-l-eye"]))
        meta["actors"][name] = {
            "vertices": len(used),
            "eyeFront": float(np.ptp(actor.rest[ball, 2]) - (actor.rest[ball].mean(0) - actor.rest[ball].min(0))[2]),
            "parts": {k: lookup[t].ravel().tolist() for k, t in actor.parts.items()},
            "eyeLevel": heads[0],
        }
        print(
            name,
            len(used),
            "vertices, eye",
            np.round(heads[90], 3),
            "hip",
            round(hip_drop, 3),
            "lowest",
            positions[0, :, 1].min().round(3),
        )
    (out / "scene.json").write_text(json.dumps(meta))


def main() -> None:
    bake(OUT, CAST, FRAMES, {"shotFrames": SHOT_FRAMES})


if __name__ == "__main__":
    main()
