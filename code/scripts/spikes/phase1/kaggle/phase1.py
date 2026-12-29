"""Phase 1 on Kaggle: install ComfyUI, fetch pinned models, run jobs, record what happened.

ComfyUI listens on this machine only (127.0.0.1). Nothing here opens a tunnel.
Each finished job is saved straight away under /kaggle/working/results/<job>/.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

BATCH = Path(__file__).parent
WORK = Path("/kaggle/working")
RESULTS = WORK / "results"
TEMP = Path("/kaggle/temp")  # models go here; it is not saved with the notebook
COMFY = TEMP / "ComfyUI"
PORT = 8188

REPOS = {
    COMFY: ("Comfy-Org/ComfyUI", "908b255d84823bcd8449ce149bdd1ef3706a6490"),
    COMFY / "custom_nodes/ComfyUI-GGUF": ("city96/ComfyUI-GGUF", "6ea2651e7df66d7585f6ffee804b20e92fb38b8a"),
    COMFY / "custom_nodes/ComfyUI-LTXVideo": (
        "Lightricks/ComfyUI-LTXVideo",
        "ced6bad92b82f90028e1e1fd5a37527302550fc5",
    ),
}

ZIMAGE = ("Comfy-Org/z_image_turbo", "6fc90a3b1b653e935a0d175e260736de25b84df5")
QWEN = ("Comfy-Org/Qwen-Image_ComfyUI", "1f12b17be14c89b026c51a91d67c32f84bb047bc")
LTX = ("Lightricks/LTX-2.5", "69ecadd4932572caf956135d41cbcdbd697aa442")
LAYOUT = ("Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render", "892901ee494ccc0b19b0928c68c12c230fa3a06b")

# (repository, revision), file, ComfyUI folder, size in GB
MODELS = {
    "portrait": [
        (ZIMAGE, "split_files/diffusion_models/z_image_turbo_bf16.safetensors", "diffusion_models", 12.31),
        (ZIMAGE, "split_files/text_encoders/qwen_3_4b.safetensors", "text_encoders", 8.04),
        (ZIMAGE, "split_files/vae/ae.safetensors", "vae", 0.34),
    ],
    "stills": [
        (
            ("unsloth/Qwen-Image-Edit-2511-GGUF", "52838251db242ddd8e8d0118de36c71006d7c397"),
            "qwen-image-edit-2511-Q4_K_M.gguf",
            "diffusion_models",
            12.84,
        ),
        (
            ("lightx2v/Qwen-Image-Edit-2511-Lightning", "107d238d68b8387e32843d0b4a2e24ceb0d3ad86"),
            "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
            "loras",
            0.85,
        ),
        (QWEN, "split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors", "text_encoders", 9.38),
        (QWEN, "split_files/vae/qwen_image_vae.safetensors", "vae", 0.25),
    ],
    "render": [
        (
            ("unsloth/LTX-2.5-GGUF", "ac3c540c6025903784336e99b2dc179385c4c3b7"),
            "distilled/ltx-2.5-22b-distilled-UD-Q4_K_XL.gguf",
            "diffusion_models",
            14.0,
        ),
        (LTX, "text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors", "text_encoders", 15.37),
        (LTX, "vae/ltx-2.5-video-vae-bf16.safetensors", "vae", 1.47),
        (
            LTX,
            "latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors",
            "latent_upscale_models",
            1.0,
        ),
        (LAYOUT, "ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors", "loras", 1.31),
    ],
}
GATED = [LTX, LAYOUT]


def sh(*args: str, cwd: Path | None = None) -> None:
    done = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"{' '.join(args)[:200]}\n{done.stdout[-1500:]}\n{done.stderr[-3000:]}")


def gpu_names() -> list[str]:
    if not shutil.which("nvidia-smi"):
        return []
    query = ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]
    return subprocess.run(query, capture_output=True, text=True).stdout.strip().splitlines()


def install() -> None:
    TEMP.mkdir(parents=True, exist_ok=True)
    for folder, (repo, commit) in REPOS.items():
        if not (folder / ".git").exists():
            folder.mkdir(parents=True, exist_ok=True)
            sh("git", "init", "-q", cwd=folder)
            sh("git", "remote", "add", "origin", f"https://github.com/{repo}.git", cwd=folder)
        sh("git", "fetch", "-q", "--depth", "1", "origin", commit, cwd=folder)
        sh("git", "checkout", "-q", "--force", commit, cwd=folder)
    needs = [str(folder / "requirements.txt") for folder in REPOS]
    sh(sys.executable, "-m", "pip", "install", "-q", *[a for n in needs for a in ("-r", n)])
    shutil.copy(BATCH / "conditioning_nodes.py", COMFY / "custom_nodes/phase1_conditioning.py")
    print("Installed. GPU:", gpu_names() or "none (dry run only)")


def hf_token(needed: bool) -> str | None:
    if not needed:
        return None
    from kaggle_secrets import UserSecretsClient

    try:
        return UserSecretsClient().get_secret("HF_TOKEN")
    except Exception as error:
        raise RuntimeError("Add a Kaggle secret named HF_TOKEN (Add-ons > Secrets) and tick it here.") from error


def check_access(stage: str) -> None:
    """Can this account read the gated files? Downloads nothing."""
    from huggingface_hub import HfApi

    repos = {repo for repo, *_ in MODELS[stage]}
    token = hf_token(any(repo in GATED for repo in repos))
    for name, _ in repos:
        try:
            HfApi(token=token).auth_check(name)
        except Exception as error:
            raise RuntimeError(f"No access to {name}. Accept its terms at https://huggingface.co/{name}") from error
        print("Access OK:", name)


def download(stage: str) -> None:
    from huggingface_hub import hf_hub_download

    files = MODELS[stage]
    token = hf_token(any(repo in GATED for repo, *_ in files))
    missing = [f for f in files if not (COMFY / "models" / f[2] / Path(f[1]).name).exists()]
    need, free = sum(f[3] for f in missing), shutil.disk_usage(TEMP).free / 1e9
    if need + 5 > free:
        raise RuntimeError(f"These models need {need:.0f} GB, but only {free:.0f} GB is free in {TEMP}.")
    for (repo, revision), name, folder, size in missing:
        start = time.time()
        got = hf_hub_download(repo, name, revision=revision, token=token, local_dir=TEMP / "hf" / repo)
        target = COMFY / "models" / folder / Path(name).name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(got)
        print(f"{size:5.1f} GB in {time.time() - start:4.0f} s  {Path(name).name}")


class Server:
    """ComfyUI on this machine only."""

    def __init__(self, reserve_gb: float = 0) -> None:
        """reserve_gb keeps GPU memory free for the work. That much more of the model waits in RAM."""
        self.log = (WORK / "comfyui.log").open("a")
        flags = [] if gpu_names() else ["--cpu"]
        if reserve_gb:
            flags += ["--reserve-vram", str(reserve_gb)]
        self.process = subprocess.Popen(
            [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", str(PORT)]
            + ["--disable-auto-launch", "--disable-partner-nodes", *flags],
            cwd=COMFY,
            stdout=self.log,
            stderr=subprocess.STDOUT,
        )
        for _ in range(300):
            if self.process.poll() is not None:
                break
            try:
                self.call("/system_stats")
                return
            except OSError:
                time.sleep(1)
        self.stop()
        raise RuntimeError("ComfyUI did not start:\n" + log_tail())

    def call(self, path: str, body: dict | None = None) -> dict:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=60) as reply:
            return json.loads(reply.read() or b"{}")

    def stop(self) -> None:
        self.process.terminate()
        try:
            self.process.wait(20)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.log.close()

    def __enter__(self) -> "Server":
        return self

    def __exit__(self, *_: object) -> None:
        self.stop()

    def check(self, graph: dict) -> None:
        """Compare a graph with the nodes that are really installed. Needs no models."""
        problems = []
        for key, node in graph.items():
            kind = node["class_type"]
            info = self.call(f"/object_info/{kind}").get(kind)
            if info is None:
                problems.append(f"{key}: node {kind} is not installed")
                continue
            required, optional = info["input"].get("required", {}), info["input"].get("optional", {})
            given = node["inputs"]
            problems += [f"{key} ({kind}): missing input {n}" for n in required if n not in given]
            problems += [
                f"{key} ({kind}): unknown input {n}"
                for n in given
                if n.split(".")[0] not in required and n.split(".")[0] not in optional
            ]
            for name, value in given.items():
                if isinstance(value, list) and value[0] not in graph:
                    problems.append(f"{key} ({kind}): {name} points to {value[0]}, which does not exist")
        if problems:
            raise RuntimeError("The graph does not fit the installed nodes:\n" + "\n".join(problems))
        print(f"Graph OK: {len(graph)} nodes")


def log_tail(lines: int = 40) -> str:
    return "\n".join((WORK / "comfyui.log").read_text(errors="replace").splitlines()[-lines:])


class Peak(threading.Thread):
    """The most GPU memory and RAM used while a job runs."""

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.vram = self.ram = 0.0
        self.running = True

    def run(self) -> None:
        import psutil

        query = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
        while self.running:
            used = subprocess.run(query, capture_output=True, text=True).stdout.split()
            self.vram = max(self.vram, *(int(u) / 1024 for u in used if u.isdigit()), 0.0)
            self.ram = max(self.ram, psutil.virtual_memory().used / 2**30)
            time.sleep(2)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def job_hash(graph: dict, inputs: list[Path], stage: str, note: dict) -> str:
    """Changes when the graph, a prompt, an input file or a model changes."""
    parts = [graph, note, [sha(p) for p in inputs], [[*f[0], f[1]] for f in MODELS[stage]]]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


class Session:
    """Runs jobs one at a time, and refuses to start one that would pass the GPU-time limit."""

    def __init__(self, max_minutes: float, job_minutes: float = 30) -> None:
        self.start, self.max_minutes, self.job_minutes = time.time(), max_minutes, job_minutes
        RESULTS.mkdir(parents=True, exist_ok=True)

    def used(self) -> float:
        return (time.time() - self.start) / 60

    def finished(self, name: str, key: str) -> dict | None:
        """The result of the same job from this session, or from an earlier one added as input."""
        for path in [RESULTS / name / "result.json", *Path("/kaggle/input").glob(f"**/results/{name}/result.json")]:
            if path.exists():
                result = json.loads(path.read_text())
                if result["hash"] == key and result["status"] == "ok":
                    if path.parent != RESULTS / name:
                        shutil.copytree(path.parent, RESULTS / name, dirs_exist_ok=True)
                    return result
        return None

    def run(
        self, server: Server, name: str, graph: dict, inputs: list[Path], stage: str, note: dict, reuse: bool = True
    ) -> dict:
        key = job_hash(graph, inputs, stage, note)
        if reuse and (done := self.finished(name, key)):
            print(f"{name}: already done, skipped")
            return done
        if self.used() + self.job_minutes > self.max_minutes:
            print(f"{name}: not started. {self.used():.0f} of {self.max_minutes:.0f} minutes used.")
            return {"job": name, "status": "not started"}
        for path in inputs:
            shutil.copy(path, COMFY / "input" / path.name)
        peak, start = Peak(), time.time()
        peak.start()
        status, error, files = self._wait(server, graph, start)
        peak.running = False
        minutes = (time.time() - start) / 60
        folder = RESULTS / name
        folder.mkdir(parents=True, exist_ok=True)
        for file in files:
            shutil.copy(file, folder / f"output{file.suffix}")
        result = {
            "job": name,
            "hash": key,
            "status": status,
            "minutes": round(minutes, 2),
            "peak_vram_gb": round(peak.vram, 2),
            "peak_ram_gb": round(peak.ram, 2),
            "gpu": gpu_names(),
            "error": error,
            **note,
        }
        (folder / "graph.json").write_text(json.dumps(graph, indent=1))
        (folder / "result.json").write_text(json.dumps(result, indent=1))
        print(f"{name}: {status}, {minutes:.1f} min, {peak.vram:.1f} GB GPU, {peak.ram:.1f} GB RAM {error[:1500]}")
        return result

    def _wait(self, server: Server, graph: dict, start: float) -> tuple[str, str, list[Path]]:
        try:
            job = server.call("/prompt", {"prompt": graph})["prompt_id"]
        except urllib.error.HTTPError as problem:
            return "rejected", problem.read().decode()[:3000], []
        while True:
            time.sleep(3)
            if server.process.poll() is not None:
                tail = log_tail(200)
                if "out of memory" in tail:
                    return "out of memory", "ComfyUI stopped: out of GPU memory.\n" + tail, []
                return "crashed", "ComfyUI stopped. See comfyui.log.\n" + tail, []
            if time.time() - start > self.job_minutes * 60:
                server.stop()  # the caller must start a new one
                return "too slow", f"Passed the {self.job_minutes:.0f} minute limit.", []
            try:
                entry = server.call(f"/history/{job}").get(job)
            except OSError:
                continue  # busy loading a model
            if not entry:
                continue
            if entry["status"]["status_str"] != "success":
                detail = [m[1] for m in entry["status"]["messages"] if m[0] == "execution_error"]
                text = detail[0]["exception_message"] if detail else log_tail()
                memory = "memory" in text.lower()
                return ("out of memory" if memory else "failed"), text, []
            return (
                "ok",
                "",
                [
                    COMFY / "output" / item["subfolder"] / item["filename"]
                    for output in entry["outputs"].values()
                    for group in output.values()
                    if isinstance(group, list)
                    for item in group
                    if isinstance(item, dict) and item.get("type") == "output"
                ],
            )


def batch() -> dict:
    return json.loads((BATCH / "batch.json").read_text())


def find_result(name: str) -> Path:
    """An output from an earlier notebook that was added as an input."""
    for path in [RESULTS / name, *Path("/kaggle/input").glob(f"**/results/{name}")]:
        for file in sorted(path.glob("output.*")):
            return file
    raise FileNotFoundError(f"{name} not found. Use Add Input and pick the output of the earlier notebook.")


def named_copy(file: Path, name: str) -> Path:
    """ComfyUI loads inputs by file name, so each one needs its own."""
    target = TEMP / "inputs" / f"{name}{file.suffix}"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(file, target)
    return target


def summary() -> None:
    rows = [json.loads(p.read_text()) for p in sorted(RESULTS.glob("*/result.json"))]
    print(f"{'job':32} {'status':14} {'min':>6} {'GPU GB':>7} {'RAM GB':>7}")
    for r in rows:
        print(f"{r['job']:32} {r['status']:14} {r['minutes']:6.1f} {r['peak_vram_gb']:7.1f} {r['peak_ram_gb']:7.1f}")
    (WORK / "summary.json").write_text(json.dumps(rows, indent=1))
