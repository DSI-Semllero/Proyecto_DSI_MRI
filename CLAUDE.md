# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Medical imaging data platform ("Plataforma Interactiva de BrainWeb") for managing and visualizing MRI brain image datasets from BrainWeb's Simulated Brain Database (SBD). The project enables systematic download, indexing, and serving of MRI volumes via a REST API, with a planned frontend visualization layer.

The project is primarily in **Spanish** (documentation, commit messages, guides). Commits follow the **Commitizen** convention: `type(scope): description`.

## Running the API

```bash
pip install -r DataBase/api/requirements.txt
cd DataBase/api && python app.py
# Runs on http://localhost:5000
```

## Running the Frontend

```bash
cd frontend && npm install && npm run dev
# Vite dev server with proxy to the API
```

## Running Tests

```bash
cd DataBase/api && python -m pytest tests/ -v
```

11 integration tests covering: list, pagination, filters (class/modality/noise/rf), detail, download, 404s, all 108 volumes exist on disk, and path portability (no backslashes or absolute paths).

## Running the Data Downloader

The download script uses different BrainWeb endpoints per subject:
- **Normal**: `POST /cgi/brainweb1` (alias `ICBM normal`)
- **MS**: `POST /cgi/brainweb2` (alias `AI msles2`)

```bash
# Edit config to select subject ("normal" or "ms")
# Then run:
python DataBase/scripts/download_sbd.py
```

## Rebuilding the Index

If the index is out of sync with files on disk, regenerate it:

```bash
python DataBase/scripts/rebuild_index.py
# Scans DataBase/data/raw/ and writes 108 entries with portable relative paths
```

## Architecture

**REST API (Flask)** follows a service/route separation pattern:

- `DataBase/api/app.py` — Flask entry point, registers blueprints
- `DataBase/api/config.py` — Centralized path constants (BASE_DIR, DATA_DIR, INDEX_FILE, etc.)
- `DataBase/api/routes/volumes.py` — HTTP endpoints for volumes (list, detail, download, NIfTI conversion, 2D slice extraction)
- `DataBase/api/services/index_service.py` — Loads JSONL index, normalizes any path format (relative, Windows abs, Linux abs) to local absolute paths, filters and paginates
- `DataBase/api/services/file_service.py` — Resolves file paths against DATA_DIR, validates existence, and converts MNC to NIfTI format
- `DataBase/api/tests/test_volumes_api.py` — Integration tests using Flask test client

**Data pipeline:**
- `DataBase/scripts/download_sbd.py` — Downloads from BrainWeb (brainweb1 for normal, brainweb2 for MS), saves .mnc.gz files, writes execution logs
- `DataBase/scripts/rebuild_index.py` — Regenerates index.jsonl by scanning files on disk (portable relative paths via `as_posix()`)
- `DataBase/config/download_config.json` — Controls which modalities (T1/T2/PD), noise levels (0-9), and RF levels (0/20/40) to download
- `DataBase/metadata/volumes/index.jsonl` — Line-delimited JSON index of all volumes (volume_id, class, modality, noise, rf, path, size_bytes)
- `DataBase/metadata/runs/` — JSON logs per download execution

**Data flow:** BrainWeb API → download_sbd.py → raw files + index.jsonl → index_service → volumes routes → client

**Frontend (React + Vite):**
- `frontend/` — Single-page application for MRI visualization
- `frontend/src/App.jsx` — Main app component
- `frontend/src/DemoApiViewer.jsx` — Demo component consuming the API
- `frontend/src/MRIViewer.jsx` — MRI volume viewer component
- `frontend/vite.config.js` — Vite config with proxy to Flask API

**Documentation:**
- `DataBase/data/preview/CATALOGO_IMAGENES.md` — Visual catalog of all MRI image categories with sample images
- `development_guides/` — Per-developer step-by-step guides

## Development Context

Three developers have assigned responsibilities:
- **Manuel**: Volume endpoints (`/api/volumes`) — implemented
- **Camila**: Health, config, runs, stats endpoints (`/api/health`, `/api/config`, `/api/runs`, `/api/stats`) — pending
- **Jhan**: Frontend visualization (Bloque B) — in progress (React + Vite app in `frontend/`)

Detailed per-developer guides are in `development_guides/`.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/volumes` | GET | List volumes with pagination and filters (class, modality, noise, rf) |
| `/api/volumes/<volume_id>` | GET | Volume detail |
| `/api/volumes/<volume_id>/download` | GET | Download original .mnc.gz file |
| `/api/volumes/<volume_id>/nifti` | GET | Download volume converted to NIfTI (.nii.gz) on-the-fly |
| `/api/volumes/<volume_id>/slice` | GET | 2D PNG slice extraction. Params: `axis` (axial/sagital/coronal), `index` (slice number) |

## Key Dependencies

- **Flask** — Web framework
- **nibabel** — NIfTI/MNC neuroimaging file I/O
- **numpy** — Array operations for slice extraction
- **Pillow** — PNG image generation for slices

## Key Conventions

- MRI data files (.mnc.gz, .nii.gz) and `DataBase/data/` are gitignored — never commit them (except `DataBase/data/preview/CATALOGO_IMAGENES.md` which is force-added)
- Volume IDs follow the pattern: `{class}_{modality}_pn{noise}_rf{rf}` (e.g., `normal_t1_pn0_rf0`)
- The JSONL index stores portable relative paths (forward slashes, relative to `data/raw/`); run `python DataBase/scripts/rebuild_index.py` to regenerate from disk
- All paths must be cross-platform compatible (Windows + Linux). Use `Path.as_posix()` when writing paths to files, never store absolute paths
- New API endpoint groups should follow the existing pattern: create a route blueprint in `routes/` and a service in `services/`, then register the blueprint in `app.py`
- The API resolves relative paths from the index against `DATA_DIR` (defined in `config.py`) at runtime — this is what makes the same code work on both OSes

## Known Issues

- The `/nifti` and `/slice` endpoints have no integration tests yet
