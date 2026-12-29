# Shot Studio

Direct actors in a simple 3D scene, and open-weight AI models turn each approved shot into realistic video.
A university project by Team 13 (SWE 4506, Design Project I).

**Status, 29 December 2026:** the project skeleton runs, and the first model test (Phase 1) is ready to run. There is no editor yet.

- [BUILD_PLAN.md](BUILD_PLAN.md): what we build, and in which order
- [DESIGN.md](DESIGN.md): the interface
- [doc/decisions.md](doc/decisions.md): decisions and checked facts
- [Phase 1 test](code/scripts/spikes/phase1/README.md): how to run it on Kaggle

## Run it

You need [Bun](https://bun.sh) and [uv](https://docs.astral.sh/uv/). uv installs Python 3.12 by itself.

Terminal 1, the server:

```sh
cd code/server
uv sync
uv run uvicorn app.main:app --reload
```

Terminal 2, the web app:

```sh
cd code/client
bun install
bun run dev
```

Open http://localhost:5173. The page shows whether the server is reachable.

**On an external drive (exFAT):** macOS adds `._` files there, and they break Python packages. Put the Python environment on the internal disk before `uv sync`:

```sh
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/shot-studio"
```

PostgreSQL and Redis are not used yet. When they are, `cp .env.example .env`, set a password, and run `docker compose up -d`.

## Check your changes

```sh
cd code/server && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
cd code/client && bun run lint && bun run test && bun run build
```

After changing the API, run `bun run types` in `code/client` to update the TypeScript types.

## Rules

- This repo is public. Never commit tokens, `.env` or files from `code/data/`.
- Work on a branch and open a pull request into `development`. Do not push to `main`.
