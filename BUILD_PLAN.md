# Shot Studio: Build Plan

Status: active plan, version 2, 29 December 2026. Version 2 uses free GPUs only: rendering runs in a private Kaggle notebook. The reasons are in `doc/decisions.md`.
Audience: a coding agent and the four-person Team 13 (SWE 4506, Design Project I).
Companion file: **`DESIGN.md`** describes the interface: screens, wording, colours, sizes, button logic and error states. Read it before building anything the user sees.

---

## 0. Rules for the agent

1. Read this whole file and `DESIGN.md` before changing anything. This plan wins on data, models, cost and phases. `DESIGN.md` wins on the interface.
2. Work through the phases in section 17 in order. Do not start a phase until the previous phase meets its acceptance list. Phase 1 (render gate) and Phase 2 may run in parallel.
3. Items marked **VERIFY** are unconfirmed. Check them at the official source, record the result in `doc/decisions.md`, then continue.
4. Items marked **HUMAN** need a person. Stop and ask. These always include: creating accounts, accepting model licences, running anything on Kaggle or Colab, deleting files, and pushing to `main`.
5. Never use a paid service. Never use free GPU time from a test, a loop or a retry handler without going through the GPU-time guard (section 6.3).
6. **No mocks.** Never build fake models, placeholder outputs or simulated renders. Every model call runs a real model, and every clip shown in the app is a real grey clip or a real render. If a model is unavailable, show the real error. See section 6.4.
7. Do not add features outside section 2.2. Put ideas in `doc/later.md`.
8. Never put secrets in the repo. The GitHub repo is public.
9. Keep commits small. Use branches and pull requests into `development`.
10. If this plan conflicts with what you find in reality, explain the conflict and propose a fix before changing the architecture.

---

## 1. The product

**Shot Studio is a web app in which a user directs actors in a simple 3D scene, and open-weight AI models turn each approved shot into realistic video. The shots are then joined into a finished film.**

- **Primary user:** an independent filmmaker or film student with a story, but no actors, sets or 3D skills.
- **Focus:** short dialogue scenes. Language: English first.
- **Core idea:** 3D gives control. Diffusion gives realism. The grey 3D clip controls position, movement and camera. An approved still controls appearance.

What we claim is different (do not claim that nobody has done this; Intangible, Autodesk Flow Studio, Reallusion AI Studio and OpenField already combine 3D control and AI rendering):

1. **Voice-first dialogue scenes.** Speech sets the timing. Lips, acting, cameras and cuts follow it.
2. **One performance, many cameras.** Every shot films the same performance, so action matches across cuts.
3. **Honest edits.** After a change, the app shows exactly which shots are out of date and the estimated GPU minutes, and re-renders only those.
4. **Open and self-hostable.** Every required model has open weights.

---

## 2. Scope

### 2.1 Version 1 target

One film of 1 to 2 minutes, two or three scenes, up to two characters per shot, two locations, eight camera presets, shots of at most 121 rendered frames (5.04 s at 24 fps).

### 2.2 In scope

| Area | Version 1 |
|---|---|
| Script | Idea to script, pasted script, or scene-by-scene description |
| Characters | Human-shaped (people, robots, aliens, upright animals) and simple objects |
| Voices | One voice per character, delivery controls per line |
| 3D stage | Actors, props, marks, motion clips, lip movement, cameras, lights |
| Look test | One approved still per shot |
| Render | Grey clip and still to realistic video |
| Film timeline | Order, trim, music, volume, fades, one colour grade, MP4 export |
| Editing | Manual controls and a prompt box |
| History | Undo, versions, out-of-date tracking |

### 2.3 Out of scope for Version 1

Four-legged or custom skeletons, generated 3D worlds, crowds, fight choreography, live multi-user editing, phone layout (also not in `DESIGN.md` section 8 any more), free-form node canvas, training a video model from scratch, Unreal Engine, MetaHumans, Pixel Streaming.

Store `body_type` on every character from day one, so four-legged characters can be added later.

---

## 3. What already exists in the repo, and what to do with it

Checked on 29 December 2026: local folder and `origin/main` are the same (commit `da679f8`, three commits). **There is no application code yet.**

Done on 29 December 2026 on the branch `chore/reset-repo`, after approval:

| Item | What happened |
|---|---|
| `client/` | Moved to `code/client/`. The starter page, styles and demo images were replaced |
| React Compiler in `vite.config.ts` | Kept for now. Code using React Three Fiber mutates refs every frame. If the compiler causes stale or missing updates, exclude those files or remove the plugin |
| `server/`, `models/`, `storage/`, `scripts/` | Held only empty folders. Removed. The new folders are in section 7 |
| `docs/PROJECT.md`, `docs/Shot Studio design and build plan.pdf` | Out of date. Deleted by the owner, on purpose. Do not restore them |
| `docs/Team13_Proposal_DP-I.pdf` | Moved to `doc/proposal.pdf` |
| `docs/DP-I Course Plan.pdf` | Removed from the repo. It is still in the Git history, which is not rewritten |
| `docs/BUILD_PLAN.md`, `docs/DESIGN.md` | Moved to the root |
| `.gitignore` | `*._` corrected to `._*`. Runtime files are in `code/data/` |
| `origin/development`, `origin/integration` | Two commits behind `main`. **HUMAN:** fast-forward `development`. Leave `integration` unused |

The course asks for source in `/code` and documents in `/doc` (`proposal.pdf`, `progress-presentation.*`, `final-presentation.*`, `project-report.pdf`), and a link to an SRS in the final presentation.

**The direction has changed from the submitted proposal.** `doc/supervisor-approval.md` lists every change on one page. **HUMAN:** get approval from the supervisors, and record it in `doc/decisions.md`. Not approved yet on 29 December 2026.

---

## 4. User flow

Running example: *"A daughter tells her father she got a visa."*

| Step | The user | The system | Status after |
|---|---|---|---|
| **1. Plan** | Enters an idea, script or scene descriptions. Edits and approves the plan | Writes scenes, beats and a shot list as validated JSON | Plan approved |
| **2. Cast** | Picks or creates characters | Stores appearance, voice and body versions | Cast ready |
| **3. Voices** | Listens, edits delivery, re-records lines | Generates speech and word timings. Sets beat lengths | Timing locked |
| **4. Stage** | Moves actors and props, changes actions | Builds the grey set. Applies motion clips and lip movement | Grey |
| **5. Shoot** | Chooses presets or moves cameras. Plays the grey film | Suggests a wide shot, close-ups and reactions | Grey |
| **6. Look test** | Approves one still per shot | Turns the first grey frame into a realistic still | Look approved |
| **7. Render** | Sees the estimated minutes and clicks Render. The shot joins the next batch | A private Kaggle notebook renders the batch. The app imports it and runs automatic checks | Done |
| **8. Finish** | Trims, adds music, colour and fades. Exports | Joins video and the original voices into an MP4 | Exported |

