# Phase 1: does the idea work on a free GPU?

Three shots of a daughter telling her father about her visa: a wide, a silent close-up, and a close-up of her speaking.
Each has a grey 3D clip. LTX-2.5 must turn them into realistic video of **the same woman**, with **the same camera**.

**Nothing here has run on a GPU yet.** The graphs were compared with the source code of the pinned nodes, not executed.
LTX-2.5 officially needs 32 GB of GPU memory, and Kaggle's T4 has 16 GB, so "it does not fit" is a possible and useful result.

## Do this, in order

### A. Hugging Face (about 5 minutes)

1. Sign in at https://huggingface.co.
2. Open https://huggingface.co/Lightricks/LTX-2.5, read the licence, and accept it.
3. Open https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render and accept that one too.
4. Go to **Settings > Access Tokens** and create a token of type **Read**. Copy it. Never put it in a file, a cell or a chat.

### B. Kaggle setup (about 10 minutes)

5. Sign in with **your own** account. In **Settings**, verify your phone number, or GPU and internet stay locked.
6. Read https://www.kaggle.com/terms and https://www.kaggle.com/aup, and the staff post linked in `doc/decisions.md`. Stop if you think this test is not allowed.
7. **Create > New Dataset.** Upload `code/data/phase1/phase1_batch.zip`. Name it `phase1-batch`. Keep it **Private**.
8. **Create > New Notebook**, then **File > Import Notebook**. Do this for each file in `kaggle/`: `1_portrait.ipynb`, `2_stills.ipynb`, `3_render.ipynb`. Keep them **Private**.
9. In each notebook: **Add Input > Your Datasets > phase1-batch**, and set **Internet on**.
10. In notebook 3: **Add-ons > Secrets**, add a secret named exactly `HF_TOKEN`, paste the token, and tick it for this notebook.

### C. Free check, without a GPU

11. In each notebook set **Accelerator: None** and choose **Run All**. Each must end with "Dry run finished".
    This installs everything, checks the graphs against the real nodes, and checks access to the models. It uses no GPU hours.
    If one stops with an error, send me the error and do not continue.

### D. The real run

12. Look at your GPU hours in **Settings**. You need up to 9 hours in the worst case. Notebooks stop at 1, 2.5 and 5 hours by themselves.
13. **Notebook 1:** choose **GPU T4 x2**, then **Save Version > Save & Run All**. When it is done, open the version and choose the best portrait: real skin, neutral face, clear hairline.
14. **Notebook 2:** **Add Input** and pick the output of notebook 1. Set `PORTRAIT` to your number. GPU T4 x2, **Save & Run All**.
    Then choose one still for each shot. **Reject any still where the head, the hands, the table or the camera moved.** If both versions of a shot are bad, stop and tell me.
15. **Notebook 3:** **Add Input** and pick the output of notebook 2. Set `STILLS`. Check that `HF_TOKEN` is still ticked. GPU T4 x2, **Save & Run All**.
    It renders 768x448 first, then 1280x704. It stops by itself if a shot fails or takes over 30 minutes. **Do not retry it with other settings.**

"Save & Run All" keeps running after you close the browser. If you use an interactive session instead, stop it when you finish, because it uses GPU hours while it is open.

### E. Score

16. Download the output of notebook 3, unzip it, and run this from this folder:

    ```sh
    python3 score.py prepare ~/Downloads/<unzipped folder>
    ```

17. At least two people fill in their own sheet in `code/data/phase1/score/`. The rules are in [SCORING.md](SCORING.md).
18. Run `python3 score.py result`. It prints PASS or FAIL. Send me that, and `summary.json`.

If a session stops early, add its output as an input and run the notebook again. Finished shots are skipped.

## Make the grey clips again

Only needed if you change the scene. Needs Google Chrome and ffmpeg.

```sh
bun install
uv run --project ../../../server python grey/fetch_meshes.py   # once, downloads the CC0 body meshes
uv run --project ../../../server python grey/build_scene.py
bun run clips
python3 make_batch.py
```

The clips have no voice. The mouth shapes in the speaking shot were timed by hand.
