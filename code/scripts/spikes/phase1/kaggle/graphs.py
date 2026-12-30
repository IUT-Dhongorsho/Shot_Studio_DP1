"""The four ComfyUI graphs for Phase 1, as plain dictionaries.

render() follows the two-stage distilled graph that Lightricks publishes with the
Layout to Render LoRA. The flat version it was checked against is OpenField's
server/graphs/stage.ts (MIT License, (c) 2026 David Wexler / Strangeloop Studios).
"""

from pathlib import Path
from typing import Any

from phase1 import MODELS

Graph = dict[str, dict[str, Any]]


def node(kind: str, **inputs: Any) -> dict[str, Any]:
    return {"class_type": kind, "inputs": inputs}


def names(stage: str) -> list[str]:
    return [Path(file).name for _, file, _, _ in MODELS[stage]]


def portrait(prompt: str, seed: int) -> Graph:
    model, encoder, vae = names("portrait")
    return {
        "model": node("UNETLoader", unet_name=model, weight_dtype="default"),
        "clip": node("CLIPLoader", clip_name=encoder, type="lumina2", device="default"),
        "vae": node("VAELoader", vae_name=vae),
        "shift": node("ModelSamplingAuraFlow", model=["model", 0], shift=3.0),
        "pos": node("CLIPTextEncode", clip=["clip", 0], text=prompt),
        "neg": node("ConditioningZeroOut", conditioning=["pos", 0]),
        "size": node("EmptySD3LatentImage", width=1024, height=1024, batch_size=1),
        "sample": node(
            "KSampler", model=["shift", 0], positive=["pos", 0], negative=["neg", 0], latent_image=["size", 0],
            seed=seed, steps=9, cfg=1.0, sampler_name="res_multistep", scheduler="simple", denoise=1.0,
        ),
        "image": node("VAEDecode", samples=["sample", 0], vae=["vae", 0]),
        "save": node("SaveImage", images=["image", 0], filename_prefix="portrait"),
    }  # fmt: skip


def still(prompt: str, seed: int, grey: str, person: str, width: int, height: int) -> Graph:
    """Picture 1 is the grey frame (layout), picture 2 is the reference portrait."""
    model, lora, encoder, vae = names("stills")
    method = "index_timestep_zero"
    images = {"image1": ["grey", 0], "image2": ["person", 0]}
    return {
        "unet": node("UnetLoaderGGUF", unet_name=model),
        "fast": node("LoraLoaderModelOnly", model=["unet", 0], lora_name=lora, strength_model=1.0),
        "shift": node("ModelSamplingAuraFlow", model=["fast", 0], shift=3.1),
        "norm": node("CFGNorm", model=["shift", 0], strength=1.0),
        "clip": node("CLIPLoader", clip_name=encoder, type="qwen_image", device="default"),
        "vae": node("VAELoader", vae_name=vae),
        "grey": node("LoadImage", image=grey),
        "person": node("LoadImage", image=person),
        "pos": node("TextEncodeQwenImageEditPlus", clip=["clip", 0], prompt=prompt, vae=["vae", 0], **images),
        "neg": node("ConditioningZeroOut", conditioning=["pos", 0]),
        "pos2": node("FluxKontextMultiReferenceLatentMethod", conditioning=["pos", 0], reference_latents_method=method),
        "neg2": node("FluxKontextMultiReferenceLatentMethod", conditioning=["neg", 0], reference_latents_method=method),
        "size": node("EmptySD3LatentImage", width=width, height=height, batch_size=1),
        "sample": node(
            "KSampler", model=["norm", 0], positive=["pos2", 0], negative=["neg2", 0], latent_image=["size", 0],
            seed=seed, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple", denoise=1.0,
        ),
        "image": node("VAEDecode", samples=["sample", 0], vae=["vae", 0]),
        "save": node("SaveImage", images=["image", 0], filename_prefix="still"),
    }  # fmt: skip


def encode(prompts: dict[str, str]) -> Graph:
    graph = {"clip": node("CLIPLoader", clip_name=names("render")[1], type="ltxv", device="default")}
    for name, text in prompts.items():
        graph[f"text_{name}"] = node("CLIPTextEncode", clip=["clip", 0], text=text)
        graph[f"save_{name}"] = node("Phase1SaveConditioning", conditioning=[f"text_{name}", 0], name=name)
    return graph