Rules that hold everywhere:

- The film is always playable. A shot without a final video plays its grey clip.
- Nothing that uses GPU quota runs without a click that shows the estimate.
- Old results are never deleted automatically. The user can restore any version.
- A value set by hand is **pinned**. AI changes must not overwrite it unless the user unpins it.

### 4.1 Screens

| Screen | Purpose |
|---|---|
| **Start** | One box for an idea, script or scene descriptions, and recent films |
| **Story** | The script as editable text, with characters, delivery and play buttons |
| **Shots** | One picture with Sketch, Still and Final versions, the camera, the next step and its GPU minutes. Staging also happens here, directly in the sketch |
| **Film** | Playback, order, trim, music, volume, fades, colour and export |
| **Characters** | Library for the whole account: appearance, voice, versions and "used in" |

The prompt box is on Story, Shots and Characters. Each of Story, Shots, Film and Characters has one control panel on the right. There is no Board or node canvas in Version 1. **`DESIGN.md` has the full specification,** including the label and button for every status below.

Shot status values: `grey`, `look_ready`, `look_approved`, `queued`, `rendering`, `done`, `out_of_date`, `failed`. Show the last good clip together with `out_of_date` and `failed`. "Making a still" in `DESIGN.md` is not a status: the server derives it from the running still job, and sends that job with the shot. `queued` means "in a batch that has not started".

---

## 5. Architecture

```text
Browser (React, Three.js)
  | REST + Server-Sent Events
  v
FastAPI  --->  PostgreSQL   (documents, versions, jobs, GPU-time ledger)
  |      --->  File store   (local disk first, S3-compatible later)
  v
Redis + Celery
  |-- cpu queue        speech, alignment, lips, ffmpeg, checks, export
  `-- batch queue      packs approved work into one batch, imports the results
                         `-- RenderBackend
                               |-- notebook     private Kaggle notebook, started by hand (default)
                               `-- local_comfy  any machine with enough VRAM, if the team ever gets one
```

### 5.1 Locked decisions

| Topic | Decision | Reason |
|---|---|---|
| Frontend | React, Vite, TypeScript, Three.js with React Three Fiber, Zustand, TanStack Query, Tailwind | Vite is already set up. This is an editor behind a login, so Next.js adds little |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2, Alembic | Schema-first API and long-running jobs. The server folder is empty, so switching from Django is free |
| Jobs | Celery and Redis | Already agreed by the team |
| 3D | Three.js renders the grey clip in the browser | The user sees exactly what the AI receives. No GPU server is needed for editing |
| Blender | Offline only, for preparing rigs, clips and props | Keeps the server simple |
| Realistic video | LTX-2.5 22B with the official Layout-to-Render IC-LoRA, **if it passes Phase 1** | It is built for this exact task. Its official minimum is 32 GB of VRAM, so a compressed version on a T4 is unproven |
| GPU work | Stills and video run in one private Kaggle notebook, in batches. Colab free is the backup | The team has no GPU machine and no budget. The laptop is an M2 with 8 GB |
| Laptop work | Only small CPU models: Kokoro, Rhubarb, word timing. No image or video models | 8 GB of memory |
| Timing | Integer frames at 24 fps | Avoids rounding drift |
| Units | Metres, Y up, right-handed, characters face +Z | Matches Three.js and glTF |

### 5.2 Rules of responsibility

- **The language model writes intent, never coordinates.** It says `"father sits at table.seat_n"`. Code turns that into numbers.
- **The server owns timing.** Only the Python resolver calculates beat and shot start and end frames. The client displays the result.
- **The client owns posing.** `evaluateScene(resolvedScene, frame)` is a pure function that returns every transform, blendshape weight and camera value. Preview and export both use it.
- **Model code never imports app code.** Each model sits behind an interface (section 11.1).

---

## 6. Running it on free resources

**Budget: zero.** No Modal, and no service that can charge a card. Facts below were read on 29 December 2026. Sources are in `doc/decisions.md`.

### 6.1 What runs where

| Work | Where |
|---|---|
| Web app, API, database, queue, files | A team laptop |
| Speech, word timing, lips, export | The same laptop, on the CPU |
| Script planning | A small open model on the laptop, if one passes the test in section 11.3. If none does, ask the team before using a free hosted API |
| Grey 3D and clip export | The user's browser |
| **Character pictures, stills and realistic video** | **A private Kaggle notebook: T4 x2 (16 GB each), 29 GB of RAM, about 30 GPU hours a week, 12 hours per session** |
| The same, if Kaggle is unavailable | Colab free. Its limits change and are not promised |
| Public demo URL | Open. The course asks for a hosted app, and a local hosting server is allowed |

### 6.2 The notebook backend

`RENDER_BACKEND=notebook` is the default.

1. The user approves shots. The app puts them in one batch: `batch.json`, grey clips, stills and the input hash of every job.
2. A person uploads the batch as a **private** Kaggle dataset and runs the private notebook by hand.
3. The notebook skips jobs that are already done, renders the rest one at a time, and **saves after every shot**. A stopped session loses at most one shot.
4. The person downloads the results and imports them. The app accepts a file only if its input hash matches the job.

Stills and videos are separate steps with an approval between them, so a new scene needs **at least two notebook runs**. Batch as many shots as possible, because loading the models takes several minutes each time.

**Rules for Kaggle.**

- Use only the owner's own account. No second accounts, no public endpoint, no tunnel, no keep-alive tricks.
- `HF_TOKEN` is stored in Kaggle Secrets. It is never written in a file, a cell or a chat.
- **Known risk:** a Kaggle staff post reported as 9 December 2026 lists "image generation services" and "general service hosting" as unsuitable, and says such work can be stopped or lead to account action. Model evaluation is described as fine. Phase 1 is an evaluation. Using a notebook as the app's regular renderer is a **grey area**, even by hand. **HUMAN:** read the current rules, and ask Kaggle support before Phase 4.
- Later, the app may start the notebook through the official Kaggle API from the owner's machine. Do not build this before that question is answered.

**Frame sizes.** A film has one `frame_size`, 1280x704, which sets the framing. `shots[].quality` sets only the size of the video render:

| Quality | Size | Notes |
|---|---|---|
| Draft | 768x448 | Same height of view, slightly narrower. Export scales and crops it |
| Standard | 1280x704 | Offer it only if Phase 1 shows that it fits a T4 |
| Full HD | 1920x1088, cropped to 1920x1080 | Hidden until a real test passes. It is not expected to fit a T4 |

The still is always made at 1280x704, so changing only Quality keeps the still.

### 6.3 GPU-time guard (part of the first notebook)

- Values: `GPU_WEEKLY_HOURS=30`, `GPU_RESERVE_HOURS=5`, `SHOT_LIMIT_MINUTES=30`, `SESSION_LIMIT_MINUTES=300`.
- Before a batch: estimate its minutes from measured shots of the same size, compare them with the weekly hours left, and refuse if the reserve would be used. The hours left come from the Kaggle settings page or `kaggle quota`, never from a guess.
- In the notebook: do not start a shot that could pass the session limit. Stop a shot after 30 minutes.
- After a batch: store the real minutes in `gpu_time_ledger`. The whole session counts, including downloads, because Kaggle counts it too.
- Use the input hash as an idempotency key. Two clicks must never create two identical jobs.
- Never retry automatically because a picture looks bad.
- The interface shows minutes, never money.

### 6.4 Developing without mocks

Use real models from the first day, and avoid paying for the same work twice.

- **Reuse real results.** Every output is saved under its input hash (section 9). Asking for the same shot again returns the saved real render and uses no GPU time. This is the normal cache, not a fake.
- **Share real results.** Keep a small set of real voices, stills and videos from Phase 1 and 2 in shared storage, so all four members can work on the timeline, statuses and export without rendering again. Label them with their model, seed and settings.
- **Develop at draft size,** 768x448. A new shot costs real GPU minutes, so render it only when the change needs a new video.
- **Build in this order:** a model must pass Phase 1 before any render screen is built. The grey stage needs no AI model, so it can be built at the same time.
- **When Kaggle is unavailable or the weekly hours are used,** show the shot as `grey` or `failed`. Never show a stand-in video.

---

## 7. Repository layout

```text
/README.md                 setup and usage
/BUILD_PLAN.md             this file
/DESIGN.md                 interface specification
/docker-compose.yml        postgres, redis
/.env.example
/doc/
  proposal.pdf  supervisor-approval.md  srs.md  decisions.md  later.md  asset-licences.md
  progress-presentation.*  final-presentation.*  project-report.pdf
