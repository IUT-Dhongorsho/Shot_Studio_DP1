# Decisions and checked facts

## Decisions, 29 December 2026

| Topic | Decision |
| --- | --- |
| Budget | Zero. No Modal, and no service that can charge a card |
| Rendering | `notebook` is the default backend: a private Kaggle notebook, batches, run by hand. Colab free is the backup |
| Kaggle account | The owner's account only. No public endpoint, tunnel or keep-alive tricks |
| Guard | GPU minutes instead of money: estimate, weekly hours left, no duplicate jobs |
| Local GPU | Assume there is none. The laptop is an M2 with 8 GB and runs no image or video models |
| Rendering interface | Not built until one model passes Phase 1 |
| Backup model | Wan 2.1 VACE 1.3B, only if LTX does not fit, takes over 30 minutes a shot, or looks poor |
| Reference picture | The owner's AI-made picture of the daughter, front close-up only. The grey hair and prompts were changed to match |
| Kaggle runs | Portrait and stills start from the official CLI. The render notebook starts from the Kaggle page, because CLI versions could not read `HF_TOKEN` |
| LTX-2.5 run 1, 30 December | Failed. Out of GPU memory at step 1 of the wide shot, 768x448, T4. ComfyUI kept 13.5 GB of the model on the GPU and left no room for the work. RAM peaked at 7.9 of 30 GB. About 25 GPU minutes used |
| LTX-2.5 run 2 | The owner chose to stay with LTX. One change: 6 GB of GPU memory is kept free, so more of the model waits in RAM |
| LTX-2.5 run 2, 30 December | The wide shot at 768x448 finished both video stages (3.7 and 6.3 minutes), then ran out of GPU memory while decoding the frames. 12.8 minutes, RAM peak 22.3 GB, 20 GPU minutes in all. No video saved |
| LTX-2.5 run 3 | One change: frames are decoded in 256-pixel tiles instead of 512 |
| LTX-2.5 run 3, 30 December | All three shots finished at 768x448, 121 frames: wide 14.9, close 13.8, speaking 13.7 minutes. GPU peak 11.5 GB, RAM peak 25.0 GB. The wide shot at 1280x704 ran out of GPU memory in video stage 2 after 20.2 minutes, so the run stopped. 1.16 GPU hours in all |
| Phase 1 gate | Open. Waiting for blind scores from at least two people |
| Course plan PDF | Removed from the repo. Git history is not rewritten |
| Shot length | `edit_frames` and `render_frames` are stored separately. Extra frames are trimmed |
| Python environment | On the internal disk. The exFAT SSD breaks Python packages |

## Open

| Topic | State |
| --- | --- |
| Supervisor approval of the new direction and the LTX licence | Not approved yet. Page: `supervisor-approval.md` |
| Progress presentation date | Not confirmed. Working date: week of 4 January 2027 |
| Roles A to D | Not decided |
| Kaggle as the app's regular renderer | Not cleared. See below |

## Checked facts, 29 December 2026

**Kaggle**

- Notebook limits: 12 hours per session, 20 GB saved in `/kaggle/working`. Source: https://www.kaggle.com/docs/notebooks
- The account's own quota page shows 30 GPU hours a week.
- T4 x2 is two separate 16 GB cards, not one of 32 GB.
- A staff post, reported as 9 December 2026, lists "general service hosting, LLM endpoints, compute farming, image generation services" as unsuitable: https://www.kaggle.com/discussions/product-feedback/766456. **Read only through search results and a [third-party guide](https://dev.to/furkangozukara/free-gpu-for-comfyui-on-kaggle-2026-rules-setup-speeds-3jk4).** The terms and acceptable use pages could not be read by a script. A person must read them.

**LTX-2.5**

- Official minimum is 32 GB of VRAM and 32 GB of RAM. A Kaggle T4 has 16 GB and 29 GB. No source was found that tests the Layout to Render LoRA on 16 GB.
- `Lightricks/LTX-2.5` and the LoRA are gated: each needs its terms accepted.
- Licence: LTX-2.x Community License. Free under $10M yearly revenue. No claim on results. Results must be labelled as machine generated. Watermarks and safety features must not be removed. No product that directly competes with Lightricks without a separate licence.

**Software**

- LTXVideo's "Load Conditioning" node drops the `unprocessed_ltxav_embeds` flag, which the LTX text encoder sets. We use our own small save and load nodes.
- ComfyUI-GGUF does not list the Gemma 4 text encoder, so the official int8 encoder is used with it.
- ComfyUI v0.50.0 uses float32 for LTX and Qwen on a T4, because the T4 has no real bf16 support.

Exact model and code versions are in `code/scripts/spikes/phase1/kaggle/phase1.py`.

## Phase 1 result

Three LTX-2.5 shots finished at 768x448 on 30 December 2026. The details are in the decisions table. The user chose to continue to Phase 2 on the assumption that they look good. This is not a scored pass: blind scores from at least two people are still missing.

## Phase 2 checks, 31 December 2026

- **Voice model:** Qwen3-TTS 1.7B (VoiceDesign and Base, Apache 2.0) is preferred over Kokoro, because the user wants unique voices that show emotion. It runs on Kaggle without a GPU, at about 40 seconds for a short line. Not final until the full voice test is heard.
- **One voice, many emotions:** Base has no emotion setting. We take the speaker identity from the calm main clip and the delivery from an emotion clip. First line tested, similarity to the main clip: 0.65, against 0.46 when only the emotion clip is copied.
- **Lips:** Rhubarb Lip Sync 1.14.0 (MIT, 87 MB download) runs on the laptop through Rosetta, about 5 seconds a line. Tested on one real line: it found the pause to within 0.03 seconds and closed the lips for the M in "March".
- **Voices of "The Visa":** `daughter_1` and `father_1`, locked by checksum in `code/scripts/spikes/phase2/voices/cast.json`. In the full test, the mixed method scored 0.66 on average against the main clip, simple copying 0.33, and different voices 0.39. It won 17 of 18 lines. Provisional: Claude recommended these voices and the user said to continue.
- **Grey film:** 292 frames, 12.2 seconds, three shots of 73, 121 and 113 rendered frames, with real voices. The father looks down instead of putting down a cup, and the cut to him comes later, so that his shot fits in 121 frames.
