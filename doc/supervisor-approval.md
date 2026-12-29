# Shot Studio: request to approve changes to the proposal

Team 13, SWE 4506. **Draft**, 29 December 2026. Proposal dated 20 November 2026.

**What stays:** a web app where a user describes a scene, directs 3D characters, cameras and light, and edits any shot later with prompts or by hand. The 3D scene stays the source of truth.

**What is new:** the 3D scene is no longer the final picture. It is a simple grey sketch that controls position, movement and camera. An open-weight AI video model then turns each approved shot into realistic video.

**Why:** realistic people are very hard to make with simple 3D rendering, and new open-weight video models can follow a 3D layout.

| Topic | Proposal | Now |
| --- | --- | --- |
| Final picture | Rendered 3D. "Does not compete with photorealistic video models" | Realistic AI video, controlled by the 3D scene |
| Characters | One per shot | Up to two per shot |
| Length | Shots up to 10 s | Shots up to 5 s, joined into a film of 1 to 2 minutes |
| Sound | Not mentioned | Spoken dialogue, which sets the timing. Lips follow the voice |
| Main users | Animation studios, advertising agencies and game developers | Independent filmmakers and film students |
| Character movement | Generated motion (HY-Motion), generated and auto-rigged meshes (TRELLIS.2, UniRig) | Ready-made bodies and movement clips |
| Web app | Next.js | React with Vite. FastAPI, PostgreSQL, Redis and Celery stay |
| Blender | Clean-up, rendering and export | Preparing assets only |
| GPU and hosting | Hosted APIs as a fallback, and a VPS | No paid services. Free Kaggle GPU sessions, in batches. App hosting not decided |
| Weeks 12 to 13 | Video decompiler and rigging research | Rendering in the app, film timeline and export |
| **Dropped** | Turning a video into an editable shot (UC6). Exporting the 3D scene (part of UC7) | Export is a finished MP4 |
| **Research** | Rigging benchmark and dataset for AI-made meshes, with a blind user study | How much work is saved by re-rendering only changed shots, how well the video follows the 3D scene, whether characters stay the same, and a user study |

**Licence of the video model.** LTX-2.5 uses the LTX-2.x Community License. The weights are open and free for us (under $10M yearly revenue), and it makes no claim on our videos. But it is **not** an OSI-approved open source licence. It limits some uses, requires that videos are labelled as machine generated, and does not allow products that directly compete with its owner, Lightricks, without a separate agreement. Lightricks sells an AI filmmaking app, LTX Studio, so this matters if Shot Studio ever becomes more than a course project. The other AI models planned for pictures are Apache 2.0. The backup video model, Wan 2.1 VACE 1.3B, is also Apache 2.0, but has a lower resolution.

**Main risk.** We have no GPU budget. We are testing now whether the model runs on a free GPU and whether the result looks real. If it fails, we test the backup model. If both fail, we will come back to you before building more.

**Please confirm:**

1. Is the new direction approved?
2. Is the LTX licence acceptable, or must every model have an OSI-approved licence?
3. Is the changed research question acceptable?
4. Can the department offer a GPU with 24 GB of memory or more?