/code/
  client/src/
    app/                   routes, layout, providers
    features/start/  story/  shots/  film/  characters/  prompt/
    engine/                evaluateScene, camera solver, exporter (no React)
    api/                   generated types and client
  server/app/
    main.py  settings.py
    api/                   routers only
    schemas/               Pydantic: film document, operations, API
    db/                    models, session, migrations
    domain/                resolver, hashing, staleness, operations, estimator
    services/              planner, voice, lips, looks, render, export, gpu_time
    backends/              llm, tts, lips, image, video (one folder each, real models only)
    jobs/                  Celery app and tasks
  server/tests/
  kaggle/                  the render notebook and its Python files (after Phase 1)
  assets/                  small CC0 test assets and manifest.json
  scripts/                 blender/, spikes/, eval/
  data/                    git-ignored runtime files
```

Generate TypeScript types from the FastAPI OpenAPI schema with `bun run types`. Do not write the same type twice. The generator runs with its own TypeScript 5, because it does not support the client's TypeScript 7 yet.

---

## 8. Data model

### 8.1 Database tables

| Table | Main fields |
|---|---|
| `users` | id, email, password_hash, created_at |
| `projects` | id, owner_id, title, head_version_id, created_at |
| `project_versions` | id, project_id, parent_id, number, document (JSONB), schema_version, author (`user`, `ai`, `system`), summary, created_at |
| `operations` | id, version_id, type, payload, inverse, source_prompt |
| `characters` | id, owner_id, name, head_version_id, archived |
| `character_versions` | id, character_id, number, body_type, appearance (JSONB), voice (JSONB), body (JSONB), created_at |
| `assets` | id, kind, file_key, metadata (JSONB), licence, source_url |
| `artifacts` | id, project_id, kind, owner_ref, input_hash, state_hash, file_key, metadata (JSONB), model_id, seed, created_at |
| `approvals` | id, artifact_id, user_id, created_at |
| `jobs` | id, project_id, kind, status, input_hash (unique while active), batch_id, progress, attempt, backend, error_code, error_detail, timestamps |
| `batches` | id, project_id, status (`packed`, `running`, `imported`), estimated_minutes, session_minutes, file_key, created_at |
| `gpu_time_ledger` | id, batch_id, job_id, kind (`reserve`, `settle`, `release`), minutes, created_at |

`artifacts.kind`: `voice`, `alignment`, `lips`, `reference_sheet`, `body_mesh`, `grey_video`, `grey_first`, `depth_first`, `id_mask`, `look`, `video`, `lipfix_video`, `film`.

Files are written once under a content-based key and are never edited in place.

### 8.2 The film document

The project version stores one JSON document. It contains creative choices only. Generated files live in `artifacts`. Characters are referenced by id **and version**, so a library edit cannot silently change a finished film.

```json
{
  "schema_version": 1,
  "title": "The Visa",
  "fps": 24,
  "frame_size": [1280, 704],
  "style": { "prompt": "warm realistic drama, night, soft window light", "grade": "neutral" },
  "cast": {
    "daughter": { "character_id": "chr_01", "character_version": 3 },
    "father": { "character_id": "chr_02", "character_version": 1 }
  },
  "sets": {
    "kitchen": {
      "look_prompt": "small apartment kitchen, worn wood, evening",
      "props": [
        { "id": "table", "asset_id": "ast_table_01", "position": [0, 0, 0], "yaw_deg": 0 }
      ],
      "marks": {
        "seat_s": { "position": [0, 0, 0.8], "yaw_deg": 180, "posture": "sit" },
        "seat_n": { "position": [0, 0, -0.8], "yaw_deg": 0, "posture": "sit" }
      },
      "lights": [ { "id": "window", "type": "area", "position": [2, 2, 0], "intensity": 1.0 } ]
    }
  },
  "scenes": [
    {
      "id": "sc1",
      "set": "kitchen",
      "lighting": { "time": "evening", "main_light": "right", "brightness": 1.0 },
      "start_state": {
        "daughter": { "mark": "seat_s", "offset": [0, 0, 0] },
        "father": { "mark": "seat_n", "offset": [0, 0, 0] }
      },
      "beats": [
        { "id": "b1", "type": "line", "who": "daughter", "text": "I got the visa.",
          "delivery": { "emotion": "nervous", "intensity": 0.4, "pace": 0.9, "volume": 1.0 },
          "voice_artifact_id": null,
          "gap_before": 12, "look_at": "father", "action": "talk_small" },
        { "id": "b2", "type": "action", "who": "father", "action": "put_down_cup",
          "gap_before": 6, "duration": 48, "look_at": "daughter" }
      ],
      "shots": [
        { "id": "sh1", "from": { "beat": "b1", "edge": "start", "offset": -12 },
          "to": { "beat": "b1", "edge": "end", "offset": 6 },
          "camera": { "preset": "close_up", "subject": "daughter", "angle": "eye", "side": "A",
                      "move": "push_in", "move_amount": 0.15,
                      "overrides": { "lens_mm": null, "height_m": null, "side_m": null } },
          "quality": "draft", "look_prompt": "", "seed": 1001 }
      ]
    }
  ],
  "timeline": {
    "clips": [ { "id": "c1", "shot": "sh1", "trim_in": 0, "trim_out": 0, "transition_in": { "type": "cut", "frames": 0 } } ],
    "music": [ { "id": "m1", "asset_id": "ast_music_01", "start": 0, "volume": 0.3, "duck": true } ],
    "fade_in": 0, "fade_out": 12, "voice_volume": 1.0
  },
  "pins": [ "/scenes/sc1/shots/sh1/camera/preset" ]
}
```

These fields serve the controls in `DESIGN.md` section 9.1:

- `scenes[].lighting` belongs to the scene, so it affects every shot in it.
- `start_state.*.offset` is metres from the mark, for each actor in each scene.
- `camera.overrides` holds values set by hand. `null` means "use the preset".
- `delivery.volume` is used only in the film mix. It is **not** part of the voice hash.
- `voice_artifact_id` is the chosen take. `null` means the newest.
- `quality` is `draft`, `standard` or `full_hd` (section 6.2).
- `style.grade` is the colour look. Export choices are sent with the export request and are not stored.

Validation rules (Pydantic plus a semantic validator):

- Ids are unique. Every reference exists.
- `frame_size` values are divisible by 64.
- Each resolved shot has two lengths. `edit_frames` is what the film uses. `render_frames` is the next `8n + 1` at or above it, from 9 to 121. The extra frames are rendered at the end and **trimmed in the edit**, so the film never gets longer. If `render_frames` would pass 121, return an error that suggests a split.
- Shots may overlap in scene time. This is how two cameras film the same moment.
- An `action` must exist for the character's `body_type`.
- `pins` use stable ids, as in the example, not list positions.

### 8.3 Timing resolver

`resolve(document, artifacts) -> ResolvedFilm`

1. A line beat's length is its voice length in frames, rounded up. Without a voice, estimate 2.5 words per second and mark it `provisional`.
2. An action beat uses `duration`.
3. Beats run in order: `start = previous.end + gap_before`. An optional `overlap_with` lets a reaction run during a line.
4. Shot start and end come from their beat anchors, and are clamped to the scene. This gives `edit_frames`. Then `render_frames` is the next `8n + 1`.
5. Return absolute scene frames, film frames, and validation messages.

Because shots attach to beats, a longer line moves everything after it without breaking the cameras.

---

## 9. Out-of-date tracking

This is a core feature, not a detail. Treat the film like a software build.

### 9.1 Hashes

Each hash is SHA-256 over canonical JSON (sorted keys, floats rounded to 4 decimals) and always includes the model id and pipeline version.

| Artifact | Inputs |
|---|---|
| Voice | Line text, delivery without `volume`, voice settings |
| Lips | Voice artifact hash |
| Grey clip | Resolved scene over the shot's `render_frames`, camera, lighting, body versions, set, props |
| **Grey state hash** | Rounded output of `evaluateScene` for every frame, limited to entities visible in the id mask, plus camera, lighting and the film's `frame_size`. Not `quality` |
| Look | First-frame part of the grey state, appearance versions of **visible** characters, set look, style, shot look prompt, seed |
| Video | Grey state hash, **approved** look id, render prompt, seed, `quality` |
| Lip fix | Video hash, voice hash |
| Film | Timeline, chosen clip ids, voices, music, grade |

### 9.2 The important shortcut

Grey clips are free, so re-export them whenever anything in the scene changes. Then compare the new **grey state hash** with the old one. If it is the same, the look and video stay valid. This means moving a chair outside the frame does not mark a shot out of date.

### 9.3 Expected behaviour (write these as tests)

| Change | Must become out of date | Must stay valid |
|---|---|---|
| Music, fade, grade, line volume | Film export | All shots |
| Quality of one shot | That shot's video | Its grey and still |
| Scene lighting | Every shot in that scene | Other scenes |
| One camera | That shot's grey, look and video | Other shots |
| Line delivery, same length, speaker off screen | Voice and film mix | That shot's video |
| Line text, new length | Voice, lips, shots that show the speaker or use changed motion | Shots whose grey state is unchanged |
| Daughter's jacket | Looks and videos where she is visible | Shots without her |
| Library character edited | Nothing, until the user accepts the new version | Everything |

When a library character changes, ask: **"Keep the old version, update this scene, or update the whole film?"** and show the number of shots and the estimated minutes.

**"Update both" needs two steps** when the stills are out of date too: it makes the new stills first, waits for the user to approve them, and only then renders. It never renders from a still that nobody has seen.

---

## 10. API

All routes are under `/api/v1`, need a signed-in user, and check project ownership.

| Method and path | Purpose |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /me` | Accounts, using an HTTP-only session cookie |
| `GET/POST /projects`, `GET/DELETE /projects/{id}` | Projects |
| `GET /projects/{id}/state` | Document, resolved timing, artifact and shot status in one response |
| `POST /projects/{id}/operations` | Apply typed operations. Body includes `base_version` |
| `POST /projects/{id}/undo`, `/redo`, `GET /versions`, `POST /versions/{vid}/restore` | History |
| `POST /projects/{id}/plan` | Create a plan proposal from text |
| `POST /projects/{id}/prompt` | Convert a prompt and selection to proposed operations. **Does not apply them** |
| `GET/POST /characters`, `POST /characters/{id}/versions` | Library |
| `POST /projects/{id}/voices` | Generate missing or selected lines |
| `POST /projects/{id}/shots/{sid}/grey` | Upload the grey clip, first frame, depth, id mask and state hash |
| `POST /projects/{id}/shots/{sid}/looks` | Create a still |
| `POST /artifacts/{aid}/approve` | Approve a still or video version |
| `POST /projects/{id}/render/estimate` | Shots, minutes, and weekly hours left |
| `POST /projects/{id}/render` | Add shots to the next batch, with the estimate id |
| `GET /batches/{id}/file` | Download the packed batch |
| `POST /batches/{id}/results` | Import results. Refuses files whose input hash does not match |
| `POST /projects/{id}/export` | Export the film |
| `GET /jobs/{id}`, `POST /jobs/{id}/cancel` | Jobs |
| `GET /projects/{id}/events` | SSE: `job.progress`, `job.done`, `job.failed`, `artifact.created`, `project.version` |

