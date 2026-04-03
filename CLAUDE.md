# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Medical imaging data platform ("Plataforma Interactiva de BrainWeb") for managing and visualizing MRI brain image datasets from BrainWeb's Simulated Brain Database (SBD). The project enables systematic download, indexing, and serving of MRI volumes via a REST API, with a planned frontend visualization layer.

The project is primarily in **Spanish** (documentation, commit messages, guides).

## Running the API

```bash
pip install -r DataBase/api/requirements.txt
cd DataBase/api && python app.py
# Runs on http://localhost:5000
```

## Running Tests

```bash
cd DataBase/api && python -m pytest tests/ -v
```

11 integration tests covering: list, pagination, filters, detail, download, 404s, disk existence, path portability.

## Running the Data Downloader

```bash
python DataBase/scripts/download_sbd.py
```

Downloads MRI volumes from BrainWeb API, saves .mnc.gz files to `DataBase/data/raw/`, and logs execution metadata to `DataBase/metadata/runs/`.

## Architecture

**REST API (Flask)** follows a service/route separation pattern:

- `DataBase/api/app.py` — Flask entry point, registers blueprints
- `DataBase/api/config.py` — Centralized path constants (BASE_DIR, DATA_DIR, INDEX_FILE, etc.)
- `DataBase/api/routes/volumes.py` — HTTP endpoints for volumes (list, detail, download)
- `DataBase/api/services/index_service.py` — Loads JSONL index, normalizes any path format (relative, Windows abs, Linux abs) to local absolute paths, filters and paginates
- `DataBase/api/services/file_service.py` — Resolves file paths and validates existence

**Data pipeline:**
- `DataBase/scripts/download_sbd.py` — Downloads from BrainWeb (brainweb1 for normal, brainweb2 for MS), saves .mnc.gz files, writes execution logs
- `DataBase/scripts/rebuild_index.py` — Regenerates index.jsonl by scanning files on disk (portable relative paths)
- `DataBase/config/download_config.json` — Controls which modalities (T1/T2/PD), noise levels (0-9), and RF levels (0/20/40) to download
- `DataBase/metadata/volumes/index.jsonl` — Line-delimited JSON index of all volumes (volume_id, class, modality, noise, rf, path, size_bytes)
- `DataBase/metadata/runs/` — JSON logs per download execution

**Data flow:** BrainWeb API → download_sbd.py → raw files + index.jsonl → index_service → volumes routes → client

## Development Context

Three developers have assigned responsibilities:
- **Manuel**: Volume endpoints (`/api/volumes`) — implemented
- **Camila**: Health, config, runs, stats endpoints (`/api/health`, `/api/config`, `/api/runs`, `/api/stats`) — pending
- **Jhan**: Frontend visualization (Bloque B) — planned

Detailed per-developer guides are in `development_guides/`.

## Key Conventions

- MRI data files (.mnc.gz, .nii.gz) and `DataBase/data/` are gitignored — never commit them
- Volume IDs follow the pattern: `{class}_{modality}_{noise}_{rf}` (e.g., `normal_t1_pn0_rf0`)
- The JSONL index stores portable relative paths (forward slashes, relative to `data/raw/`); run `python DataBase/scripts/rebuild_index.py` to regenerate from disk
- New API endpoint groups should follow the existing pattern: create a route blueprint in `routes/` and a service in `services/`, then register the blueprint in `app.py`