def render(prompt_name: str, seed: int, grey: str, look: str, height: int) -> Graph:
    """Grey clip + still -> realistic clip. Stage 1 at half size, then twice the size."""
    model, _, vae, upscaler, lora = names("render")

    def guide(cond: str, latent: list[Any], image: str, frame: int, factor: Any, crop: str) -> dict[str, Any]:
        return node(
            "LTXAddVideoICLoRAGuide", positive=[cond, 0], negative=[cond, 1], vae=["vae", 0], latent=latent,
            image=[image, 0], frame_idx=frame, strength=1.0, latent_downscale_factor=factor, crop=crop,
            use_tiled_encode=False, tile_size=256, tile_overlap=64, use_streaming=False, tile_frames=97,
        )  # fmt: skip

    def sample(number: int, sigmas: str) -> Graph:
        guided = f"look{number}"
        return {
            f"noise{number}": node("RandomNoise", noise_seed=seed),
            f"cfg{number}": node("CFGGuider", model=["lora", 0], positive=[guided, 0], negative=[guided, 1], cfg=1.0),
            f"sigmas{number}": node("ManualSigmas", sigmas=sigmas),
            f"sample{number}": node(
                "SamplerCustomAdvanced", noise=[f"noise{number}", 0], guider=[f"cfg{number}", 0],
                sampler=["sampler", 0], sigmas=[f"sigmas{number}", 0], latent_image=[guided, 2],
            ),
            f"crop{number}": node(
                "LTXVCropGuides", positive=[guided, 0], negative=[guided, 1], latent=[f"sample{number}", 0]
            ),
        }  # fmt: skip

    return {
        "vae": node("VAELoader", vae_name=vae),
        "unet": node("UnetLoaderGGUF", unet_name=model),
        "lora": node("LTXICLoRALoaderModelOnly", model=["unet", 0], lora_name=lora, strength_model=1.0),
        "upscaler": node("LatentUpscaleModelLoader", model_name=upscaler),
        "sampler": node("KSamplerSelect", sampler_name="euler_ancestral"),
        "clip_in": node("LoadVideo", file=grey),
        "parts": node("GetVideoComponents", video=["clip_in", 0]),
        "half": node(
            "ResizeImageMaskNode", input=["parts", 0], resize_type="scale shorter dimension",
            **{"resize_type.shorter_size": height // 2}, scale_method="lanczos",
        ),
        "size": node("GetImageSize", image=["half", 0]),
        "look": node("LoadImage", image=look),
        "pos": node("Phase1LoadConditioning", name=prompt_name),
        "neg": node("Phase1LoadConditioning", name="negative"),
        "cond": node("LTXVConditioning", positive=["pos", 0], negative=["neg", 0], frame_rate=["parts", 2]),
        "empty": node("EmptyLTXVLatentVideo", width=["size", 0], height=["size", 1], length=["size", 2], batch_size=1),
        "grey1": guide("cond", ["empty", 0], "half", 0, ["lora", 1], "disabled"),
        "look1": guide("grey1", ["grey1", 2], "look", -1, ["lora", 1], "center"),
        **sample(1, "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"),
        "double": node("LTXVLatentUpsampler", samples=["crop1", 2], upscale_model=["upscaler", 0], vae=["vae", 0]),
        "grey2": guide("cond", ["double", 0], "half", 0, 1.0, "disabled"),
        "look2": guide("grey2", ["grey2", 2], "look", -1, 1.0, "center"),
        **sample(2, "0.909375, 0.725, 0.421875, 0.0"),
        "frames": node(
            "VAEDecodeTiled", samples=["crop2", 2], vae=["vae", 0],
            # 512 ran out of memory on a T4. All frames stay together, so there are no joins in time.
            tile_size=256, overlap=64, temporal_size=128, temporal_overlap=32,
        ),
        "video": node("CreateVideo", images=["frames", 0], fps=["parts", 2]),
        "save": node("SaveVideo", video=["video", 0], filename_prefix="render", format="auto", codec="auto"),
    }  # fmt: skip