- If `base_version` is not the current version, return `409` with the current version. The client reloads and reapplies.
- Error shape: `{ "code": "shot_too_long", "message": "...", "details": {} }`.
- After an SSE reconnect, the client calls `/state`. Never depend on receiving every event.

Job states: `queued -> running -> succeeded | failed | cancelled`. A periodic task checks for jobs that stopped reporting and asks the backend for their real status before marking them failed.

---

## 11. Pipeline stages

### 11.1 Interfaces

```python
class RenderBackend(Protocol):
    id: str
    def estimate(self, jobs: list[RenderJob]) -> TimeEstimate: ...   # minutes
    def submit(self, batch: Batch) -> Path | None: ...               # notebook: the zip to upload
    def status(self, batch_id: str) -> BatchStatus: ...
    def collect(self, batch_id: str, results: Path) -> list[RenderResult]: ...
    def cancel(self, batch_id: str) -> None: ...
```

A `RenderJob` is a still or a video, so both use the same batches.

Create the same kind of small interface for `LLMBackend`, `TTSBackend` and `LipsBackend`. Implement each one with a real model from section 11.2. Do not write fake implementations.

### 11.2 Models

| Job | First choice | Fallback | Licence notes |
|---|---|---|---|
| Planning, prompt edits | A small Qwen instruct model that runs on the 8 GB laptop, through Ollama. Choose by the schema test below | Another open model. A free hosted API only as an emergency | Prefer Apache 2.0 |
| Speech | Kokoro-82M (fixed voices, runs on a CPU) | Qwen3-TTS or Chatterbox in the Kaggle batch, if delivery is too flat | Qwen3-TTS and Kokoro: Apache 2.0. Chatterbox: MIT, adds a watermark |
| Word timing | faster-whisper with alignment | Even split by syllables | **VERIFY** |
| Lips, first version | Rhubarb Lip Sync (CPU, simple mouth shapes) | Loudness-driven jaw | **VERIFY** |
| Lips, better version | NVIDIA Audio2Face-3D v3.0 to ARKit blendshapes. Needs a GPU, so not planned | Keep Rhubarb | SDK: MIT. Weights: NVIDIA Open Model License |
| Character pictures and stills | Qwen-Image-Edit-2511, Q4 GGUF with the 4-step Lightning LoRA. First portrait of a character: Z-Image Turbo | Z-Image Turbo with a depth ControlNet, as in OpenField | All Apache 2.0 |
| Props | CC0 libraries first. TRELLIS.2 for special items | Simple shapes | **VERIFY** VRAM and licence |
| Rigging | Pre-rigged templates. UniRig for new meshes | Manual Blender rig | **VERIFY** |
| **Realistic video** | **LTX-2.5 22B distilled (Q4 GGUF) + Layout-to-Render IC-LoRA** | Wan 2.1 VACE 1.3B (Apache 2.0, 480p only) | LTX-2.x Community License: open weights, free under $10M yearly revenue, gated download. It is **not** strictly open source. Results must be labelled as machine generated |
| Lip repair | Only if the Phase 1 face test fails. Compare LatentSync and MuseTalk | Keep mouths small or off camera | **VERIFY** |

