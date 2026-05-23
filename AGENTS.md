# Agent Notes

- This repo is a couple of standalone Python scripts; there is no package/CI config, so treat it as ad-hoc scripts rather than a buildable project.
- `batch_2_to_79.py` and `finalize_and_check.py` hardcode macOS absolute paths (e.g., `/Users/lingsuimengxuan/...`) and will not work on other machines without updating `VIDEO_DIR` and related paths.
- `batch_2_to_79.py` expects `GEMINI_API_KEY` from a `.env` file loaded at a hardcoded path; adjust the path or env var before running.
- `finalize_and_check.py` runs a worker script `worker_ep.py` for missing episodes; the script is referenced but not present in this repo.
- The repo contains a `.env` with real keys; never read, copy, or commit secrets from it.
