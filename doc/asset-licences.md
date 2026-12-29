# Asset and model licences

Checked on 29 December 2026.

## Assets

| Asset | Source | Licence | Used in |
| --- | --- | --- | --- |
| Human body mesh, body shapes, expressions, skeleton weights | [MakeHuman](https://github.com/makehumancommunity/makehuman), commit `a8bc2d54ff0a` | CC0 1.0. The program's own code is AGPL and is not used | Phase 1 grey clips |
| Kitchen, props, hair, clothes shape | Made in our own code | Ours | Phase 1 grey clips |
| Reference picture of the daughter | Supplied by the project owner, 29 December 2026. Stated to be AI-made and allowed for this use. **Source app and its terms: to be filled in** | To be confirmed | Phase 1 stills. Not in the repo |

The meshes are downloaded by a script and are not in the repo.

## Models

| Model | Use | Licence |
| --- | --- | --- |
| LTX-2.5 22B, and the Layout to Render LoRA | Realistic video | LTX-2.x Community License. Open weights, **not** an OSI open source licence. Free under $10M yearly revenue. Results must be labelled as machine generated |
| Qwen-Image-Edit 2511, and the Lightning LoRA | Stills | Apache 2.0 |
| Z-Image Turbo | First portrait of a character | Apache 2.0 |
| Wan 2.1 VACE 1.3B | Backup for video, not used yet | Apache 2.0 |

## Code

| Code | Use | Licence |
| --- | --- | --- |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | Runs the models in the notebook. Not copied into this repo | GPL-3.0 |
| [OpenField](https://github.com/wexloops/openfield) `server/graphs/stage.ts` | Reference for the video graph in `code/scripts/spikes/phase1/kaggle/graphs.py` | MIT, (c) 2026 David Wexler / Strangeloop Studios |

Full MIT notice for OpenField:

> MIT License
>
> Copyright (c) 2026 David Wexler / Strangeloop Studios
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.
>
> ---
>
> This license covers OpenField's own source code only.
>
> OpenField does not include, redistribute or sublicense any model weights. The
> models it drives are downloaded from their publishers and carry their own
> terms, some of which restrict commercial use or exclude particular countries.
> See docs/MODELS.md for the license attached to each one.