**HUMAN:** accept the LTX licence on Hugging Face and create a read-only token. If the supervisors require an OSI-approved licence for every model, use the Wan path and expect more work.

Pin the exact model revision and file hash next to the notebook code. For Phase 1 they are in `code/scripts/spikes/phase1/kaggle/phase1.py`.

### 11.3 Planning

- Three calls, not one: (a) script and beats, (b) cast and set needs, (c) shots.
- Force JSON output, validate with Pydantic, and send validation errors back for at most two repairs. Then show a clear error with the raw text saved.
- Give the model the allowed lists: actions, marks, presets, body types.
- Model test: 20 ideas. Pick the smallest model where at least 18 give a valid document within two repairs.
- Shot rules are code, not AI: the first shot of a scene is a wide or two-shot, the speaker is normally visible, and a shot lasts at least 1.5 s.

### 11.4 Characters

A character version has three independent parts, so changing one does not affect the others:

- `appearance`: description, front, side and three-quarter pictures, wardrobe notes
- `voice`: model, voice id or reference clip, default delivery
- `body`: `body_type`, mesh, skeleton map, face map (`arkit`, `simple_mouth`, `none`), height in metres

Creating a character:

1. Description to one front picture. The user approves it.
2. The approved picture to side and three-quarter views, on a plain background.
3. Choose a template body by type and build, and scale it to height. **A template is enough.** The grey body only needs the right size, silhouette and movement. Generate a custom mesh only for unusual shapes.
4. Choose or design a voice.

Body types for Version 1: `humanoid` and `object`. Objects use hop, tilt, squash and turn, with an optional simple mouth.

### 11.5 Voice

1. Generate each line at 24 kHz or higher. Trim silence and normalise loudness.
2. Align words. Store word start and end times.
3. Convert the length to frames. This updates the resolver.
4. Keep several takes. The user chooses one.

### 11.6 Stage, motion and lips

- Load glTF characters on one shared humanoid skeleton. Retarget all clips to it offline in Blender.
- First clip set: idle stand, idle sit, talk small, talk big, listen, nod, shake head, look away, sit down, stand up, walk, turn, pick up, put down, point, laugh, sigh.
- Layers, in order: base posture, action clip, additive talking gesture, look-at for head and eyes, lips, blink.
- Blend 6 to 10 frames between clips. Lock feet when standing or sitting. Use two-bone IK for hands that touch a prop.
- Walking uses a straight path between marks with simple obstacle avoidance.
- Lips come from the voice. Emotion adds brow, eyelid and mouth-corner weights.
- `evaluateScene` must be deterministic: no `Date.now()`, no unseeded random, no physics state.

**Asset licences:** the repo is public. Mixamo files may be used in a project but should not be redistributed as raw files, so do not commit them. Prefer CC0 sources, such as Quaternius animation packs. **VERIFY** and record every asset in `doc/asset-licences.md`.

### 11.7 Cameras

