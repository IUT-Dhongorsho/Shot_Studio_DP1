"""Two small ComfyUI nodes: save encoded prompts to disk, and load them back.

They let the text encoder and the video model run in separate processes, because
together they need about all of Kaggle's 29 GB of RAM. LTXVideo's own loader is not
used: it drops the "unprocessed_ltxav_embeds" flag, which changes the result.
"""

from pathlib import Path

import folder_paths
import torch


def _file(name: str) -> Path:
    return Path(folder_paths.get_output_directory()) / f"{name}.cond.pt"


class Phase1SaveConditioning:
    RETURN_TYPES = ()
    FUNCTION = "save"
    OUTPUT_NODE = True
    CATEGORY = "phase1"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"conditioning": ("CONDITIONING",), "name": ("STRING", {"default": ""})}}

    def save(self, conditioning, name):
        torch.save([[tensor, options] for tensor, options in conditioning], _file(name))
        return {"ui": {}}


class Phase1LoadConditioning:
    RETURN_TYPES = ("CONDITIONING",)
    FUNCTION = "load"
    CATEGORY = "phase1"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"name": ("STRING", {"default": ""})}}

    @classmethod
    def IS_CHANGED(cls, name):
        return _file(name).stat().st_mtime

    def load(self, name):
        return (torch.load(_file(name), map_location="cpu", weights_only=True),)


NODE_CLASS_MAPPINGS = {
    "Phase1SaveConditioning": Phase1SaveConditioning,
    "Phase1LoadConditioning": Phase1LoadConditioning,
}