Presets: `wide`, `two_shot`, `medium`, `close_up`, `over_shoulder`, `reaction`, `insert`, `free`.
Modifiers: angle (`low`, `eye`, `high`), move (`static`, `push_in`, `pull_out`, `pan`, `orbit`, `track`), lens, side.

Solver:

- Distance for a subject: `d = (visible_height / 2) / tan(vertical_fov / 2)`. Start with visible heights of 0.45 m for a close-up, 0.9 m for a medium and 2.4 m for a wide, scaled by character height / 1.75.
- Put the eyes at about one third from the top. Leave space in the look direction.
- For two people, keep all cameras on side `A` of the line between them. Crossing needs an explicit user choice.
- Move the camera forward or change its side angle if a prop blocks the face. Test with rays to the head.
- Ease all moves. Limit speed, because fast motion gives poor AI results.

### 11.8 Grey clip export

For each shot, the browser produces:

| File | Details |
|---|---|
| `grey.mp4` | H.264, high bitrate, 24 fps, `render_frames` long (`8n + 1`), width and height divisible by 64 |
| `first.png` | First frame, without loss |
| `depth_first.png` | First-frame depth, near = white |
| `id_first.png` and `visible.json` | Which entities appear, and in which frames |
| `state_hash` | Section 9.1 |

- Step the clock frame by frame. Never record in real time.
- Clay material: matte neutral grey, soft light, no hard flashing shadows, no text, outlines, gizmos or grid.
- Fill the background to the edges with walls, floor or horizon. Empty backgrounds can cause bands and drift.
- Use WebCodecs. If it is unavailable, upload PNG frames and encode on the server.
- Sizes are in section 6.2. All sizes keep the same vertical field of view.

### 11.9 Look still

Quality depends on this step more than any other.

1. Inputs: `first.png`, plus one reference picture for each visible character (two at most, which suits a three-image edit model).
2. The instruction must say: keep the camera, framing, positions, poses and sizes exactly. Change only materials, people, light and atmosphere.
3. Run automatic checks before showing the still:
   - **Layout:** estimate depth from the still, align scale and shift, compare with the rendered depth, and compare character silhouettes with the id mask.
   - **Identity:** compare the face with the character's reference. Use an image-feature model for non-humans. **VERIFY** the licence of any face model.
   - **Leftover grey:** reject stills that still look like clay.
4. Warn, but let the user override. Tune thresholds on at least 20 hand-labelled stills. Do not invent them.
5. For later shots in a scene, also pass one approved still from the same scene as a style guide, so light and set stay consistent. If the model's image limit is reached, describe the style in text instead.

If the still and grey clip disagree, the video tends to follow the still. **A still with moved objects must not be rendered.**

### 11.10 Realistic render

- Model: LTX-2.5 distilled with `ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors` at strength 1.0.
- Required inputs: the grey clip, the approved still, and one or two sentences of prompt.
- The prompt describes the finished shot: who, where, light, action, camera. **Never use "clay", "3D", "render" or "Unreal".** End with a request for stable geometry and a steady camera, when that is true.
- Start from the public two-stage ComfyUI workflow: half size first, then a 2x latent upscale and refine. OpenField's `server/graphs/stage.ts` (MIT) is a working reference. Keep its licence notice if code is copied.
- Output is silent. The original voices are added at export.
- Save the seed, workflow hash, model revisions, GPU type, minutes and peak memory with each result.

How the notebook runs it:

- ComfyUI listens on the notebook machine only. Repositories and models are pinned to exact commits.
- Prompts are encoded in a separate process first, because the text encoder (15 GB) and the video model (14 GB) together need about all of the 29 GB of RAM.
- A T4 has no real bf16 support, so ComfyUI computes in float32. This is safe but slow.
- Each graph is checked against the installed nodes before any model is downloaded. This works without a GPU, so it uses no GPU hours.

### 11.11 Video checks

- Correct frame count and size. No black, frozen or corrupt frames.
- First frame is close to the approved still.
- Character identity and position are sampled at the start, middle and end.
- Large differences between grey motion and video motion raise a warning.
- Results are **warnings**, not automatic re-renders.

### 11.12 Export

FFmpeg steps: choose the best available clip for each shot, trim it to `edit_frames`, scale and crop, apply transitions, apply the colour LUT, mix voices at resolved times, add music with ducking, normalise loudness, and encode H.264 with AAC.

- Show the same grade in the browser with the same LUT.
- The export report lists any shot that still uses a grey clip.
- Add a short "Made with AI" note to the film's metadata and the export screen.

---

## 12. Prompt box

The model never edits the document directly. It selects from typed operations:

`set_line_text`, `set_delivery`, `add_beat`, `remove_beat`, `reorder_beats`, `set_action`, `set_look_at`, `move_to_mark`, `move_prop`, `set_set_look`, `set_style`, `swap_character_version`, `add_shot`, `remove_shot`, `split_shot`, `set_camera_preset`, `set_camera_move`, `set_camera_angle`, `set_shot_look`, `set_transition`, `set_grade`, `set_music_volume`.

Flow:

1. Send the prompt, the selected item, a short document summary, and the allowed operations.
2. Validate the returned operations. Drop those that touch pinned values, and tell the user.
3. Show a preview: "Changes the camera of shot 2. 1 shot will be out of date, about 12 minutes."
4. Apply only after confirmation. Free changes may apply at once, with Undo.
5. If the request is unclear, ask one short question instead of guessing.

Every operation has an inverse, so undo works the same for manual and AI edits.

---

## 13. When things fail

| Failure | Response |
|---|---|
| Plan JSON is invalid | Two repairs, then an editable error |
| Speech fails | Keep provisional timing. The scene still plays |
| Look moved an object | Show the warning. Try a new seed or a stronger layout instruction |
| Video drifts | Shorten the shot, slow the camera, or change the seed |
| Lips are weak | Use the lip repair step, a wider framing, or a reaction shot |
| GPU out of memory | Mark the shot `failed`, say why, and offer Draft. The notebook continues with the next shot |
| Weekly GPU hours used | Keep editing and grey export working. Say when the hours reset |
| Kaggle unavailable, or the session stopped | Finished shots can still be imported. The rest stay in the batch. The film plays with grey clips |
| Browser closes during export | Nothing is lost. The next visit offers to export again |
| Two tabs edit at once | `409`, reload, reapply |

---

## 14. Security, consent and licences

- Hash passwords with Argon2. Use HTTP-only, SameSite cookies and CSRF protection.
- Check file type by content. Limit size, duration and dimensions. Generate all file names.
- Run FFmpeg with argument lists, never shell strings.
- Treat scripts and prompts as untrusted text. The language model has no tools and no file access.
- Serve files through signed, short-lived URLs or an ownership check.
- **Real people:** do not create characters from photos or voice recordings of real people without their recorded consent. Version 1 should not offer upload of a real person's face or voice.
- Refuse sexual content, and any harmful content involving minors.
- Keep `doc/asset-licences.md` and a model licence table up to date. Both go into the final report.

---

## 15. Tests

| Level | Must cover |
|---|---|
| Unit | Resolver, `8n + 1` snapping, hashes, staleness table (section 9.3), operations and their inverses, pins, camera solver, GPU-time guard |
| Contract | Every backend passes the same test suite, run against the real model by a person, through the GPU-time guard. Never in CI |
| Golden | Fixed scene gives fixed resolved timing and state hash |
| Export | Grey clip has the right size, frame count and fps, checked with `ffprobe` |
| Integration | Idea to MP4 with real models, run by hand on a laptop and Kaggle before each release |
| End to end | Playwright: create, edit, approve, render one real draft shot, export. Run by hand, within the GPU-time guard |
| Manual GPU | A short checklist run by a person before each demo |

CI on every pull request: `oxlint`, `tsc`, client tests, `ruff`, type check, `pytest`. CI has no GPU, so it runs only tests that need no model: resolver, hashing, staleness, operations, camera solver, GPU-time guard, export with saved real clips. It never fakes a model.

---

## 16. Evaluation for the report

| Question | Measure | Compare with |
|---|---|---|
| Does partial re-rendering save work? | GPU minutes for 10 typical edits | Re-rendering the whole scene |
| Are the right shots marked? | Correct and missed out-of-date shots over 30 edits | Hand-labelled answers |
| Does the video follow the 3D scene? | Position and camera agreement with the grey clip | Text-to-video with the same description |
| Do characters stay the same? | Identity score across shots, plus human rating | The same model without reference pictures |
| Do lips match? | Human rating | With and without lip repair |
| Is it usable? | Task success, time, and SUS with 8 to 10 people | None |
| Is it realistic? | Blind preference | Grey clip, and one AI video tool |

Report failures as well as good examples. Keep every prompt, seed and version, so results can be repeated.

---

## 17. Build phases

### Phase 0: Reset the repo

- [x] Section 3 approved, folders restructured, `.gitignore` fixed
- [x] Root README, `.env.example`, Docker Compose for PostgreSQL and Redis
- [x] FastAPI health route. Client shows API status
- [x] CI, `doc/decisions.md`, `doc/srs.md` (headings)
- [ ] **HUMAN:** supervisors approve the new direction
- [ ] GitHub issues for Phases 1 to 4 (needs approval, because the repo is public)

**Accept when:** a new team member can run the client and server from the README in under 20 minutes.

### Phase 1: Render gate (most important)

No app code. Everything is in `code/scripts/spikes/phase1/`. Goal: find out if the central idea works on a free GPU.

Three shots of the same scene, 121 frames each, with one realistic reference picture of the daughter:

| Shot | Content | Question |
|---|---|---|
| `sh1_wide` | Both people at the kitchen table, slow push-in | Do layout and camera hold? |
| `sh2_close` | Close-up of the daughter, silent | Does she look real? Is she the same person? |
| `sh3_speaking` | Close-up of her saying "I got the visa, Dad. I leave in March." | Do the lips and the face survive? |

- [x] Grey clips at 768x448 and 1280x704, three notebooks, scoring sheet
- [ ] **HUMAN:** Hugging Face licence and token, Kaggle setup (`code/scripts/spikes/phase1/README.md`)
- [ ] **HUMAN:** run the notebooks: portrait, then stills, then video at 768x448, then 1280x704
- [ ] Record memory, minutes per shot and failures
- [ ] At least two people score the results without seeing the settings

**Pass:** she looks real, she is the same person in all three shots, and the camera matches the grey clip. The exact rule is in `SCORING.md`.

| Result | Action |
|---|---|
| Pass at one size or more | Continue with LTX. Use the measured minutes in the guard |
| Out of memory, or a shot takes over 30 minutes | Stop. Test Wan 2.1 VACE 1.3B with depth control and the same reference picture. Check its licence and memory first |
| It runs but looks poor | Record that low resolution or strong compression may be the cause. Try better stills and a slower camera once. Then test Wan VACE |
| Both models fail | Stop and ask the team. The product then needs another GPU or another idea |

**Do not build any rendering interface until one model passes.** A robot character is tested later, in Phase 7.

**Accept when:** results, clips, minutes and the decision are in `doc/decisions.md`.

### Phase 2: One scene, end to end, by script

Everything here is real: real speech, real stills and real renders.

- [ ] Film document schema, resolver and hashing, with tests
- [ ] One handwritten scene: two actors, three to five beats, three shots
- [ ] Speech, timing and simple lips
- [ ] Minimal Three.js page that plays the scene and exports grey clips
- [ ] Pack a batch, run it on Kaggle by hand, import the results, join with FFmpeg

**Accept when:** two commands, one before and one after the notebook, turn the JSON file into an MP4 of 12 seconds or more with voices. **This is the progress demo.**

### Phase 3: Stage

- [ ] Accounts, projects, versions, `/state`, operations, undo
- [ ] Shots screen in Sketch, following `DESIGN.md`: move actors and props directly, change actions
- [ ] Basic Story screen: editable lines and play buttons
- [ ] Camera presets, solver, side-of-line rule
- [ ] Scene timeline and full grey playback
- [ ] Reliable export of all shots

**Accept when:** a user can rebuild the Phase 2 scene without touching JSON.

### Phase 4: Looks and rendering in the app

- [ ] Jobs, SSE, cancel, recovery after a restart
- [ ] **HUMAN:** answer the Kaggle question in section 6.2 first
- [ ] GPU-time guard, estimate in minutes, batch export and import
- [ ] Look creation, checks and approval
- [ ] Still and Final views with versions, and the main button logic in `DESIGN.md` section 5.3
- [ ] One real draft shot through the whole path

**Accept when:** a full scene renders from the UI, a repeated click creates one job, and the guard blocks a job in a test.

### Phase 5: Film timeline and export

- [ ] Order, trim, music, volume, fades, grade
- [ ] Server export and download

**Accept when:** preview and export match within one frame.

### Phase 6: Out-of-date tracking

- [ ] All hashes, grey state shortcut, status on shots
- [ ] "Update N shots" with minutes
- [ ] Restore older versions

**Accept when:** every row in section 9.3 passes as an automated test.

### Phase 7: Character library

- [ ] Create, edit, version and reuse characters
- [ ] Human, robot and one object character
- [ ] Update choice: keep, scene or film

**Accept when:** one character appears in two projects, and editing it does not change either until accepted.

### Phase 8: AI planning and prompt box

- [ ] Idea to approved plan
- [ ] Prompt box with previewed operations
- [ ] Full Start and Story screens, as in `DESIGN.md`

**Accept when:** 18 of 20 test ideas give a playable grey film, and 25 of 30 test prompts give the right operation.

### Phase 9: Evaluate and finish

- [ ] Run section 16
- [ ] Security check, deployment, README, report, slides, backup demo video
- [ ] **Optional, only if Phase 1 showed a need:** fine-tune a LoRA for talking close-ups

About the optional LoRA: train on pairs of a real clip and a grey copy of its movement, using LTX's IC-LoRA trainer. A related paper, RealMaster, used 1,216 clips and reports a few hours on one GPU (one H200 in its settings). One LTX-2.5 control-LoRA trainer reports a 42 GB peak, so it needs a 48 GB card, which the team does not have. Treat this as future work unless a free one appears. Use only consenting people or properly licensed footage. Start with 50 to 100 pairs as a trial, and compare with the untouched model on held-out clips.

### If time runs out, cut in this order

1. Fine-tuning
2. Object characters
3. Prompt box on Story and Characters (keep it on Shots)
4. AI-created characters (ship six ready-made ones)
5. Music and grading

**Never cut:** Phases 1 to 4, export, and basic out-of-date tracking.

---

## 18. Course deadlines

The course plan puts the **progress presentation in week 11**, the first week after midterms, and the **final presentation in week 16**.

If the proposal date (20 November 2026) was the end of week 4, week 11 starts around **4 January 2027** and week 16 around **8 February 2027**. This is an estimate. The team works with the week of 4 January until it is confirmed. **HUMAN: confirm both dates.**

If the progress presentation really is about a week away, do only this:

| Priority | Item |
|---|---|
| 1 | Supervisor approval for the new direction |
| 2 | Phase 1 at 768x448 |
| 3 | Handwritten scene playing in the browser as a grey film |
| 4 | The three Phase 1 renders, if they pass. If they fail, show that result honestly |
| 5 | Slides: use cases, features, tools, timeline, **database design** (section 8.1), current status compared with the proposal |
| 6 | A recorded backup of the demo |

The talk is 7 minutes. Show the grey shot, the approved still and the final video side by side.

---

## 19. Team split

Names are not decided yet. Write them in `doc/decisions.md`.

| Role | Owns | First task |
|---|---|---|
| **A. Render** | Notebook, looks, video, checks, GPU time | Phase 1 |
| **B. Stage** | Three.js engine, cameras, motion, grey export | Grey clips for Phase 1 |
| **C. Backend** | Schema, API, jobs, hashing, batches, GPU-time guard, export | Phase 0, then resolver |
| **D. Product and AI** | UI, script, voices, library, prompt box, user tests | Voices and lips for the first scene |

B and C agree on the film document and `ResolvedFilm` before writing features. Only C changes the schema after Phase 2, by pull request.

---

## 20. Main risks

| Risk | Early sign | Plan |
|---|---|---|
| LTX does not fit a T4, or is too slow | Phase 1 | Wan VACE 1.3B, at lower quality |
| Faces fail in close-ups | `sh2_close` or `sh3_speaking` fails | Wider shots and more reactions |
| Kaggle stops the notebook or the account | A warning or a blocked session | Read the rules, ask support, use Colab as backup. Keep every finished render on the laptop |
| Weekly GPU hours run out before a demo | Less than 10 hours left | Drafts, caching, the guard. Finish demo renders a week early |
| Two notebook runs per scene feel slow to users | User tests | Large batches, clear waiting text, playable sketch film |
| Scope is too large | Phase 3 is late | Use the cut list |
| Supervisor rejects the change | No reply this week | Present it as an extension of the proposal's editable shot, with Blender kept for assets |
| A model or free plan changes | Failed download, changed page | Pinned versions, file hashes, backend interfaces |
| Similar products exist | Judges mention Intangible or OpenField | Show dialogue timing, shared performance and measured partial edits |

OpenField (MIT) already has a browser 3D stage connected to the same LTX model. Study it in Phase 0. Reusing parts is allowed with its licence notice and clear credit in the report. Do not present its work as ours.

---

## 21. Open questions for the team

- [ ] Exact progress and final presentation dates
- [ ] Supervisor approval of the new direction
- [ ] Is the "open weights" LTX licence acceptable, or must every model be OSI open source?
- [ ] Does Kaggle allow this use as the app's regular renderer? Ask support before Phase 4
- [ ] Where is the app hosted for the course? A local hosting server is allowed
- [ ] Which planning model runs on an 8 GB laptop and passes the test in section 11.3?
- [ ] Can the department provide a GPU of 24 GB or more, or other free access?
- [ ] Names for roles A to D

---

## 22. References

| Topic | Link |
|---|---|
| LTX Layout to Render guide | https://docs.ltx.io/open-source-model/vfx-post-production/layout-to-render |
| Layout-to-Render model card | https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render |
| LTX-2 code and trainer | https://github.com/Lightricks/LTX-2 |
| OpenField (MIT) | https://github.com/wexloops/openfield |
| Blender to LTX example (MIT) | https://github.com/amirmushichge/blender-ltx-layout-to-render |
| Wan 2.2 | https://github.com/Wan-Video/Wan2.2 |
| Qwen-Image-Edit-2511, quantised | https://huggingface.co/unsloth/Qwen-Image-Edit-2511-GGUF |
| Audio2Face-3D | https://github.com/NVIDIA/Audio2Face-3D |
| RealMaster paper | https://arxiv.org/pdf/2603.23462 |
| Kaggle notebook limits | https://www.kaggle.com/docs/notebooks |
| Kaggle staff post on unsuitable work | https://www.kaggle.com/discussions/product-feedback/766456 |
| LTX-2.5 GGUF files | https://huggingface.co/unsloth/LTX-2.5-GGUF |
| Kaggle rules summary | https://dev.to/furkangozukara/free-gpu-for-comfyui-on-kaggle-2026-rules-setup-speeds-3jk4 |
| LTX-2.5 speed test | https://inferencekey.com/research/ltx-2-5-video-own-lora |
| Hugging Face Spaces and ZeroGPU quota | https://huggingface.co/docs/hub/spaces-api-endpoints |
| Intangible help docs, for workflow study | https://help.intangible.ai/ |
